import io
from pathlib import Path
import tempfile
import unittest
import zipfile

import epmc


class DeploymentChecks(unittest.TestCase):
    def test_identifier_resolution_queries(self):
        self.assertEqual(epmc.identifier_query('41575444'), 'EXT_ID:41575444 AND SRC:MED')
        self.assertEqual(epmc.identifier_query('pmc12856354'), 'PMCID:PMC12856354')
        self.assertEqual(epmc.identifier_query('https://doi.org/10.1167/tvst.15.1.29'), 'DOI:"10.1167/tvst.15.1.29"')
        for value in ('', 'cancer AND open_access:y', '../paper.pdf', '10.1234/x" OR cancer'):
            with self.assertRaises(ValueError):
                epmc.identifier_query(value)

    def test_rejects_login_pages_and_incomplete_xml(self):
        for data, kind in [(b'<html>Sign in</html>', 'pdf'), (b'<html>403 Forbidden</html>', 'xml'), (b'<article><front/></article>', 'xml')]:
            with self.assertRaises(ValueError):
                epmc.validate(data, kind)

    def test_refuses_wrong_checksum_before_writing(self):
        data = b'<article><front><article-meta><title-group><article-title>Test</article-title></title-group></article-meta></front><body><p>Body</p></body></article>'
        with tempfile.TemporaryDirectory() as temp:
            target = Path(temp) / 'test.xml'
            with self.assertRaises(ValueError):
                epmc.save_file(target, data, 'xml', 'https://example.org', '0' * 32)
            self.assertFalse(target.exists())

    def test_preserves_different_existing_file(self):
        data = b'<article><front><article-meta><title-group><article-title>Test</article-title></title-group></article-meta></front><body/></article>'
        with tempfile.TemporaryDirectory() as temp:
            target = Path(temp) / 'test.xml'
            target.write_bytes(b'my existing file')
            with self.assertRaises(FileExistsError):
                epmc.save_file(target, data, 'xml', 'https://example.org')
            self.assertEqual(target.read_bytes(), b'my existing file')

    def test_zip_expansion_limit(self):
        output = io.BytesIO()
        with zipfile.ZipFile(output, 'w', zipfile.ZIP_DEFLATED) as z:
            z.writestr('large.txt', b'x' * 2048)
        original = epmc.CONFIG['max_file_mb']
        try:
            epmc.CONFIG['max_file_mb'] = 0.001
            with self.assertRaises(ValueError):
                epmc.validate(output.getvalue(), 'zip')
        finally:
            epmc.CONFIG['max_file_mb'] = original

    def test_repeated_api_zip_with_changed_timestamp_preserves_original(self):
        def archive(year, content):
            output = io.BytesIO()
            with zipfile.ZipFile(output, 'w') as z:
                member = zipfile.ZipInfo('supplement.txt', date_time=(year, 1, 1, 0, 0, 0))
                z.writestr(member, content)
            return output.getvalue()
        old, new = archive(2025, b'data'), archive(2026, b'data')
        self.assertNotEqual(old, new)
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / 'supp.zip'
            path.write_bytes(old)
            result = epmc.save_file(path, new, 'zip', 'https://example.org')
            self.assertTrue(result['reused_existing'])
            self.assertEqual(path.read_bytes(), old)

    def test_changed_supplement_payload_preserves_original(self):
        def archive(content):
            output = io.BytesIO()
            with zipfile.ZipFile(output, 'w') as z:
                z.writestr('supplement.txt', content)
            return output.getvalue()
        old, new = archive(b'old'), archive(b'new')
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / 'supp.zip'
            path.write_bytes(old)
            with self.assertRaises(FileExistsError):
                epmc.save_file(path, new, 'zip', 'https://example.org')
            self.assertEqual(path.read_bytes(), old)


if __name__ == '__main__':
    unittest.main()
