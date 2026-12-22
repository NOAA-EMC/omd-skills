"""Regression tests for refresh ownership and installed-tree integrity."""
import hashlib
import json
import os
import shutil
import stat
from pathlib import Path

from tests.installer_fixtures import InstallerTestCase


class InstallerHardeningTests(InstallerTestCase):
    def set_legacy_skill_hash(self, project, target):
        lock = self.ompd(project) / self.LOCK_NAME
        records = [json.loads(line) for line in lock.read_text().splitlines()]
        record = next(row for row in records if row['type'] == 'skill')
        rows = []
        for path in sorted(p for p in target.rglob('*') if p.is_file() and not p.is_symlink()):
            rows.append(f"{path.relative_to(target).as_posix()}\t{hashlib.sha256(path.read_bytes()).hexdigest()}\n\n")
        record['content_hash'] = 'sha256:' + hashlib.sha256(''.join(rows).encode()).hexdigest()
        lock.write_text(''.join(json.dumps(row, separators=(',', ':')) + '\n' for row in records))

    def test_selective_refresh_preserves_unselected_agent(self):
        project = self.make_project()
        self.run_installer(project, '--agents', 'claude,codex', '--skills', 'slurm')
        self.run_installer(project, '--agents', 'codex', '--skills', 'slurm')
        self.assertTrue((Path(project) / '.claude/skills/slurm').is_symlink())
        self.assertIn('.claude/skills/slurm', self.paths_in(project, 'skill'))

    def test_stale_shared_skill_keeps_unselected_owner(self):
        cat = self.make_catalog_copy()
        project = self.make_project()
        self.run_installer(project, '--agents', 'codex,opencode', '--domains', 'hpc-skills',
                           '--mode', 'copy', install_sh=cat / 'install.sh')
        shutil.rmtree(cat / 'skills/hpc-skills/slurm')
        self.run_installer(project, '--agents', 'codex', '--domains', 'hpc-skills',
                           '--mode', 'copy', install_sh=cat / 'install.sh')
        self.assertTrue((Path(project) / '.agents/skills/slurm').is_dir())
        entry = next(row for row in self.lock_entries(project)
                     if row['path'] == '.agents/skills/slurm')
        self.assertEqual(entry['agents'], ['opencode'])
        self.run_installer(project, 'uninstall', '--agents', 'opencode', install_sh=cat / 'install.sh')
        self.assertFalse((Path(project) / '.agents/skills/slurm').exists())

    def test_catalog_and_installed_edits_are_not_overwritten(self):
        cat = self.make_catalog_copy()
        project = self.make_project()
        args = ('--agents', 'codex', '--skills', 'slurm', '--mode', 'copy')
        self.run_installer(project, *args, install_sh=cat / 'install.sh')
        target = Path(project) / '.agents/skills/slurm/SKILL.md'
        target.write_text(target.read_text() + '\nlocal change\n')
        source = cat / 'skills/hpc-skills/slurm/SKILL.md'
        source.write_text(source.read_text() + '\ncatalog change\n')
        self.run_installer(project, *args, install_sh=cat / 'install.sh', check_rc=3)
        self.assertIn('local change', target.read_text())
        self.assertNotIn('catalog change', target.read_text())
        self.run_installer(project, *args, install_sh=cat / 'install.sh', stdin='y\n', env={'OMD_FORCE_INTERACTIVE': '1'})
        self.assertIn('catalog change', target.read_text())
        self.run_installer(project, *args, install_sh=cat / 'install.sh')

    def test_instruction_local_edit_survives_catalog_update(self):
        cat = self.make_catalog_copy()
        project = self.make_project()
        args = ('--agents', 'copilot', '--skills', 'slurm', '--instructions')
        self.run_installer(project, *args, install_sh=cat / 'install.sh')
        rel = '.github/instructions/code-review-generic.instructions.md'
        target = Path(project) / rel
        target.write_text(target.read_text() + '\nlocal change\n')
        source = cat / rel
        source.write_text(source.read_text() + '\ncatalog change\n')
        self.run_installer(project, *args, install_sh=cat / 'install.sh', check_rc=3)
        self.assertIn('local change', target.read_text())
        self.assertNotIn('catalog change', target.read_text())
        self.run_installer(project, *args, install_sh=cat / 'install.sh', stdin='y\n', env={'OMD_FORCE_INTERACTIVE': '1'})
        self.assertIn('catalog change', target.read_text())
        self.run_installer(project, *args, install_sh=cat / 'install.sh')

    def test_replaced_instruction_symlink_survives_refresh_and_uninstall(self):
        project = self.make_project()
        args = ('--agents', 'copilot', '--skills', 'slurm', '--instructions')
        self.run_installer(project, *args)
        target = Path(project) / '.github/instructions/code-review-generic.instructions.md'
        target.unlink()
        target.symlink_to('missing')
        self.run_installer(project, *args, check_rc=3)
        self.run_installer(project, 'uninstall', '--agents', 'copilot')
        self.assertTrue(target.is_symlink())
        self.assertEqual(os.readlink(target), 'missing')

    def test_approved_instruction_symlink_replacement_does_not_modify_target(self):
        project = self.make_project()
        args = ('--agents', 'copilot', '--skills', 'slurm', '--instructions')
        self.run_installer(project, *args)
        target = Path(project) / '.github/instructions/code-review-generic.instructions.md'
        foreign = Path(project) / 'foreign.md'
        foreign.write_text('keep this file\n')
        target.unlink()
        target.symlink_to(foreign)
        self.run_installer(project, *args, stdin='y\n', env={'OMD_FORCE_INTERACTIVE': '1'})
        self.assertFalse(target.is_symlink())
        self.assertEqual(foreign.read_text(), 'keep this file\n')

    def test_link_and_executable_changes_prevent_refresh_and_uninstall(self):
        cat = self.make_catalog_copy()
        source = cat / 'skills/hpc-skills/slurm'
        (source / 'integrity-script').write_text('script\n')
        (source / 'integrity-script').chmod(0o755)
        (source / 'integrity-link').symlink_to('SKILL.md')
        project = self.make_project()
        args = ('--agents', 'codex', '--skills', 'slurm', '--mode', 'copy')
        self.run_installer(project, *args, install_sh=cat / 'install.sh')
        target = Path(project) / '.agents/skills/slurm'
        self.assertTrue((target / 'integrity-script').stat().st_mode & stat.S_IXUSR)
        (target / 'integrity-script').chmod(0o644)
        (target / 'integrity-link').unlink()
        (target / 'integrity-link').symlink_to('missing')
        self.run_installer(project, *args, install_sh=cat / 'install.sh', check_rc=3)
        self.run_installer(project, 'uninstall', '--agents', 'codex', install_sh=cat / 'install.sh')
        self.assertTrue(target.exists())
        self.assertEqual(os.readlink(target / 'integrity-link'), 'missing')
        self.assertFalse((target / 'integrity-script').stat().st_mode & stat.S_IXUSR)

    def test_tree_hash_detects_links_and_executable_bits_independently(self):
        cat = self.make_catalog_copy()
        source = cat / 'skills/hpc-skills/slurm'
        (source / 'integrity-script').write_text('script\n')
        (source / 'integrity-script').chmod(0o755)
        (source / 'integrity-link').symlink_to('SKILL.md')
        for change in ('mode', 'link', 'empty-dir', 'newline-name', 'fifo'):
            with self.subTest(change=change):
                project = self.make_project()
                args = ('--agents', 'codex', '--skills', 'slurm', '--mode', 'copy')
                self.run_installer(project, *args, install_sh=cat / 'install.sh')
                target = Path(project) / '.agents/skills/slurm'
                if change == 'mode':
                    (target / 'integrity-script').chmod(0o644)
                elif change == 'link':
                    (target / 'integrity-link').unlink()
                    (target / 'integrity-link').symlink_to('missing')
                elif change == 'empty-dir':
                    (target / 'local-empty-dir').mkdir()
                elif change == 'newline-name':
                    (target / 'local\nfile').write_text('local')
                else:
                    os.mkfifo(target / 'local-fifo')
                self.run_installer(project, *args, install_sh=cat / 'install.sh', check_rc=3)

    def test_replaced_root_symlink_is_not_removed_or_refreshed(self):
        project = self.make_project()
        args = ('--agents', 'codex', '--skills', 'slurm')
        self.run_installer(project, *args)
        link = Path(project) / '.agents/skills/slurm'
        link.unlink()
        link.symlink_to('/tmp/other-skill')
        self.run_installer(project, *args, check_rc=3)
        self.run_installer(project, 'uninstall', '--agents', 'codex')
        self.assertTrue(link.is_symlink())
        self.assertEqual(os.readlink(link), '/tmp/other-skill')

    def test_catalog_mode_and_link_changes_refresh_clean_copy(self):
        cat = self.make_catalog_copy()
        source = cat / 'skills/hpc-skills/slurm'
        (source / 'integrity-script').write_text('script\n')
        (source / 'integrity-script').chmod(0o755)
        (source / 'integrity-link').symlink_to('SKILL.md')
        project = self.make_project()
        args = ('--agents', 'codex', '--skills', 'slurm', '--mode', 'copy')
        self.run_installer(project, *args, install_sh=cat / 'install.sh')
        (source / 'integrity-script').chmod(0o644)
        (source / 'integrity-link').unlink()
        (source / 'integrity-link').symlink_to('integrity-script')
        self.run_installer(project, *args, install_sh=cat / 'install.sh')
        target = Path(project) / '.agents/skills/slurm'
        self.assertFalse((target / 'integrity-script').stat().st_mode & stat.S_IXUSR)
        self.assertEqual(os.readlink(target / 'integrity-link'), 'integrity-script')
        self.run_installer(project, *args, install_sh=cat / 'install.sh')

    def test_symlink_replaced_by_matching_directory_survives_uninstall(self):
        cat = self.make_catalog_copy()
        project = self.make_project()
        self.run_installer(project, '--agents', 'codex', '--skills', 'slurm', install_sh=cat / 'install.sh')
        target = Path(project) / '.agents/skills/slurm'
        target.unlink()
        shutil.copytree(cat / 'skills/hpc-skills/slurm', target, symlinks=True)
        self.run_installer(project, 'uninstall', '--agents', 'codex', install_sh=cat / 'install.sh')
        self.assertTrue(target.is_dir())

    def test_legacy_hash_migrates_only_when_stage_matches(self):
        cat = self.make_catalog_copy()
        project = self.make_project()
        args = ('--agents', 'codex', '--skills', 'slurm', '--mode', 'copy')
        self.run_installer(project, *args, install_sh=cat / 'install.sh')
        target = Path(project) / '.agents/skills/slurm'
        self.set_legacy_skill_hash(project, target)
        self.run_installer(project, *args, install_sh=cat / 'install.sh')
        record = next(row for row in self.lock_entries(project) if row['type'] == 'skill')
        self.assertTrue(record['content_hash'].startswith('sha256-tree-v2:'))

    def test_legacy_hash_missing_stage_or_changed_mode_is_preserved(self):
        cat = self.make_catalog_copy()
        source = cat / 'skills/hpc-skills/slurm'
        (source / 'integrity-script').write_text('script\n')
        (source / 'integrity-script').chmod(0o755)
        for change in ('missing-stage', 'mode'):
            with self.subTest(change=change):
                project = self.make_project()
                args = ('--agents', 'codex', '--skills', 'slurm', '--mode', 'copy')
                self.run_installer(project, *args, install_sh=cat / 'install.sh')
                target = Path(project) / '.agents/skills/slurm'
                self.set_legacy_skill_hash(project, target)
                if change == 'missing-stage':
                    shutil.rmtree(self.ompd(project) / (self.LOCK_NAME + '.d') / 'skills/slurm')
                else:
                    (target / 'integrity-script').chmod(0o644)
                self.run_installer(project, *args, install_sh=cat / 'install.sh', check_rc=3)
                self.assertTrue(target.exists())
                self.run_installer(project, 'uninstall', '--agents', 'codex', install_sh=cat / 'install.sh')
                self.assertTrue(target.exists())
