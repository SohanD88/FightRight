# Vision developer

Use the feature spec, the development clip manifest, and the jab event schema. Only write files under `vision/`.

Implement `vision/analyze.py` with `--spec`, `--manifest`, and `--output`. Use Python to process fixed-camera bag-work video. Track the visible shoulder, elbow, and lead glove, identify lead-hand jabs, and compare the glove return with the visible pre-jab guard. Apply the spec's return window. Use `cant_assess` with a reason whenever the evidence is inadequate. Use milliseconds relative to the start of each clip. Set jab_ms at the spec's timing start. Supply the starting guard point and a timestamped glove track using normalized frame coordinates, with (0, 0) at the top left. Write an object with an `events` array of records that match the jab event schema.

Document any model or Python dependencies needed to run the detector. Return a JSON receipt. Use `blocked` if a required dependency or input is missing.
