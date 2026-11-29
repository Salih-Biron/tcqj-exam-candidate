#!/usr/bin/env python3
"""Verify reconstruction files against the SHA-256 and sizes in an artifact index."""

import argparse
import hashlib
import json
from pathlib import Path


def verify_run(run_dir: Path) -> int:
    index_path = run_dir / "artifacts" / "artifacts.json"
    artifacts = json.loads(index_path.read_text(encoding="utf-8"))["artifacts"]
    if not artifacts:
        raise ValueError(f"{index_path}: empty artifact index")

    for artifact in artifacts.values():
        path = run_dir / artifact["path"]
        size = path.stat().st_size
        if size != artifact["bytes"]:
            raise ValueError(f"{path}: expected {artifact['bytes']} bytes, found {size}")
        with path.open("rb") as stream:
            digest = hashlib.file_digest(stream, "sha256").hexdigest()
        if digest != artifact["sha256"]:
            raise ValueError(f"{path}: SHA-256 mismatch")

    return len(artifacts)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run_dir", nargs="+", type=Path)
    for run_dir in parser.parse_args().run_dir:
        try:
            count = verify_run(run_dir)
        except (OSError, ValueError, KeyError) as error:
            parser.exit(status=1, message=f"{run_dir}: {error}\n")
        print(f"{run_dir}: verified {count} artifact files")


if __name__ == "__main__":
    main()
