"""Create and verify a SHA-256 manifest for a directory of files.

A backup is only trustworthy if you can prove its contents are unchanged.
This tool records the size and SHA-256 hash of every file under a directory
into a JSON manifest, then later re-checks the directory against that
manifest and reports files that are missing, changed, or newly added.

Standard library only. Paths in the manifest are relative POSIX paths, so a
manifest stays valid when the backup folder is moved to another machine.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

CHUNK_SIZE = 64 * 1024


def hash_file(path: Path) -> str:
    """Return the SHA-256 hex digest of a file, read in chunks."""
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(CHUNK_SIZE), b""):
            digest.update(chunk)
    return digest.hexdigest()


def build_manifest(root: Path, exclude: Path | None = None) -> dict:
    """Hash every regular file under ``root`` into a manifest dict.

    ``exclude`` is typically the manifest file itself when it lives inside
    the directory being backed up; it must not hash itself.
    """
    root = root.resolve()
    if not root.is_dir():
        raise NotADirectoryError(f"not a directory: {root}")
    excluded = exclude.resolve() if exclude is not None else None

    files: dict[str, dict] = {}
    for path in sorted(root.rglob("*")):
        if not path.is_file() or path.is_symlink():
            continue
        if excluded is not None and path.resolve() == excluded:
            continue
        relative = path.relative_to(root).as_posix()
        files[relative] = {"sha256": hash_file(path), "size": path.stat().st_size}
    return {"algorithm": "sha256", "files": files}


def write_manifest(root: Path, manifest_path: Path) -> dict:
    """Build a manifest for ``root`` and write it as sorted JSON."""
    manifest = build_manifest(root, exclude=manifest_path)
    manifest_path.write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    return manifest


def verify_manifest(root: Path, manifest_path: Path) -> dict:
    """Compare ``root`` against a saved manifest.

    Returns {"ok": [...], "changed": [...], "missing": [...], "extra": [...]}
    with sorted relative paths in each list.
    """
    saved = json.loads(manifest_path.read_text(encoding="utf-8"))
    expected: dict = saved["files"]
    current = build_manifest(root, exclude=manifest_path)["files"]

    ok, changed, missing = [], [], []
    for relative, record in expected.items():
        if relative not in current:
            missing.append(relative)
        elif current[relative] != record:
            changed.append(relative)
        else:
            ok.append(relative)
    extra = [relative for relative in current if relative not in expected]
    return {
        "ok": sorted(ok),
        "changed": sorted(changed),
        "missing": sorted(missing),
        "extra": sorted(extra),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    subparsers = parser.add_subparsers(dest="command", required=True)

    create = subparsers.add_parser("create", help="write a manifest for a directory")
    create.add_argument("directory", type=Path)
    create.add_argument("manifest", type=Path)

    verify = subparsers.add_parser("verify", help="check a directory against a manifest")
    verify.add_argument("directory", type=Path)
    verify.add_argument("manifest", type=Path)

    args = parser.parse_args(argv)

    if args.command == "create":
        manifest = write_manifest(args.directory, args.manifest)
        print(f"recorded {len(manifest['files'])} file(s) in {args.manifest}")
        return 0

    report = verify_manifest(args.directory, args.manifest)
    for label in ("ok", "changed", "missing", "extra"):
        for relative in report[label]:
            print(f"{label:>7}  {relative}")
    problems = report["changed"] + report["missing"] + report["extra"]
    if problems:
        print(f"FAILED: {len(problems)} problem(s) found")
        return 1
    print(f"OK: all {len(report['ok'])} file(s) match the manifest")
    return 0


if __name__ == "__main__":
    sys.exit(main())
