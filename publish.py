#!/usr/bin/env python3
"""Packs a car or stage and adds it to the signed list, catalogue.txt.

    ./publish.py ID FOLDER    a new version
    ./publish.py              only the pictures, as they are now

ID is a manifest in packs/, FOLDER the finished car or stage. The archive goes to out/. A pack's pictures are
pictures/ID/*.jpg, 1280x720, in the order of their names: the first is its card's in the launcher. They can change
without a new version. Nothing leaves this computer: the commands that publish it are printed. $RERBR is the launcher
that packs (default: the release build in the rerbr checkout beside this repository's); $RERBR_KEY is the private key
(default: ~/.config/rerbr/catalogue-key.pem).
"""

import hashlib
import json
import os
import pathlib
import subprocess
import sys
import tempfile

HERE = pathlib.Path(__file__).resolve().parent
LIST = HERE / "catalogue.txt"
RELEASES = "https://github.com/JodusNodus/rerbr-content/releases/download"
FILES = "https://raw.githubusercontent.com/JodusNodus/rerbr-content/main"
GIT = subprocess.run(
    ["git", "rev-parse", "--path-format=absolute", "--git-common-dir"], cwd=HERE, capture_output=True, text=True, check=True
).stdout.strip()
# This repository's main checkout, from a worktree too.
MAIN = pathlib.Path(GIT).parent
RERBR = pathlib.Path(os.environ.get("RERBR", MAIN.parent / "rerbr/target/release/rerbr"))
KEY = pathlib.Path(os.environ.get("RERBR_KEY", "~/.config/rerbr/catalogue-key.pem")).expanduser()
# The key the launcher knows (KEYS in rerbr's official/catalogue.rs).
PUBLIC = "decc1d184f518ec4729296ede08fef04acc825e9e1b0ae82472e8341041a6bc8"
# GitHub takes files under 2 GiB.
LIMIT = 2 << 30
# The launcher reads pictures up to 4 MiB; ours are to load at once.
PICTURE_LIMIT = 700_000


def openssl(*args):
    return subprocess.run(["openssl", *args], check=True, stdout=subprocess.PIPE).stdout


def sign(text):
    """The list's text under its signature."""
    if openssl("pkey", "-in", KEY, "-pubout", "-outform", "DER")[-32:].hex() != PUBLIC:
        sys.exit(f"{KEY} is not the key the launcher knows")
    with tempfile.NamedTemporaryFile() as file:
        file.write(text.encode())
        file.flush()
        signature = openssl("pkeyutl", "-sign", "-rawin", "-inkey", KEY, "-in", file.name)
    return f"{signature.hex()}\n{text}"


def pictures(pack):
    """The list's entries of the pack's pictures, checked."""
    entries = []
    for path in sorted((HERE / "pictures" / pack).glob("*.jpg")):
        found = subprocess.run(["identify", "-format", "%m %w %h", path], check=True, capture_output=True, text=True)
        if found.stdout != "JPEG 1280 720" or path.stat().st_size > PICTURE_LIMIT:
            sys.exit(f"{path}: not a 1280x720 JPEG of at most {PICTURE_LIMIT // 1000} kB")
        sha256 = hashlib.sha256(path.read_bytes()).hexdigest()
        entries.append({"url": f"{FILES}/{path.relative_to(HERE)}", "sha256": sha256})
    return entries


def read(path):
    """The packs in the list at `path`."""
    return json.loads(path.read_text().split("\n", 1)[1])["packs"] if path.exists() else []


def write(packs, to=LIST):
    """Writes and signs the list, each pack with its pictures as they are now."""
    packs = [{**pack, "pictures": pictures(pack["id"])} for pack in packs]
    to.write_text(sign(json.dumps({"packs": packs}, indent=1, ensure_ascii=False) + "\n"))


def add(manifest, archive, releases=RELEASES, to=LIST):
    """Adds `archive` to the list. A version that is in it already must be the same file."""
    data = archive.read_bytes()
    if len(data) >= LIMIT:
        sys.exit(f"{archive.name} is too large for a GitHub release")
    tag = f"{manifest['id']}-{manifest['version']}"
    entry = {
        **manifest,
        "url": f"{releases}/{tag}/{archive.name}",
        "size": len(data),
        "sha256": hashlib.sha256(data).hexdigest(),
    }
    packs = read(to)
    same = [p for p in packs if (p["id"], p["version"]) == (manifest["id"], manifest["version"])]
    if any(p["sha256"] != entry["sha256"] for p in same):
        sys.exit(f"{tag} is in the list with another file: raise the version")
    write([p for p in packs if p not in same] + [entry], to)
    return tag


def main():
    if len(sys.argv) == 1:
        write(read(LIST))
        print("catalogue.txt has the pictures. To publish them:\n")
        print("  git add pictures catalogue.txt && git commit -m Pictures && git push")
        return
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    path = HERE / "packs" / f"{sys.argv[1]}.json"
    manifest = json.loads(path.read_text())
    if not RERBR.is_file():
        sys.exit(f"{RERBR} is missing: cargo build --release -p rbr-launcher in rerbr, or set RERBR")
    archive = HERE / "out" / f"{manifest['id']}-{manifest['version']}.zip"
    texts = [HERE / "licences" / name for name in manifest["licence_texts"]]
    # Refuses a version that is in out/ already.
    packed = subprocess.run([RERBR, "--pack", sys.argv[2], path, archive.parent, *texts])
    if packed.returncode:
        sys.exit(packed.returncode)
    tag = add(manifest, archive)
    print(f"\n{tag} is in catalogue.txt. To publish it, the archive first:\n")
    print(f"  gh release create {tag} {archive.relative_to(HERE)} --title '{manifest['name']} {manifest['version']}' --notes ''")
    print(f"  git add packs pictures licences catalogue.txt && git commit -m '{tag}' && git push")


if __name__ == "__main__":
    main()
