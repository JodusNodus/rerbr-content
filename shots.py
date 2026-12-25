#!/usr/bin/env python3
"""Pictures of a car for the launcher's gallery, on the Playground, in every paint it has.

    ./shots.py CAR_FOLDER OUT [NAME...]

CAR_FOLDER is a finished car, OUT gets NAME.jpg, 1280x720 (default: every one in SHOTS). It uses rerbr's release builds
(rbr-launcher, rbr-render, rbr-standalone) and the Playground's archive in out/ (the main checkout's too), in files of its own: nothing of the
player's shows or changes. Run it through rerbr's scripts/heavy.sh.
"""

import importlib.util
import os
import pathlib
import subprocess
import sys
import tempfile
import zipfile
from concurrent.futures import ThreadPoolExecutor

import publish

RERBR = publish.RERBR.resolve().parents[2]
BUILD = RERBR / "target/release"
# The frame of the drive, whether in the car's own paint (or its first skin), and the viewer's arguments.
SHOTS = {
    "slide": (5500, True, "--fov 45 --flyby 7,-3.2,0.8 --sun golden"),
    "front": (1500, True, "--fov 45 --flyby 6.5,2.6,0.6 --sun best"),
    "back": (2600, True, "--fov 45 --flyby -6.5,2.6,0.9 --sun best"),
    "cockpit": (2600, True, "--view cockpit --fov 65 --no-particles --sun best"),
    "night": (2600, True, "--view cockpit --fov 65 --no-particles --sun night"),
    "turn": (3600, True, "--fov 45 --flyby 7,-3,0.9 --sun best"),
    "paint": (3600, False, "--fov 45 --flyby 7,-3,0.9 --sun best"),
    "chase": (4500, True, "--sun best"),
    "wide": (14000, True, "--fov 60 --flyby 26,14,9 --sun golden"),
}


def render_shots():
    """rerbr's scripts/render-shots.py: it turns the launcher's command into a picture's."""
    spec = importlib.util.spec_from_file_location("render_shots", RERBR / "scripts/render-shots.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def main():
    if len(sys.argv) < 3 or set(sys.argv[3:]) - SHOTS.keys():
        sys.exit(__doc__)
    car, out, shots = pathlib.Path(sys.argv[1]).resolve(), pathlib.Path(sys.argv[2]).resolve(), render_shots()
    yards = [p for repo in (publish.HERE, publish.MAIN) for p in (repo / "out").glob("playground-*.zip")]
    yard = max(yards, key=lambda p: p.stat().st_mtime, default=None)
    if not yard or not (car / "car.json").exists():
        sys.exit("needs a car's folder, and the Playground's archive in out/ (it is on the releases page)")
    out.mkdir(parents=True, exist_ok=True)
    skin = next(iter(sorted(car.glob("Cars/*/skins/*"))), "none")
    with tempfile.TemporaryDirectory(prefix="shots-") as home:
        home = pathlib.Path(home)
        zipfile.ZipFile(yard).extractall(home / "official/tracks")
        (home / "vehicles").mkdir()
        (home / "vehicles" / car.name).symlink_to(car)
        (home / "sources.ini").touch()
        env = {**shots.player_env(), "RERBR_HOME": str(home)}
        programs = ["--viewer", BUILD / "viewer", "--standalone", BUILD / "rbr-standalone"]
        listed = subprocess.run([publish.RERBR, "--list"], env=env, capture_output=True, text=True).stdout
        name = next((l for l in listed.splitlines() if l.startswith("Spec car: ") and f"/{car.name}/car.json" in l), None)
        if not name:
            sys.exit(f"the launcher does not list {car.name}")
        name = name.removeprefix("Spec car: ").split(" — ")[0].rsplit(" (", 1)[0]
        (home / "launcher-settings.ini").write_text(f"[launcher]\nno_install = on\nphysics = physical\ncar = {name}\n")
        lines = subprocess.run([publish.RERBR, "--command", *programs], env=env, capture_output=True, text=True, check=True)

        def take(shot):
            at, own, args = SHOTS[shot]
            args = args.split() + ["--car-skin", "none" if own else str(skin)]
            png = home / f"{shot}.png"
            what = {"view": "chase", "args": args, "at": at}
            env, command = shots.shot_command(BUILD, lines.stdout.splitlines(), what, png, "1920x1080")
            done = subprocess.run(command, env=env, capture_output=True, text=True)
            if done.returncode:
                return f"{shot}: {done.stderr[-300:]}"
            jpg = out / f"{shot}.jpg"
            subprocess.run(["magick", png, "-strip", "-resize", "1280x720", "-quality", "88", jpg], check=True)
            return f"{shot}: ok"

        with ThreadPoolExecutor(3) as pool:
            print("\n".join(pool.map(take, sys.argv[3:] or SHOTS)))


if __name__ == "__main__":
    main()
