"""5.0 #145: the same files every build. tools/build_content.py is run twice
into two folders; every file it writes (the parts, their list and the full
zip) must come out byte for byte the same.
Run from the repo root: python3 tests/reproducible_build_test.py"""
import hashlib
import pathlib
import subprocess
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent


def build(out):
    subprocess.run([sys.executable, str(ROOT / "tools" / "build_content.py"), "--version", "0.0.0-repro",
                    "--out", str(out), "--zip"], check=True, capture_output=True, cwd=ROOT)
    return {p.relative_to(out).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(out.rglob("*")) if p.is_file()}


def main():
    with tempfile.TemporaryDirectory() as a, tempfile.TemporaryDirectory() as b:
        first = build(pathlib.Path(a))
        second = build(pathlib.Path(b))
    differ = sorted(k for k in set(first) | set(second) if first.get(k) != second.get(k))
    for k in differ[:20]:
        print("  differs:", k)
    print(f"{len(first)} files, {len(differ)} differ")
    sys.exit(1 if differ or not first else 0)


if __name__ == "__main__":
    main()
