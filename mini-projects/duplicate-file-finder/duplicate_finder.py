"""Duplicate file finder (stdlib only).

Scans a folder recursively and reports groups of files with identical
content. Two cheap tricks keep it fast:

1. Group by file size first -- files with different sizes can never be
   duplicates, so most files never get hashed at all.
2. Only SHA-256 the files that share a size, reading them in chunks so
   large files do not have to fit in memory.

This tool only *reports* duplicates. It never deletes or moves anything;
deciding which copy to keep is a human decision.

Usage:
    python3 duplicate_finder.py [folder] [--min-size BYTES]

Without a folder it runs a small self-contained demo in a temp directory.
"""

from __future__ import annotations

import argparse
import hashlib
import os
import sys
import tempfile
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path

CHUNK_SIZE = 64 * 1024


@dataclass(frozen=True)
class DuplicateGroup:
    """Files that share the same size and SHA-256 digest."""

    digest: str
    size: int
    paths: tuple[Path, ...]

    @property
    def wasted_bytes(self) -> int:
        """Bytes reclaimable if all but one copy were removed."""
        return self.size * (len(self.paths) - 1)


def hash_file(path: Path, chunk_size: int = CHUNK_SIZE) -> str:
    """Return the SHA-256 hex digest of a file, read in chunks."""
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(chunk_size), b""):
            digest.update(chunk)
    return digest.hexdigest()


def find_duplicates(root: Path, min_size: int = 1) -> list[DuplicateGroup]:
    """Find duplicate files under ``root`` (recursive).

    Files smaller than ``min_size`` bytes are ignored; the default of 1
    skips empty files, which are all trivially "duplicates" of each other.
    Symlinks are not followed, so a link never duplicates its target.
    Groups are sorted by wasted bytes, largest first.
    """
    root = Path(root)
    if not root.is_dir():
        raise NotADirectoryError(f"not a directory: {root}")
    if min_size < 0:
        raise ValueError("min_size must be >= 0")

    by_size: dict[int, list[Path]] = defaultdict(list)
    for dirpath, _dirnames, filenames in os.walk(root, followlinks=False):
        for name in filenames:
            path = Path(dirpath) / name
            if path.is_symlink():
                continue
            try:
                size = path.stat().st_size
            except OSError:
                continue  # vanished or unreadable mid-scan; skip it
            if size >= min_size:
                by_size[size].append(path)

    groups: list[DuplicateGroup] = []
    for size, paths in by_size.items():
        if len(paths) < 2:
            continue  # unique size: cannot be a duplicate, never hashed
        by_digest: dict[str, list[Path]] = defaultdict(list)
        for path in paths:
            try:
                by_digest[hash_file(path)].append(path)
            except OSError:
                continue
        for digest, dupes in by_digest.items():
            if len(dupes) >= 2:
                groups.append(
                    DuplicateGroup(
                        digest=digest,
                        size=size,
                        paths=tuple(sorted(dupes)),
                    )
                )

    groups.sort(key=lambda group: (-group.wasted_bytes, group.digest))
    return groups


def total_wasted_bytes(groups: list[DuplicateGroup]) -> int:
    return sum(group.wasted_bytes for group in groups)


def format_bytes(count: int) -> str:
    value = float(count)
    for unit in ("B", "KiB", "MiB", "GiB"):
        if value < 1024 or unit == "GiB":
            return f"{value:.0f} {unit}" if unit == "B" else f"{value:.1f} {unit}"
        value /= 1024
    return f"{value:.1f} GiB"  # pragma: no cover - loop always returns


def format_report(groups: list[DuplicateGroup], root: Path) -> str:
    lines = [f"Scanned: {root}"]
    if not groups:
        lines.append("No duplicate files found.")
        return "\n".join(lines)
    for group in groups:
        lines.append(
            f"\n{len(group.paths)} copies x {format_bytes(group.size)}"
            f"  sha256:{group.digest[:12]}..."
            f"  (wasted {format_bytes(group.wasted_bytes)})"
        )
        for path in group.paths:
            lines.append(f"  {path}")
    lines.append(
        f"\n{len(groups)} duplicate group(s), "
        f"{format_bytes(total_wasted_bytes(groups))} reclaimable "
        "if you keep one copy of each."
    )
    lines.append("Nothing was deleted -- this tool only reports.")
    return "\n".join(lines)


def run_demo() -> int:
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / "notes").mkdir()
        (root / "report.txt").write_text("quarterly numbers\n" * 50)
        (root / "notes" / "report-copy.txt").write_text("quarterly numbers\n" * 50)
        (root / "notes" / "report-backup.txt").write_text("quarterly numbers\n" * 50)
        (root / "unique.txt").write_text("only one of me\n")
        # Same size as unique.txt? No -- different content, padded to match
        # report.txt's size on purpose: size alone must not flag it.
        (root / "same-size-different.txt").write_text("x" * (root / "report.txt").stat().st_size)
        (root / "empty-a.txt").write_text("")
        (root / "empty-b.txt").write_text("")
        print(format_report(find_duplicates(root), root))
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("folder", nargs="?", help="folder to scan (default: demo)")
    parser.add_argument(
        "--min-size",
        type=int,
        default=1,
        help="ignore files smaller than this many bytes (default: 1)",
    )
    args = parser.parse_args(argv)
    if args.folder is None:
        return run_demo()
    root = Path(args.folder)
    try:
        groups = find_duplicates(root, min_size=args.min_size)
    except (NotADirectoryError, ValueError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 2
    print(format_report(groups, root))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
