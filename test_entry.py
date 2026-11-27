"""TDD-lite tests for the news-image-20261126 entry.

Run: python3 test_entry.py
Checks, per the kit gate (RULES.txt):
  1. main.py exists and imports stdlib only (no PIL, no network).
  2. Running it twice writes byte-identical entry.png (determinism).
  3. entry.png is a whole PNG, 1024x1024, at most 1 MiB.
  4. The program honours MAKEFUN_OUTPUT_DIR and resolves paths
     from the script location, not the working directory.
"""
import ast
import hashlib
import os
import struct
import subprocess
import sys
import tempfile
from pathlib import Path

ENTRY_DIR = Path(__file__).resolve().parent
MAIN = ENTRY_DIR / "main.py"

FAILURES = []


def check(name, ok, detail=""):
    print(("PASS " if ok else "FAIL ") + name + (f" -- {detail}" if detail else ""))
    if not ok:
        FAILURES.append(name)


def test_stdlib_only():
    src = MAIN.read_text(encoding="utf-8")
    tree = ast.parse(src)
    allowed = {
        "binascii", "hashlib", "os", "struct", "sys", "zlib",
        "math", "pathlib", "typing",
    }
    bad = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for a in node.names:
                if a.name.split(".")[0] not in allowed:
                    bad.add(a.name)
        elif isinstance(node, ast.ImportFrom):
            if node.module and node.module.split(".")[0] not in allowed:
                bad.add(node.module)
    check("stdlib-only imports", not bad, f"non-stdlib: {sorted(bad)}" if bad else "ok")
    check("no network calls in main.py",
          "urllib" not in src and "socket" not in src and "requests" not in src)


def run_main(out_dir, cwd):
    env = dict(os.environ, MAKEFUN_OUTPUT_DIR=str(out_dir))
    return subprocess.run(
        [sys.executable, str(MAIN)], env=env, cwd=cwd,
        capture_output=True, text=True, timeout=120,
    )


def png_dims(path):
    data = path.read_bytes()
    assert data[:8] == b"\x89PNG\r\n\x1a\n", "not a PNG signature"
    w, h = struct.unpack(">II", data[16:24])
    assert data[12:16] == b"IHDR"
    return w, h, len(data)


def test_build_and_gate():
    with tempfile.TemporaryDirectory() as td:
        out1 = Path(td) / "out1"
        out2 = Path(td) / "out2"
        # run from a different cwd on purpose: paths must not depend on cwd
        r1 = run_main(out1, cwd=td)
        check("run 1 exits 0", r1.returncode == 0, r1.stderr.strip()[-300:])
        r2 = run_main(out2, cwd=td)
        check("run 2 exits 0", r2.returncode == 0, r2.stderr.strip()[-300:])
        p1, p2 = out1 / "entry.png", out2 / "entry.png"
        check("entry.png written (run 1)", p1.exists())
        check("entry.png written (run 2)", p2.exists())
        if p1.exists() and p2.exists():
            h1 = hashlib.sha256(p1.read_bytes()).hexdigest()
            h2 = hashlib.sha256(p2.read_bytes()).hexdigest()
            check("deterministic bytes", h1 == h2, h1[:16])
            w, h, size = png_dims(p1)
            check("PNG 1024x1024", (w, h) == (1024, 1024), f"{w}x{h}")
            check("PNG <= 1 MiB", size <= 1_048_576, f"{size} bytes")
            check("PNG non-trivial size", size > 10_000, f"{size} bytes")


def main():
    check("main.py exists", MAIN.exists())
    if MAIN.exists():
        test_stdlib_only()
        test_build_and_gate()
    print()
    if FAILURES:
        print(f"{len(FAILURES)} FAILING: {FAILURES}")
        sys.exit(1)
    print("ALL TESTS GREEN")


if __name__ == "__main__":
    main()
