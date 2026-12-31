"""Check the files passed between FightRight's Blood workflow stages."""

import json
import sys
from pathlib import Path


OUTCOMES = {"returned", "late_return", "cant_assess"}
HOLDOUT_MANIFEST = Path("fixtures/holdout.local.json")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def nonempty(value):
    return isinstance(value, str) and bool(value.strip())


def milliseconds(value):
    return type(value) is int and value >= 0


def normalized_point(point):
    return isinstance(point, dict) and all(
        type(point.get(axis)) in (int, float) and 0 <= point[axis] <= 1
        for axis in ("x", "y")
    )


def read_object(path):
    with path.open(encoding="utf-8") as source:
        data = json.load(source)
    require(isinstance(data, dict), f"{path} must contain a JSON object.")
    return data


def validate_spec(spec):
    for field in ("jab_definition", "timing_start", "guard_reference"):
        require(nonempty(spec.get(field)), f"Spec needs {field}.")
    for field in ("return_window_ms", "timestamp_tolerance_ms"):
        value = spec.get(field)
        require(milliseconds(value) and value > 0, f"Spec needs a positive {field}.")
    outcomes = spec.get("outcomes")
    require(isinstance(outcomes, dict) and outcomes.keys() == OUTCOMES, "Spec needs all three outcomes.")
    require(all(nonempty(value) for value in outcomes.values()), "Outcome rules cannot be empty.")
    checks = spec.get("acceptance_checks")
    require(isinstance(checks, list) and checks and all(map(nonempty, checks)), "Spec needs acceptance checks.")


def validate_receipt(receipt):
    require(nonempty(receipt.get("summary")), "The stage receipt needs a summary.")
    require(receipt.get("status") == "ready", f"Stage did not report ready: {receipt['summary']}")


def validate_events(data):
    events = data.get("events")
    require(isinstance(events, list), "Detector output needs an events array.")
    seen = set()
    for event in events:
        require(isinstance(event, dict), "Each jab event must be an object.")
        clip = event.get("clip_id")
        require(nonempty(clip), "A jab event needs a clip_id.")
        start, jab, end = (event.get(key) for key in ("evidence_start_ms", "jab_ms", "evidence_end_ms"))
        require(all(map(milliseconds, (start, jab, end))) and start <= jab < end, f"{clip}: invalid evidence interval.")
        require((clip, jab) not in seen, f"{clip}: duplicate jab at {jab} ms.")
        seen.add((clip, jab))

        outcome = event.get("outcome")
        require(outcome in OUTCOMES, f"{clip} at {jab} ms: invalid outcome.")
        require("return_ms" in event and "reason" in event, f"{clip} at {jab} ms: include return_ms and reason.")
        returned, reason = event["return_ms"], event["reason"]
        require(returned is None or (milliseconds(returned) and jab <= returned <= end), f"{clip} at {jab} ms: invalid return time.")
        require(reason is None or nonempty(reason), f"{clip} at {jab} ms: invalid reason.")
        guard = event.get("guard_point")
        track = event.get("glove_track")
        require("guard_point" in event and (guard is None or normalized_point(guard)), f"{clip}: invalid guard point.")
        require(isinstance(track, list), f"{clip}: a jab event needs a glove track array.")
        previous = start - 1
        for point in track:
            require(normalized_point(point), f"{clip}: invalid glove position near {jab} ms.")
            time = point.get("at_ms")
            require(milliseconds(time) and previous < time <= end, f"{clip}: invalid glove track timestamp.")
            previous = time
        if outcome != "cant_assess":
            require(guard is not None and track, f"{clip}: the guard result needs visible replay evidence.")
        if outcome == "returned":
            require(returned is not None, f"{clip} at {jab} ms: a return needs a timestamp.")
        if outcome == "cant_assess":
            require(returned is None and nonempty(reason), f"{clip} at {jab} ms: an unassessable jab needs a reason and no return time.")


def validate_report(report):
    require(nonempty(report.get("summary")), "The verification report needs a summary.")
    checks = report.get("checks")
    require(isinstance(checks, list) and checks, "The verification report needs at least one check.")
    failed = []
    for check in checks:
        require(isinstance(check, dict), "Each verification check must be an object.")
        for field in ("name", "expected", "actual"):
            require(nonempty(check.get(field)), f"A verification check needs {field}.")
        require(check.get("status") in ("passed", "failed"), "A check needs a passed or failed status.")
        require("clip_id" in check and "timestamp_ms" in check, "A check needs clip and time fields.")
        clip, timestamp = check["clip_id"], check["timestamp_ms"]
        require(clip is None or nonempty(clip), "The check's clip_id must be text or null.")
        require(timestamp is None or milliseconds(timestamp), "The check's timestamp_ms must be a timestamp or null.")
        if check["status"] == "failed":
            failed.append(f"{check['name']} ({clip}, {timestamp} ms): expected {check['expected']}, got {check['actual']}")
    require(not failed, "\n".join(failed))
    require(report.get("status") == "passed", f"Verification did not pass: {report['summary']}")


def validate_manifest(path):
    clips = read_object(path).get("clips")
    require(isinstance(clips, list) and clips, f"{path}: add at least one labeled clip.")
    ids, videos = set(), set()
    for clip in clips:
        require(isinstance(clip, dict), f"{path}: each clip must be an object.")
        clip_id, video = clip.get("id"), clip.get("video")
        require(nonempty(clip_id) and nonempty(video), f"{path}: each clip needs id and video.")
        require(clip.get("lead_hand") in ("left", "right"), f"{path}: {clip_id} needs a left or right lead_hand.")
        video = Path(video).expanduser().resolve()
        require(video.is_file(), f"{path}: video for {clip_id} does not exist at {video}.")
        require(clip_id not in ids and video not in videos, f"{path}: duplicate clip or video.")
        ids.add(clip_id)
        videos.add(video)
        labels = clip.get("labels")
        require(isinstance(labels, list), f"{path}: {clip_id} needs a labels array (empty for a clip with no jabs).")
        times = set()
        for label in labels:
            require(isinstance(label, dict), f"{path}: each label for {clip_id} must be an object.")
            jab = label.get("jab_ms")
            require(milliseconds(jab) and jab not in times, f"{path}: invalid or repeated timestamp for {clip_id}.")
            require(label.get("outcome") in OUTCOMES, f"{path}: {clip_id} at {jab} ms needs a valid outcome.")
            times.add(jab)
    return ids, videos


def main(kind, path):
    if kind == "manifests":
        dev_ids, dev_videos = validate_manifest(path)
        holdout_ids, holdout_videos = validate_manifest(HOLDOUT_MANIFEST)
        require(not (dev_ids & holdout_ids or dev_videos & holdout_videos), "Use separate clips and IDs for development and final verification.")
        return

    validators = {
        "spec": validate_spec,
        "receipt": validate_receipt,
        "events": validate_events,
        "report": validate_report,
    }
    validators[kind](read_object(path))


if __name__ == "__main__":
    try:
        main(sys.argv[1], Path(sys.argv[2]))
    except (OSError, ValueError, TypeError) as error:
        print(error, file=sys.stderr)
        sys.exit(1)
