# Spare Dock

[По-русски](README.ru.md) · [Research design](docs/experiment-protocol.md) · [Data audit](docs/data.md)

**If the station you plan to use cannot take your bike in 15 minutes, which nearby station should you have picked as a backup before leaving?**

Imagine two options. The first usually has plenty of space, but often fills up at the same time as your destination. The second has fewer spaces and may still accept returns when you need it. Spare Dock will test whether learning from those difficult moments helps choose between them.

**Design stage · 15 December 2026.** The source files have been inspected. No model has been fitted, no strategy has won and there is no app to run yet. The technical design is in Russian.

## What will count as evidence?

Using [Dublin City Council's 2025 station reports](https://data.smartdublin.ie/dataset/dublinbikes-api), each method will pick one backup from the same nearby options. The replay will check the destination after 15 minutes and the backup after 20. The main comparison counts double failures per 1,000 fully observed scenarios. A second analysis will show how missing reports could change the conclusion.

The planned offline viewer will let readers choose a station and time, see what each method chose, then reveal the recorded outcomes and inspect the source rows. It will cover historical scenarios only. Distances are straight-line estimates. Neither personal journeys nor actual time savings are observed.

[Prior work](docs/evidence-review.md) · [Equations and examples](docs/methodology.md) · [Viewer design](docs/architecture.md) · [How to check the work](docs/verification-plan.md) · [Reuse and attribution](docs/data.md#rights)
