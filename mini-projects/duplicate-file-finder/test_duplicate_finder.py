"""Tests for duplicate_finder.py -- size grouping + SHA-256 duplicates.

Run from this directory with either:
    python3 -m unittest test_duplicate_finder -v
    python3 test_duplicate_finder.py
"""

import hashlib
import tempfile
import unittest
from pathlib import Path

from duplicate_finder import (
    find_duplicates,
    format_bytes,
    format_report,
    hash_file,
    main,
    total_wasted_bytes,
)


class DuplicateFinderTestCase(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def write(self, relative, content):
        path = self.root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        if isinstance(content, bytes):
            path.write_bytes(content)
        else:
            path.write_text(content)
        return path


class TestHashFile(DuplicateFinderTestCase):
    def test_matches_hashlib_sha256(self):
        path = self.write("a.bin", b"hello duplicates")
        self.assertEqual(
            hash_file(path), hashlib.sha256(b"hello duplicates").hexdigest()
        )

    def test_chunked_reading_gives_same_digest(self):
        data = b"x" * 10000
        path = self.write("big.bin", data)
        # A tiny chunk size forces many reads; the digest must not change.
        self.assertEqual(hash_file(path, chunk_size=7), hashlib.sha256(data).hexdigest())

    def test_empty_file_hashes_to_empty_digest(self):
        path = self.write("empty.txt", "")
        self.assertEqual(hash_file(path), hashlib.sha256(b"").hexdigest())


class TestFindDuplicates(DuplicateFinderTestCase):
    def test_identical_files_are_one_group(self):
        a = self.write("a.txt", "same content here")
        b = self.write("b.txt", "same content here")
        groups = find_duplicates(self.root)
        self.assertEqual(len(groups), 1)
        self.assertEqual(set(groups[0].paths), {a, b})
        self.assertEqual(groups[0].size, len("same content here"))

    def test_unique_files_are_not_flagged(self):
        self.write("a.txt", "first file")
        self.write("b.txt", "second, longer file")
        self.assertEqual(find_duplicates(self.root), [])

    def test_same_size_different_content_is_not_flagged(self):
        # Size grouping alone would pair these; the hash must separate them.
        self.write("a.txt", "aaaaaaaa")
        self.write("b.txt", "bbbbbbbb")
        self.assertEqual(find_duplicates(self.root), [])

    def test_three_copies_form_single_group(self):
        for name in ("one.txt", "two.txt", "three.txt"):
            self.write(name, "triple copy")
        groups = find_duplicates(self.root)
        self.assertEqual(len(groups), 1)
        self.assertEqual(len(groups[0].paths), 3)

    def test_search_is_recursive(self):
        top = self.write("report.txt", "quarterly numbers")
        nested = self.write("archive/2026/report-copy.txt", "quarterly numbers")
        groups = find_duplicates(self.root)
        self.assertEqual(len(groups), 1)
        self.assertEqual(set(groups[0].paths), {top, nested})

    def test_empty_files_ignored_by_default(self):
        self.write("empty-a.txt", "")
        self.write("empty-b.txt", "")
        self.assertEqual(find_duplicates(self.root), [])

    def test_empty_files_included_when_min_size_zero(self):
        self.write("empty-a.txt", "")
        self.write("empty-b.txt", "")
        groups = find_duplicates(self.root, min_size=0)
        self.assertEqual(len(groups), 1)
        self.assertEqual(groups[0].size, 0)

    def test_min_size_filters_small_files(self):
        self.write("small-a.txt", "tiny")
        self.write("small-b.txt", "tiny")
        self.write("big-a.txt", "a much bigger duplicated payload")
        self.write("big-b.txt", "a much bigger duplicated payload")
        groups = find_duplicates(self.root, min_size=10)
        self.assertEqual(len(groups), 1)
        self.assertGreaterEqual(groups[0].size, 10)

    def test_min_size_boundary_is_inclusive(self):
        self.write("a.txt", "12345")
        self.write("b.txt", "12345")
        self.assertEqual(len(find_duplicates(self.root, min_size=5)), 1)
        self.assertEqual(find_duplicates(self.root, min_size=6), [])

    def test_groups_sorted_by_wasted_bytes_descending(self):
        # Small group: 2 copies x 4 B -> 4 B wasted.
        self.write("s1.txt", "smol")
        self.write("s2.txt", "smol")
        # Large group: 3 copies x 100 B -> 200 B wasted, must come first.
        for name in ("l1.txt", "l2.txt", "l3.txt"):
            self.write(name, "L" * 100)
        groups = find_duplicates(self.root)
        self.assertEqual(len(groups), 2)
        self.assertEqual(groups[0].size, 100)
        self.assertEqual(groups[1].size, 4)

    def test_paths_within_group_are_sorted(self):
        self.write("z-last.txt", "ordered")
        self.write("a-first.txt", "ordered")
        groups = find_duplicates(self.root)
        names = [path.name for path in groups[0].paths]
        self.assertEqual(names, sorted(names))

    def test_missing_folder_raises(self):
        with self.assertRaises(NotADirectoryError):
            find_duplicates(self.root / "does-not-exist")

    def test_file_as_root_raises(self):
        path = self.write("not-a-folder.txt", "content")
        with self.assertRaises(NotADirectoryError):
            find_duplicates(path)

    def test_negative_min_size_raises(self):
        with self.assertRaises(ValueError):
            find_duplicates(self.root, min_size=-1)

    def test_symlink_is_not_counted_as_duplicate(self):
        target = self.write("original.txt", "link target content")
        try:
            (self.root / "link.txt").symlink_to(target)
        except (OSError, NotImplementedError):
            self.skipTest("symlinks not supported here")
        self.assertEqual(find_duplicates(self.root), [])


class TestWastedBytesAndReport(DuplicateFinderTestCase):
    def test_wasted_bytes_counts_extra_copies_only(self):
        for name in ("a.txt", "b.txt", "c.txt"):
            self.write(name, "0123456789")  # 10 bytes, 3 copies
        groups = find_duplicates(self.root)
        self.assertEqual(groups[0].wasted_bytes, 20)
        self.assertEqual(total_wasted_bytes(groups), 20)

    def test_total_wasted_bytes_of_no_groups_is_zero(self):
        self.assertEqual(total_wasted_bytes([]), 0)

    def test_format_bytes_units(self):
        self.assertEqual(format_bytes(0), "0 B")
        self.assertEqual(format_bytes(512), "512 B")
        self.assertEqual(format_bytes(1024), "1.0 KiB")
        self.assertEqual(format_bytes(1536), "1.5 KiB")
        self.assertEqual(format_bytes(1024 * 1024), "1.0 MiB")

    def test_report_when_nothing_found(self):
        self.write("only.txt", "unique")
        report = format_report(find_duplicates(self.root), self.root)
        self.assertIn("No duplicate files found.", report)

    def test_report_lists_copies_and_reclaimable(self):
        self.write("a.txt", "duplicated payload")
        self.write("sub/b.txt", "duplicated payload")
        report = format_report(find_duplicates(self.root), self.root)
        self.assertIn("2 copies", report)
        self.assertIn("a.txt", report)
        self.assertIn("b.txt", report)
        self.assertIn("1 duplicate group(s)", report)
        self.assertIn("Nothing was deleted", report)

    def test_scan_never_deletes_anything(self):
        a = self.write("a.txt", "keep me")
        b = self.write("b.txt", "keep me")
        find_duplicates(self.root)
        self.assertTrue(a.exists())
        self.assertTrue(b.exists())


class TestMain(DuplicateFinderTestCase):
    def test_main_on_folder_returns_zero(self):
        self.write("a.txt", "cli content")
        self.write("b.txt", "cli content")
        self.assertEqual(main([str(self.root)]), 0)

    def test_main_on_missing_folder_returns_two(self):
        self.assertEqual(main([str(self.root / "nope")]), 2)


if __name__ == "__main__":
    unittest.main()
