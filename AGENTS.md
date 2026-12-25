# Agent guide

This repository is public and every player's launcher reads it. Nothing is made here: cars come from rerbr-cars, stages
from rerbr-tracks. `README.md` has the layout; the manifest's fields are in rerbr's `docs/packs.md`.

- A push or a release here reaches players at their next start of the launcher. Do either only when the user asked for
  that pack and version. Prepare it locally, commit, and show what would go out.
- A published version never changes: neither its release's file nor its entry. A fix is a new `version`. Raise `driving`
  too when the car or stage itself drives differently, not for a default setup; ReRBR's times do not go by it yet (rerbr's `notes/sources.md`), so say so
  when handing over the first version that raises it. A `folder` and an `id` stay the same for good.
- The archive goes up before the list: `gh release create`, then the push. `publish.py` prints both commands.
- `catalogue.txt` is signed: only `publish.py` writes it. The key is `~/.config/rerbr/catalogue-key.pem`; never print it,
  copy it or put it in a repository.
- No sources, no reference photos, nothing from another game. Every work under a licence that asks for it is in the
  manifest's `credits`, and the licence's text in `licences/`.

## A new version

On a branch in a worktree, `wt switch --create cars/NAME`:

1. `packs/ID.json`: raise the `version`; for a new pack copy the nearest manifest.
2. A car: `RERBR_CONTENT=~/worktrees/rerbr-content/cars-NAME ./car pack ID` in rerbr-cars. A stage: `./publish.py ID FOLDER`
   here. The Playground's `FOLDER` is `target/playground/Kiln_Yard` in rerbr-tracks, its `version` the one in that folder's
   `track.ini` and a patch number, `0.41.0`.
3. A new pack's pictures (below).
4. Commit, and show the user what would go out.

It packs with the launcher's release build in `~/Projects/rerbr` (`cargo build --release -p rbr-launcher`). To redo a version
that is not published yet, delete its archive from `out/` and run `git checkout main -- catalogue.txt`, then pack again. The
same after a conflict in `catalogue.txt`: the list is signed as a whole and cannot be merged by hand.

## Pictures

`pictures/ID/1.jpg`, `2.jpg`…: 1280x720 JPEGs of at most 700 kB, four or so, the first being the card's. They show only our
own content: a car on the Playground, a stage with one of our cars; never an RBR, community or converted stage or car.
rerbr-cars' `./car previews` are for judging a car. These are taken with:

    ~/Projects/rerbr/scripts/heavy.sh ./shots.py CAR_FOLDER OUT      # CAR_FOLDER: cars/ID/build/ID in rerbr-cars

Look at all of them and copy the best to `pictures/ID/`: `turn` in the heritage paint for the card, `cockpit`, `night`, and
`paint`, the stock colour. `./publish.py` without arguments then signs the list with the pictures as they are; new pictures
need no new version.

## Trying it first

Drop `out/ID-VERSION.zip` on the launcher to install a pack that is not published. `RERBR_HOME=DIR` keeps the try out of the
player's own files. `RERBR_CATALOGUE=URL rerbr` reads another list, which must be signed with our key too.
