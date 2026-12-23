"""Instruction selection and lifecycle integration tests."""
from pathlib import Path

from tests.installer_fixtures import InstallerTestCase


class InstructionSelectionTests(InstallerTestCase):
    def test_selective_defaults_and_explicit_enable_disable(self):
        project = self.make_project()
        args = ('--agents', 'codex', '--skills', 'slurm')
        self.run_installer(project, *args)
        target = Path(project) / 'AGENTS.md'
        self.assertFalse(target.exists())
        self.run_installer(project, *args, '--instructions')
        self.assertIn('omd-skills:begin', target.read_text())
        self.run_installer(project, *args)
        self.assertTrue(target.exists())
        self.run_installer(project, *args, '--no-instructions')
        self.assertFalse(target.exists())
        self.run_installer(project, 'uninstall', '--agents', 'codex')

    def test_full_install_and_no_instructions(self):
        project = self.make_project()
        self.run_installer(project, '--agents', 'codex')
        self.assertTrue((Path(project) / 'AGENTS.md').exists())
        self.run_installer(project, '--agents', 'codex', '--no-instructions')
        self.assertFalse((Path(project) / 'AGENTS.md').exists())

    def test_shared_block_keeps_other_agent(self):
        project = self.make_project()
        self.run_installer(project, '--agents', 'codex,opencode', '--skills', 'slurm', '--instructions')
        self.run_installer(project, '--agents', 'codex', '--skills', 'slurm', '--no-instructions')
        self.assertTrue((Path(project) / 'AGENTS.md').exists())
        entries = self.lock_entries(project)
        block = next(e for e in entries if e['path'] == 'AGENTS.md')
        self.assertEqual(block['agents'], ['opencode'])

    def test_skills_only_and_instruction_flags_conflict(self):
        project = self.make_project()
        for flag in ('--instructions', '--no-instructions'):
            with self.subTest(flag=flag):
                result = self.run_installer(
                    project, '--agents', 'codex', '--skills-only', flag, check_rc=2
                )
                self.assertIn('cannot be combined', result.stderr)

    def test_user_scope_selective_instruction_lifecycle(self):
        home = self.make_project()
        env = {'HOME': str(home)}
        # Use the user-scope fixture to exercise global adapter destinations.
        import subprocess
        from tests.installer_fixtures import INSTALL_SH
        import os

        run_env = os.environ.copy()
        run_env.update(env)
        run_env.pop('CODEX_HOME', None)
        base = ['bash', str(INSTALL_SH), '--scope', 'user', '--agents', 'codex',
                '--skills', 'slurm', '--no-interactive']
        target = Path(home) / '.codex' / 'AGENTS.md'
        for extra, expected in (([], False), (['--instructions'], True),
                                ([], True), (['--no-instructions'], False)):
            subprocess.run(base + extra, env=run_env, check=True, capture_output=True)
            self.assertEqual(target.exists(), expected)
