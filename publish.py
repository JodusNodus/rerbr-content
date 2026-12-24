#!/usr/bin/env python3
"""Packs a car or stage and adds it to the signed list, catalogue.txt.

    ./publish.py ID FOLDER

ID is a manifest in packs/, FOLDER the finished car or stage. The archive goes to out/. Nothing leaves this computer:
the commands that publish it are printed. $RERBR is the launcher that packs (default: rerbr on the path); $RERBR_KEY is
the private key (default: ~/.config/rerbr/catalogue-key.pem).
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
KEY = pathlib.Path(os.environ.get("RERBR_KEY", "~/.config/rerbr/catalogue-key.pem")).expanduser()
# The key the launcher knows (KEYS in rerbr's official/catalogue.rs).
PUBLIC = "decc1d184f518ec4729296ede08fef04acc825e9e1b0ae82472e8341041a6bc8"
# GitHub takes files under 2 GiB.
LIMIT = 2 << 30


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
    packs = json.loads(to.read_text().split("\n", 1)[1])["packs"] if to.exists() else []
    same = [p for p in packs if (p["id"], p["version"]) == (manifest["id"], manifest["version"])]
    if any(p["sha256"] != entry["sha256"] for p in same):
        sys.exit(f"{tag} is in the list with another file: raise the version")
    packs = [p for p in packs if p not in same] + [entry]
    to.write_text(sign(json.dumps({"packs": packs}, indent=1, ensure_ascii=False) + "\n"))
    return tag


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    path = HERE / "packs" / f"{sys.argv[1]}.json"
    manifest = json.loads(path.read_text())
    archive = HERE / "out" / f"{manifest['id']}-{manifest['version']}.zip"
    texts = [HERE / "licences" / name for name in manifest["licence_texts"]]
    # Refuses a version that is in out/ already.
    packed = subprocess.run([os.environ.get("RERBR", "rerbr"), "--pack", sys.argv[2], path, archive.parent, *texts])
    if packed.returncode:
        sys.exit(packed.returncode)
    tag = add(manifest, archive)
    print(f"\n{tag} is in catalogue.txt. To publish it, the archive first:\n")
    print(f"  gh release create {tag} {archive.relative_to(HERE)} --title '{manifest['name']} {manifest['version']}' --notes ''")
    print(f"  git add packs catalogue.txt && git commit -m '{tag}' && git push")


if __name__ == "__main__":
    main()
