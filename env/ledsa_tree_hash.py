# -*- coding: utf-8 -*-
"""Fingerprint of a LEDSA source tree (to show that the tree used is identical in content to a release tag).

Recipe: all files except __pycache__/ and *.pyc; for each file, sorted by the bytes of its relative path (POSIX
separators), the line  path NUL sha256(content with CRLF -> LF) LF ; SHA-256 over all lines.
Usage: python env/ledsa_tree_hash.py <root>   -> number of files and the SHA-256
"""
import hashlib
import sys
from pathlib import Path


def tree_hash(root):
    root = Path(root)
    files = [p for p in root.rglob("*")
             if p.is_file() and "__pycache__" not in p.parts and p.suffix != ".pyc"]
    lines = []
    for p in files:
        rel = p.relative_to(root).as_posix().encode("utf-8")
        h = hashlib.sha256(p.read_bytes().replace(b"\r\n", b"\n")).hexdigest().encode("ascii")
        lines.append((rel, rel + b"\0" + h + b"\n"))
    total = hashlib.sha256(b"".join(line for _, line in sorted(lines))).hexdigest()
    return len(files), total


if __name__ == "__main__":
    n, h = tree_hash(sys.argv[1])
    print(f"{n} files, sha256 {h}")
