import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

SCRIPT = Path(__file__).resolve().parents[2] / 'skills/nsight-port-cpu-to-gpu/scripts/artifact_layout.py'


def load_module():
    spec = importlib.util.spec_from_file_location('artifact_layout', SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class ArtifactLayoutTests(unittest.TestCase):
    def test_names_preserve_identity_and_avoid_collisions(self):
        m = load_module()
        self.assertNotEqual(m.component('a/b'), m.component('a b'))
        self.assertNotIn('/', m.component('../a'))
        self.assertEqual(m.component('hello'), m.component('hello'))

    def test_registers_attempts_and_manifest_without_overwriting(self):
        m = load_module()
        with tempfile.TemporaryDirectory(prefix='project space ') as tmp:
            root = Path(tmp) / '.nsight-ai-port'
            a = m.reserve(root, 'logs', 'case 1', 'round 1', 'kernel/a', 'stdout.log')
            b = m.reserve(root, 'logs', 'case 1', 'round 1', 'kernel/a', 'stdout.log')
            self.assertNotEqual(a, b)
            doc = json.loads((root / 'artifact-manifest.json').read_text())
            self.assertEqual([x['kernel'] for x in doc['artifacts']], ['kernel/a', 'kernel/a'])
            self.assertTrue(a.is_relative_to(root.resolve()))
            self.assertTrue(a.is_file() and b.is_file())

    def test_distinct_contexts_and_invalid_output_are_reported(self):
        m = load_module()
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / 'root with spaces'
            a = m.reserve(root, 'logs', 'p1', '1', 'k1', 'result.log')
            b = m.reserve(root, 'logs', 'p2', '1', 'k2', 'result.log')
            self.assertNotEqual(a, b)
            root2 = Path(tmp) / 'not-a-directory'
            root2.write_text('occupied')
            with self.assertRaises(OSError):
                m.reserve(root2, 'logs', 'p', '1', 'k', 'result.log')

    def test_interrupted_reservation_is_reported_and_preserved(self):
        m = load_module()
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            first = m.reserve(root, 'logs', 'p', 'r', 'k', 'x.log')
            orphan = first.parent.parent / 'attempt-0002'
            orphan.mkdir()
            (orphan / 'partial.log').write_text('keep')
            with self.assertRaisesRegex(ValueError, 'unlisted'):
                m.reserve(root, 'logs', 'p', 'r', 'k', 'x.log')
            self.assertEqual((orphan / 'partial.log').read_text(), 'keep')

    def test_rejects_symlink_escape_and_invalid_name(self):
        m = load_module()
        with tempfile.TemporaryDirectory() as tmp, tempfile.TemporaryDirectory() as outside:
            root = Path(tmp)
            (root / 'logs').symlink_to(outside, target_is_directory=True)
            with self.assertRaises(ValueError):
                m.reserve(root, 'logs', 'p', 'r', 'k', 'x.log')
            with self.assertRaises(ValueError):
                m.reserve(root, 'reports', 'p', 'r', 'k', '../bad')
