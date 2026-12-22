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
