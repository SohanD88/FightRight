# FightRight

FightRight uses Blood to coordinate four Codex roles for a shadowboxing review feature. The feature finds lead-hand jabs and flags a slow return to guard so you can replay the evidence.

## Run the workflow

Use Blood 0.0.28 or a compatible release and Python 3. A live run also needs the Codex CLI signed in. Run these commands from the repository root.

| Command | What it runs |
| --- | --- |
| `blood run -- --dry-run` | Checks all five stages with the example JSON in `fixtures/dry-run/`. Works without Codex or footage. |
| `blood run -- --pm-only` | Calls the read-only PM agent and validates its spec. Works without footage. |
| `blood run -- --live` | Runs the four roles, the detector on the development clips, and the verifier on the separate final clips. The tester and developer stages can write code in their assigned directories. |

Blood prints the run folder under `runs/`. It contains `stages.log`, the spec, stage receipts, event data, the final verification report, and per-command logs as each becomes available. The sample report comes from fixture data. To check the workflow itself, run `blood check` and `blood test`.

Live stages use your Codex CLI model. Set `FIGHTRIGHT_CODEX_MODEL` for a run if you need to choose a specific model from your Codex model picker. A live run locks the project until it finishes. If a run is interrupted and leaves `runs/.live-lock`, remove that empty directory after checking that the run has stopped.

## Add your clips

Copy `fixtures/clips.sample.json` to `fixtures/clips.local.json` for development and to `fixtures/holdout.local.json` for the final check. Use separate videos and IDs in the two files. For each clip, enter its path (absolute or relative to the repository root), lead hand, and reference labels in milliseconds from the start of the clip. Use an empty labels array for a clip that contains no jabs.

Use short, fixed-camera clips of one person shadowboxing with bare hands or gloves. Include some natural movement and other punches. Record the lead hand for each clip. Label each visible jab as `returned`, `late_return`, or `cant_assess`. Keep personal clips under the ignored `fixtures/local/` directory or outside the checkout. Blood passes the development manifest to the build roles and supplies the final manifest to the verifier.

## Follow the handoffs

1. The **PM** reads `brief.md`. Codex returns `spec.json`, which sets the timing and acceptance rules.
2. The **tester** turns the spec and development labels into `tests/verify_jab_review.py`.
3. The **vision developer** builds `vision/analyze.py`. Blood runs it against the development clips and checks `jab-events.json` against the event contract.
4. The **app developer** uses those events to build `app/review.py`. The replay displays the evidence interval, the starting guard, and the tracked lead hand when visible.
5. **Blood runs the verifier** on the final clips. A failed result stays in the run folder with its clip, timestamp, expected result, and actual result when available. The runner stops on failure so you can review it before restarting.

After a successful live run, use the path printed by Blood to open the replay.

```sh
python3 app/review.py --manifest fixtures/clips.local.json --events "/path/to/the/printed/run/folder/jab-events.json"
```

The role prompts define the app, detector, and verifier entry points. If a live stage needs a missing Python package or model, its receipt and logs should identify the dependency.
