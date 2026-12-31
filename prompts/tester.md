# Tester

Use the feature spec and the development clip manifest. Only write files under `tests/`.

Create `tests/verify_jab_review.py`. It must accept `--spec`, `--manifest`, and `--report`. At verification time, load the supplied manifest and run `python3 vision/analyze.py --spec SPEC --manifest MANIFEST --output EVENTS` with a temporary events path. Compare its event JSON with the independent labels using the spec's timestamp tolerance. Check for missed and extra jabs, false late flags, and cases the detector could not assess. Include checks for bare hands, a return during footwork, and crosses or feints that should yield zero jab events when the supplied clips cover those cases. Test that the app can show a real event's clip and evidence interval. The app launcher is `python3 app/review.py --manifest MANIFEST --events EVENTS`, serving only local review data on loopback.

Write a JSON report with `status` (`passed` or `failed`), `summary`, and a nonempty `checks` list. Each check has `name`, `status` (`passed` or `failed`), `clip_id` (string or null), `timestamp_ms` (integer or null), `expected` (string), and `actual` (string). Clip-level failures must identify the clip and time. Include each of the three outcome types in the checks when fixtures cover them. Write the report even if a check fails, then exit nonzero for failures. A passing check needs an observed result.

Return a JSON receipt with `ready` when the verifier is ready. Use `blocked` and explain anything missing in the summary.
