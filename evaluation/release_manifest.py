"""Verify a release checkout without Git, or explicitly refresh its tracked file list."""
import argparse
import hashlib
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "RELEASE-MANIFEST.sha256"


def sha(name):
    path = ROOT / name
    if not path.resolve().is_relative_to(ROOT) or path.is_symlink():
        raise ValueError(f"Unexpected path: {name}")
    return hashlib.sha256(path.read_bytes()).hexdigest()


def tracked():
    output = subprocess.check_output(["git", "ls-files", "-z"], cwd=ROOT)
    return set(output.decode("utf8").split("\0")) - {"", MANIFEST.name}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="Hash tracked worktree files after staging additions")
    args = parser.parse_args()
    if args.write:
        data = "".join(f"{sha(name)}  {name}\n" for name in sorted(tracked()))
        MANIFEST.write_bytes(data.encode("utf8"))
    seen = set()
    for line in MANIFEST.read_text("utf-8-sig").splitlines():
        digest, name = line.split("  ", 1)
        if name in seen or sha(name) != digest:
            raise ValueError(f"Duplicate or modified file: {name}")
        seen.add(name)
    if not seen:
        raise ValueError("Empty release manifest")
    if (ROOT / ".git").exists():
        diff = seen ^ tracked()
        if diff:
            raise ValueError(f"Manifest differs from Git index: {sorted(diff)[:10]}")
    print(f"Verified {len(seen)} release files")


if __name__ == "__main__":
    main()
