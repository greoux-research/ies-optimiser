# IES Optimiser

IES Optimiser sizes and dispatches electricity generation, storage and
Power-to-X in a continuous linear model with hourly chronology. It is designed
for exploratory capacity planning and scenario comparisons.

1. Define the study question, scenarios and policy. Gather a case JSON and
   the hourly profiles it references.
2. Validate each case and solve it in a fresh directory. Check status,
   accounting, physical balances and provenance before comparing results.
3. Report the assumptions, units, solver, limits and commands with the results
   so another person can repeat the study.

- **Study users** can start with the [synthetic examples](examples/README.md)
  or the [paired electricity and hydrogen study](docs/paired-hydrogen-study.md).
- **Modelling assistants** can run `ies-optimiser guide` or read the
  [packaged study protocol](src/ies_optimiser/assistant-guide.md). When execution
  is unavailable, the guide identifies what remains to be run.
- **Developers** can follow the [setup guide](docs/ies-optimiser-setup-guide.md)
  and [repository instructions](AGENTS.md).

## Installation

Use Python 3.11 or later and check the [platform targets](docs/support-matrix.md).
In an active virtual environment, install the published package from PyPI:

```bash
python -m pip install ies-optimiser
ies-optimiser --version
```

Install a supplied wheel or the accepted source checkout to use unreleased
features described in the [changelog](CHANGELOG.md). The setup guide covers
both paths. Wheels include the thermodynamics executable.

## Run a study

Inspect `ies-optimiser --help` and `ies-optimiser schema input`, `schema options`
and `schema result` for the installed version. Keep case fields, run options
and Python `RunConfig` settings separate. GLOP is the default. The accepted
source checkout supports CLP through `RunConfig(solver="CLP")` in Python.

From a directory containing a fresh copy of the repository's `examples/`:

<!-- tested -->
```bash
ies-optimiser validate examples/electricity-storage/case.json --json
ies-optimiser examples/electricity-storage/case.json carbon-constraint=150
```

The direct command writes a result beside the case copy. To read results
programmatically, use the Python API:

<!-- tested -->
```python
import ies_optimiser

result = ies_optimiser.solve('examples/power-to-x-thermal/case.json')
assert result.optimal and result.accounting_ok, result.status
print(result.document['system']['cost'])  # USD for the modelled year
```

For a portable record, use `ies-optimiser run` with a new output directory,
then `ies-optimiser verify`. Bundle verification checks integrity and saved
consistency. Use independent balance and cost checks before interpreting
the results. If a battery omits `inflow_profile` and bundle creation fails,
validate and solve a fresh case copy directly. See the [API guide](docs/ies-optimiser-api.md)
for bundle limits, diagnostics, options and replay.

## Compare and interpret

Use matching inputs, electricity service and policy when comparing scenarios.
Different solver builds can produce different equally optimal dispatches.
Check units, capacity limits, shortage, emissions and resource cost before
interpreting the mix. The [modelling guide](docs/ies-optimiser-modelling-approach.md)
and [file reference](docs/ies-optimiser-io-file-structure.md) explain the model
and result fields.

The checkout includes [illustrative datasets](datasets/README.md), independent
balance checks, a comparator and four analysis tools in `tools/`.
`product_costs.py` reports direct cost per produced or delivered unit.
`cost_allocation.py` shows dedicated and shared allocations.
`storage_flows.py` reports flows and losses with simultaneous cycling removed.
`capacity_bounds.py` checks limits against the original input and presents
available reduced costs. The installed package does not include these
checkout tools, example inputs or datasets. The `results/` archive retains the
original model assumptions and provenance. [Verification history](docs/baseline-verification.md).

## Licence and citation

The code, thermodynamics sources and synthetic examples use the MIT licence.
See the [dataset licence and sources](datasets/README.md) for the illustrative
profiles. [Report an issue](https://github.com/greoux-research/ies-optimiser/issues).

Gréoux Research (2024). *IES Optimiser: a linear optimiser-based integrated
energy system modelling environment.* [Project repository](https://github.com/greoux-research/ies-optimiser)
