"""Behavior checks for the distributed Doxygen XML converter."""
import importlib.util
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = (Path(__file__).resolve().parents[1] / 'skills/documentation-skills/'
          'doxygen-zensical/templates/doxygen_xml_to_md.py')


@unittest.skipUnless(importlib.util.find_spec('defusedxml'), 'requires defusedxml')
class DoxygenXmlTemplateTests(unittest.TestCase):
    def run_converter(self, xml):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source = root / 'xml'
            source.mkdir()
            (source / 'sample.xml').write_text(xml, encoding='utf-8')
            output = root / 'out'
            result = subprocess.run([sys.executable, str(SCRIPT), '--xml-dir', str(source),
                                     '--out-dir', str(output)], capture_output=True, text=True)
            page = output / 'class_example.md'
            return result, page.read_text(encoding='utf-8') if page.exists() else ''

    def test_valid_xml_produces_reference_page(self):
        result, page = self.run_converter('<doxygen><compounddef kind="class"><compoundname>Example</compoundname><briefdescription><para>Hello</para></briefdescription></compounddef></doxygen>')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('# `Example` (class)', page)
        self.assertIn('Hello', page)

    def test_entity_declaration_is_rejected(self):
        result, page = self.run_converter('<!DOCTYPE doxygen [<!ENTITY x "expanded">]><doxygen><compounddef kind="class"><compoundname>Example</compoundname><briefdescription><para>&x;</para></briefdescription></compounddef></doxygen>')
        self.assertNotEqual(result.returncode, 0)
        self.assertNotIn('expanded', page)
        self.assertIn('EntitiesForbidden', result.stderr)

    def test_malformed_xml_fails(self):
        result, _ = self.run_converter('<doxygen>')
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('ParseError', result.stderr)
