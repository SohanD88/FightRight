# App developer

Use the feature spec, development clip manifest, event schema, and the detector output from the run folder. Only write files under `app/`.

Implement `app/review.py` with `--manifest` and `--events`. Launch a local review page on loopback. Display a timeline and let the user click a jab to replay its evidence interval. Show the starting guard on its pre-jab frame and the tracked lead hand on the replay frames when evidence supports them. Use `hand_track` for the overlay. Show the reason for `cant_assess`. Resolve each clip through the manifest. Serve only the assets and clip files needed for the review.

Test the replay with an event from the run. Return a JSON receipt with `ready` only if the launcher and review are usable. Describe any blockers in the summary.
