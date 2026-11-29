"""Regression checks for the documentation freshness template."""
import os
import runpy
import tempfile
import unittest
from pathlib import Path

SCRIPT = (Path(__file__).resolve().parents[1] / 'skills/documentation-skills/'
          'diataxis-docs/templates/diataxis_check.py')


class DiataxisTemplateTests(unittest.TestCase):
    def test_git_blob_oid_treats_dash_prefixed_name_as_file(self):
        git_blob_oid = runpy.run_path(str(SCRIPT))['git_blob_oid']
        previous = Path.cwd()
        with tempfile.TemporaryDirectory() as temp:
            try:
                os.chdir(temp)
                Path('-w').write_text('hello\n', encoding='utf-8')
                self.assertEqual(git_blob_oid(Path('-w')), 'ce013625030ba8dba906f756967f9e9ca394464a')
            finally:
                os.chdir(previous)
