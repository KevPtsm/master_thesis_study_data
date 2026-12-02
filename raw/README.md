# Study raw data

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
The main reliance analysis also requires at least one recorded agent-detail opening
within the trial. This leaves 489 trials from 49 sessions. RSR is available for both
OPs in 34 sessions, RAIR for both OPs in 37 sessions, and all four scores in 31 sessions.
The four separate score counts are 36 (RSR subagents), 44 (RSR team), 39 (RAIR
subagents), and 42 (RAIR team). An opening is access to details, not proof of reading.
Without the opening filter, all four scores are defined in each included session.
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
