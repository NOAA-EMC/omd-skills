"""Behavior checks for the distributed Doxygen XML converter."""
import importlib.util
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = (Path(__file__).resolve().parents[1] / 'skills/documentation-skills/'
          'doxygen-zensical/templates/doxygen_xml_to_md.py')


@unittest.skipUnless(importlib.util.find_spec('defusedxml'), 'requires defusedxml')
class DoxygenXmlTemplateTests(unittest.TestCase):
    def setUp(self):
        self._temp = tempfile.TemporaryDirectory()
        self.addCleanup(self._temp.cleanup)
        self._out = Path(self._temp.name) / 'out'

    def run_converter(self, xml, extra=None):
        root = Path(self._temp.name)
        source = root / 'xml'
        if source.exists():
            shutil.rmtree(source)
        if self._out.exists():
            shutil.rmtree(self._out)
        source.mkdir()
        (source / 'sample.xml').write_text(xml, encoding='utf-8')
        for name, body in (extra or {}).items():
            (source / name).write_text(body, encoding='utf-8')
        result = subprocess.run([sys.executable, str(SCRIPT), '--xml-dir', str(source),
                                 '--out-dir', str(self._out)], capture_output=True, text=True)
        return result, self.read_page('class_example.md')

    def read_page(self, name):
        page = self._out / name
        return page.read_text(encoding='utf-8') if page.exists() else ''

    def read_index(self):
        return self.read_page('index.md')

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

    def test_member_anchor_and_summary_table(self):
        xml = ('<doxygen><compounddef kind="class" id="c1"><compoundname>Grid</compoundname>'
               '<briefdescription><para>Grid of values.</para></briefdescription>'
               '<sectiondef kind="public-func"><memberdef kind="function" id="c1_m1">'
               '<type>void</type><definition>void resize</definition>'
               '<argsstring>(int n)</argsstring><name>resize</name>'
               '<param><type>int</type><declname>n</declname></param>'
               '<briefdescription><para>Resize.</para></briefdescription>'
               '</memberdef></sectiondef></compounddef></doxygen>')
        result, _ = self.run_converter(xml)
        self.assertEqual(result.returncode, 0, result.stderr)
        page = self.read_page('class_grid.md')
        self.assertIn('## API summary', page)
        self.assertIn('[`resize(n)`](#member-c1_m1)', page)
        self.assertIn('<a id="member-c1_m1"></a>', page)
        self.assertIn('## Methods details', page)

    def test_reference_becomes_cross_page_link(self):
        xml = ('<doxygen><compounddef kind="class" id="c1"><compoundname>helm::Grid</compoundname>'
               '<sectiondef kind="public-func"><memberdef kind="function" id="c1_m1">'
               '<type><ref refid="ns1">helm</ref> Grid</type>'
               '<definition>helm::Grid make</definition><argsstring>()</argsstring>'
               '<name>make</name></memberdef></sectiondef></compounddef></doxygen>')
        result, _ = self.run_converter(
            xml,
            extra={'namespace_helm.xml': '<doxygen><compounddef kind="namespace" id="ns1">'
                   '<compoundname>helm</compoundname></compounddef></doxygen>'})
        self.assertEqual(result.returncode, 0, result.stderr)
        page = self.read_page('class_helm_grid.md')
        self.assertIn('](namespace_helm.md)', page)

    def test_bracketed_text_is_escaped(self):
        xml = ('<doxygen><compounddef kind="class" id="c1"><compoundname>Example</compoundname>'
               '<briefdescription><para>Uses [in] and [out].</para></briefdescription>'
               '</compounddef></doxygen>')
        result, page = self.run_converter(xml)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('\\[in\\]', page)
        self.assertIn('\\[out\\]', page)

    def test_grouped_index_lists_namespaces_and_types(self):
        result, _ = self.run_converter(
            '<doxygen><compounddef kind="class" id="c1"><compoundname>helm::Grid</compoundname>'
            '</compounddef></doxygen>',
            extra={'namespace_helm.xml': '<doxygen><compounddef kind="namespace" id="ns1">'
                   '<compoundname>helm</compoundname></compounddef></doxygen>'})
        self.assertEqual(result.returncode, 0, result.stderr)
        index = self.read_index()
        self.assertIn('## Namespaces', index)
        self.assertIn('## Classes and Structs', index)

    def test_pipe_in_compound_brief_is_escaped_in_summary_table(self):
        result, _ = self.run_converter(
            '<doxygen><compounddef kind="class" id="c1"><compoundname>helm::Widget</compoundname>'
            '<briefdescription><para>a | b</para></briefdescription>'
            '</compounddef></doxygen>',
            extra={'namespace_helm.xml': '<doxygen><compounddef kind="namespace" id="ns1">'
                   '<compoundname>helm</compoundname></compounddef></doxygen>'})
        self.assertEqual(result.returncode, 0, result.stderr)
        page = self.read_page('namespace_helm.md')
        self.assertIn('a \\| b', page)
