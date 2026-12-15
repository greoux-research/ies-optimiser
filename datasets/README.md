# Illustrative cases

These cases and profiles come from the source checkout. Copy the case and
all referenced profiles to a fresh study directory before a direct solve.
See the [current capped electricity and hydrogen comparison](../docs/paired-hydrogen-study.md).

Four examples of IES Optimiser input structure and use, sharing one electricity system
and adding one Power-to-X process at a time. Inputs are illustrative assumptions,
not a representation of a country, a forecast, or current cost estimates.

| Case | Additional demand |
|---|---|
| [elec-grid](elec-grid/) | None |
| [Hydrogen](elec-grid+power-to-hydrogen/) | Electrolysis and hydrogen storage |
| [Water: RO](elec-grid+power-to-water-ro/) | Reverse osmosis and water storage |
| [Water: MED](elec-grid+power-to-water-med/) | Multi-effect distillation, cogeneration and water storage |

Each folder contains its input JSON and three 8,760-hour CSV profiles: electricity
demand (`dmnd.csv`), solar (`solr.csv`) and wind (`wind.csv`). All cases share
5.69 TWh/year of electricity demand. Capacities are optimised continuously.
`tools/build_datasets.py` regenerates the rounded inputs and copies the profiles.

Profile paths are relative to each input's own directory. Keep the case JSON
and CSV files together. Follow the [paired study commands](../docs/paired-hydrogen-study.md#reproduce-the-comparison)
to copy, validate and solve. The checkout-only `tools/run_cases.sh` runner
also copies inputs into a new run directory before solving.

The case pages retain September 2026 archive tables. They compare **base** runs with **capped** runs under the model and reporting assumptions of that archive: a carbon budget of
50 kg CO₂ per MWh of electricity demand and at most 5% electricity unserved.
Electricity costs are allocated resource costs per served MWh, excluding shortage
penalties. For new reports, `tools/product_costs.py` adds dedicated plant, store
and process variable costs to electricity and heat valued at their hourly
balance duals. It reports direct costs per unit delivered and per unit produced,
with shortage penalties separate. The published figures based on the
[September 2026 archive](../results/elec-grid-2026-09-26/) use the report's
earlier convention. Curtailment is available solar or wind generation that was
unused. Generated surplus is electricity dispatched beyond consumption.

Profiles: demand derived from ENTSO-E; solar/wind from
[Renewables.ninja](https://www.renewables.ninja/), licensed
[CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/).
