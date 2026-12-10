import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

FIXTURE = Path(__file__).resolve().parents[2] / 'tests/fixtures/porting-artifacts'


class LegacyPortTests(unittest.TestCase):
    def test_resume_twice_keeps_original_scripts_and_profile(self):
        with tempfile.TemporaryDirectory(prefix='legacy project ') as tmp:
            root = Path(tmp)
            shutil.copytree(FIXTURE, root, dirs_exist_ok=True)
            config_path = root / '.nsight-ai-port/config.json'
            before = config_path.read_bytes()
            config = json.loads(before)
            profile = root / '.nsight-ai-port/profiles/case_a/round_1/summary.txt'
            for _ in range(2):
                subprocess.run(['sh', config['build_correctness']], cwd=root, check=True)
                subprocess.run(['sh', config['run_correctness']], cwd=root, check=True)
            self.assertEqual(before, config_path.read_bytes())
            self.assertEqual(profile.read_text(), 'fixture profile\n')
            self.assertTrue(json.loads((root / '.nsight-ai-port/progress.json').read_text())['checkpoint_pending'])

    def test_missing_profile_fails_without_deleting_scripts(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            shutil.copytree(FIXTURE, root, dirs_exist_ok=True)
            (root / '.nsight-ai-port/profiles/case_a/round_1/summary.txt').unlink()
            script = root / '.nsight-ai-port/build_correctness.sh'
            result = subprocess.run(['sh', str(script)], cwd=root)
            self.assertNotEqual(result.returncode, 0)
            self.assertTrue(script.is_file())


class FlavorLegacyCommandTests(unittest.TestCase):
    def test_flavor_cpu_paths_run_recorded_legacy_scripts(self):
        import re
        skill = Path(__file__).resolve().parents[2] / 'skills/nsight-port-cpu-to-gpu'
        guides = ('cpp/kokkos/translation.md', 'cpp/cuda/translation.md',
                  'fortran/openacc/translation-sibling.md',
                  'fortran/openmp/translation-sibling.md')
        for guide in guides:
            with self.subTest(guide=guide), tempfile.TemporaryDirectory(prefix='legacy port ') as tmp:
                section = (skill / 'flavors' / guide).read_text().split('### Dual-path verification', 1)[1]
                commands = re.search(r'```bash\n(.*?)```', section, re.S).group(1)
                cpu = commands.split('# 3. GPU build', 1)[0]
                root = Path(tmp)
                shutil.copytree(FIXTURE, root, dirs_exist_ok=True)
                (root / '.nsight-ai-port/env.sh').write_text('# test environment\n')
                config_path = root / '.nsight-ai-port/config.json'
                config = json.loads(config_path.read_text())
                for key in ('build_correctness', 'run_correctness'):
                    old = root / config[key]
                    replacement = old.with_name(old.stem + ' with spaces.sh')
                    old.rename(replacement)
                    config[key] = str(replacement.relative_to(root))
                config_path.write_text(json.dumps(config))
                subprocess.run(['bash', '-eu', '-c', cpu], cwd=root, check=True)
