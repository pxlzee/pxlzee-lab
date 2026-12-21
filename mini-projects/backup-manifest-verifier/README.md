# Backup Manifest Verifier

Weekend mini-project, 20 December 2026.

## Goal

A backup you cannot verify is just a hope. This small tool records the size
and SHA-256 hash of every file in a directory into a JSON manifest, then
later re-checks the directory against that manifest and reports each file as
`ok`, `changed`, `missing`, or `extra` — so silent corruption, an accidental
edit, or a half-finished copy gets caught instead of trusted.

## How to run

```bash
python3 backup_manifest.py create <directory> <manifest.json>
python3 backup_manifest.py verify <directory> <manifest.json>   # exit 1 on problems
python3 -m unittest -v                                          # 8 tests
```

No dependencies beyond the Python standard library (`hashlib`, `json`,
`pathlib`). The manifest may live inside the backed-up directory; it excludes
itself instead of trying to hash its own contents.

## Result

```text
$ python3 backup_manifest.py create /tmp/backup-demo /tmp/backup-demo/manifest.json
recorded 2 file(s) in /tmp/backup-demo/manifest.json
$ python3 backup_manifest.py verify /tmp/backup-demo /tmp/backup-demo/manifest.json
     ok  notes.txt
     ok  photos/a.jpg
OK: all 2 file(s) match the manifest
# after editing notes.txt:
     ok  photos/a.jpg
changed  notes.txt
FAILED: 1 problem(s) found        (exit code 1)
```

All 8 unit tests pass, including a same-size edit (only the hash catches it),
missing/extra detection, and the CLI exit codes a cron job or script would
rely on.

## What I learned

- File size and modification time are weak evidence: a same-length edit keeps
  both plausible, while a SHA-256 hash changes completely. Verification has
  to hash the content, not trust metadata.
- Relative POSIX paths in the manifest keep it valid after the backup folder
  is moved or restored on another machine; absolute paths would break it.
- A verifier must exclude its own manifest file, or every run reports itself
  as an unexplained extra/changed file and the report stops being trusted.
- Exit codes are part of the interface: `verify` returning 1 on problems is
  what lets a scheduled backup job alert instead of failing silently.
