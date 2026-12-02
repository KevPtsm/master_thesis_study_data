# Explorative Analyse mit geöffneten Agent-Details

Grundlage sind unverändert die 55 eingeschlossenen Personen und ihre 2.200 Haupttrials. Ein Trial zählt als geöffnet, wenn mindestens ein detail_events-Eintrag open=true enthält. Alle erfassten Ereignisse liegen vor oder bei der abschließenden Bestätigung des Trials. Eine Mindestlesedauer wird nicht verlangt. Agreement Trials bleiben ausgeschlossen. Fehlende Scores werden nicht auf null gesetzt.

Die Originalscores wurden aus den Rohdaten reproduziert und gegen alle 220 Werte des Datenanhangs geprüft. Auch die ursprünglichen H1-/H2-p-Werte werden reproduziert.

Der Filter liefert weiterhin keine statistische Unterstützung für H1 oder H2. Für H1 bleiben 34 Personen (p = 0.4657), für H2 31 Personen (p = 0.3240). Ein nicht signifikanter Test belegt keine Gleichheit der OPs. Die Konfidenzintervalle lassen weiterhin Unterschiede in beide Richtungen zu.

## Einzelne Scores

Jede Person erhält das gleiche Gewicht. Die Personengruppen unterscheiden sich zwischen den vier gefilterten Scores. Diese Tabelle ist deshalb kein gepaarter OP-Test.

| Score | Bisher M (n) | Nur geöffnet M (n) | Geeignete Trials bisher → geöffnet | Geöffnet mit nur 1–2 Trials |
|---|---:|---:|---:|---:|
| rsr_subagents | 0.5409 (55) | 0.4819 (36) | 232 → 112 | 12 |
| rsr_team | 0.5361 (55) | 0.4799 (44) | 226 → 136 | 18 |
| rair_subagents | 0.6785 (55) | 0.6902 (39) | 246 → 113 | 19 |
| rair_team | 0.6446 (55) | 0.6954 (42) | 260 → 128 | 18 |

## Gepaarte Vergleiche

OP-Differenzen sind Agent teams minus Subagents. H2 verwendet D = ΔRSR − ΔRAIR. Die Tests verwenden wie die Hauptanalyse die einseitige Alternative < 0. 95%-Konfidenzintervalle sind zweiseitig. Der RAIR-Vergleich ist zusätzlich explorativ.

| Vergleich | Datengrundlage | n | Differenz | 95%-KI | t | df | p einseitig | dz |
|---|---|---:|---:|---|---:|---:|---:|---:|
| RSR | Original, alle 55 | 55 | -0.0048 | [-0.1112, 0.1016] | -0.091 | 54 | 0.4638 | -0.012 |
| RSR | Alle Trials derselben gefilterten Personen | 34 | 0.0270 | [-0.1081, 0.1621] | 0.406 | 33 | 0.6563 | 0.070 |
| RSR | Nur geöffnete Trials | 34 | -0.0069 | [-0.1679, 0.1542] | -0.087 | 33 | 0.4657 | -0.015 |
| RAIR | Original, alle 55 | 55 | -0.0339 | [-0.1208, 0.0530] | -0.781 | 54 | 0.2191 | -0.105 |
| RAIR | Alle Trials derselben gefilterten Personen | 37 | -0.0455 | [-0.1451, 0.0540] | -0.927 | 36 | 0.1800 | -0.152 |
| RAIR | Nur geöffnete Trials | 37 | 0.0078 | [-0.1280, 0.1437] | 0.117 | 36 | 0.5461 | 0.019 |
| H2 | Original, alle 55 | 55 | 0.0290 | [-0.1098, 0.1678] | 0.419 | 54 | 0.6616 | 0.057 |
| H2 | Alle Trials derselben gefilterten Personen | 31 | 0.1101 | [-0.0556, 0.2758] | 1.357 | 30 | 0.9075 | 0.244 |
| H2 | Nur geöffnete Trials | 31 | -0.0394 | [-0.2141, 0.1352] | -0.461 | 30 | 0.3240 | -0.083 |

## Mittelwerte in denselben Personen

Für den RSR-Vergleich werden nur Personen mit RSR in beiden OPs verwendet. Für RAIR gilt das entsprechend. H2 benötigt alle vier Scores.

| Vergleich | Datengrundlage | Score | M |
|---|---|---|---:|
| RSR (n=34) | all | rsr_subagents | 0.4809 |
| RSR (n=34) | all | rsr_team | 0.5078 |
| RSR (n=34) | opened | rsr_subagents | 0.4809 |
| RSR (n=34) | opened | rsr_team | 0.4740 |
| RAIR (n=37) | all | rair_subagents | 0.7024 |
| RAIR (n=37) | all | rair_team | 0.6569 |
| RAIR (n=37) | opened | rair_subagents | 0.6734 |
| RAIR (n=37) | opened | rair_team | 0.6812 |
| H2 (n=31) | all | rsr_subagents | 0.4968 |
| H2 (n=31) | all | rsr_team | 0.5290 |
| H2 (n=31) | all | rair_subagents | 0.7713 |
| H2 (n=31) | all | rair_team | 0.6934 |
| H2 (n=31) | opened | rsr_subagents | 0.5274 |
| H2 (n=31) | opened | rsr_team | 0.4812 |
| H2 (n=31) | opened | rair_subagents | 0.7392 |
| H2 (n=31) | opened | rair_team | 0.7324 |

## Trialgewichtete Anteile

Diese Anteile gewichten Personen mit mehr geeigneten Trials stärker. Sie entsprechen der Darstellungsart der bestehenden Details-Tabelle, nicht den personengewichteten Mittelwerten der Hauptanalyse.

| Score | Geöffnet, korrekte Entscheidungen / Trials | Anteil |
|---|---:|---:|
| rsr_subagents | 58 / 112 | 0.5179 |
| rsr_team | 67 / 136 | 0.4926 |
| rair_subagents | 85 / 113 | 0.7522 |
| rair_team | 90 / 128 | 0.7031 |

## Interpretation und Grenzen

Diese nachträgliche Auswahl ist eine explorative Zusatzanalyse. Öffnen wird während des Trials von den Personen selbst gewählt und kann mit Unsicherheit, Schwierigkeit oder Interesse zusammenhängen. Unterschiede zur Hauptanalyse können sowohl durch die ausgewählten Trials als auch durch die veränderte Personengruppe entstehen. Der Vergleich mit allen Trials derselben Personen trennt den Wechsel der Personen vom Wechsel der Trials, beseitigt aber die Auswahl innerhalb der Personen nicht.

Mindestens eine Öffnung zeigt Zugriff auf mindestens einen Detailbereich. Sie beweist weder Lesen oder Verstehen noch das Öffnen aller drei Agenten. Die oft kleinen Nenner machen die gefilterten Scores ungenauer. Die Analyse ersetzt deshalb nicht die ursprünglichen Hypothesentests.

Bei 18 der 2.200 Haupttrials erfolgte die erste Öffnung erst nach dem letzten Klick auf eine finale Antwortoption, aber vor der abschließenden Bestätigung. Auch diese Trials erfüllen den angefragten Filter mindestens einer Öffnung während des Trials. Der Filter belegt deshalb nicht in jedem Trial eine Öffnung vor der Auswahl der gespeicherten Antwort.

Reproduktion mit NumPy und SciPy aus dem Daten-Verzeichnis

```sh
python3 scripts/analyze_opened_details.py
```

Daten-SHA256: `c66121db28f1b9fb5933316b4e57648838fcc66d926895867f2d9fe4cacfa1e0`
