# Diagnose LEDSA/LEM im dichten Rauch (2026-11-25)

Prüfskripte zu den Fragen „−2,5 % bei k 0,5–1,5“ und „ab k ≈ 1,25 liegt LEDSA unter dem LEM“. Befund und
Zahlen stehen in `METHODS.md` (Repo-Wurzel), §8.3 „Messgrenze statt k-Grenze“. Die Skripte sind Diagnose, keine
Pipeline-Schritte; sie schreiben nur in den Ausgabeordner aus dem Argument. Laufzeit je Skript ~10 min.

Aufruf mit dem hh2-venv (`PYTHONIOENCODING=utf-8`, `PYTHONPATH=` leer): `python <skript> <ausgabeordner>`.

Gemeinsam: alle (Lauf, Raum) aus `STACKS`, Quellen und Gültigkeitsmaske wie `ledsa_h2_profiles.collect`, LEDSA-Schicht
an der LEM-Höhe, LEDSA und LEM als 11-s-Mittel (LEM mit `lem_filter`), nur Zeiten mit beiden gültig. Verhältnis je
Klasse = Summe LEDSA / Summe LEM; Median über Lauf × Höhe × Array. LEM-Belag wie `ledsa_h2_fouling`: `R_lo` =
Rest kurz vor dem Putzen (untere Abschätzung, `Diagnostics/fouling_residuals.csv`), als konstanter Abzug.

| Skript | Klassen | Ergebnis 2026-11-25 (Hauptgröße farbg) |
|---|---|---|
| `kklassen.py` | LEM-k, Anstieg / nach der LEM-Spitze bis zur Lüftung | Stapel nach der Spitze k 0,5–1,25 roh 0,91–0,94, mit LEM − R_lo 0,99–1,01; darüber 0,95 / 0,92 / 0,88 |
| `tauklassen.py` | optische Dicke τ = k × Weglänge (Kamera → LED auf LEM-Höhe; Stapel Mittel beider Kameras), einmal nach LEM-k, einmal nach dem Mittel aus LEDSA und LEM − R_lo (Bland-Altman, Zeilen `ref = BA`) | BA: Stapel τ 1–5 0,98–1,03, 5,5–6 0,90, > 6 0,75–0,83; Kästen (Weg 2,6–3,0 m) bis τ 5 1,02–1,09, 5–5,5 0,93 (3 Serien) |
| `tauklassen_maske.py <sicherung> <ausgabe>` | wie `tauklassen.py`, Maske aus einer gesicherten Variante (`runs/*/plots_h2`) | Testlauf 2026-11-25 (Kette mit `H2_LEDSA_TAU_MAX` 5,0 / 5,5): BA-Stapel 5–5,5 zu 99 % gesperrt (vorher 0,97), ab 5,5 ganz → τ-Maske verworfen (`METHODS.md` §8.4) |
| `snrklassen.py [b30]` | Rest-Signal der LEDs ±0,1 m um die LEM-Höhe in Vielfachen von σ_Kamera (nur Einzelkameras mit optischem Schwarz) | ab 3σ ohne Gang (F2-Kameras 0,94–1,00, Kästen 1,01–1,11); unter 3σ kaum gültige Werte (F2-Kameras b30 ~790 s gegen ~20 000 s darüber) |

Vorbehalte: Klassen nach dem LEM-Wert überzeichnen den Abfall (Regression zur Mitte: LEM punktförmig, LEDSA über den
Strahl), Klassen nach dem LEDSA-Signal verzerren in die Gegenrichtung → maßgeblich die Bland-Altman-Klassen. τ > 5,5 nur
in den b30-Läufen, > 6 nur 2–6 Serien. Die Weglänge ist die des Strahls zur LED auf LEM-Höhe, nicht die aller Strahlen
durch die Schicht.
