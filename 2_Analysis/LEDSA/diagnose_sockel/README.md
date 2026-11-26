# Diagnose Fernfeld-Sockel (2026-11-25)

Prüfskripte, mit denen die ±6–21 % ohne Sockelabzug bei b30_220_300_R2/R3 F2L B1 geklärt wurden. Befund, Zahlen und die
daraus abgeleitete Sockel-Zone (`ledsa_h2_saturation.ped_zone`) stehen in `METHODS.md` (Repo-Wurzel), §6.5
„Sockel-Zone“. Die Skripte sind Diagnose, keine Pipeline-Schritte; sie schreiben nichts ins Repo
(Ausnahmen: Ausgabeordner per Argument). Laufzeit je Skript etwa 1–10 min (liest die Schritt-3-Dateien in `runs/`).

Aufruf mit dem hh2-venv aus diesem Ordner (`PYTHONIOENCODING=utf-8`, `PYTHONPATH=` leer), außer den beiden
`rohbild_*`-Skripten (Conda-Env `ledsa` mit rawpy).

| Skript | Frage | Ergebnis 2026-11-25 |
|---|---|---|
| `sockel_je_led_plateau.py` | S, P, farbg je LED im Plateau 1200–1900 s, nach Höhe gebündelt (B1, b30_300_R2/R3, uvcb_300_R2) | T_S ≈ 0,25 %, b ≈ 6, farbg 5–9 σ; Sockelabzug hebt b je Strahl um 0,3–2,3 % |
| `profile_farbg_vs_sum.py` | invertierte Profile farbg gegen sum_col_val, Pfadsummen A·k gegen b | farbg Delle 1,8–2,0 m / Buckel 2,1–2,3 m, sum glatt; Pfadsummen gleich (1,009 / 1,015) |
| `sockel_zaehlwerte_lem.py` | Sockel je LED in Zählwerten, Streuung, LEDSA/LEM bei 1,5/1,9/2,3 m | LEDs 33–41 (R2) bzw. 33–37 (R3): Sockel-Streuung 44–134 bzw. 47–79 statt ~5–15, Median bis −40 |
| `sockel_zeitverlauf.py` | Zeitverlauf von Sockel-Median und -Streuung je Zeitfenster | Streuung schon vor der Zündung (R2) bzw. ab ~60 s (R3), nicht rauchbedingt |
| `bandpixel_ledsa_geometrie.py` | Pixelzahl der Fernfeld-Bänder je LED mit LEDSAs `build_farfield_geometry` (braucht LEDSA v0.13.0 unter `LEDSA_EXPORT`) | eine Seite nur 12–50 Pixel neben der zweiten Leiste; auffällige LEDs liegen in ±9 LEDs davon |
| `nachinversion_sockel_ersetzt.py` | Nachinversion mit LEDSAs Löser (NNLS + Krümmungsstrafe, λ 0,5) mit dem Sockel der ruhigen Nachbarn | reproduziert LEDSA auf 3 Stellen; korrigiert farbg/sum 0,96–1,04 statt 0,87–1,20 |
| `inventar_springender_sockel.py <ausgabeordner>` | alle 39 Kameras: LEDs mit Sockel-Sprung > 3 × Median, Sprung relativ zum Signal im dichtesten Abschnitt | alle B1-Läufe betroffen; nur in b30 Sprung > Signal (2,7–11 ×), sonst ≤ 0,17 |
| `maske_schichtanteil_test.py` | sperrt die Weglängen-Regel (> 0,5) die betroffenen Schichten? | nein, ungültiger Anteil höchstens 0,33–0,38 → Zonen-Maske |
| `fremd_im_band.py <ausgabeordner>` | alle Kameras: Pixel je Bandseite (LEDSA-Geometrie) und LED-Fundstellen von `-s1`, die nicht in den Suchbereichen liegen (Lage aus `plots/led_search_areas.plot.pdf` per `pdftotext -bbox`, MiKTeX) und in den Bändern | Kästen beide Seiten ~3000 Pixel, auf einer Seite ein Nachbarstreifen (240–316 Pixel bei 146/150 LEDs), andere Seite frei; F1U/F3U volle Bänder, keine Fremdpunkte; F2U J1 unterste 4 LEDs dünne Seite (6–600 Pixel, Leistenende); PDF nicht lesbar bei b30_220_300_R2 F1U_B4 und b30_220_300_R3 F2U_J1 |
| `dunkelbilder.py <ausgabeordner>` | Fremdlicht (2026-11-26): alle Kameras, Bilder mit > 95 % der LEDs unter 2 % des Referenzsignals; farbg < 0 hieße zu viel Sockelabzug | 2925 Bilder in 18 Kameras, farbg ≥ −0,44 σ, B4 ±3·10⁻⁵ des Referenzsignals → kein Hinweis (`METHODS.md` §8.2); Kästen nie ganz dunkel |
| `rohbild_uebersicht.py <bild.CR3> <ausgabe.png>` | ganzes Rohbild (Grünkanal) mit den Suchbereichen | Suchbereiche = Spalte 1 Zeile, Spalte 2 Spalte; Bilder vor der Zündung teils verdeckt |
| `rohbild_baender.py <bildordner> <ausgabeordner> <bild> ...` | Bandpegel beider Seiten aus dem Rohbild, Ausschnitte mit den Bändern | rechte Seite fast leer (0–32 Grünpixel), linke ruhig; keine Szenenstörung |

Rohbilder: `<H2_IMAGES_ROOT>\H2_b30_220_300_R2\3_LEDSA\26-08-12_V2_B1_F2L`.
`rohbild_baender.py` nimmt vereinfacht an, dass die Leiste entlang der Bildzeilen läuft (B1: Neigung ~1°), und zieht den
festen Schwarzwert 511 ab; LEDSA nutzt die Leistenrichtung und das optische Schwarz.
