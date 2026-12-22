import io
import json
import stat
import tempfile
import unittest
import zipfile
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

import release_preflight as rp


def package(*names):
    stream = io.BytesIO()
    with zipfile.ZipFile(stream, "w") as archive:
        for name in names:
            archive.writestr(name, b"" if isinstance(name, str) and name.endswith("/") else b"payload")
    return stream.getvalue()


def scan(*names, require=()):
    with zipfile.ZipFile(io.BytesIO(package(*names))) as archive:
        return rp.inspect(archive, require)


class TestPreflight(unittest.TestCase):
    def assert_issue(self, reason, *paths):
        result = scan(*paths)
        self.assertIn(reason, [issue["reason"] for issue in result["issues"]])
        self.assertFalse(result["crc_checked"])

    def test_normal_jar(self):
        result = scan("META-INF/", "META-INF/mods.toml", "assets/雪.png",
                      require=["META-INF/mods.toml"])
        self.assertTrue(result["crc_checked"])
        self.assertEqual(result["entries"], 3)
        self.assertEqual(result["bytes"], 14)

    def test_required_is_case_sensitive(self):
        result = scan("data.Json", require=["data.json"])
        self.assertEqual(result["issues"], [{"reason": "missing-file", "path": "data.json"}])

    def test_directory_is_not_file(self):
        self.assert_issue("empty-archive", "docs/")

    def test_segments(self):
        for path in ["../name", "/name", "a//b", "foo.", "foo "]:
            with self.subTest(path=path):
                self.assert_issue("invalid-segment", path)

    def test_reserved_names(self):
        self.assert_issue("reserved-device", "a/Nul.txt")
        self.assert_issue("invalid-character", "C:/file")

    def test_normalization(self):
        self.assert_issue("duplicate-or-collision", "docs/Café.md", "docs/cafe\u0301.md")

    def test_file_can_never_be_parent(self):
        self.assert_issue("file-as-directory", "docs/help.txt", "DOCS")

    def test_private_material(self):
        self.assert_issue("review-private-file", "nested/.env.local")
        self.assertTrue(scan(".env.example")["crc_checked"])

    def test_editor_artifacts(self):
        self.assert_issue("development-file", ".idea/workspace.xml")

    def test_special_entries(self):
        symlink = zipfile.ZipInfo("shortcut")
        symlink.external_attr = (stat.S_IFLNK | 0o777) << 16
        self.assert_issue("special-entry", symlink)

    def test_caps_prevent_data_read(self):
        with patch.object(rp, "MAX_BYTES", 1), patch.object(zipfile.ZipFile, "testzip") as crc:
            self.assert_issue("size-limit", "data")
            crc.assert_not_called()

    def test_cli_with_corruption(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "build.zip"
            for data, expected in [(package("data"), 0),
                                   (package("data").replace(b"payload", b"PAYLOAD"), 1),
                                   (b"broken", 2)]:
                path.write_bytes(data)
                with redirect_stdout(io.StringIO()) as out:
                    self.assertEqual(rp.main([str(path), "--json"]), expected)
                report = json.loads(out.getvalue())
                self.assertEqual(report["crc_checked"], expected == 0)


if __name__ == "__main__":
    unittest.main()
