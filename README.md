# ReRBR content

The finished cars and stages of [ReRBR](https://github.com/JodusNodus/rerbr), as packs its launcher installs. Nothing is
built here: this repository holds what was built, not its sources.

The launcher lists them under Get more cars… and Get more stages…, and says when an installed one has an update. To install
one by hand, take its `.zip` from the releases and drop it on the launcher.

## What is here

| Path | Contents |
| --- | --- |
| `packs/<id>.json` | Each pack's manifest: name, version, licence and credits. ReRBR's `docs/packs.md` defines it |
| `pictures/<id>/` | Each pack's pictures for the launcher's gallery, 1280x720 JPEGs in the order of their names |
| `licences/` | The texts of the licences the packs name; each pack holds its own |
| `catalogue.txt` | The list the launcher reads: a signature, then each version's manifest, URL, size, SHA-256 and pictures |
| `publish.py` | Packs a car or stage and adds it to the list, or only renews its pictures; it prints the commands that publish it |
| `shots.py` | Takes the pictures of a car, on the Playground |
| Releases | The packs themselves, one release per version (`<id>-<version>`) |

A published version never changes. A fix is a new version.

## Licences

Each pack has its own licence and credits, in its manifest here and in the `rerbr-pack.json` inside the pack. Works
under CC-BY-4.0 are used under <https://creativecommons.org/licenses/by/4.0/>. Marks and names shown on the cars belong
to their owners.
