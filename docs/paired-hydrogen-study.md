# Compare capped electricity and hydrogen cases

Use the supplied illustrative island cases to compare least-cost electricity
supply with and without hydrogen demand. Both use the same electricity demand,
weather profiles, 8,760-hour chronology and closed storage boundaries. The
assumptions are illustrative. A currency basis for a real investment decision
would need to be established separately.

## Reproduce the comparison

Run the following Bash commands from the accepted source checkout with its
package installed. The input and result copies go under a new `runs/`
directory. For an installed-only study, use the same two case files and their
CSV profiles supplied separately and run the validation and solve lines on
those copies.

```bash
set -eu
mkdir -p runs
study=$(mktemp -d runs/hydrogen-pair.XXXXXX)
cp -R datasets/elec-grid "$study/electricity"
cp -R datasets/elec-grid+power-to-hydrogen "$study/hydrogen"
electricity="$study/electricity/elec-grid.json"
hydrogen="$study/hydrogen/elec-grid+power-to-hydrogen.json"
ies-optimiser --version
ies-optimiser validate "$electricity" carbon-constraint=50 non-served-power-constraint=0.05 --json
ies-optimiser validate "$hydrogen" carbon-constraint=50 non-served-power-constraint=0.05 --json
ies-optimiser "$electricity" carbon-constraint=50 non-served-power-constraint=0.05
ies-optimiser "$hydrogen" carbon-constraint=50 non-served-power-constraint=0.05
python tools/check_invariants.py "$study"/electricity/*.ies-optimiser*.json "$study"/hydrogen/*.ies-optimiser*.json
python tools/capacity_bounds.py "$electricity" "$study"/electricity/*.ies-optimiser*.json
python tools/capacity_bounds.py "$hydrogen" "$study"/hydrogen/*.ies-optimiser*.json
```

The two direct solves keep the original cases unchanged and avoid the known
bundle preparation issue when `inflow_profile` is absent. Each result records
case and profile hashes, options, engine and solver version. Recheck these
against the case copies and retain the commands, return codes, inputs and
outputs. Direct solve supplies no bundle manifest or bundle verification.

Check that both electricity demand profiles and service match and that all
balance and accounting checks pass. Use `demand.x` to find hydrogen by
`iden` and take its served demand as total minus unmet demand. An inactive
product has zero delivery. Divide the difference in `system.cost` by the
difference in delivered hydrogen. Flag material electricity service
differences or a zero delivery difference before interpreting the quotient.

## Accepted reference comparison

The numbers below are rounded from the capped `eg-cn` and `h2-cn`
default GLOP runs in the [Phase 10 verification record](baseline-verification.md#phase-10-r1--integration-and-reference-candidate-2026-12-14).
The same data and options apply to both cases.

| Annual quantity | Electricity only | Electricity and hydrogen |
| --- | ---: | ---: |
| System resource cost (million USD) | 614.924 | 629.083 |
| Electricity served (MWh) | 5,690,000 | 5,690,000 |
| Hydrogen delivered (kg) | 0 | 3,983,000 |
| System emissions (kg CO₂eq) | 284,500,000 | 284,500,000 |

The incremental resource cost is **3.555 USD/kg delivered**
(`(629082805.601179 - 614924155.354386) / 3983000`). Neither case has
electricity shortfall. The annual 5% ceiling is slack. The carbon budget
binds in both cases. The renewable wind and battery upper capacity limits
also bind in both cases, and coal is at its zero lower capacity limit.

| Investment | Unit | Electricity only | With hydrogen |
| --- | --- | ---: | ---: |
| Nuclear | MW | 13.89 | 9.86 |
| Coal | MW | 0.00 | 0.00 |
| Combined-cycle gas | MW | 437.89 | 438.94 |
| Open-cycle gas | MW | 155.14 | 154.95 |
| Solar | MW | 2,642.14 | 2,756.38 |
| Wind | MW | 1,000.00 | 1,000.00 |
| Battery storage | MWh | 5,000.00 | 5,000.00 |
| Electrolyser | kg/h | — | 1,280.97 |
| Hydrogen storage | kg | — | 37,789.20 |

Solar is the main new generation investment. On the recorded electricity-only
run, annual generator electricity is about 3,136 GWh solar, 2,176 GWh wind,
549 GWh combined-cycle gas, 41 GWh nuclear and 6 GWh open-cycle gas. With
hydrogen it is about 3,330, 2,218, 549, 29 and 6 GWh in the same order.
Generation here excludes discharge from the battery.

The quotient answers a paired system question. Pooled allocated costs and
direct product costs have their own denominators. Duals give local marginal
values, and surplus describes output above the balance requirement.
Hourly dispatch can vary across equally optimal solutions. Weather, costs,
technology assumptions and policy govern the applicability of the result.
