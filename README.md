# Hasenheide 2 – LEDSA evaluation

Evaluation of the camera-based LED extinction measurements (LEDSA) of the **Hasenheide 2** fire tests
(10–13 August 2026): pool fires of three fuels in the three-room test apartment of the Hasenheide campaigns (rooms F1 =
fire room, F2, F3). The repository holds vertical extinction-coefficient profiles k(z, t) per test and room, the
validity masks, the comparison with the laser extinction meters (LEM) and the SICK transmissometer, the code and
configurations that produced them, and the description of the photo handover.

**Method reference:** [`METHODS.md`](METHODS.md) documents every processing step and decision. The software
environments are described in [`env/README.md`](env/README.md).

**Scope.** Measurement side only. A comparison with FDS simulations is not part of this repository. The sister
repository for the Hasenheide 1 campaign is [openbcl/hasenheide1-ledsa](https://github.com/openbcl/hasenheide1-ledsa);
the Hasenheide 1 experiments are published in M. Osburg et al., Fire Safety Journal 167 (2027) 104997,
https://doi.org/10.1016/j.firesaf.2026.104997.

**LEDSA:** [FireDynamics/LEDSmokeAnalysis](https://github.com/FireDynamics/LEDSmokeAnalysis), release v0.13.0;
method papers: Arnold et al. (2021), https://doi.org/10.1002/fam.2841; Börger et al. (2023),
https://doi.org/10.1016/j.firesaf.2023.103929; Börger et al. (2024), https://doi.org/10.1007/s10694-023-01470-z.

## Tests

Test names `H2_<fuel>_<pan>_<mass>_R<n>`: fuel `uvcb` = C7-UVCB heptane mixture, `nhep` = n-heptane (≥ 99 %),
`b30` = n-heptane/toluene 70/30 (mass fractions); pan = edge length of the square pan in mm; mass in g; R = repetition.
Times in s after ignition (start of the measurement data); flame-out and ventilation ("window F3 open") from the test
metadata. LEDSA sources per room: two cameras = stacked inversion (lower + upper camera), one camera = single camera.

| Test | Date | Flame-out / s | Ventilation (local time) | F1 | F2 (pair) | F2K (box cameras) | F3 |
|---|---|---|---|---|---|---|---|
| H2_uvcb_160_075_R1 | 2026-08-10 | 198 | 16:43:28 | J2 | B1 + B4 | – | J1 |
| H2_uvcb_220_300_R1 | 2026-08-10 | 272 | 18:43:40 | J2 | – | – | J1 |
| H2_uvcb_220_300_R2 | 2026-08-11 | 271 | 11:55:31 | J2 | B1 + J1 | B2 + B3 | B4 |
| H2_nhep_220_300_R1 | 2026-08-11 | 297 | 16:42:27 | J2 | B1 + J1 | – | B4 |
| H2_nhep_220_300_R2 | 2026-08-12 | 291 | 10:51:06 | B4 | – | – | – |
| H2_nhep_220_600_R1 | 2026-08-12 | 536 | 14:50:20 | B4 | B1 + J1 | B2 + B3 | – |
| H2_nhep_220_600_R2 | 2026-08-13 | 545 | 11:03:18 | B4 | B1 + J1 | – | – |
| H2_b30_220_300_R1 | 2026-08-11 | 261 | 14:40:02 | J2 | – | B2 + B3 | – |
| H2_b30_220_300_R2 | 2026-08-12 | 249 | 12:40:05 | B4 | B1 + J1 | B2 + B3 | – |
| H2_b30_220_300_R3 | 2026-08-13 | 262 | 13:13:18 | – | B1 + J1 | B3 + B2 | – |
| H2_b30_220_600_R1 | 2026-08-12 | 459 | 16:28:02 | B4 | – | – | – |
| H2_b30_220_600_R2 | 2026-08-13 | 460 | 15:41:31 | – | – | – | B4 |

27 test/room combinations from 39 camera series. Camera positions and LED strips: `2_Analysis/LEDSA/setup/`.

## Contents

| Path | Content |
|---|---|
| `1_Measurements/<test>/1_Processed_data/<test>_processed.csv` | LEM and SICK transmission and extinction (1 s), header with the test metadata needed here. Reduced copy: the other sensors of the campaign (thermocouples, load cell, …) are not included. |
| `1_Measurements/experiment_metadata.txt` | metadata of the 12 tests (date, ignition, flame-out, fuel, mass, pan, ventilation, sensor layout) |
| `1_Measurements/_Scripts/` | the parts of the measurement pipeline that the LEDSA scripts use (plot helpers, metadata reader, ventilation time, LEM failure masks) |
| `2_Analysis/Diagnostics/fouling_residuals.csv` | soot film on the LEM optics (residual before cleaning), input of the LEDSA/LEM comparison |
| `2_Analysis/Plotstyle/` | figure style (LaTeX preamble, colours, markers) |
| `2_Analysis/LEDSA/*.py` | the evaluation scripts (`ledsa_h2_*.py`; configuration in `ledsa_h2_config.py`) |
| `2_Analysis/LEDSA/tools/` | Git-Bash chains (LEDSA per camera, rooms, regeneration; `tools/README.md`) |
| `2_Analysis/LEDSA/setup/` | camera assignment and positions, LED strips, image sorting plan, F2 floor plan, pose checks |
| `2_Analysis/LEDSA/runs/<test>/<position>_<camera>/` | per camera series: LEDSA configuration (`config.ini`, `config_analysis.ini`), logs, search areas, LED arrays, path lengths per layer, image times, and the k files `analysis/extinction_coefficients/linear/<quantity>/` |
| `2_Analysis/LEDSA/runs/<test>/stacked_<room>/` | stacked inversions of camera pairs (`config_stacked.ini`, image-pair time alignment `time_alignment_*.txt`, k files) |
| `2_Analysis/LEDSA/runs/<test>/plots_h2/` | validity masks (`saturation_<room>.csv.gz`), profile and time-series figures (PDF), LEDSA/LEM tables (`ledsa_vs_lem_*.csv`), clock offsets |
| `2_Analysis/LEDSA/inventory/` | photo inventory, drift survey, read noise, far-field pedestal share, method sensitivities, LEM film comparison, red/green, box-camera rays, overall table `ledsa_summary.csv` |
| `2_Analysis/LEDSA/diagnose_messgrenze/`, `diagnose_sockel/` | diagnosis scripts with their own README (German) |
| `photo_handover/` | description of the raw-image handover (German): series, positions, LED strips, LEDSA 0.13.0 configurations |
| `env/` | software environments |

The k files in `runs/` are raw LEDSA output (no mask, no zeroing, no Widmann normalisation); the reported quantities
are produced by `ledsa_h2_profiles.py`. Main quantity: `farbg_sum_col_val` (box sum minus LEDSA's far-field pedestal);
`sum_col_val` (without pedestal) is kept as a cross-check. Their headers say "LEDSA 0.9.4" although LEDSA 0.13.0
computed them (see `env/README.md`).

**Not included:** the raw images (CR3/NEF, 39 735 images in 63 series; the handover description and file list are in
`photo_handover/` and `2_Analysis/LEDSA/inventory/`; file checksums went with the images), the per-image LEDSA readout
(step 3), LEDSA's search-area control plots, the drone videos, and the FDS comparison. Paths outside the repository are
placeholders: `<H2_IMAGES_ROOT>` (folder with `<test>/3_LEDSA/<series>/`), `<H2_CAMPAIGN_ROOT>` (folder whose
`1_Measurements/` holds the tests), `<H2_LEDSA_REPO>` (this repository), `<LEDSA_0.13.0>` (LEDSA source tree).

## Reproduce

Requirements: Python 3.12 with `env/requirements-analysis.txt` (`python -m venv .venv`, then
`.venv/Scripts/pip install -r env/requirements-analysis.txt`), a LaTeX installation for the figures (see
`env/README.md`), and Git Bash for the shell chains. Run from `2_Analysis/LEDSA` with `PYTHONIOENCODING=utf-8` and an
empty `PYTHONPATH`.

Without raw images (from the files in this repository):

```
python ledsa_h2_profiles.py <test> <room>      # profiles, time series, LEDSA/LEM table of one test/room
bash tools/regen_all.sh                        # all 27 test/rooms, LEM film comparison, red/green, ledsa_summary.csv
python ledsa_h2_kasten_rays.py eval            # box-camera rays, Widmann exponent, box-camera figures
python ledsa_h2_method_sens.py ratios          # method sensitivities of LEDSA/LEM
```

`regen_all.sh` expects the analysis Python at `HH2_PY` (see `tools/README.md`). Checked on 2026-11-26: these steps
reproduce the committed tables and figure PDFs of `runs/*/plots_h2/` and `inventory/` byte for byte (Windows,
toolchain as in `env/README.md`).

With raw images: LEDSA 0.13.0 per camera and room (`tools/regen_ledsa_0130.sh`, `tools/README.md`); replace the
placeholder `<H2_IMAGES_ROOT>` in the `config.ini` files and set `H2_IMAGES_ROOT` / `H2_CAMPAIGN_ROOT`.

## Licence and citation

Code (`*.py`, `*.sh`): MIT. Data, configurations, documentation and figures: CC BY 4.0. See [`LICENSE`](LICENSE) and
[`CITATION.cff`](CITATION.cff).
