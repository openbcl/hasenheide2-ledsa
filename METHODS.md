# Methods: LEDSA 0.13.0 evaluation of the Hasenheide 2 tests

This document describes how the extinction-coefficient results in this repository were obtained: which images and
settings went into LEDSA, which LEDSA steps were run with which parameters, where the pipeline deviates from a plain
LEDSA run, how the LEDSA output was post-processed and masked, and how it compares with the laser extinction meters
(LEM). It is written for readers who know LEDSA but not this pipeline. Paths starting with `runs/`, `setup/`,
`inventory/`, `tools/`, `diagnose_messgrenze/`, `diagnose_sockel/` and bare script names `ledsa_*.py` are relative to
`2_Analysis/LEDSA/`; all other paths are relative to the repository root. Code comments, console output and some
column values are in German; the headings below carry the German names the code comments refer to.

Contents: 1 Overview · 2 Setup · 3 Images, inventory and timing · 4 LEDSA processing · 5 Post-processing ·
6 Validity mask · 7 LEDSA versus LEM · 8 Checks and sensitivities · 9 Limitations

---

## 1. Overview („Überblick“)

**What is measured.** Vertical profiles of the extinction coefficient k(z, t) in the rooms F1 (fire room), F2 and F3 of
the three-room test apartment, obtained with LEDSA from photographs of vertical LED strips taken through the smoke at
5-s intervals (10–13 August 2026, campaign Hasenheide 2, H2). LEDSA divides the height range into horizontal layers and
inverts the attenuation along the camera–LED lines of sight into one k per layer and image.

**Tests.** 12 pool-fire tests with LEDSA image series, named `H2_<fuel>_<pan>_<mass>_R<n>` (pan edge in mm, fuel mass
in g): `uvcb` = C7-UVCB heptane mixture, `nhep` = n-heptane, `b30` = n-heptane/toluene 70/30. Time zero, flame-out and
ventilation ("window F3 opened") come from `1_Measurements/experiment_metadata.txt` (`Start_time`, `Burning_Duration`,
`Start_ventilation`). Two further tests of the campaign (an ethanol test and `H2_uvcb_160_075_R2`) have no LEDSA images.

**Sources per room** (`ledsa_h2_config.py`: `STACKS`, `SINGLES`; table per test in `README.md`):

| Source | Room | Cameras (positions) | Strip / channel | Inversion | Tests |
|---|---|---|---|---|---|
| F2 pair | F2 | lower F2L + upper F2U | two green strips LED 2.1 / 1 | stacked | 7 |
| F2K | F2 | box cameras F2LL + F2LU | red strip LED 2.2 / 0 | stacked | 5 |
| F1U | F1 | one camera | green strip LED 1 / 1 | single camera | 10 |
| F3U | F3 | one camera | green strip LED 3 / 1 | single camera | 5 |

This gives 27 test/room combinations from 39 camera series. The main quantity is `farbg_sum_col_val` (box sum minus
LEDSA's far-field pedestal, §4.3); `sum_col_val` (without pedestal) is computed in the same LEDSA run as a cross-check.

**Included:** LEDSA configurations, step logs, search areas, path lengths per layer and raw LEDSA k files of every
camera series and stack (`runs/`), validity masks, figures and LEDSA/LEM tables (`runs/<test>/plots_h2/`), inventories,
checks and sensitivities (`inventory/`, `setup/`), and the LEM/SICK data needed for the comparison (`1_Measurements/`).
**Not included:** the raw images (described in `photo_handover/`), the per-image readout of LEDSA step 3
(`runs/**/analysis/channel*/`), and any comparison with FDS simulations. An earlier evaluation state (a modified LEDSA
version with a side-band pedestal) was replaced by the v0.13.0 evaluation described here and is not part of this
repository.

---

## 2. Setup („Aufbau“)

### 2.1 Cameras

| Folder name | Camera | Note |
|---|---|---|
| B1 | Canon EOS R50 | lens with image stabiliser; file counter restarts at `DSC_0001` in every test |
| B2, B3 | Canon EOS M50 | box cameras (F2LL/F2LU) |
| B4 | Nikon D610 | mounted rotated by 90°; no optical-black margin in the raw file (§4.6) |
| J1 / J2 | Canon EOS R7 | J2 on 10 and 11 August only |

B1–B4 are the cameras C1, C2, C3 and N1 of Hasenheide 1. Exposure is constant within a test; where the lab book differs,
the EXIF values (column `exposure` of `setup/ledsa_camera_assignment.csv`) apply. Image interval 5 s
(`inventory/series_summary.csv`, `interval_s`; the one 10-s series, B2 in `H2_uvcb_220_300_R1`, is not evaluated).

### 2.2 Positions and LED strips

Coordinates in m (`setup/ledsa_camera_positions.csv`, `setup/ledsa_led_strips.csv`): origin at the marked inner corner
of F1 on the corridor side, x across the building towards the windows, y along the building towards F3, z above floor.

| Position | x | y | z | Looks at |
|---|---|---|---|---|
| F1U | 0 | 2.513 | 1.968 | LED 1 (F1) |
| F2L / F2U | 0 | 6.996 | 0.973 / 2.02 | LED 2.1 (F2) |
| F2LL | 3.308 | 4.956 | 1.107 | LED 2.2 (F2, east wall), Plexiglas box |
| F2LU | 2.808 | 5.07 | 1.756 | LED 2.2 (F2, east wall), Plexiglas box |
| F3U | 0 | 12.675 | 2.078 | LED 3 (F3) |

F1U, F2L, F2U and F3U look from the corridor through a glass pane in a core hole of the corridor wall (pane at x = 0;
the camera stood about 5 cm behind it, not measured). The evaluation places these cameras on the pane and does not use
LEDSA's `pane_distance`; the line of sight is then offset by at most 3 cm at the pane. The box cameras sit in Plexiglas
protective boxes inside F2, directly at the box pane. F1L and F3L were not used.

| Strip | Colour | x | y | z bottom – top | Used by |
|---|---|---|---|---|---|
| LED 1 | green | 4.193 | 3.451 | 0.058 – 2.53 | F1U |
| LED 2.1 "gerade" / "schräg" | green | 4.521 | 7.377 / 7.219 | 0.045 / 0.145 – 2.53 | F2 pair (150 / 144 LEDs) |
| LED 2.2 | red | 3.208 | 7.654 | 0.053 – 2.53 | F2K (150 LEDs) |
| LED 2.2 | green / blue | 3.323 / 3.358 | 7.583 | 0.158 – 2.53 | single rays only (§8.7) |
| LED 3 | green | 4.456 | 11.919 | 0.125 – 2.50 | F3U (144 LEDs) |

LED pitch 1/60 m. The given x of the red LED 2.2 strip (3.028 m) was replaced by 3.208 m: triangulation from the test
images (`ledsa_resection_check.py`, `setup/ledsa_resection_check.csv`) gave 3.213/3.215 m, while all other strips
reproduced their x within 0.2–1.3 cm (LED 2.1 "schräg" 2.5–3.3 cm). "Schräg" (oblique) does not mean an inclined strip
(top and bottom lie within 3 and 8 mm above each other); it presumably refers to the orientation of the emitting surface.

---

## 3. Images, inventory and timing („Fotos, Inventar und Zeit“)

### 3.1 Archive and inventory

The raw images (CR3/NEF, 39 735 images in 63 test series) lie under
`<H2_IMAGES_ROOT>\<test>\3_LEDSA\<YY-MM-DD>_V<n>_<camera>_<position>\`, sorted into this structure by whole-folder renames
(`ledsa_sort.py`, `setup/ledsa_sort_plan.csv`, `setup/ledsa_sort_log.csv`). Scripts address the folders by their
original key; `ledsa_paths.py` maps it to the sorted folder below `<H2_CAMPAIGN_ROOT>`. `ledsa_photo_inventory.py`
writes `inventory/files.csv.gz` (all files), `inventory/exif.csv` (every 20th and the last image per folder),
`inventory/series_summary.csv` and `inventory/series_gaps.csv`. Images are ordered by EXIF time, never by file name
(counter overflow 9999 → 0001 in three folders; B1 restarts per test).

Not recorded (file counters without gaps): J1 in `H2_nhep_220_300_R2`, B3 in `H2_nhep_220_600_R2`, J2 from 12 August.
Of the evaluated series, B3 (upper box camera) ends at +553 s in `H2_b30_220_300_R2` and has a 969-s gap (about
1051–2020 s) in `H2_nhep_220_600_R1`; there the comparison uses the lower box camera (§7.1). The F2 pair of
`H2_uvcb_220_300_R1` is not evaluated: B4 (F2U) started only at +191 s, when k in F2 was already 0.6–0.76 1/m, so no
smoke-free reference exists.

### 3.2 Camera assignment

`ledsa_camera_assignment.py` → `setup/ledsa_camera_assignment.csv`: camera → position per test from the lab book,
checked against the test images. B2 and B3 swap the boxes on 13 August (confirmed by resection); a free resection of the
F2 pair places B1 at z = 0.98 m (F2L) and J1 at z = 2.02 m (F2U). Without LEDSA images: F1 in `H2_b30_220_300_R3` and
`H2_b30_220_600_R2`; F3 on 12 August and in `H2_nhep_220_600_R2`.

### 3.3 Drift survey

`ledsa_drift_survey.py` → `inventory/drift_survey*.csv/png/pdf`: every 20th image (100 s) of every series is registered
against the LEDSA reference image by phase correlation (Bayer green, binned, band-pass, Hann window, sub-pixel peak;
translation only). Values are valid with PSR ≥ 8 (peak against the scatter of the correlation surface) and ≤ 5 px from a
5-point running median; aliases on the periodic LED raster are resolved by a Viterbi path over the candidate peaks.
Result (2076 images, 63 series): marked movement only for B1 in `H2_uvcb_160_075_R1` (creeping, 216 px),
`H2_b30_220_300_R1` (jump of about 60 px) and `H2_nhep_220_300_R2` (12.7 px), and B4 F3U in `H2_b30_220_300_R3` (12 px);
all others ≤ 5 px. Of these only B1 in `H2_uvcb_160_075_R1` belongs to an evaluated source; it is tracked (§4.4). Survey
values > 5 px should be checked against the single values: the 28.2 px listed for B3 in `H2_b30_220_300_R3` are alias
jumps of one LED pitch in dense smoke; all late high-quality images show a stable −3.9 px.

### 3.4 Clock offsets („Uhrversatz“)

The camera clocks were not synchronised. LEDSA 0.13.0 computes `Experiment_Time = (EXIF time −
exif_time_infront_real_time) − start_time`; `ledsa_h2_config.py` sets `start_time` to `Start_time` of the test and
`exif_time_infront_real_time` to the clock offset (camera minus real time, `CLOCK_OFFSET_S`), so all cameras share t = 0.
Canon image times carry fractions of a second.

Offsets were checked with `ledsa_h2_clock.py` → `runs/<test>/plots_h2/clock_offset_<room>.csv`: per single camera and
LEM height, the nearest LEDSA layer (`sum_col_val`, post-processed as in §5) is cross-correlated with the LEM (25-s
running median), lags ±120 s, window −30…900 s, Pearson r with parabolic peak. The method detects errors larger than
about 10 s; below about 5 s offsets are irrelevant for ±10-s averages. Offsets were set only where the data support
them (`ledsa_h2_config.py retime` changes an offset without re-reading EXIF):

| Test | Camera (position) | Offset / s | Basis |
|---|---|---|---|
| H2_uvcb_160_075_R1 | B1 (F2L) | −3635 | −1 h (inventory) and −35 s from cross-correlation with LEM and B4 (about ±8 s) |
| H2_uvcb_160_075_R1 | J1 (F3U) | +30 | window F3 opens in the images at 2036–2041 s (lab book 2008 s); correlation +29.9 s |
| H2_uvcb_220_300_R2 | B4 (F3U) | +15 | window area changes in the images at 1843/1848 s (lab book 1831 s); correlation +17.6 / +29.8 s |
| H2_nhep_220_300_R1 | B4 (F3U) | +15 | same camera, day and height pattern as `H2_uvcb_220_300_R2` |
| H2_nhep_220_600_R1 | B1, J1 (F2 pair) | −20, −20 | both −18.4 … −20.8 s at 2.3 m (r 0.99–1.00) |
| H2_nhep_220_600_R2 | B1, J1 (F2 pair) | −32, −23 | 2.3 m; the cameras differ by about 9 s, more than the 3-s pairing tolerance |
| H2_b30_220_600_R2 | B4 (F3U) | −80 | three LEM heights −78 … −85 s (r 0.98 against 0.94–0.95 at zero lag) |

All other series use 0 s. The B1 clock was reset between H2_uvcb_160_075_R1 and H2_uvcb_220_300_R1, so offsets are not constant
per camera. Height- or line-of-sight-dependent deviations (box cameras against LEM or F2 pair, heights at the layer
interface) were interpreted as transport/line-of-sight effects and not corrected. **F1U stays at 0 s:** the only F1
LEM (2.3 m) gives −64…+19 s across tests without an independent check, and from 12 August 14:20 there is no LEM in F1;
F1 time series and fixed-time profiles carry a clock uncertainty of up to about 60 s (peak and plateau values do not).

### 3.5 Reference images („Referenzbilder“)

LEDSA normalises every image by I₀, the mean over the reference images. The first image of every J1 series (Canon R7) is
much too dark (in `H2_uvcb_220_300_R2` also the first J2 image, about 5 %), and single images before ignition are partly
covered by people. `ledsa_h2_config.select_ref_images` therefore chooses `ref_img_indices` per room: among the first
20 images of each camera, an image is valid if the median over all LEDs of (LED sum / LED median) is within ±2 %, at most
2 % of the LEDs deviate by more than 20 % (partial occlusion), and it lies before the end of the reference window = first
LEM response in the room (k > 0.01 1/m) − 20 s, at most +20 s. The first 10 image numbers valid in all cameras of the
room are used, at least 5 (warning below 10); otherwise a fallback with 5 s margin and at least 3 images applies (F1U J2
in `H2_uvcb_220_300_R2`: images 2–4). The reference image of the LED search (`-s1`) is the 10th image, except J1 in
`H2_b30_220_300_R2` (image 10 partly covered, image 31 used; `REF_IMG_INDEX`).

### 3.6 Partially covered and defective images („Teilverdeckung“)

- **Defective raw files** (`BAD_IMAGES`): in `H2_b30_220_300_R2` J1, `2C6A1833.CR3` (+4 s) cannot be decoded and
  `2C6A1832/1835/1837/1839.CR3` (−1/+14/+24/+34 s) have pixel values near 8196 or 0. They are removed after step 3 with
  `ledsa_h2_config.py drop` (image list renumbered, readout redone through LEDSA's restart path; nothing replaced). A
  search over all 39 series (side-band mean ≥ 8000 or drop to 0) found no other cases.
- **Covered images around ignition** (`ledsa_h2_profiles.load_ledsa`): images with t ≤ 0 and k > 0.1 1/m in any layer
  (`PRE_K_MAX`) and the first image after ignition if k > 1.0 1/m (`POST_K_MAX`) are dropped before interpolation,
  because they would enter the zero value at t = 0. Later covered single images are caught by the sigma clipping (§5).

---

## 4. LEDSA processing with v0.13.0 („Umstellung auf LEDSA 0.13.0“)

### 4.1 Version and chains

LEDSA release v0.13.0 (FireDynamics/LEDSmokeAnalysis), run from an exported source tree on `PYTHONPATH`; environments,
tree hash and the reason why the k-file headers say "LEDSA 0.9.4" are given in `env/README.md`. Chains (Git Bash,
`tools/README.md`): `run_cam.sh` per camera, `pair_chain.sh` / `single_chain.sh` per room, `regen_ledsa_0130.sh` for a
complete recomputation from the raw images, `regen_all.sh` for everything downstream.

### 4.2 Per-camera chain („Ablauf je Kamera“)

Working folder `runs/<test>/<position>_<camera>/`:

1. `ledsa_h2_config.py config` → `config.ini`: image folder (placeholder `<H2_IMAGES_ROOT>`), first/last image from the
   inventory, `start_time` and clock offset (§3.4), `img_rotation = 0` (sensor orientation; B4 strips lie horizontally),
   `farfield_distances = 150 300`, search radius 8 px (B1, J1), 10 px (B2, B3, J2) or 12 px (B4), channel 1 (green) or 0
   (red, box cameras), `pixel_value_percentile` per camera (`PIXEL_PERCENTILE`: 99.98–99.99, because the LEDSA default
   99.875 picked up halos, ghost columns and neighbouring strips; default kept for B1 and B4 in `H2_uvcb_160_075_R1`),
   `max_num_leds = 1300`, 2 arrays for the F2 pair, 1 otherwise.
2. `python -m ledsa -s1`, then `ledsa_h2_config.py edges`: end LEDs per strip within the image windows `STRIP_WINDOWS`
   and 3D end points from `setup/ledsa_led_strips.csv`. Hidden end LEDs (`EDGE_SKIP`; F1U, lower end of LED 1 covered by
   a stool, 9 LEDs, in `H2_nhep_220_300_R1` and by the fire set-up, 14–32 LEDs, in the B4 tests of 12/13 August) move the
   end point inwards by that number of LED pitches.
3. `python -m ledsa -s2`, `-coord`, `-s3_fast -rgb`.
4. Only B1 in `H2_uvcb_160_075_R1`: tracking (§4.4).
5. Read noise (§4.6); per room `ledsa_h2_config.py analysis` (reference images, `config_analysis.ini`,
   `stacked_<room>/config_stacked.ini`), `-a` per camera and `-as` per stack (both quantities in one run), clock check,
   validity mask (§6), profiles and tables (§5, §7).

The LED-search settings came from `ledsa_h2_s1scan.py`: LEDSA's search on the reference image for percentiles
99.875–99.99, found points grouped into strips (gap > 40 px), proposal = smallest percentile with exactly the expected
LED counts and no foreign points, window = strip ± 30 px. The red LED 2.2 group of the box cameras was identified by the
red/green ratio of the box sums per channel pixel (red group 1.33–1.53, other groups 0.04–0.05).

### 4.3 Far-field pedestal and quantities („Fernfeld-Sockel“)

LEDSA 0.13.0 subtracts a black level per image taken from the optical black (e.g. 511.7–511.9 instead of the metadata
value 511 for B1 in `H2_uvcb_220_300_R2`) and scales to the white point. Per LED it writes the box sum `sum_col_val` and
the far-field pedestal: two bands beside the strip, 150–300 px across it, excluding all pixels closer than 150 px to any
found LED, smoothed along the strip on each side, the darker side taken; `farbg_sum_col_val` = box sum − pedestal. LEDSA
discards LEDs with relative intensity ≤ 0. Bands at 25–60 px were tested on `H2_b30_220_300_R2/R3` (F2 stacked,
plateau): LEDSA/LEM rose only by about 1 percentage point (0.917/0.940 → 0.928/0.952) and the mask became stricter, so
150–300 px was kept. Results: `analysis/extinction_coefficients/linear/<quantity>/`.

### 4.4 Motion correction of B1 („Bewegungskorrektur B1“)

`ledsa_h2_track.py` (B1, `H2_uvcb_160_075_R1`, channel 1): per image, the channel-1 image is smoothed (5 × 5 mean) and a
global shift relative to the previous image is searched (±26 px across the strip, ±6 px along it, less than half an LED
pitch), anchored along the strip at its lower end; every LED then moves to the local maximum within ±3 px if it stands
out (peak > 4 × local median). The readout is redone with LEDSA's `generate_analysis_data` at the per-image positions
(same box and far-field definition as `-s3_fast`). With v0.13.0 the drift reached −212 px and all 294 LEDs were
followed. The `channel0`/`channel2` readouts of this series use fixed positions and are not read by any script.

### 4.5 Inversion and stacking („Einstellungen“)

| Setting | Value |
|---|---|
| solver | `linear` (NNLS with curvature penalty), `lambda_reg = 0.5` (LEDSA default 1e-3) |
| layers / domain | 25 layers, `domain_bounds = 0.0 2.53` m (top LED of the F1/F2 strips; layer thickness 0.1012 m) |
| reference images | `num_ref_images = 10`, `ref_img_indices` per room (§3.5) |
| quantities | `reference_property = farbg_sum_col_val sum_col_val` |
| channels | `camera_channels = 1` (F2 pair, F1U, F3U) or `0` (F2K) |
| camera position | table values of §2.2, no `pane_distance` |
| stacking | `time_sync_tolerance = 3` s; lower camera = `simulation_0`; arrays paired by index |

Every camera is also inverted on its own (`config_analysis.ini`); F1U and F3U exist only as single cameras.
`config_stacked.ini` gives the working folders as `<H2_LEDSA_REPO>\…`.

### 4.6 Read noise σ_camera

`ledsa_h2_noise.py` → `inventory/ledsa_read_noise.csv`: read noise of the box sum per test and camera from the optical
black (masked left sensor margin) of the reference images, with the formula LEDSA 0.12.0 used for its noise column:
σ_sum = √(Σ_c n_c (σ_c s_c)²), σ_c = standard deviation of the optical black of Bayer colour c, s_c = white /
(white − black_c), n_c = pixels of that colour in the 2R × 2R box; mean over the reference images. Values: B1 24.6–26.2,
J1 26.7–27.1, B3 29.6–30.3, J2 34.0–34.5, B2 42.1–43.0 counts; coefficient of variation ≤ 1.2 %. B4 has no optical-black
margin (< 8 px, LEDSA's minimum width) and gets the U_B criterion (§6.2).

---

## 5. Post-processing to profiles and time series („Nachbearbeitung“)

`ledsa_h2_profiles.py <test> <room>` reads the LEDSA k files of the stack and of each camera and applies, per layer:

1. **1-s grid** from −30 s (to 2700 s; to 3600 s in `ledsa_h2_fouling.py` and `ledsa_h2_colour.py`) by linear
   interpolation; a grid point is NaN if the nearest image is more than 8 s away (`GAP_S`), so gaps are not bridged.
2. **Zeroing:** subtract the value at t = 0 (mean of the first 10 grid points if that is not finite).
3. **Widmann normalisation to 638 nm:** k × (638/λ)^−1.0088 with λ = 628 / 521 / 468 nm for channels 0 / 1 / 2 (values
   of the Hasenheide 1 evaluation; green factor 0.815). They are not measured for the H2 LEDs (§8.7).
4. **Sigma clipping:** centred running median over 51 values (at least 3); values deviating by more than 0.5 × the
   running standard deviation of the residuals are replaced by the median. With this threshold about half of the values
   are replaced (51–56 % per layer in four series checked: `H2_uvcb_220_300_R2` F2 and F2K, `H2_b30_220_300_R2` F2,
   `H2_nhep_220_300_R1` F1), so the clip acts in effect as a smoothing with the running 51-s median, not only against
   single-image outliers. The LEM is filtered the same way for the comparison (§7.1).
5. **Validity mask** (§6): invalid (t, layer) set to NaN.

Profiles are ±10-s means around 200, 400, 600 and 800 s; time series are shown at the layers nearest to 1.5, 1.9 and
2.3 m (`runs/<test>/plots_h2/ledsa_profiles_<room>[_farbg].pdf`, `ledsa_timeseries_<room>[_farbg].pdf`; `_farbg` = main
quantity). LEM and SICK come from `1_Measurements/<test>/1_Processed_data/<test>_processed.csv`: LEM in F2 at 1.5 / 1.9 /
2.3 m (LEM_2/3/4), in F1 at 2.3 m (LEM_1, until 12 August 14:20, then in F3 at 1.5 m), in F3 at 1.9 / 2.3 m (LEM_6/5);
SICK at 2.3 m in F2 (uvcb tests). Profile figures show the nearest measured value, time series a 25-s running median.
Failed LEM channels are NaN from the first invalid time (`1_Measurements/_Scripts/h2_meta.QC_INVALID_FROM`: LEM_1 F1 in
`H2_uvcb_220_300_R1` from 915 s and `H2_nhep_220_300_R1` from 1069 s; LEM_2 F2 in `H2_uvcb_220_300_R1` from 1480 s and
`H2_nhep_220_600_R1` from 1354 s).

---

## 6. Validity mask („Gültigkeitsmaske“)

`ledsa_h2_saturation.py flag <test> <room>` → `runs/<test>/plots_h2/saturation_<room>.csv.gz`: share of invalid path
length per source, array, image time and layer, for several criteria (columns `bezug` = quantity, `schwelle` =
threshold, `u_b`, `quelle` = source, `anteil` = share); constants `SAT_*` in `ledsa_h2_config.py`. In dense smoke hardly
any LED light arrives along the 4.5–5-m lines of sight of the F2 pair; the box then holds mostly pedestal and noise, and
LEDSA returns a lower bound instead of k.

### 6.1 Ray and layer criteria

- **Ray** (cameras with optical black): invalid if `farbg_sum_col_val` < 3 σ_camera (§4.6).
- **Layer:** invalid if invalid rays contribute more than 0.5 of the path length in that layer (path lengths from
  `led_array_<n>_distances_per_layer.txt`, rows in LEDSA's order); stacks count both cameras together (image pairs within
  3 s). Layers without any ray (share 0/0) are not masked by this rule.
- The mask is mapped to the 1-s grid via the nearest image within 8 s.

The thresholds are set, not derived. With a path share of 0.25 instead of 0.5, 36 % of (t, layer) were masked in
`H2_b30_220_300_R3` (F2, 600–1200 s) against 7 % with 0.5. σ_camera is the read noise; in smoke `farbg` scatters
1.1–1.3 × more, so "3 σ" is effectively about 2.3–2.7 σ (sensitivity SNR 3.6 and 5 in §8.5).

### 6.2 Camera B4 without optical black (U_B)

A B4 ray is invalid if `farbg` ≤ 0 or if a relative pedestal error U_B shifts its optical depth by more than 10 %:
Δb = U_B (P/S + P₀/S₀), P = far-field pedestal, S = `farbg` of image and reference, tested for b > 0.1; U_B = 0.2 (set;
rows with 0.1 and 0.3 are also written, §8.5). The layer rule is the same.

### 6.3 Secondary quantity `sum_col_val`

Masked with the criterion of §6.1/6.2 **and** its own raw criterion (invalid if S − P ≤ 0 or the raw optical depth
−ln(S/S₀) underestimates −ln((S − P)/(S₀ − P₀)) by more than 10 %, for b > 0.1; layer share > 0.5). The main criterion is
needed because the raw criterion, formed with the small far-field pedestal, does not recognise the under-reading in
dense smoke.

### 6.4 Single-camera layer validity

For single-camera profiles (F1U, F3U and the single cameras of the stacks), `ledsa_h2_profiles.invalid_layers` sets to
NaN the lowest layer (0–0.1 m) and all layers below the lowest evaluated LED, where no ray ends and a value would come
only from the regularisation (F1U with B4: up to 0.25–0.46 m). Layers with rays but poor resolution remain.

### 6.5 Pedestal zone („Sockel-Zone“)

**Finding.** Without pedestal subtraction, LEDSA/LEM on the plateau of B1 (F2L) in `H2_b30_220_300_R2/R3` changed by
+11…+21 % at 1.9 m and −6…−12 % at 2.3 m. Cause, from LEDSA's far-field geometry: B1's second strip lies only about 140 px beside the
first, so for one group of LEDs one band side keeps only 12–50 pixels after the 150-px exclusion. The pedestal of these
LEDs jumps from image to image (up to 130–180 counts per box against 5–10 for the other LEDs, in R2 already before
ignition); the smoothing along the strip (running median over 15 and mean over 5 LEDs) carries this ±9 LEDs further, and
the minimum of both sides picks the lowest values (pedestal median down to −40 instead of about +20 counts). `farbg` is
then too high and the optical depth too small. This matters only where little LED signal is left (b30 plateau, box sums
150–200 counts, T ≈ 0.25 %); the inversion turns it into a dip at 1.8–2.0 m and a bump at 2.1–2.3 m. A re-inversion with
LEDSA's solver and the pedestal of the quiet neighbouring LEDs gives `farbg`/`sum_col_val` 0.96–1.04 at the LEM layers
instead of 0.87–1.20; the raw images (checked for R2 B1) show no scene disturbance in the bands. Stacked profiles are not
affected (0.96–1.005, no dip), and the path-share rule does not catch it (invalid share at most 0.33–0.38). Scripts and
numbers: `diagnose_sockel/` (README there).

**Rule** (`ledsa_h2_saturation.ped_zone`; `SAT_PED_JIT`, `SAT_PED_SNR`, `SAT_PED_MARGIN`): pedestal jump per LED =
standard deviation of the image-to-image difference / √2 (t > 0); an LED is conspicuous if its jump exceeds 3 × the
strip median; its ray is invalid where `farbg` < 10 × jump (bias of the minimum about 0.5 × jump, i.e. ≤ 5 % in T), only
after ignition. In images with such rays, all layers from 0.2 m before these LEDs to the strip end on the side away from
the camera are masked in the single-camera profile (main quantity; stacks unchanged). Zones occur in
`H2_b30_220_300_R2/R3` for B1 on 378–404 images (140–2155 s) and for J1 (lower LEDs, 347–361 images), otherwise on single
images in a few series. In the LEDSA/LEM tables this masks the F2L B1 plateau at 1.9/2.3 m in these two tests and four
single-camera peaks (`H2_uvcb_220_300_R2` 1.9 m both arrays and 2.3 m array 1, `H2_nhep_220_600_R2` 1.9 m array 1).

### 6.6 Where the mask acts

The mask is applied to the inverted profiles. Invalid rays still enter LEDSA's inversion and can bias neighbouring
layers that are marked valid; a per-ray exclusion inside the inversion is not implemented.

---

## 7. LEDSA versus LEM („LEDSA/LEM-Lücke und LEM-Fouling“)

### 7.1 Comparison windows

`ledsa_h2_profiles.compare_table` → `runs/<test>/plots_h2/ledsa_vs_lem_<room>.csv`, merged in
`inventory/ledsa_summary.csv` (`ledsa_h2_summary.py`). Per source, array and LEM height, LEDSA is the layer whose centre
is nearest to the LEM height (1.467 / 1.872 / 2.277 m). The LEM is filtered like LEDSA (|k| > 5 1/m → NaN, sigma
clipping 51 s / 0.5 σ); both are then averaged over 11 s and used only at times with a valid LEM.

- **Peak:** maximum of the 11-s mean in 60–900 s, separately for LEDSA and LEM; LEDSA only if valid throughout ±10 s
  around the LEM peak. The former LEM filter (25-s running median) is kept as cross-check (`peak_lem_median`).
- **Plateau:** the mixed room after the fire and before ventilation: mean from 1200 s to min(1900 s, ventilation) per
  test (`ledsa_h2_profiles.plateau_window`; ventilation = window F3 opened, from the test metadata) at the times where
  both are valid, at least 100 s (`plateau_valid_s`). Ventilation starts at 1506 and 1527 s in the nhep 300 g tests and
  at 1818–1891 s in nine further tests; only `H2_uvcb_160_075_R1` (2008 s) keeps the full 1200–1900 s. Valid plateau
  time of the main sources therefore 307–701 s; `H2_nhep_220_600_R1` 1.5 m has 154 s (LEM_2 failure).

For F2K in `H2_b30_220_300_R2` and `H2_nhep_220_600_R1` the summary uses the lower box camera (`F2LL_B2`; §3.1).

### 7.2 Soot film on the LEM optics

A soot film on the LEM optics makes the LEM read too high. `ledsa_h2_fouling.py` takes the residual per LEM from
`2_Analysis/Diagnostics/fouling_residuals.csv` (optics cleaned after the test; the level ≈ 0 after cleaning confirms a
removable film): **R_lo** = level in the last 60 s before cleaning (`resid_prewipe_1pm`, lower estimate), **R_hi** =
median in the window ventilation + 450 s to cleaning (`fouling_resid_1pm`, upper estimate, may contain residual smoke);
negative values are set to 0; LEMs with `flag_artifact` or `flag_no_plateau` are skipped (no residual for
`H2_nhep_220_300_R1`). Variants: LEM − R constant from t = 0 (`const_lo`, `const_hi`) and a fouling curve
f(t) = R ∫₀ᵗ k dt / ∫₀^t_vent k dt (11-point mean of the LEM, t_vent = window F3 opened, f = R afterwards). Output:
`runs/<test>/plots_h2/ledsa_vs_lem_fouling_<room>_farbg.csv` (also the decay window ventilation + 200…800 s and the mean
difference LEM − LEDSA); figures `inventory/ledsa_fouling_ratio_<room>_farbg.png/pdf`.

The fouling curve lets the film keep growing during the plateau. In `H2_uvcb_220_300_R2` F2 at 2.3 m, however, LEM −
LEDSA (stacked) is 0.084 1/m on the plateau and 0.097 1/m in the decay window, against R_lo = 0.086 and R_hi = 0.139 1/m:
an additive offset of the size of the film that persists while k falls. Hence the constant variant is reported. The data
are consistent with an early build-up of the film but do not prove it; the film at the peak is not separable.

### 7.3 Current state

Computed from `inventory/ledsa_summary.csv` (rows `reference_property = farbg_sum_col_val`): per test and room the main
source (stacked for F2/F2K, lower box camera in the two cases of §7.1, single camera for F1U/F3U), mean over the LED
arrays per test, room and height, then median and range over test × height (n values):

| Source | Peak LEDSA/LEM | Plateau LEDSA/LEM | Plateau LEDSA/(LEM − R_lo) |
|---|---|---|---|
| F1U (2.3 m) | 0.88 (0.81–0.92), n = 5 | 0.87 (0.82–0.91), n = 5 | 1.00 (0.96–1.05), n = 5 |
| F2 pair (stacked) | 0.93 (0.90–1.10), n = 15 | 0.93 (0.85–1.08), n = 21 | 0.99 (0.95–1.09), n = 17 |
| F2K (box cameras) | 1.04 (0.96–1.09), n = 6 | 0.96 (0.86–1.00), n = 15 | 1.02 (0.98–1.08), n = 14 |
| F3U | 0.93 (0.86–0.95), n = 8 | 0.95 (0.86–0.97), n = 8 | 0.96 (0.86–0.97), n = 6 |

- On the plateau LEDSA reads below the LEM (medians 0.87–0.96). For F1U, F2 and F2K, subtracting R_lo brings the medians
  to 0.99–1.02; in F3 the residuals of the values used are small (R_lo ≤ 0.009 1/m) and the median stays at 0.96. At the
  peak the medians of the F2 pair and the single cameras lie below the LEM, that of the box cameras above it.
- **No b30 peak is measurable:** all b30 peak windows are masked (§6). In `H2_b30_220_600_R2` F3U the peak and plateau
  windows are masked (600–1800 s completely). B30 plateaus are measurable (F2 pair, F2K, F1U).
- F1 has no LEM from 12 August 14:20 (`H2_b30_220_600_R1`, `H2_nhep_220_600_R1/R2`: LEDSA profiles only); in
  `H2_uvcb_220_300_R1` and `H2_nhep_220_300_R1` the F1 LEM fails before the plateau (§5).
- F3U in `H2_b30_220_300_R1/R3` is not evaluated: B4 (1/500 s, F22) sees the LEDs only in the first few hundred seconds
  (R1: whole image dark from about 300 s to the series end at 1348 s; R3: strip in the noise from about 300 to 2200 s,
  visible again after ventilation). F3 with B30 is outside the measuring range at this exposure.

---

## 8. Checks and sensitivities („Prüfungen und Sensitivitäten“)

### 8.1 Far-field bands of all cameras („Fernfeld-Bänder“)

`diagnose_sockel/fremd_im_band.py` counts the pixels per band side with LEDSA's geometry and looks for light points found
by `-s1` that lie in the bands (LEDSA excludes only pixels near evaluated LEDs). Box cameras: both sides about 3000
pixels; on one side a neighbouring strip touches 240–316 pixels (146 of 150 LEDs), the other side is free, so the minimum
of the sides takes the free one as long as foreign light only raises the level (light below the search threshold is not
captured). F1U/F3U: full bands, no foreign points. F2U J1: the lowest 4 LEDs (z 0.04–0.09 m) keep only 6–600 pixels on
one side; their scatter spreads over the smoothing width, the same cause as for B1, covered by the pedestal zone.
`H2_uvcb_160_075_R1` F2U B4: 64–66 LEDs per strip with a thin side, but without conspicuous scatter and never in dense
smoke (T ≥ 0.21). Pedestal share in the reference images (`ledsa_h2_method_sens.py pedestal` →
`inventory/ledsa_pedestal_share.csv`, median over the LEDs): median 0.46 % over 39 cameras; above 1 % in 7 of 10 box
cameras (up to 2.5 %) and 3 of 14 F2-pair cameras (up to 1.5 %); F1U ≤ 0.34 %, F3U ≤ 0.80 %.

### 8.2 Ambient light in the far-field pedestal („Fremdlicht im Fernfeld-Sockel“)

Ambient light brighter beside the strip than behind the LEDs would subtract too much and raise k at small T (error ≈ δ/T).
LEDSA writes only the combined pedestal, so `diagnose_sockel/dunkelbilder.py` uses images in which more than 95 % of the
LEDs are below 2 % of their reference signal (strip off or covered, or dense smoke): there `farbg` = residual LED light
− δ, and too large a pedestal would show as `farbg` < 0. 2925 such images in 18 of 39 cameras: cameras with optical black
never below −0.44 σ (median +5.9 σ); B4 (b30 600 g, F1U/F3U, T around 10⁻³ for 30 min) −4 to +3 counts (5th percentile /
median), about ±3·10⁻⁵ of the reference signal, i.e. ≤ 1 % at τ = 5.5. The box cameras never have nearly all LEDs dark
and cannot be checked this way. No indication of an excessive subtraction.

### 8.3 Measurement limit in dense smoke („Messgrenze statt k-Grenze“)

`diagnose_messgrenze/` (README there), all (test, room), LEM minus constant R_lo. Stacked, after the LEM peak up to
ventilation, k 0.5–1.25 1/m: raw 0.91–0.94, with LEM − R_lo 0.99–1.01, i.e. no residual beyond the film. Above that the
ratio falls with the optical depth, not with k: in classes of the mean of LEDSA and LEM − R_lo (Bland–Altman; classes by
LEM value exaggerate the drop by regression to the mean) times the path length to the LED at LEM height, stacked τ 1–5
0.98–1.03, 5–5.5 0.97, 5.5–6 0.90, above 6 0.75–0.83; box cameras (path 2.6–3.0 m instead of 4.5–4.7 m) up to τ 5 (k up
to about 1.8 1/m) 1.02–1.09. The limit lies at T ≈ 0.25–0.4 % (τ 5.5–6), somewhat below the signal-to-noise limit
(τ_max ≈ 6.4–7.6 at SNR 3 for the 4.5–4.9-m F2 rays, k_max ≈ 1.15–1.35 1/m at 638 nm): the mask lets slightly biased
layers pass there. Sorted by the residual LED signal at LEM height (≥ 3 σ), there is no trend (F2 cameras 0.94–1.00, box
cameras 1.01–1.11). Caveats: τ > 5.5 only in b30 tests, > 6 only 2–6 series; path length of the ray to the LED at LEM
height, not of all rays through the layer.

### 8.4 τ mask tested and rejected („Test τ-Maske verworfen“)

The switch `H2_LEDSA_TAU_MAX` (`ledsa_h2_config.SAT_TAU_MAX`; off without the variable) additionally masks every ray
whose measured optical depth −ln(farbg/farbg₀) exceeds the value. The full chain was run with 5.0 and 5.5
(`diagnose_messgrenze/tauklassen_maske.py`). The drop disappears (stack from τ 5.5 fully masked), but the class 5–5.5,
which agrees with the LEM (0.97), is also 99 % removed (5.0 and 5.5 act almost alike), presumably because rays through a
layer are mostly longer than the ray at LEM height and cross the denser upper layers. The b30 300 g F2 plateau of R2/R3
(LEDSA/(LEM − R_lo) 0.95–1.01) would be masked completely, and the valid coverage of the b30 fire phase in F1/F2 would
drop from 0.83–0.91 to 0.10–0.35. The τ mask is not used; the documented measurement limit (§8.3) applies, and a mask
would have to act per layer, not per ray. Without the variable, the chain reproduces the main state exactly.

### 8.5 Method sensitivities of LEDSA/LEM

`ledsa_h2_method_sens.py ratios` → `inventory/ledsa_method_sensitivity.csv`: LEDSA/LEM (`farbg_sum_col_val`) per test,
room, source (stacks and single cameras), array and height, variant against standard. Ranges computed from that file
(all rows; "box" = F2K and box-camera sources):

| Variant | Peak | Plateau |
|---|---|---|
| mask SNR 3.6 (= 3 × 1.2) instead of 3 | unchanged | ≤ 0.03 % |
| mask SNR 5 | unchanged | −1.4 … +0.6 % |
| U_B 0.1 / 0.3 instead of 0.2 (rooms with B4) | unchanged | unchanged |
| former LEM filter (25-s running median) | −2.7 … +0.2 % (median −0.3 %) | unchanged |
| without pedestal subtraction, not box | −2.7 … +2.1 % (median −0.7 %) | −6.0 … +2.2 % (median −0.6 %) |
| without pedestal subtraction, box | −4.0 … −0.8 % (median −1.9 %) | −6.4 … −0.9 % (median −2.6 %) |

"Without pedestal subtraction" = `sum_col_val` with the main mask at the same times; it is the outer bound for a pedestal
that is too large (if neighbouring-strip light lies in the band, the true k lies between both quantities). Peaks do not
change with a stricter SNR because the b30 peaks are already masked at SNR 3 and the other peaks not even at 5.

### 8.6 Red versus green („Rot gegen Grün“)

`ledsa_h2_colour.py` → `inventory/ledsa_colour_F2.csv/png`: F2K (LED 2.2, red, 628 nm; stacked, or the lower box camera
where the stack has a gap) against the stacked F2 pair (LED 2.1, green, 521 nm), `farbg`, both normalised to 638 nm with
exponent 1.0088; with correct normalisation and the same smoke on both lines of sight the ratio is 1. Four tests
(`H2_uvcb_220_300_R2`, `H2_nhep_220_600_R1`, `H2_b30_220_300_R2/R3`), 1.5 / 1.9 / 2.3 m, medians: plateau (1200 s to
min(1900 s, ventilation), §7.1) 0.98–1.06; rise 0.79–1.24 (different lines of sight: LED 2.1 at x = 4.52 m, LED 2.2 at 3.21 m); decay (ventilation +
200…800 s) 1.08–1.25. A line k_red = m k_green + c after the peak gives m 0.92–1.13 and c −0.006…+0.073 1/m; the split
into additive and multiplicative parts holds only while c is constant in time.

### 8.7 Box cameras F2K and single rays („Kästen“)

`ledsa_h2_kasten_rays.py` reads single strips directly from the raw images (`read`: strip window minus side-band median
in 10-cm height bins of the strip's own Bayer channel, heights by counting LEDs from the lower end) →
`runs/<test>/<position>_<camera>/kasten_rays.csv.gz`; `eval` → `inventory/ledsa_kasten_rays.csv`, figures
`inventory/ledsa_kasten_rays*.png/pdf`. For horizontally layered smoke, τ/L to an LED at height z is the mean k over
[z_camera, z], independent of the strip and without inversion. The box cameras see LED 2.2 red, green and blue side by
side and the two LED 2.1 strips; F2L (B1) sees LED 2.1 and, at the image edge, LED 2.2. Tests `H2_uvcb_220_300_R2` and
`H2_nhep_220_600_R1`; phases relative to the LEM peak at 2.3 m; medians from `inventory/ledsa_kasten_rays.csv`:

- **Colour on practically the same ray** (LED 2.2, layers ≥ 1 m, Widmann-normalised): red/green 1.02–1.11 in all three
  cameras including B1, blue/green 0.98–1.00 → a multiplicative colour factor of the LEDs or their normalisation, not of
  the boxes.
- **H2 Widmann exponent** (`ledsa_h2_kasten_rays.py exponent` → `inventory/ledsa_kasten_rays_exponent.csv`): ln k against
  ln λ over the three colours of LED 2.2 on the same ray, n = 1.0088 − slope, layers ≥ 1 m, all colours k > 0.1 1/m:
  pooled **n = 0.78** (14 816 values; per camera uvcb 0.79–0.80, nhep 0.70–0.75; smaller at the peak); red–green alone
  0.71, green–blue 0.93. With n = 0.78, green values normalised with 1.0088 (F2 pair, F1U, F3U) would be about 5 % too low
  (`factor_dev_pct`, pooled 4.8 %); red changes by < 1 %. Red–green and green–blue give different exponents, so the
  spectral dependence is not a pure power law, or the effective wavelengths differ from the assumed ones (camera
  sensitivity not included). The evaluation keeps 1.0088.
- **Line of sight:** ray to LED 2.2 green against the stacked pair profile integrated along the same ray (LEDs at 1.45 /
  1.85 / 2.45 m). `H2_uvcb_220_300_R2`: lower box camera rise 1.04–1.30, peak 1.08–1.19, after the peak 1.08–1.12,
  plateau 0.96–1.00; upper box camera 0.91–1.00 / 1.03–1.10 / 1.11–1.17 / 1.01–1.02; B1 0.99–1.04 in all phases.
  `H2_nhep_220_600_R1`: lower box 0.99–1.12, upper box 1.05–1.13, B1 1.03–1.07. The box rays cross the door-side half
  of F2 and read more smoke there during rise, peak and after flame-out, while all rays agree on the mixed plateau; this
  is read as a horizontal non-uniformity of the smoke in F2 (interpretation, not proven).
- Boxes and LEDs were cleaned after every test, so each test starts clean; a film on the box panes would act like the LEM
  film (additive, growing during the test). Its size was not measured.

### 8.8 λ sweep and camera pose check

Both checks were made on the earlier evaluation state (before the switch to v0.13.0, quantity `sum_col_val`); of their
outputs only `setup/ledsa_pose_check.csv` and `setup/ledsa_pose_plateau.csv` are in this repository.

- **λ sweep** (`ledsa_h2_lambda_sweep.py`, λ = 0.005 / 0.05 / 0.5 / 5 / 50, stacked F2 of `H2_uvcb_160_075_R1`,
  `H2_uvcb_220_300_R2`, `H2_nhep_220_600_R1`): LEDSA penalises only the curvature, so constant and linear profiles are not
  distorted. Plateau at 1.9/2.3 m changed by ≤ ±1.5 %, at 1.5 m by ≤ ±3 %; peak at 1.9/2.3 m ≤ ±2.2 %; larger only at the
  layer interface (1.5 m) with strong smoothing (`H2_uvcb_160_075_R1`, λ = 50: −10 … −14 %).
- **Camera pose** (`ledsa_h2_pose_check.py`): a pinhole fit to all LEDs (focal length and radial distortion free) is not
  consistent (10–19 px overall, subsets 3–7 px at positions far apart), so the optical model and strip coordinates do not
  support cm-accurate camera positions; only the lateral position of B1 is robust (y ≈ 7.25–7.35 m instead of 6.996 m),
  which changes the path lengths by < 1 % because the depth x stays at 0. On the mixed plateau (1200–1700 s), where every
  ray must give the same mean k, the table positions gave the most uniform ray/profile ratios (B1 0.98–1.06, B2
  0.91–1.00, B3 0.94–1.01) compared with the resection and the full fit; the table positions are kept.

---

## 9. Limitations („Einschränkungen“)

- **Dense smoke:** LEDSA under-reads above τ ≈ 5.5–6 along the ray (§8.3); the mask removes the b30 peaks but lets
  slightly biased layers pass near the limit. Invalid rays still enter the inversion (§6.6).
- **Wavelength normalisation:** the effective wavelengths of the H2 LEDs and cameras are not measured; the exponent
  measured on the H2 smoke (0.78) differs from the 1.0088 used, which would make green-channel values about 5 % too low
  (§8.7).
- **LEM reference:** the LEM is a point measurement read too high by a soot film; R_lo and R_hi bracket the film only
  approximately, and the film at the peak is not determined (§7.2). LEDSA's own optics (LEDs, panes, Plexiglas boxes)
  also foul; this was not measured.
- **Clocks:** offsets come from the data; F1U is uncertain by up to about 60 s; box cameras were not corrected (§3.4).
- **Plateau window:** it ends at ventilation (§7.1), so its length differs between tests (about 300 s in the nhep 300 g
  tests, about 620–700 s otherwise).
- **Geometry:** camera positions as given (behind-pane cameras placed on the pane); box-camera positions uncertain at
  the cm level (§8.8); the far-field pedestal is unreliable where a second strip lies within 150 px (§6.5).
- **Coverage:** no b30 peak values; F3 with b30 only partly or not evaluable; F1 without LEM from 12 August 14:20; some
  F2K and F2-pair series end early or have gaps (§3.1).
- **Not part of this repository:** the raw images, the per-image readout, and any FDS comparison.
