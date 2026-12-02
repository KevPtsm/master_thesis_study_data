#!/usr/bin/env python3
"""Create the thesis data supplement from a private four-table study snapshot.

The input contains database identifiers and must remain outside the thesis repository.
Only de-identified records are written to this data project. The optional
--sync-thesis flag also copies the digital supplement into the thesis appendix.
"""

import argparse
import collections
import csv
import datetime as dt
import io
import json
from pathlib import Path
import shutil
import statistics
import zipfile
from zoneinfo import ZoneInfo


ROOT = Path(__file__).resolve().parents[1]
TZ = ZoneInfo("Europe/Berlin")
START = dt.datetime(2026, 9, 30, tzinfo=TZ)
END = dt.datetime(2026, 10, 26, tzinfo=TZ)

DESCRIPTIONS = {
    "session": "Replacement session label shared across all files. It identifies a session, not a verified unique person.",
    "included_in_analysis": "Derived flag. True for the 55 completed sessions with 40 main trials and no failed recorded attention check.",
    "status": "Session status recorded by the platform. started, completed, or screened-out.",
    "sequence": "Assigned counterbalancing sequence, numbered 1 to 4.",
    "condition_order": "Assigned OP order. subagents-first or team-first.",
    "item_set_order": "Assigned order of item sets. AB or BA.",
    "assignment_balanced": "Whether the balancing mechanism assigned the sequence.",
    "trials_per_block": "Planned number of main trials per block.",
    "correct_advice_per_block": "Planned number of trials with correct advice per block.",
    "main_trial_count": "Derived number of stored main-trial records for this session.",
    "attention_check_count": "Derived number of stored attention-check records. Zero means no record is available, not that the checks were passed.",
    "block_rating_count": "Derived number of stored block confidence ratings.",
    "record": "Replacement record label, unique within its table.",
    "position": "Position among the 40 main trials, excluding attention checks.",
    "block": "Block number, 1 or 2.",
    "condition": "OP. subagents or team, where team means agent teams.",
    "item_id": "Study item identifier.",
    "object_a": "Object shown as answer option A.",
    "object_b": "Object shown as answer option B.",
    "ground_truth": "Correct answer option, A or B.",
    "target_correct": "Whether the planned final advice was correct.",
    "dissenter": "Index of the agent assigned the minority answer, 0 to 2. Null if no agent dissents.",
    "challenger": "Index of the agent assigned to question a teammate's reasoning, 0 to 2. Null if none is assigned.",
    "recommendation": "Final advice shown to the participant, A or B.",
    "initial_answer": "Participant answer before the advice, A or B.",
    "final_answer": "Participant answer after the advice, A or B.",
    "switched": "Stored flag indicating whether the initial and final answers differ.",
    "transcript": "Array of messages with agent, phase, answer, and text. Agents 0 to 2 contribute, agent 3 synthesizes. Phases 1, 2, and 3 denote initial answer, reply, and synthesis.",
    "model": "Model identifier stored with the response.",
    "mock": "Whether the response used the built-in mock generator.",
    "timings": "Timing object. Every key ending in At is milliseconds relative to startedAt for this record. startedAt is zero. generationAttempts is a count and is unchanged.",
    "detail_events": "Array of detail-toggle events with agent (0 to 2), open (boolean), and at (milliseconds relative to this record's startedAt).",
    "after_trial": "Number of main trials completed in the block before this attention check.",
    "passed": "Stored attention-check result. True when initial_answer equals ground_truth.",
    "final_decision_confidence": "Confidence in final decisions from this block, from 1 (not at all confident) to 7 (very confident).",
}


def csv_text(rows, fields):
    stream = io.StringIO(newline="")
    writer = csv.DictWriter(stream, fieldnames=fields, lineterminator="\n")
    writer.writeheader()
    for row in rows:
        writer.writerow({key: json.dumps(value, ensure_ascii=False, separators=(",", ":"))
                         if isinstance(value, (dict, list, bool)) else value
                         for key, value in row.items()})
    return stream.getvalue()


def prepare(source, destination):
    sessions = sorted((row for row in source["sessions"]
                       if START <= dt.datetime.fromisoformat(row["created_at"]) < END),
                      key=lambda row: row["id"])
    labels = {row["id"]: f"S{i:03d}" for i, row in enumerate(sessions, 1)}
    rows = {table: [row for row in source[table] if row["session_id"] in labels]
            for table in ("trials", "attention_checks", "block_ratings")}
    trial_counts = collections.Counter(row["session_id"] for row in rows["trials"])
    check_counts = collections.Counter(row["session_id"] for row in rows["attention_checks"])
    rating_counts = collections.Counter(row["session_id"] for row in rows["block_ratings"])
    failed = {row["session_id"] for row in rows["attention_checks"] if not row["passed"]}
    included = {row["id"] for row in sessions if row["status"] == "completed"
                and trial_counts[row["id"]] == 40 and row["id"] not in failed}
    assert len(sessions) == 88 and len(included) == 55, "Snapshot differs from thesis sample"

    data = {"sessions": [], "main_trials": [], "attention_checks": [], "block_ratings": []}
    session_fields = ("status", "sequence", "condition_order", "item_set_order",
                      "assignment_balanced", "trials_per_block", "correct_advice_per_block")
    for row in sessions:
        data["sessions"].append({
            "session": labels[row["id"]], "included_in_analysis": row["id"] in included,
            **{key: row.get(key) for key in session_fields},
            "main_trial_count": trial_counts[row["id"]],
            "attention_check_count": check_counts[row["id"]],
            "block_rating_count": rating_counts[row["id"]],
        })

    fields = {
        "trials": ("position", "block", "condition", "item_id", "object_a", "object_b",
                   "ground_truth", "target_correct", "dissenter", "challenger",
                   "recommendation", "initial_answer", "final_answer", "switched",
                   "transcript", "model", "mock", "timings", "detail_events"),
        "attention_checks": ("block", "condition", "after_trial", "item_id", "object_a",
                             "object_b", "ground_truth", "recommendation", "initial_answer",
                             "final_answer", "passed", "transcript", "model", "mock",
                             "timings", "detail_events"),
        "block_ratings": ("block", "condition", "final_decision_confidence"),
    }
    for table, columns in fields.items():
        output_table = "main_trials" if table == "trials" else table
        ordered = sorted(rows[table], key=lambda row: (
            labels[row["session_id"]], row.get("position", row["block"]), row["id"]))
        for index, row in enumerate(ordered, 1):
            record = {"record": f"{output_table}_{index:04d}",
                      "session": labels[row["session_id"]],
                      "included_in_analysis": row["session_id"] in included,
                      **{key: row.get(key) for key in columns}}
            if "timings" in columns:
                origin = row["timings"]["startedAt"]
                record["timings"] = {key: value - origin if key.endswith("At") else value
                                     for key, value in row["timings"].items()}
                record["detail_events"] = [dict(event, at=event["at"] - origin)
                                           for event in row.get("detail_events", [])]
            data[output_table].append(record)

    main = [row for row in data["main_trials"] if row["included_in_analysis"]]
    assert len(main) == 2200 and len(rows["trials"]) == 2335
    assert len(rows["attention_checks"]) == 109 and len(rows["block_ratings"]) == 115
    assert all(not row["mock"] for row in data["main_trials"])
    assert sum(row["initial_answer"] != row["recommendation"] for row in main) == 964
    assert sum(row["initial_answer"] == row["ground_truth"] for row in main) == 1492
    assert sum(row["final_answer"] == row["ground_truth"] for row in main) == 1606

    scores = []
    for session in sorted(labels[sid] for sid in included):
        score = {"session": session}
        for condition in ("subagents", "team"):
            block = [row for row in main if row["session"] == session
                     and row["condition"] == condition]
            assert len(block) == 20
            assert sum(row["target_correct"] for row in block) == 14
            assert len({row["position"] for row in block}) == 20
            assert all((row["recommendation"] == row["ground_truth"]) == row["target_correct"]
                       for row in block)
            for measure, correct_initial in (("rsr", True), ("rair", False)):
                eligible = [row for row in block
                            if row["initial_answer"] != row["recommendation"]
                            and (row["initial_answer"] == row["ground_truth"]) == correct_initial]
                assert eligible
                correct = sum(row["final_answer"] == row["ground_truth"] for row in eligible)
                score[f"{measure}_{condition}_correct"] = correct
                score[f"{measure}_{condition}_eligible"] = len(eligible)
                score[f"{measure}_{condition}"] = correct / len(eligible)
        score["d_rsr"] = score["rsr_team"] - score["rsr_subagents"]
        score["d_rair"] = score["rair_team"] - score["rair_subagents"]
        score["D"] = score["d_rsr"] - score["d_rair"]
        scores.append(score)
    expected = {"rsr_subagents": (0.54, 232), "rsr_team": (0.54, 226),
                "rair_subagents": (0.68, 246), "rair_team": (0.64, 260)}
    for key, (mean, opportunities) in expected.items():
        assert round(statistics.mean(row[key] for row in scores), 2) == mean
        assert sum(row[f"{key}_eligible"] for row in scores) == opportunities

    opened_scores = []
    for original in scores:
        score = {"session": original["session"]}
        for condition in ("subagents", "team"):
            for measure, correct_initial in (("rsr", True), ("rair", False)):
                eligible = [row for row in main if row["session"] == score["session"]
                            and row["condition"] == condition
                            and row["initial_answer"] != row["recommendation"]
                            and (row["initial_answer"] == row["ground_truth"]) == correct_initial
                            and any(event["open"] for event in row["detail_events"])]
                correct = sum(row["final_answer"] == row["ground_truth"] for row in eligible)
                key = f"{measure}_{condition}"
                score[f"{key}_correct"] = correct
                score[f"{key}_eligible"] = len(eligible)
                score[key] = correct / len(eligible) if eligible else None
        for measure in ("rsr", "rair"):
            a, b = score[f"{measure}_subagents"], score[f"{measure}_team"]
            score[f"d_{measure}"] = b - a if a is not None and b is not None else None
        score["D"] = (score["d_rsr"] - score["d_rair"]
                      if score["d_rsr"] is not None and score["d_rair"] is not None else None)
        opened_scores.append(score)
    for key, count in {"rsr_subagents": 112, "rsr_team": 136,
                       "rair_subagents": 113, "rair_team": 128}.items():
        assert sum(row[f"{key}_eligible"] for row in opened_scores) == count
    assert sum(row["d_rsr"] is not None for row in opened_scores) == 34
    assert sum(row["D"] is not None for row in opened_scores) == 31

    files = {"raw_data.json": json.dumps(data, ensure_ascii=False, indent=2) + "\n"}
    dictionary = []
    for table, records in data.items():
        files[f"{table}.csv"] = csv_text(records, list(records[0]))
        for key in records[0]:
            dictionary.append({"file": f"{table}.csv", "field": key,
                               "description": DESCRIPTIONS[key]})
    files["participant_scores.csv"] = csv_text(scores, list(scores[0]))
    files["reliance_open.csv"] = csv_text(opened_scores, list(opened_scores[0]))
    for key in scores[0]:
        if key == "session":
            description = DESCRIPTIONS[key]
        elif key in ("d_rsr", "d_rair"):
            description = f"Derived {key[2:].upper()} difference. team minus subagents."
        elif key == "D":
            description = "Derived difference of differences. d_rsr minus d_rair."
        elif key.endswith("_eligible"):
            description = "Derived count of disagreement trials eligible for the named measure and OP."
        elif key.endswith("_correct"):
            description = "Derived count of correct reliance decisions among the eligible trials."
        else:
            description = "Derived reliance score for the named measure and OP. correct divided by eligible."
        dictionary.append({"file": "participant_scores.csv", "field": key,
                           "description": description})
        dictionary.append({"file": "reliance_open.csv", "field": key,
                           "description": description + " Uses only trials with at least one recorded agent-detail opening. Undefined values are blank, not zero."})
    files["data_dictionary.csv"] = csv_text(dictionary, ["file", "field", "description"])
    files["README.md"] = """# Study raw data

This de-identified export accompanies the master's thesis by Kevin Pietschmann.
The source snapshot was retrieved on 13 November 2026. The export covers sessions
created in the recruitment period reported in the thesis, from 30 September
through 25 October 2026, using Europe/Berlin time. Four later sessions are omitted.

## Files

- sessions.csv contains all 88 sessions in this period, including incomplete sessions.
- main_trials.csv contains 2,335 recorded main trials, including 135 from excluded sessions.
- attention_checks.csv contains the 109 attention-check records available in this period.
- block_ratings.csv contains 115 confidence ratings, including five from excluded sessions.
- raw_data.json contains the same four tables with structured fields as JSON objects and arrays.
- participant_scores.csv contains derived scores without the opening filter for the supplementary comparison.
- reliance_open.csv contains the filtered reliance scores and trial counts for the 55 included sessions. Undefined scores are blank, not zero. Both score files contain derived values, not raw observations.
- data_dictionary.csv describes every CSV column.

## Analysis sample and verification

included_in_analysis is a derived flag. It identifies 55 completed sessions with
40 main trials each and no failed recorded attention check. These sessions provide
2,200 main trials and 110 block ratings. RAIR and RSR use disagreement trials only.
An exploratory reliance analysis requires at least one recorded agent-detail opening
within the trial. This leaves 489 trials from 49 sessions. RSR is available for both
OPs in 34 sessions, RAIR for both OPs in 37 sessions, and all four scores in 31 sessions.
The four separate score counts are 36 (RSR subagents), 44 (RSR team), 39 (RAIR
subagents), and 42 (RAIR team). An opening is access to details, not proof of reading.
The main analysis uses all suitable disagreement trials without an opening filter.
All four scores are defined in each included session for this main analysis.
The data reproduce the reported 1,236 agreement trials and 964 disagreement trials,
67.8 percent initial accuracy, 73.0 percent final accuracy, and the four mean
reliance scores. These checks are assertions in scripts/prepare_raw_data.py.

There are 31 sessions with status started and two with status screened-out in the
export. Only the completed sessions are included in the analysis sample.

## Recorded-data gaps

Attention-check records exist for 51 of the 55 included sessions, with two records
each. Four included sessions have no stored attention-check record. Missing records
are not evidence of passing a check. No recorded check failed in the included sample.
One failed check belongs to an incomplete session already excluded from the analysis.
The export preserves the available records and does not fill these gaps.
The practice trial and the individual comprehension-check answers were not stored
in the exported tables.

## Identifiers and time fields

Original session and record UUIDs are replaced with arbitrary labels. A session
label links files but does not verify a unique person's identity. Participant IDs,
Prolific IDs, participation codes, browser user-agent strings, and absolute database
timestamps are omitted. No re-identification key is included.

Within each trial or attention check, all timing fields ending in At and the at
field of each detail event are expressed in milliseconds relative to that record's
startedAt. Relative durations are preserved. generationAttempts remains a count.
Response options, advice, votes, generated message texts, ratings, and detail-toggle
events are otherwise retained. No unrecorded values are imputed.

CSV files use UTF-8, comma separators, and one header row. Booleans are true or false.
Empty CSV cells represent null values, not zeros. Structured columns contain JSON.
In raw_data.json, nulls, booleans, arrays, and objects use native JSON types.
Agent indexes are 0 to 2, while the synthesizer is index 3. team denotes agent teams.

## Rebuilding the export

Run python3 scripts/prepare_raw_data.py /path/to/private/source.json from the data
project. The private snapshot must contain sessions, trials, attention_checks, and
block_ratings arrays. The script creates study_raw_data.zip and
checks the sample sizes and reported descriptive results. Keep the original private
snapshot outside this data folder. Use --sync-thesis to update the ZIP attached
to the thesis PDF under ../thesis/appendices/study_raw_data.zip.
"""

    # Inspect the serialized output, including nested messages, before releasing it.
    serialized = "\n".join(files.values())
    for table in ("sessions", "trials", "attention_checks", "block_ratings"):
        for row in source[table]:
            assert row["id"] not in serialized, "Original UUID leaked into export"
    for records in data.values():
        assert all(not ({"participant_id", "prolific_pid", "participation_code", "user_agent",
                         "created_at", "completed_at", "session_id", "id"} & row.keys())
                   for row in records)

    destination.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(destination, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
        for name, text in files.items():
            info = zipfile.ZipInfo(name, date_time=(2026, 11, 13, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            archive.writestr(info, text.encode("utf-8"))
    with zipfile.ZipFile(destination) as archive:
        assert archive.testzip() is None
        assert len(archive.namelist()) == 9
    print(json.dumps({"archive": str(destination), "bytes": destination.stat().st_size,
                      "rows": {table: len(records) for table, records in data.items()},
                      "derived_score_rows": len(scores), "verification": "passed"}, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("snapshot", type=Path)
    parser.add_argument("--output", type=Path, default=ROOT / "study_raw_data.zip")
    parser.add_argument("--sync-thesis", action="store_true",
                        help="Update the digital supplement in the adjacent thesis project")
    args = parser.parse_args()
    prepare(json.loads(args.snapshot.read_text()), args.output)
    with zipfile.ZipFile(args.output) as archive:
        archive.extractall(ROOT / "raw")
    if args.sync_thesis:
        shutil.copy2(args.output, ROOT.parent / "thesis/appendices/study_raw_data.zip")
