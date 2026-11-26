# Software environments

Two Python environments were used (Windows 11, Git Bash for the shell scripts in `2_Analysis/LEDSA/tools/`).

| Environment | Used for | Python | File |
|---|---|---|---|
| LEDSA environment (conda) | LEDSA itself (`python -m ledsa ...`) and the scripts that call LEDSA or read raw images in this environment (`ledsa_h2_config.py`, `ledsa_h2_s1scan.py`, `ledsa_h2_track.py`, `ledsa_h2_noise.py`, `ledsa_h2_kasten_rays.py read`, `ledsa_h2_pedestal_check.py`, `ledsa_h2_pose_check.py fit`) | 3.12.14 | `requirements-ledsa-env.txt` (`pip freeze`) |
| Analysis environment (venv) | post-processing, result tables and figures (`ledsa_h2_profiles.py`, `ledsa_h2_saturation.py`, `ledsa_h2_fouling.py`, `ledsa_h2_colour.py`, `ledsa_h2_summary.py`, `ledsa_h2_clock.py`, `ledsa_h2_method_sens.py`, `ledsa_h2_kasten_rays.py eval`, the diagnosis scripts) | 3.12.11 | `requirements-analysis.txt` (`pip freeze`) |

The environment of most scripts is named in their docstring ("hh2-venv" = the analysis environment, "Conda-Env ledsa" =
the LEDSA environment); `tools/env.sh` locates both (`LEDSA_PY`, `HH2_PY`).

**LEDSA version.** LEDSA 0.13.0, tag `v0.13.0` of
[FireDynamics/LEDSmokeAnalysis](https://github.com/FireDynamics/LEDSmokeAnalysis), commit
`8555ca074816d070453c9fdbdd8170ec166ec503`. It was run from an exported source tree (`git archive` of the tag) that
`tools/env.sh` puts on `PYTHONPATH` (variable `LEDSA_EXPORT`); `env.sh` stops if `import ledsa` resolves to any other
location. The source tree used is identical in content to the tag: `python env/ledsa_tree_hash.py <root>` (recipe in
its docstring) gives for both the source tree used and `git archive v0.13.0`: 117 files,
`13c6a02b50a27cddbc20f1f7626ec02d6c1fb60a6e43b60db9a204d8eec8c738` (checked on 2026-11-26). This is the same tree as
in the Hasenheide 1 evaluation (`openbcl/hasenheide1-ledsa`).

The conda environment also contains an older pip installation of LEDSA (0.9.4) that was **not** used for computing;
it is left out of `requirements-ledsa-env.txt`. LEDSA 0.13.0 writes the version of the *installed* package into the
headers of its output files, so the k files in `2_Analysis/LEDSA/runs/` say "LEDSA 0.9.4" although 0.13.0 computed
them. To rebuild the LEDSA environment: conda environment with Python 3.12.14,
`pip install -r env/requirements-ledsa-env.txt`, then `pip install --no-deps ledsa==0.9.4` (as here) or
`pip install --no-deps <tree of tag v0.13.0>` (the headers then say 0.13.0), and put the v0.13.0 tree on
`PYTHONPATH` via `LEDSA_EXPORT` as `tools/env.sh` expects. `tools/env.sh` looks for the conda environment at
`%USERPROFILE%\.conda\envs\ledsa\python.exe` (else set `LEDSA_PY`), for the tree at `%LOCALAPPDATA%\ledsa_v0130`
(else set `LEDSA_EXPORT`) and for the analysis venv at `%LOCALAPPDATA%\hh2_analysis_venv` (else set `HH2_PY` to an
absolute path, e.g. `$PWD/.venv/Scripts/python.exe` from the repository root).

**Figures** need a LaTeX installation (`latex`, `dvipng` on `PATH`; the packages loaded by
`2_Analysis/Plotstyle/plot_preamble.tex`: inputenc, fontenc, microtype, newtxtext, newtxmath, siunitx, mhchem,
nicefrac). The figures in this repository were made with MiKTeX 26.2 (pdfTeX 4.26, dvipng 1.16). The figure PDFs are
byte-reproducible for a fixed toolchain (Matplotlib, TeX distribution, fonts), not across machines.
