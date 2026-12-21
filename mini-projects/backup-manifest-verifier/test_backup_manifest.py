"""Tests for backup_manifest, using only synthetic files in a temp dir."""

import tempfile
import unittest
from pathlib import Path

from backup_manifest import build_manifest, hash_file, main, verify_manifest, write_manifest


class BackupManifestTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name) / "backup"
        (self.root / "nested").mkdir(parents=True)
        (self.root / "notes.txt").write_text("hello backup\n", encoding="utf-8")
        (self.root / "nested" / "data.bin").write_bytes(bytes(range(256)))
        self.manifest_path = self.root / "manifest.json"

    def tearDown(self):
        self.tmp.cleanup()

    def test_hash_matches_known_sha256(self):
        empty = Path(self.tmp.name) / "empty"
        empty.write_bytes(b"")
        self.assertEqual(
            hash_file(empty),
            "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
        )

    def test_manifest_uses_relative_posix_paths_and_sizes(self):
        manifest = build_manifest(self.root)
        self.assertEqual(sorted(manifest["files"]), ["nested/data.bin", "notes.txt"])
        self.assertEqual(manifest["files"]["nested/data.bin"]["size"], 256)

    def test_manifest_excludes_itself(self):
        write_manifest(self.root, self.manifest_path)
        report = verify_manifest(self.root, self.manifest_path)
        self.assertEqual(report["ok"], ["nested/data.bin", "notes.txt"])
        self.assertEqual(report["extra"], [])

    def test_changed_file_is_detected(self):
        write_manifest(self.root, self.manifest_path)
        (self.root / "notes.txt").write_text("tampered\n", encoding="utf-8")
        report = verify_manifest(self.root, self.manifest_path)
        self.assertEqual(report["changed"], ["notes.txt"])
        self.assertEqual(report["ok"], ["nested/data.bin"])

    def test_same_size_change_is_detected_by_hash(self):
        write_manifest(self.root, self.manifest_path)
        path = self.root / "notes.txt"
        path.write_text("hello backuX\n", encoding="utf-8")  # same length
        report = verify_manifest(self.root, self.manifest_path)
        self.assertEqual(report["changed"], ["notes.txt"])

    def test_missing_and_extra_files_are_detected(self):
        write_manifest(self.root, self.manifest_path)
        (self.root / "notes.txt").unlink()
        (self.root / "surprise.txt").write_text("new\n", encoding="utf-8")
        report = verify_manifest(self.root, self.manifest_path)
        self.assertEqual(report["missing"], ["notes.txt"])
        self.assertEqual(report["extra"], ["surprise.txt"])

    def test_cli_create_then_verify_exit_codes(self):
        self.assertEqual(main(["create", str(self.root), str(self.manifest_path)]), 0)
        self.assertEqual(main(["verify", str(self.root), str(self.manifest_path)]), 0)
        (self.root / "notes.txt").write_text("changed\n", encoding="utf-8")
        self.assertEqual(main(["verify", str(self.root), str(self.manifest_path)]), 1)

    def test_non_directory_raises(self):
        with self.assertRaises(NotADirectoryError):
            build_manifest(self.root / "notes.txt")


if __name__ == "__main__":
    unittest.main()
