# Reproduce Spare Dock · SD-01.1

[English overview](README.md) · [Описание на русском](README.ru.md) · [Design](docs/experiment-protocol.md)

## Read one case

Open the [downloaded HTML file](evidence/spare-dock.html) in Chrome or Edge.
Each example button selects the first occurrence of one outcome type.
A disabled button means that type did not occur. The menu covers each included day.
Choose an archive time and destination. Compare B, C and, where available, D.
Reveal the next two observations, then open the source records. Change the time
to hide the outcomes again. All times follow the clock in the original file.
There is no route calculation. Anyone inspecting the HTML can see the stored outcomes.

The first value in each source record is its number after the CSV header, starting
at one. The next array preserves all 15 fields in [source order](docs/data.md).
Follow the file name to [the register](docs/archive.csv). Extract records with a
CSV reader because quoted names can include commas. A missing row remains unknown.
The JSON export includes future observations only after reveal. Scores for each
candidate are in M1–M5 order (metres, free docks, then three estimated risks).
The worked example is synthetic. All other cases are archival.

## Rebuild on Windows with Python 3.12 x64

Use a fresh checkout. Run these commands from its root in PowerShell.
The first installation and download need internet. The archive is 957,126,654
bytes. Keep at least 12 GiB free for the workflow and another 12 GiB if retaining
a second run. Python packages are pinned for this environment.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --only-binary=:all: -r requirements.txt
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe reproduce.py --stop seal
```

This checks all months against the register, reproduces the profile, fits and
evaluates July–August using only January–June for training, then fits on
January–August and seals September–December decisions for every variant. Keep
the separate inventory in `runs/reproduction/final/sealed/seal.json`. To score
and cross-check these frozen decisions, run

```powershell
.\.venv\Scripts\python.exe reproduce.py --resume evaluate
```

Open `runs/reproduction/final/viewer/spare-dock.html`. Compare
`runs/reproduction/final/results/summary.json` with [the published summary](evidence/summary.json).
For a second installation use the same commands in another checkout with
`--data` pointing to the verified raw archive. To use a different run folder
supply `--root` consistently. A single `reproduce.py` call without flags also
runs the full sequence. On other platforms numerical libraries can differ.
The plan calls for exact choices and counts, with tolerances for continuous
values given in [V3–V5](docs/verification-plan.md).

### Inspect another day

```powershell
$r = 'runs/reproduction'
$f = "$r/final"
.\.venv\Scripts\python.exe -m spare_dock export runs/one-day --date 2025-09-10 --final --source "$r/input" --prepared "$r/grid" --models "$f/models" --choices "$f/choices" --sealed "$f/sealed" --results "$f/results" --verified "$f/verified"
```

For July–August use `$f = "$r/dev"` and omit `--final`. January–June show
observations without learned decisions. The two dates of the clock change are
excluded. Choose a new output directory for each export.

### What to inspect

* `input/audit.json` and `grid/profile.json` give actual file checks and coverage.
* `final/models/model.json` contains training months, history, means, scales,
  coefficients, iterations and gradient checks. `choices/choices.csv` lists the
  seven decisions per eligible situation. Variant NPZ files hold all scores.
  Candidate arrays are ordered by time, destination, distance, then backup ID.
* `results/paired.csv` holds one situation per row. In A and statuses, 0 means
  return possible, 1 means full, 2 means return disabled, blank means unknown.
  Candidate IDs and statuses are aligned by position, separated by vertical bars.
  For complete rows find the statuses for M4 and M5. When A failed, subtract the
  M5 failure indicator from the M4 indicator. Otherwise use zero. Sum, multiply
  by 1,000 and divide by the number of complete rows. Compare to base.delta.
* `daily.csv` gives day, complete count, net difference, primary failures and
  summed distance difference in millimetres. Weeks in summary.json follow the
  same order without dates, starting on day one of the window. Method arrays
  follow M1–M5, D1, D2. Intervals list net failures per thousand and metres.
  See [method definitions](docs/methodology.md) and [decision criteria](docs/experiment-protocol.md).
* `verified/verification.json` checks the main run against station/time keys.
  [repeat.json](evidence/repeat.json) records the release comparison. To repeat it,
  run `python release_check.py first_root second_root new_evidence_folder data`
  with the environment's Python and a new destination. Then run
  `python figures.py first_root new_evidence_folder data` for the plot and five cases. Browser checks use
  `python smoke.py file.html path_to_chrome.exe path_to_msedge.exe`.
* The original plan and handoff remain dated design records. The README and
  [report](REPORT.md) describe what actually ran.

A failed integrity check stops processing. Keep the failing copy, check the
month and SHA-256, and recover the original bytes. Never edit the expected
digest to force a match. Do not reuse an INCOMPLETE output. See
`python -m spare_dock --help` for individual stages. For a discrepancy please
include the commit, OS and package versions, step, expected and actual output,
and a small anonymous example. Omit private paths and credentials.

All extracted observations and derived data use [Dublin City Council, Dublinbikes API DCC](https://data.smartdublin.ie/dataset/dublinbikes-api)
under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
[Acquisition log](evidence/audit.json) · [Selection and transformations](docs/data.md).
No endorsement by the city is implied.
