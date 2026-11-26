# Hasenheide 2 — LEDSA-Fotos

Rohbilder der kamerabasierten LED-Extinktionsmessung (LEDSA) aus der Brandversuchskampagne **Hasenheide 2**
(10.–13.08.2026) im Versuchsobjekt Hasenheide. Bereitgestellt von BCL (Kontakt: Manuel Osburg) an Kristian Börger
zur weiteren Verwendung für gemeinsame Veröffentlichungen.

**Inhalt:** 39735 RAW-Bilder (CR3, NEF) in 63 Serien aus 12 Läufen. Originaldateien,
unbearbeitet, aus `<H2_IMAGES_ROOT>\<Lauf>\3_LEDSA\`.
Nicht enthalten: Drohnenvideos sowie Kalibrier- und Aufbaubilder. Zwei Läufe haben keine LEDSA-Aufnahmen
(H2_eth_220_1000_R1, H2_uvcb_160_075_R2).

## Dateien

| Datei | Inhalt |
|---|---|
| `<Lauf>/3_LEDSA/<Serienordner>/` | Bilder |
| `serien.csv` | je Serie: Zündzeit, Kamera, Position, sichtbare LED, Bildzahl, erstes/letztes Bild, Intervall, Belichtung, Uhrversatz, Beginn/Ende relativ zur Zündung, Lücken > 30 s, Bilddrift, in der BCL-Auswertung genutzte Streifen/Kanal/Stapel, nicht gefundene End-LEDs, Bemerkung |
| `positionen.csv` | Kamerapositionen (x/y/z, `pane_distance`, Blickrichtung, Aufbau; dazu x der BCL-Auswertung und des FDS) |
| `led_streifen.csv` | LED-Streifen (oberes/unteres Ende, Farbe, Anzahl LEDs, LED-Abstand) |
| `configs/<Lauf>/<Position>_<Kamera>/` | LEDSA-0.13.0-Konfiguration (`config.ini`, `config_analysis.ini`) je von BCL ausgewerteter Serie (39), `configs/<Lauf>/stacked_<Raum>/config_stacked.ini` je Kamerapaar (12) |
| `HERLEITUNG.md` | Belege für Zuordnungen, Uhrversätze und Abweichungen zwischen Labbook, EXIF und Auswertung |
| `dateiliste.tsv`, `SHA256SUMS.txt` | Pfad, Größe, Änderungszeit und SHA-256 jeder Bilddatei (nur auf dem Datenträger der Bildweitergabe, nicht in diesem Repository) |

## Läufe

Ortszeit (MESZ); V = Versuchsnummer des Tages laut Chronik. „Zündung“ = Startzeit der Messdaten (volle Minute,
`experiment_metadata.txt`) und Zeitnullpunkt aller Angaben hier; „genau“, „Flamme aus“ und „Fenster F3 auf“ (= Beginn
der Lüftung) laut Chronik (Labbook, Ablauf je Versuch).

| Lauf | Datum | V | Brennstoff | Menge / g | Wanne / mm | Zündung | genau | Flamme aus | Fenster F3 auf | LEDSA |
|---|---|---|---|---|---|---|---|---|---|---|
| H2_eth_220_1000_R1 | 2026-08-10 | V1 | Ethanol | 1000 | 220 × 220 | 14:05:00 | – | – | – | **keine** |
| H2_uvcb_160_075_R1 | 2026-08-10 | V2 | C7-UVCB-Heptangemisch (Charge 2022) | 75 | 160 × 160 | 16:10:00 | 16:10:00.970 | 16:13:18.890 | 16:43:28.700 | ja |
| H2_uvcb_220_300_R1 | 2026-08-10 | V3 | C7-UVCB-Heptangemisch (Charge 2022) | 300 | 220 × 220 | 18:13:00 | 18:13:00.340 | 18:17:32.300 | 18:43:40.410 | ja |
| H2_uvcb_160_075_R2 | 2026-08-11 | V1 | C7-UVCB-Heptangemisch (Charge 2022) | 75 | 160 × 160 | 09:53:00 | 09:53:01.060 | 09:56:01.840 | 10:23:04.050 | **keine** |
| H2_uvcb_220_300_R2 | 2026-08-11 | V2 | C7-UVCB-Heptangemisch (Charge 2022) | 300 | 220 × 220 | 11:25:00 | 11:25:01.940 | 11:29:32.510 | 11:55:31.660 | ja |
| H2_b30_220_300_R1 | 2026-08-11 | V3 | 70 % n-Heptan / 30 % Toluol (Massenanteile) | 300 | 220 × 220 | 14:09:00 | 14:09:00.500 | 14:13:21.460 | 14:40:02.620 | ja |
| H2_nhep_220_300_R1 | 2026-08-11 | V4 | n-Heptan (≥ 99 %) | 300 | 220 × 220 | 16:17:00 | 16:17:00.340 | 16:21:57.670 | 16:42:27.580 | ja |
| H2_nhep_220_300_R2 | 2026-08-12 | V1 | n-Heptan (≥ 99 %) | 300 | 220 × 220 | 10:26:00 | 10:26:00.560 | 10:30:51.350 | 10:51:06.610 | ja |
| H2_b30_220_300_R2 | 2026-08-12 | V2 | 70 % n-Heptan / 30 % Toluol (Massenanteile) | 300 | 220 × 220 | 12:09:00 | 12:09:00.560 | 12:13:09.900 | 12:40:05.580 | ja |
| H2_nhep_220_600_R1 | 2026-08-12 | V3 | n-Heptan (≥ 99 %) | 600 | 220 × 220 | 14:20:00 | 14:20:00.620 | 14:28:56.620 | 14:50:20.570 | ja |
| H2_b30_220_600_R1 | 2026-08-12 | V4 | 70 % n-Heptan / 30 % Toluol (Massenanteile) | 600 | 220 × 220 | 15:57:00 | 15:57:00.090 | 16:04:39.500 | 16:28:02.970 | ja |
| H2_nhep_220_600_R2 | 2026-08-13 | V1 | n-Heptan (≥ 99 %) | 600 | 220 × 220 | 10:33:00 | 10:33:00.470 | 10:42:05.860 | 11:03:18.340 | ja |
| H2_b30_220_300_R3 | 2026-08-13 | V2 | 70 % n-Heptan / 30 % Toluol (Massenanteile) | 300 | 220 × 220 | 12:42:00 | 12:42:00.890 | 12:46:22.650 | 13:13:18.220 | ja |
| H2_b30_220_600_R2 | 2026-08-13 | V3 | 70 % n-Heptan / 30 % Toluol (Massenanteile) | 600 | 220 × 220 | 15:10:00 | 15:10:00.370 | 15:17:40.460 | 15:41:31.980 | ja |

Lauf `H2_<Brennstoff>_<Wanne>_<Menge>_R<n>`: Wanne = Kantenlänge der quadratischen Wanne in mm, Menge in g, R =
Wiederholung. Beim Ethanol-Lauf (ohne LEDSA) passt die Startzeit der Metadaten nicht zum Brand: das Feuer brannte laut
Messdaten erst rund 1000 s später.

## Ordner und Kameras

`<Lauf>/3_LEDSA/<JJ-MM-TT>_V<n>_<Kamera>_<Position>/`. Das `V<n>` der Ordnernamen entspricht der Chronik, außer am
10.08. (Ordner V1/V2 = Chronik V2/V3).

| Kürzel | Modell | Seriennr. (EXIF) | im Einsatz | Hinweis |
|---|---|---|---|---|
| B1 | Canon EOS R50 | 253030005587 | 10.–13.08. | BCL; Dateinummer beginnt je Lauf bei DSC_0001 |
| B2 | Canon EOS M50 | 103030012246 | 10.–13.08. | BCL; im Schutzkasten (F2LL/F2LU) |
| B3 | Canon EOS M50 | 703045005027 | 10.–13.08. | BCL; im Schutzkasten (F2LL/F2LU) |
| B4 | Nikon D610 | – | 10.–13.08. | BCL; um 90° gedreht montiert |
| J1 | Canon EOS R7 | 433037000846 | 10.–13.08. | Jülich |
| J2 | Canon EOS R7 | 463037002735 | 10./11.08. | Jülich |

B1–B4 sind dieselben Geräte wie C1, C2, C3 und N1 in Hasenheide 1. Aufnahmeintervall 5 s (Ausnahme: B2 bei
uvcb_220_300_R1 10 s). Belichtung je Serie in `serien.csv`, aus EXIF; wo die Chronik abweicht, gilt EXIF (`HERLEITUNG.md`).

## Positionen

Koordinaten in m im selben Gebäudesystem wie Hasenheide 1 (Grundriss dort: `0_hasenheide1/LEDSA_Floorplan.pdf`,
nur auf dem Datenträger der Bildweitergabe, nicht in diesem Repository; Ursprung an der Marke 0,0,0 = Innenecke F1 an der Flurwand; x quer zum Gebäude Richtung Fenster, y entlang des Gebäudes
Richtung F3, z über Boden).

- **F1U, F2L, F2U, F3U:** Kamera im Flur hinter einer Glasscheibe in einer Kernbohrung der Flurwand, wie in
  Hasenheide 1. Die Scheibe liegt bei x = 0, y und z sind angegeben; die Kamera stand etwa 5 cm dahinter (Angabe der
  Versuchsdurchführung, nicht vermessen) → `x_m` = −0,05, `pane_distance_m` = 0,05. Die BCL-Auswertung und das FDS
  setzen die Kamera auf die Scheibe (`x_bcl_fds_m` = 0); der Sichtstrahl tritt dadurch höchstens 3 cm versetzt durch
  die Scheibe.
- **F2LL, F2LU:** Kameras in zwei Plexiglas-Schutzkästen im Raum F2 (unten/oben), Blick auf LED 2.2. Die Chronik nennt
  sie AquL und AquU. **B2 und B3 tauschen am 13.08. die Kästen.**
- Ohne LEDSA-Aufnahme: F1 bei b30_220_300_R3 und b30_220_600_R2, F3 am 12.08. und bei nhep_220_600_R2, F2U (J1) bei
  nhep_220_300_R2, F2LL bei nhep_220_600_R2.
- Unsichere Lagen: F2LL/F2LU und die Seitenlage von F2L (Abschnitt „Positionen“ in `HERLEITUNG.md`); F3U wurde laut
  Chronik am 13.08. verändert, die neue Lage ist nicht vermessen.

## Zeit

- Zeitnullpunkt = Spalte `zuendung` (volle Minute der Messdaten; die genaue Zündung liegt 0,1–2 s später, Spalte
  `zuendung_genau`). `beginn_s`/`ende_s`: erstes/letztes Bild relativ dazu, **nach** Abzug des Uhrversatzes.
  Uhrversatz = Kamerauhr − Echtzeit; Echtzeit = EXIF-Zeit − Uhrversatz.
- Die Kamerauhren wurden nicht abgeglichen. Uhrversätze ≠ 0 stammen aus dem Vergleich mit der Laser-Extinktion (LEM) im
  selben Raum bzw. aus dem Öffnen von Fenster F3 im Bild. Bei den übrigen Serien ist 0 angesetzt; Abweichungen von
  einigen Sekunden sind möglich (Einzelheiten in `HERLEITUNG.md`). **F1U: Uhr bis ~60 s unbestimmt.**
- EXIF-Zeit = Ortszeit (MESZ); die von Canon geschriebene Zeitzone „+01:00“ ist falsch.
- Bilder immer nach EXIF-Zeit ordnen, nicht nach Dateinamen: Zählerüberläufe 9999 → 0001 in drei Ordnern, B1 beginnt
  je Lauf bei DSC_0001.

## Hinweise für die LEDSA-Auswertung

- **Konfigurationen:** `configs/` enthält für jede von BCL ausgewertete Serie eine lauffähige LEDSA-0.13.0-
  Konfiguration (Pfade relativ, im jeweiligen Ordner starten). Übernommen aus der BCL-Auswertung: Bildfolge, Uhrversatz,
  Referenzbild der LED-Suche, Kanal, Perzentil, Suchradius, Streifen mit Kantenindizes und -koordinaten (inklusive nicht
  gefundener End-LEDs), Referenzbilder der Analyse (ohne zu dunkle oder teilverdeckte Bilder), Inversion (linear,
  λ 0,5, 25 Schichten bis zur LED-Oberkante), Fernfeld-Sockel `farfield_distances` 150 300. Die Kantenindizes gelten für
  genau diese LED-Suche (Referenzbild, Kanal, Perzentil, Radius). Abweichend von der BCL-Auswertung stehen Kameralage und
  `pane_distance` wie in `positionen.csv`. Stapel (`bcl_stapel`): F2 = F2L + F2U (LED 2.1, Kanal 1), F2K = Kästen
  F2LL + F2LU (LED 2.2 rot, Kanal 0); F1U und F3U einzeln.
- **Kamera und Scheibe:** F1U/F2L/F2U/F3U mit `camera_position` x = −0,05 m und `pane_distance` = 0,05 m (LEDSA ≥ 0.13;
  entlang der Strahlen 0,050–0,059 m). F2LL/F2LU: Kamera direkt an der Plexiglasscheibe, kein `pane_distance`.
- **LED-Streifen:** senkrecht, Enden laut `led_streifen.csv`; LED-Abstand 16,6–16,7 mm. LED 2.2 rot mit x = 3,208 m
  (aus den Bildern trianguliert; Angabe 3,028 m). Für `led_array_edge_coordinates` die jeweils im Bild sichtbaren
  End-LEDs verwenden; ist ein Ende verdeckt, den Endpunkt um die Zahl der fehlenden LEDs × LED-Abstand nach innen legen
  (Spalte `nicht_gefundene_end_leds`, so in `configs/`).
- **Zeit:** `start_time` = Spalte `zuendung`; `exif_time_infront_real_time` = Spalte `uhrversatz_s`; `time_ref_img_*`
  leer lassen.
- **Bilddrift:** LEDSA sucht die LEDs an festen Bildstellen (Suchradius 8–12 px). Spalte `drift_max_px` = größte
  Verschiebung gegenüber dem Referenzbild (Stichprobe jedes 20. Bilds). Deutlich bewegt haben sich nur B1 bei
  uvcb_160_075_R1 (216 px, kriechend), b30_220_300_R1 (Sprung um ~60 px im dichten Rauch) und nhep_220_300_R2 (13 px)
  sowie B4 F3U bei b30_220_300_R3 (12 px). Davon gehört nur B1 bei uvcb_160_075_R1 zur BCL-Auswertung; dort hat BCL
  die LED-Lagen je Bild nachgeführt, die Konfiguration in `configs/` allein reicht dafür nicht. Die drei übrigen bewegten
  Serien hat BCL nicht ausgewertet. Alle übrigen Serien ≤ 5 px.
- **Referenzbilder:** Das erste Bild jeder J1-Serie ist deutlich zu dunkel; einzelne Bilder vor der Zündung sind durch
  Personen teilverdeckt. Die BCL-Auswahl steht in `ref_img_indices` der Konfigurationen.
- **B4 (Nikon D610)** ist um 90° gedreht montiert; die BCL-Auswertung arbeitet in Sensorlage (`img_rotation = 0`), die
  Streifen liegen dann waagerecht im Bild.
- **Farbkanal** nach der Leuchtfarbe des Streifens: grün → Kanal 1, rot → Kanal 0, blau → Kanal 2.
- **Ausschlüsse:** die fünf defekten J1-Bilder bei b30_220_300_R2 (s. u.); F3U bei b30_220_300_R1 und R3 ist nicht
  auswertbar (Spalte `bemerkung`).

## Bekannte Mängel

- **Defekte Bilder, b30_220_300_R2, J1:** `2C6A1833.CR3` ist nicht dekodierbar (bei der Aufnahme beschädigt);
  `2C6A1832/1835/1837/1839.CR3` sind lesbar, die Pixelwerte aber unbrauchbar (~8196 bzw. 0). In der BCL-Auswertung
  entfernt; in den 39 dort ausgewerteten Serien gab es sonst keine solchen Bilder.
- **Nicht aufgenommen** (Bildnummern lückenlos, kein Kopierverlust): J1 bei nhep_220_300_R2, B3 bei nhep_220_600_R2,
  J2 ab 12.08. Lücken > 30 s und vorzeitige Enden stehen in `serien.csv`.
- **F3U bei b30 (B4, 1/500 s F22):** bei b30_220_300_R1 und R3 nicht auswertbar, bei b30_220_600_R2 ohne Spitze und
  Plateau; F3 bei B30 liegt mit dieser Belichtung außerhalb des Messbereichs. Bei b30 sättigt die Extinktion zeitweise
  auch in F1 (300 g).
- Einzelne Bilder vor der Zündung sind durch vorbeigehende Personen teilverdeckt.

## Veröffentlichungen

- Zu Hasenheide 2 gibt es noch keine Veröffentlichung.
- Vorgängerkampagne Hasenheide 1 (gleiches Versuchsobjekt): Osburg et al., Fire Safety Journal,
  https://doi.org/10.1016/j.firesaf.2026.104997; Reproduktionspaket https://doi.org/10.5281/zenodo.24054120.
- LEDSA-Methode: Arnold et al. 2021, Fire and Materials, doi:10.1002/fam.2841; Börger et al. 2023, Fire Safety Journal,
  doi:10.1016/j.firesaf.2023.103929; Börger et al. 2024, Fire Technology, doi:10.1007/s10694-023-01470-z.

## Prüfsummen

`SHA256SUMS.txt` (nur auf dem Datenträger der Bildweitergabe) im `sha256sum`-Format (Prüfung im Bildordner:
`sha256sum -c SHA256SUMS.txt`). Die Prüfsummen wurden
beim Lesen der Quelle berechnet; die Platte wurde nach dem Kopieren vollständig zurückgelesen und stimmt damit überein.
