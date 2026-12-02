#!/usr/bin/env python3
"""Exploratory reliance analysis restricted to trials with a detail opening.

Requires NumPy and SciPy. Does not modify the thesis or its data supplement.
Outputs participant scores, summary JSON, and a Markdown report in data/analysis/.
"""

import argparse
import csv
import hashlib
import io
import json
from pathlib import Path
import statistics
import zipfile

import numpy as np
from scipy import stats


ROOT = Path(__file__).resolve().parents[1]
KEYS = ("rsr_subagents", "rsr_team", "rair_subagents", "rair_team")


def describe(values):
    values = np.asarray(values, dtype=float)
    n = len(values)
    mean = float(values.mean())
    sd = float(values.std(ddof=1)) if n > 1 else None
    margin = float(stats.t.ppf(.975, n - 1) * sd / np.sqrt(n)) if n > 1 else None
    return {"n": n, "mean": mean, "sd": sd,
            "ci95": [mean - margin, mean + margin] if margin is not None else None}


def test_difference(values):
    result = describe(values)
    test = stats.ttest_1samp(values, 0, alternative="less")
    result.update(t=float(test.statistic), df=len(values) - 1,
                  p_one_sided_less=float(test.pvalue),
                  p_two_sided=float(stats.ttest_1samp(values, 0).pvalue),
                  dz=result["mean"] / result["sd"])
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path,
                        default=ROOT / "study_raw_data.zip")
    parser.add_argument("--output", type=Path,
                        default=ROOT / "analysis/details-open")
    args = parser.parse_args()
    with zipfile.ZipFile(args.source) as archive:
        data = json.loads(archive.read("raw_data.json"))
        published = list(csv.DictReader(io.StringIO(
            archive.read("participant_scores.csv").decode())))
    rows = [r for r in data["main_trials"] if r["included_in_analysis"]]
    sessions = sorted({r["session"] for r in rows})
    assert len(rows) == 2200 and len(sessions) == 55
    assert len({r["record"] for r in rows}) == len(rows)
    # Opening, rather than closing, is the criterion. No minimum reading time.
    for row in rows:
        assert all(type(e["open"]) is bool and e["agent"] in (0, 1, 2)
                   and 0 <= e["at"] <= row["timings"]["finishedAt"]
                   for e in row["detail_events"])
        row["opened"] = any(e["open"] for e in row["detail_events"])
    scores = {mode: {} for mode in ("all", "opened")}
    long_rows = []
    for mode in scores:
        for sid in sessions:
            scores[mode][sid] = {}
            for key in KEYS:
                measure, condition = key.split("_", 1)
                eligible = [r for r in rows if r["session"] == sid
                            and r["condition"] == condition
                            and r["initial_answer"] != r["recommendation"]
                            and (r["initial_answer"] == r["ground_truth"]) == (measure == "rsr")
                            and (mode == "all" or r["opened"])]
                correct = sum(r["final_answer"] == r["ground_truth"] for r in eligible)
                value = correct / len(eligible) if eligible else None
                scores[mode][sid][key] = value
                long_rows.append({"session": sid, "mode": mode, "score": key,
                                  "eligible": len(eligible), "correct": correct, "value": value})
    # Reproduce the existing participant scores before interpreting the filter.
    for row in published:
        for key in KEYS:
            assert abs(scores["all"][row["session"]][key] - float(row[key])) < 1e-12
    assert sum(r["eligible"] for r in long_rows if r["mode"] == "all") == 964
    summary = {"source_sha256": hashlib.sha256(args.source.read_bytes()).hexdigest(),
               "numpy_version": np.__version__, "scipy_version": __import__("scipy").__version__,
               "sessions": len(sessions), "main_trials": len(rows),
               "opened_main_trials": sum(r["opened"] for r in rows),
               "first_open_after_last_answer_selection": sum(
                   r["opened"] and not any(e["open"] and e["at"] <= r["timings"]["finalAnswerAt"]
                                           for e in r["detail_events"]) for r in rows),
               "scores": {}, "comparisons": {}}
    for key in KEYS:
        summary["scores"][key] = {}
        for mode in scores:
            records = [r for r in long_rows if r["score"] == key and r["mode"] == mode]
            available = [r for r in records if r["value"] is not None]
            summary["scores"][key][mode] = {
                **describe([r["value"] for r in available]),
                "eligible_trials": sum(r["eligible"] for r in records),
                "correct_trials": sum(r["correct"] for r in records),
                "pooled_rate": sum(r["correct"] for r in records) / sum(r["eligible"] for r in records),
                "participants_one_or_two_trials": sum(r["eligible"] <= 2 for r in available),
                "eligible_range": [min(r["eligible"] for r in available),
                                   max(r["eligible"] for r in available)]}
    sets = {
        "RSR": [s for s in sessions if all(scores["opened"][s][k] is not None for k in KEYS[:2])],
        "RAIR": [s for s in sessions if all(scores["opened"][s][k] is not None for k in KEYS[2:])],
        "H2": [s for s in sessions if all(scores["opened"][s][k] is not None for k in KEYS)]}
    for name, selected in sets.items():
        summary["comparisons"][name] = {"sessions": selected}
        for mode in scores:
            values = scores[mode]
            differences = []
            for sid in selected:
                rsr = values[sid]["rsr_team"] - values[sid]["rsr_subagents"] if name != "RAIR" else None
                rair = values[sid]["rair_team"] - values[sid]["rair_subagents"] if name != "RSR" else None
                differences.append(rsr - rair if name == "H2" else rsr if name == "RSR" else rair)
            keys = KEYS if name == "H2" else KEYS[:2] if name == "RSR" else KEYS[2:]
            summary["comparisons"][name][mode] = {
                **test_difference(differences),
                "score_means": {k: statistics.mean(values[s][k] for s in selected) for k in keys}}
    for name in ("RSR", "RAIR", "H2"):
        values = []
        for sid in sessions:
            v = scores["all"][sid]
            rsr = v["rsr_team"] - v["rsr_subagents"]
            rair = v["rair_team"] - v["rair_subagents"]
            values.append(rsr - rair if name == "H2" else rsr if name == "RSR" else rair)
        summary["comparisons"][name]["original_full_sample"] = test_difference(values)
    assert round(summary["comparisons"]["RSR"]["original_full_sample"]["p_one_sided_less"], 3) == .464
    assert round(summary["comparisons"]["H2"]["original_full_sample"]["p_one_sided_less"], 3) == .662
    args.output.mkdir(parents=True, exist_ok=True)
    (args.output / "summary.json").write_text(json.dumps(summary, indent=2, allow_nan=False) + "\n")
    with (args.output / "participant_scores.csv").open("w", newline="") as out:
        writer = csv.DictWriter(out, fieldnames=list(long_rows[0]))
        writer.writeheader()
        writer.writerows(long_rows)
    report = ["# Explorative Analyse mit geöffneten Agent-Details", "",
              "Grundlage sind unverändert die 55 eingeschlossenen Personen und ihre 2.200 Haupttrials. "
              "Ein Trial zählt als geöffnet, wenn mindestens ein detail_events-Eintrag open=true enthält. "
              "Alle erfassten Ereignisse liegen vor oder bei der abschließenden Bestätigung des Trials. "
              "Eine Mindestlesedauer wird nicht verlangt. Agreement Trials bleiben ausgeschlossen. "
              "Fehlende Scores werden nicht auf null gesetzt.", "",
              "Die Originalscores wurden aus den Rohdaten reproduziert und gegen alle 220 Werte des "
              "Datenanhangs geprüft. Auch die ursprünglichen H1-/H2-p-Werte werden reproduziert.", "",
              "Der Filter liefert weiterhin keine statistische Unterstützung für H1 oder H2. "
              f"Für H1 bleiben {summary['comparisons']['RSR']['opened']['n']} Personen "
              f"(p = {summary['comparisons']['RSR']['opened']['p_one_sided_less']:.4f}), "
              f"für H2 {summary['comparisons']['H2']['opened']['n']} Personen "
              f"(p = {summary['comparisons']['H2']['opened']['p_one_sided_less']:.4f}). "
              "Ein nicht signifikanter Test belegt keine Gleichheit der OPs. "
              "Die Konfidenzintervalle lassen weiterhin Unterschiede in beide Richtungen zu.", "",
              "## Einzelne Scores", "",
              "Jede Person erhält das gleiche Gewicht. Die Personengruppen unterscheiden sich "
              "zwischen den vier gefilterten Scores. Diese Tabelle ist deshalb kein gepaarter OP-Test.", "",
              "| Score | Bisher M (n) | Nur geöffnet M (n) | Geeignete Trials bisher → geöffnet | Geöffnet mit nur 1–2 Trials |",
              "|---|---:|---:|---:|---:|"]
    for key in KEYS:
        a, b = (summary["scores"][key][m] for m in ("all", "opened"))
        report.append(f"| {key} | {a['mean']:.4f} ({a['n']}) | {b['mean']:.4f} ({b['n']}) | "
                      f"{a['eligible_trials']} → {b['eligible_trials']} | {b['participants_one_or_two_trials']} |")
    report.extend(["", "## Gepaarte Vergleiche", "",
                   "OP-Differenzen sind Agent teams minus Subagents. H2 verwendet D = ΔRSR − ΔRAIR. "
                   "Die Tests verwenden wie die Hauptanalyse die einseitige Alternative < 0. "
                   "95%-Konfidenzintervalle sind zweiseitig. Der RAIR-Vergleich ist zusätzlich explorativ.", "",
                   "| Vergleich | Datengrundlage | n | Differenz | 95%-KI | t | df | p einseitig | dz |",
                   "|---|---|---:|---:|---|---:|---:|---:|---:|"])
    for name, comp in summary["comparisons"].items():
        for mode, label in [("original_full_sample", "Original, alle 55"),
                            ("all", "Alle Trials derselben gefilterten Personen"),
                            ("opened", "Nur geöffnete Trials")]:
            v = comp[mode]
            report.append(f"| {name} | {label} | {v['n']} | {v['mean']:.4f} | "
                          f"[{v['ci95'][0]:.4f}, {v['ci95'][1]:.4f}] | {v['t']:.3f} | "
                          f"{v['df']} | {v['p_one_sided_less']:.4f} | {v['dz']:.3f} |")
    report.extend(["", "## Mittelwerte in denselben Personen", "",
                   "Für den RSR-Vergleich werden nur Personen mit RSR in beiden OPs verwendet. "
                   "Für RAIR gilt das entsprechend. H2 benötigt alle vier Scores.", "",
                   "| Vergleich | Datengrundlage | Score | M |", "|---|---|---|---:|"])
    for name, comp in summary["comparisons"].items():
        for mode in ("all", "opened"):
            for key, mean in comp[mode]["score_means"].items():
                report.append(f"| {name} (n={comp[mode]['n']}) | {mode} | {key} | {mean:.4f} |")
    report.extend(["", "## Trialgewichtete Anteile", "",
                   "Diese Anteile gewichten Personen mit mehr geeigneten Trials stärker. "
                   "Sie entsprechen der Darstellungsart der bestehenden Details-Tabelle, "
                   "nicht den personengewichteten Mittelwerten der Hauptanalyse.", "",
                   "| Score | Geöffnet, korrekte Entscheidungen / Trials | Anteil |",
                   "|---|---:|---:|"])
    for key in KEYS:
        v = summary["scores"][key]["opened"]
        report.append(f"| {key} | {v['correct_trials']} / {v['eligible_trials']} | {v['pooled_rate']:.4f} |")
    report.extend(["", "## Interpretation und Grenzen", "",
                   "Diese nachträgliche Auswahl ist eine explorative Zusatzanalyse. Öffnen wird während "
                   "des Trials von den Personen selbst gewählt und kann mit Unsicherheit, Schwierigkeit "
                   "oder Interesse zusammenhängen. Unterschiede zur Hauptanalyse können sowohl durch "
                   "die ausgewählten Trials als auch durch die veränderte Personengruppe entstehen. "
                   "Der Vergleich mit allen Trials derselben Personen trennt den Wechsel der Personen "
                   "vom Wechsel der Trials, beseitigt aber die Auswahl innerhalb der Personen nicht.", "",
                   "Mindestens eine Öffnung zeigt Zugriff auf mindestens einen Detailbereich. Sie "
                   "beweist weder Lesen oder Verstehen noch das Öffnen aller drei Agenten. Die oft "
                   "kleinen Nenner machen die gefilterten Scores ungenauer. Die Analyse ersetzt "
                   "deshalb nicht die ursprünglichen Hypothesentests.", "",
                   f"Bei {summary['first_open_after_last_answer_selection']} der 2.200 Haupttrials "
                   "erfolgte die erste Öffnung erst nach dem letzten Klick auf eine finale Antwortoption, "
                   "aber vor der abschließenden Bestätigung. Auch diese Trials erfüllen den angefragten "
                   "Filter mindestens einer Öffnung während des Trials. Der Filter belegt deshalb "
                   "nicht in jedem Trial eine Öffnung vor der Auswahl der gespeicherten Antwort.", "",
                   "Reproduktion mit NumPy und SciPy aus dem Daten-Verzeichnis", "",
                   "```sh", "python3 scripts/analyze_opened_details.py", "```", "",
                   f"Daten-SHA256: `{summary['source_sha256']}`", ""])
    (args.output / "report.md").write_text("\n".join(report))
    print(json.dumps({"output": str(args.output), "scores": summary["scores"],
                      "comparisons": summary["comparisons"]}, indent=2))


if __name__ == "__main__":
    main()
