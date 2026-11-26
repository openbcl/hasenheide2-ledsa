# Hasenheide 2 — Herleitung der Angaben

Belege für `README.md`, `serien.csv` und `positionen.csv`. Quellen: Labbook (OneNote-Chronik je Versuch mit Tabelle
„LEDSA Einstellungen“ und Ablauf), EXIF der Bilder, Messdaten-Metadaten und die LEDSA-Auswertung bei BCL.

## Kamera → Position

- Zuordnung je Lauf aus der Chronik, geprüft gegen die Bilder (Bildausschnitt, sichtbare Streifen, Rückwärtsschnitt).
- Die Chronik schreibt die Kastenpositionen AquL (= F2LL, unten) und AquU (= F2LU, oben); am 13.08. tauschen B2 und B3
  die Kästen.
- nhep_220_600_R2 (13.08. V1): Die Chronik vermerkt „Nicht in Betrieb“ in der Zeile von B2 (AquU). Aufgenommen hat aber
  B2 (687 Bilder, Ordner `…_B2_F2LU`); von B3 gibt es keine Bilder. Es fehlt also F2LL.
- F3U: Die Chronik vermerkt am 13.08. (V2, V3) bei B4 „Position verändert“; eine neue Lage ist nicht angegeben.

## Positionen

- Koordinaten von Kameras und Streifen laut Angabe der Versuchsdurchführung. Per Triangulation aus den Laufbildern
  geprüft: alle Streifen auf 0,2–1,3 cm (LED 2.1 schräg 2,5–3,3 cm), außer LED 2.2 rot (x trianguliert 3,213/3,215 m
  statt 3,028 m → Zahlendreher, 3,208 m eingesetzt).
- „Schräg“ bezeichnet nicht die Neigung (die Streifen stehen senkrecht), vermutlich die Ausrichtung der Leuchtfläche.
- **Kameralagen unsicher:** Ein freier Rückwärtsschnitt aus den Bildern legt B3 = F2LU auf 2,94–2,96 / 4,92–4,93 /
  1,83–1,84 m statt 2,81 / 5,07 / 1,76 m. Ein Fit an alle LEDs ist
  aber nicht konsistent (Optikmodell bzw. Streifenkoordinaten reichen für cm-genaue Lagen nicht). Robust ist nur die
  Seitenlage von F2L: y ≈ 7,25–7,35 m statt 7,00 m (Weglängen dadurch < 1 % anders). Die BCL-Auswertung
  bleibt bei den Werten in `positionen.csv`, weil sie am durchmischten Plateau die gleichförmigsten Ergebnisse aller
  Strahlen liefern.
- Die Kameras der Kernbohrungen standen etwa 5 cm hinter der Scheibe (Angabe der Versuchsdurchführung); daraus
  `camera_position` x = −0,05 m und `pane_distance` = 0,05 m.

## Belichtung: Chronik gegen EXIF

Maßgeblich ist EXIF (von der Versuchsdurchführung bestätigt). Abweichungen der Chronik: B1 1/640 s (EXIF 1/250 s);
B2/B3 ab b30_220_300_R2 (12.08. V2) 1/200 s (EXIF 1/500 s); B3 am 10.08. 1/500 s (EXIF 1/640 s). Innerhalb einer Serie
abweichend nur: J2 bei uvcb_220_300_R1 das letzte Bild (F13 statt F18) und B3 bei uvcb_220_300_R2 die ersten zwei
Bilder (1/640 statt 1/500 s), beide außerhalb der Versuchszeit.

## Zeit

- Bezug: Zeitnullpunkt ist die volle Minute der Metadaten (Startzeit der Messdaten), wie in allen Messdaten, in der
  BCL-Auswertung und bei der Bestimmung der Uhrversätze. Die Zündzeiten der Chronik (ms) liegen 0,1–2 s später.
- **Uhrversätze ≠ 0:** Kreuzkorrelation der LEDSA-Extinktion einer Einzelkamera gegen die LEM im selben Raum, bei F3U
  J1 (uvcb_160_075_R1) zusätzlich das Öffnen von Fenster F3 im Bild; B4 bei nhep_220_300_R1 übernimmt den Wert derselben
  Kamera vom selben Tag (uvcb_220_300_R2). Werte je Serie in `serien.csv`. Die Uhr von B1 wurde am 10.08.
  zwischen uvcb_160_075_R1 und uvcb_220_300_R1 neu gestellt; Versätze sind je Tag und Kamera verschieden.
- **Nicht korrigiert:** Abweichungen, die als Laufzeit- bzw. Sichtstrahl-Effekt (Strahl gegen Punktmessung) gedeutet
  sind, und unsichere Werte, z. B. J1 uvcb_220_300_R1 +14,6 s, Kasten B2 +13,6 s (flache Korrelation), Kästen bei der
  Lüftung +14 bis +53 s. Nicht geprüft: F1U (die einzige LEM in F1 erlaubt keinen eindeutigen Abgleich, ab 12.08. 14:20
  keine LEM in F1) und F3U bei b30_220_300_R1/R3.

## Bekannte Mängel: Belege

- J1 b30_220_300_R2: `2C6A1833.CR3` (+4 s) nicht dekodierbar (LibRaw „data corrupted“, Original bitgleich);
  `2C6A1832/1835/1837/1839.CR3` (−1/+14/+24/+34 s) mit Pixeln auf ~8196 bzw. 0 bei unveränderter EXIF-Belichtung.
  Gesucht wurde in allen 39 von BCL ausgewerteten Serien (Seitenband-Mittel ≥ 8000 oder Einbruch auf 0).
- F3U b30_220_300_R1: in den ersten ~10 Bildern LEDs noch aus, ab ~300 s ganzes Bild schwarz (99,99-Perzentil
  5 Zählwerte) bis zum Serienende. R3: LEDs bis ~200 s sichtbar, von ~300 bis ~2200 s Streifen im Rauschen
  (Maximum 7–23 Zählwerte), nach der Lüftung wieder sichtbar.
