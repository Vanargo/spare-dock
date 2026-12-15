# Spare Dock

[По-русски](README.ru.md) · [Download the offline viewer](https://github.com/Vanargo/spare-dock/releases/download/v1.0.0/spare-dock.html) · [Results](REPORT.md) · [Reproduce](REPRODUCE.md)

**If the station you plan to use cannot take your bike in 15 minutes, which nearby station should you have picked as a backup before leaving?**

Spare Dock replays Dublin's bike-share archive. Choose a destination and a time, see five backup choices, then reveal what happened 15 and 20 minutes later. Each observation links back to a numbered record in a monthly file.

**The more complex rule did not show a clear advantage.** Across 91,285 fully observed scenarios in September–December 2025, a forecast for the backup alone led to 13 double failures. A forecast trained on destination failures led to 14. The rules picked different stations 27,442 times, yet only [five cases](evidence/differences.csv) changed the outcome. [Counts and checks](evidence/verification.json) · [Full comparison](evidence/summary.json).

## Try a decision

Download [spare-dock.html](evidence/spare-dock.html) using the raw download button and open it locally in Chrome or Edge. It contains three days of real examples, a worked example, and both languages. No installation, account, or internet connection is needed to explore the file.

Try **9 October, 16:30, station #16**. Check the two forecasts before revealing the records. Then try **11 October, 15:30, station #77**. The better choice reverses. [Check both cases](evidence/differences.csv).

Only 31.69% of eligible final scenarios had all required observations. Missing reports could change the conclusion. These are historical scenarios with equal weight. Straight-line distances do not establish routes, individual journeys or time saved. Do not use the viewer for navigation.

![Sensitivity of the estimated reduction in double failures to changes in the scenario](evidence/intervals.svg)

## Explore the evidence

[Report and limitations](REPORT.md) · [Clean installation](REPRODUCE.md) · [Internal repeat](evidence/repeat.json) · [Decision inventory](evidence/seal.json)

The original research design is in Russian. [Question](docs/project-plan.md) · [Related work](docs/evidence-review.md) · [Methods](docs/methodology.md) · [Protocol](docs/experiment-protocol.md) · [Verification plan](docs/verification-plan.md). The design documents describe the pre-run plan. External replication and testing with independent readers remain open.

## Reuse

Original code and documentation © 2026 Vanargo, [MIT](LICENSE). Data and derived records from [Dublin City Council, Dublinbikes API DCC](https://data.smartdublin.ie/dataset/dublinbikes-api), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Retrieved 15 December 2026. Records were selected, joined and used for distance calculations, predictions and comparisons. [Data notes](docs/data.md#rights). No city endorsement is implied. Dependencies retain their own licenses.
