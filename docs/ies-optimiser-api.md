# IES Optimiser Inputs, Validation and the Python API

This page is for people, scripts and AI assistants that prepare IES Optimiser cases,
check them and run them. The field-by-field meaning of inputs and results is in
the [IO File Structure](ies-optimiser-io-file-structure.md); the modelling is in the
[Modelling Approach](ies-optimiser-modelling-approach.md).

---

#### Commands

The command is `ies-optimiser`, installed with the package (`python -m ies_optimiser` is the same; in a source checkout, so is `python ies_optimiser.py`).

The command template below uses `CASE.json`, `DIR` and `NEW_DIRECTORY`
as placeholders.

```bash
ies-optimiser CASE.json [name=value ...] [--profile-base DIR]
ies-optimiser validate CASE.json [name=value ...] [--profile-base DIR] [--json]
ies-optimiser run CASE.json --output NEW_DIRECTORY [name=value ...] [--json]
ies-optimiser verify NEW_DIRECTORY --json
ies-optimiser guide
ies-optimiser schema input
ies-optimiser schema options
ies-optimiser schema result
ies-optimiser --help
ies-optimiser --version
```

`validate` checks the file and options, input structure, case semantics and
profile contents. For a generator supplying heat to a process, it also runs
the installed thermodynamics executable to obtain the cogeneration
coefficients. Validation exits 0 for valid input and 1 for invalid input.
It writes no result and does not build the LP. In JSON mode, diagnostics
have machine-readable codes and paths. `--profile-base` resolves relative
references in the same way for validation and solving. See [Profiles](#profiles).

`schema` displays the requested schema without a case file. `guide` displays
the installed modelling protocol. See [run bundles](#installed-guide-and-run-bundles)
for portable run and verification commands.

An illustrative `validate --json` refusal:

```json
{
  "command": "validate",
  "input": "case.json",
  "valid": false,
  "format": "canonical",
  "stages": {"file": "passed", "options": "passed", "structure": "failed",
             "semantics": "not run", "thermodynamics": "not run"},
  "diagnostics": [
    {"code": "value.out_of_range", "layer": "structure", "message": "'capacity_factor' must be <= 1.0, got 2",
     "path": "/generator/0/capacity_factor", "entity": "wind", "field": "capacity_factor", "hour": null}
  ],
  "removed_fields": [],
  "profile_resolution": {"mode": "input-directory", "base": "/abs/dir"}
}
```

---

#### Input formats: canonical and legacy

| | Canonical (format 1) | Legacy |
|---|---|---|
| Recognised by | `"format_version": 1` | no `format_version` |
| Holds | inputs only | inputs plus output placeholders |
| Validated by | the input schema and IES Optimiser | IES Optimiser, after its compatibility adapter |

- **The legacy adapter** (`ies_optimiser.formats`, `LEGACY_OUTPUT_FIELDS`) removes exactly these output-only fields and nothing else:
  - `solver` and `provenance`;
  - on demands: `output_ns`, `shadow_prices` and `kpis`;
  - on generators: `e_prod`, `h_prod`, `a` and `b`;
  - on stores: `e_strg`, `e_char`, `e_disc` and `e_spil`;
  - on processes: `x_prod`, `x_strg`, `x_supp` and `shadow_prices`.
- **Conditions on those fields:**
  - Output arrays must be empty.
  - Placeholder objects must be objects.
  - An array that holds values, or a field found only in results (`system`, `accounts`, `surplus`, `availability`, `heat_surplus`), means a result was given as an input. It is refused with the code `input.is_result`.
- **Any other unknown field** is not removed: it is refused.
- **Input values are unchanged,** numeric types included: an integer stays an integer.
- **Unsupported versions:** any `format_version` other than the integer 1 is refused with the code `format.unsupported_version`.

The bundled datasets are legacy documents and are read as they are. To convert any case into the canonical form, with every default written out:

```python
import ies_optimiser
canonical = ies_optimiser.to_canonical(ies_optimiser.load_input('datasets/elec-grid/elec-grid.json'))
```

Equivalent case formats describe the same optimisation. The result provenance identifies the format and the specific input bytes.

---

#### Values: absent, null, empty, zero

| Written | Meaning |
|---|---|
| field absent | the documented default (listed in the schema), written into the model's copy. Fields with no default can be absent only where the schema says so: `inflow_profile` (flat), and `var_cost_ns` / `l_ns` of an inactive commodity demand |
| `null` | refused everywhere (`value.null`); omit the field instead |
| `""` profile | a flat profile |
| `[]` | no sources (`supply_sources`); not applicable (`l_ns` of an inactive demand only) |
| `0` | itself. A demand `total` of 0 makes a commodity demand inactive; a capacity of 0 builds nothing; `var_cost_ns` 0 makes a shortfall free |
| `-1` capacity | chosen by the optimiser (`-1.0` is the same) |

- **Numbers:** they must be JSON numbers. Integers are accepted wherever a real value is. Strings, booleans, `NaN` and infinities are refused.
- **Negative values accepted:**
  - emission factors (removal);
  - costs (subsidies);
  - a carbon cap (`carbon-constraint`, which then requires net removal).
- **Units** are stated in each field's description in the schema and the models. For example, `fix_cost_prod` is in USD per MW per year for a generator.

<a id="profiles"></a>
**Profiles.** A profile takes one of three forms:

- `""` for a flat profile;
- a CSV path (one value per line, no header);
- a list of 8760 numbers. A one-dimensional NumPy array is also accepted from Python.

A relative path resolves against the input file's directory, or against `--profile-base` / `RunConfig(profile_base=...)` if given. It never resolves against the working directory.

---

#### Validation layers

Each rule has one owner. A valid case may still be **infeasible**: that is a solver status, not an input error.

| Layer | Owner | Rules |
|---|---|---|
| `file` | `api.load_input` | the file can be read and parsed as JSON |
| `format` | `formats` | `format_version`, the legacy adapter |
| `structure` | `models` (Pydantic) | types, required and unknown fields, allowed values, finite numbers, ranges, and rules within one object (`soc_min <= soc_ini <= soc_max`, heat use only on `elec + ther`, `temperature` required for `elec + ther`, `var_cost_ns` / `l_ns` required on an active demand) |
| `semantics` | `chk` | unique identifiers; demands name existing processes; a process supplies at most one active demand; heat sources exist, are cogeneration units with turbine data, and supply one process each; `l_ns[0]` at most the demand of every hour |
| `profiles` | `chk` / `fcn.as_profile` | the file exists where the rule places it, and it holds exactly 8760 finite, non-negative values, not all zero |
| `thermodynamics` | `chk.cogeneration` | admissible coefficients from `thermo/sim.bin` (`0 < a < 1`, `b > 0`, `a*b < 1`) |
| `options` | `models.SolveOptions` | recognised names, finite values, `non-served-power-constraint` in [0, 1] |
| `configuration` | `RunConfig`, `api`, `cli` | flags, solver selection and availability, `profile_base` is a directory, `source=` agrees with the case path |

Structure reports every problem it finds; later layers stop at the first.

---

#### Diagnostics

Every refusal is an `ies_optimiser.IesOptimiserError` holding `diagnostics`, a list of `Diagnostic` records. Each record has these fields:

- `code`: stable; this is the contract, while messages may be reworded;
- `layer`;
- `message`;
- `path`: a JSON Pointer into the case, using the serialised names, e.g. `/demand/x/1/l_ns`. It is `null` when the problem is not in the case;
- `entity`: an identifier, `demand.e`, `demand.x[water]`, `input` or `command line`;
- `field`;
- `hour`: **zero-based** (0 is the first hour of the year). It is set for hourly checks and for elements of inline profiles.

| Code | Meaning |
|---|---|
| `input.unreadable` | the file cannot be read or is not JSON |
| `input.is_result` | a result was given as an input |
| `format.unsupported_version` | `format_version` is not 1 |
| `field.missing`, `field.unknown` | a required field is absent; a field is not part of the format |
| `value.null`, `value.type`, `value.not_finite`, `value.out_of_range`, `value.not_allowed`, `value.empty`, `value.length`, `value.inconsistent` | a malformed value |
| `identifier.duplicate`, `reference.unknown` | identifiers and references |
| `topology.process_shared`, `topology.no_heat_source`, `topology.not_cogeneration`, `topology.heat_shared`, `cogeneration.parameters` | ownership and thermal topology |
| `shortfall.exceeds_demand` | `l_ns[0]` above the demand of an hour (`hour` set) |
| `storage.open_initial_stock` | an open run gives a store positive initial stock through a capacity decision; the path points to `soc_ini` in `flex` or `p2x` |
| `profile.not_found`, `profile.unresolvable`, `profile.unreadable`, `profile.type`, `profile.dimensions`, `profile.length`, `profile.not_finite`, `profile.negative`, `profile.zero_sum` | profiles |
| `thermo.failed` | no admissible cogeneration coefficients (`ThermoError`) |
| `option.syntax`, `option.unknown`, `option.repeated` | run options on the command line |
| `flag.unknown`, `flag.value`, `flag.repeated`, `command.usage`, `config.conflict`, `config.profile_base`, `config.invalid` | command line and configuration |

---

#### Python

The example uses the synthetic cases in the repository's `examples/` directory; it is run by the installed-artifact tests.

<!-- tested -->
```python
import ies_optimiser

path = 'examples/power-to-x-thermal/case.json'
report = ies_optimiser.validate(path)                   # a ValidationReport; never raises for a bad case
if not report.valid:
    for d in report.diagnostics:
        print(d.code, d.path, d.hour, d.message)

try:
    result = ies_optimiser.solve(path, options={'carbon-constraint': 100.0})
except ies_optimiser.IesOptimiserError as e:                    # InputError or ThermoError; nothing was solved
    print([d.to_dict() for d in e.diagnostics])
else:
    if not result.optimal:
        print('no optimal solution:', result.status)       # infeasible, unbounded, ...
    elif not result.accounting_ok:
        print('accounting check failed:', result.document['system']['checks'])
    else:
        print(result.document['system']['cost'])            # USD per year
    ies_optimiser.write_result(result, ies_optimiser.output_path(path, {'carbon-constraint': 100.0}))
```

- **Passing a case:** `solve`, `validate`, `parse_case` and `to_canonical` accept any of these:
  - a path;
  - a parsed document, in either format;
  - a `models.Case`.

  Pass the path, or `source=`, so that relative profile paths can be resolved.
- **Building a case in Python:** the models (`Case`, `Demand`, `ElectricityDemand`, `CommodityDemand`, `Generator`, `Storage`, `Process`, `SolveOptions`) accept the serialised names or descriptive Python names, such as `Generator(identifier='ocgt', fixed_cost=75182, ...)`. They are frozen, so they cannot be modified after creation.
- **Per-run settings:** `config=ies_optimiser.RunConfig(...)` sets the horizon, storage closure, thermodynamics executable and timeout, profile base and solver for one run. They are checked when the `RunConfig` is created (a positive integer horizon, a real bool, a finite positive timeout, paths as strings or path-like objects); anything else raises `InputError` with code `config.invalid` and layer `configuration`.
- **Side effects:**
  - Importing a module does nothing.
  - No function modifies the case it is given, including nested lists, dicts and arrays.
  - Nothing is written except by `write_result`.
  - Diagnostics go to the `ies_optimiser` logger; the library configures no logging.
  - Repeated solves are independent.
  - Thread safety has not been established.
- **Outcomes stay distinguishable:**
  - An invalid input, a missing profile or a thermodynamics failure raises an exception, and nothing is solved.
  - Infeasibility is `result.optimal == False` with a status, and the command line exits 1 after writing the result.
  - An accounting failure is `result.accounting_ok == False`, and the command line exits 3.

##### Open storage horizons

The default `RunConfig(storage_closes_the_year=True)` requires each store to
end at its initial inventory. With `storage_closes_the_year=False`, both
`validate` and `solve` reject an electric or product store with
`c_strg = -1`, a positive upper bound in `l_strg`, and `soc_ini > 0`.
All four bundled studies are affected in both base and capped configurations
when run open as supplied. The battery triggers the check in each study.
The hydrogen, RO and MED studies also have affected product stores.

For a separate study copy, set `soc_ini = 0` on each optimised store if it
physically starts empty. For a known existing store, specify its capacity and
initial fraction directly. For example, `c_strg = 2` and `soc_ini = 0.5`
represent one MWh of starting stock for an electric store or one unit for a
product store. If the copied case still uses relative CSV paths, pass the
original profile directory as `RunConfig(profile_base=...)`.

An open run can draw down that fixed stock. For products, gross production
is the sum of `x_prod`. Supply `x_supp` can include inventory produced
before the horizon. For electricity, `e_disc` is discharge, and generation
is recorded separately in `e_prod`. In either store, initial stock is
`soc_ini * c_strg` and the last `e_strg` or `x_strg` entry gives final stock
in the store's units. The difference is net inventory draw. Run bundles
record the closure flag and apply the same check when solving a new bundle.

---

#### Solver selection in Python

`RunConfig(solver='GLOP')` is the default. Select the compatible OR-Tools
continuous linear backend CLP by passing a configuration to the Python API.

<!-- tested -->
```python
import ies_optimiser as ies

config = ies.RunConfig(solver='CLP')
result = ies.solve('examples/power-to-x-thermal/case.json', config=config)
assert result.optimal and result.accounting_ok
assert result.document['provenance']['solver'] == 'CLP'
ies.write_result(result, 'power-to-x-thermal-clp.json')
```

Names are strings with surrounding whitespace stripped and are converted to
uppercase. An invalid name raises `InputError` when constructing
`RunConfig`. Both `solve` and `validate` check that the chosen backend is
available in the installed OR-Tools build. For an unavailable backend,
`solve` raises `InputError` and `validate` returns the same
`config.invalid` diagnostic with field `solver`. The selection is available
through Python configuration. The command line continues to use GLOP and the
case schema, solve options and default output naming use the existing
conventions. When comparing engines, give each run its own result path or
bundle directory.

Saved results record the engine in `provenance.solver`, the raw backend
`SolverVersion()` string in `provenance.solver_version`, and the separately
reported OR-Tools package version in `provenance.ortools`. These fields are
written for optimal and non-optimal solves. Older results may omit
`solver_version`. The raw string can be a backend label without a version.

| Backend | Access | Qualification coverage |
| --- | --- | --- |
| GLOP | Default, including the command line | Eight annual cases, pinned synthetic examples, and analytic primal and dual checks |
| CLP | Explicit in Python | The same eight annual cases, analytic primal and dual checks, non-optimal status, and bundle replay |

Version-specific verification and comparison criteria are recorded in the
[baseline verification log](baseline-verification.md). Different backends can
return distinct dispatches and duals on an optimal face. For study results,
check optimal status, accounting and independent feasibility before comparing
capacities or using reported marginal values.

#### Steam-cycle share

Supply a generator's `steam_share` as a finite number in `(0, 1]` to limit
heat extraction to the share of no-extraction electrical output produced by
its steam cycle. This field defaults to one. It multiplies the heat ceiling
of a coupled turbine, using the original thermodynamic coefficients `a` and
`b`. Specify the fraction from the study assumptions for the plant.

Validation applies the range to every supplied value and canonical conversion,
results and portable replay preserve an explicit share. Results also echo
an explicit share on an electricity-only unit or a turbine without a heat
consumer. These units use their normal electricity-only equations. An omitted
field stays omitted in canonical and result documents, preserving existing
case digests and bundles.

The bundled MED input uses the default full steam share. To reproduce
the separate one-third CCGT sensitivity, make a study copy and set the
CCGT share to `0.3333333333333333`, with coal and nuclear shares set to
one. Use the same input profiles and compare like-for-like base or capped
policies. If the copy is saved elsewhere, set `profile_base` to the
original profile directory.

#### Results

- **Two shapes,** described by the result schema (`ies-optimiser schema result`; shipped as `ies_optimiser/data/ies-optimiser-result-2.schema.json`):
  - **Optimal** (`solver.stat_succ` 1): inputs, hourly and annual results, `system` totals and checks.
  - **Unsuccessful** (`stat_succ` 0): inputs, solver status and provenance only. No result field and no placeholder is present, so an unavailable output cannot be read as a number.
- **Version and format:** every result records `provenance.result_format_version` (2) and `provenance.input_format`.

- **Sentinels kept for compatibility:**
  - `kpis` values are -1 where not applicable.
  - `carbon_cap` / `reliability_cap` are -1 when that option was not given.
  - `null` marks undefined allocations when there is no output at all.

Three conventions matter when reading results:

- **Allocated cost is not product cost.**
  - `kpis.cost` and `accounts.resource_cost` allocate the whole system cost, including the processes' own plant, to demands in proportion to electricity-equivalent use. This is a convention, not a measurement.
  - `tools/product_costs.py` reports dedicated fixed plant and store costs, process variable costs, and the electricity and heat each process consumes. It values electricity at the hourly electricity-balance `demand_match` and heat at the consuming process's own heat-balance `demand_match`. Both values hold the final-demand shortfall bounds fixed.
  - The report shows direct costs per delivered unit and per gross produced unit. Shortage penalties are reported separately. A zero denominator or an unavailable required dual makes the corresponding unit cost unavailable. An inventory draw can make current-year production costs and delivered volume cover different periods.
  - Neither is a tariff.
- **Surplus is not curtailment.**
  - `surplus` (on demands) and `heat_surplus` (on processes) are the hourly residuals of balance inequalities: supply beyond what was used. Its cost and emissions are reported as unallocated in `system`.
  - IES Optimiser does not report curtailment of renewable availability as such. Availability minus dispatch can be computed from `e_prod` and the availability profile.
- **Duals are marginal values, not prices paid.**
  - `demand_match` is the balance-row dual, with every bound held fixed. This is the dual used to value an extra unit of process electricity or heat at the selected optimum.
  - `demand_marginal` adds the reduced cost where unmet demand sits at a bound set by demand. It is a subgradient: exact except at breakpoints, where it is one valid value among several.
  - The carbon and reliability cap values are the duals of those caps, with `*_detail` records of what was observed.

#### Installed guide and run bundles

`ies-optimiser guide` prints the modelling guide that belongs to the installed
version. `ies-optimiser schema options` prints the machine-readable run-options
schema; like the case schema, it cannot check the contents of referenced CSVs.
Use `validate --json` for those checks.

`ies-optimiser run CASE.json --output NEW_DIRECTORY [name=value ...] [--json]`
solves once and writes a new directory. An existing destination is refused.
In JSON mode stdout is one document with `command`, `outcome`, `status`,
`bundle` and `diagnostics` on a completed run. The outcomes are `success`,
`non_optimal` and `accounting_failure`. Input refusals return
`input_invalid` with structured diagnostics; file or bundle failures return
`bundle_error`. The existing solve command retains its behaviour.

`ies-optimiser verify DIRECTORY --json` checks a saved bundle without solving.
The bundle contains `manifest.json`, `result.json`, `inputs/source-case.json`
(the exact original bytes), `inputs/case.json` (a portable canonical replay
form), `inputs/options.json`, `inputs/config.json`, and copies of consumed
profiles. If a coverage floor came from CSV, its source bytes are also kept;
replay uses the effective inline values. The manifest lists each file's size
and SHA-256 digest, original profile references and run outcome. Verification
checks those bytes, reconstructs the source case from replay references, and
compares saved options, configuration and input identities with result
provenance. It checks result shape and accounting outcome. It is a consistency
check, not a digital signature, independent validation of source data or a new
solve. The native result and source case can contain local paths and environment
details; review them before sharing. Bundle creation checks file bytes before
and after solving but does not lock source files against concurrent edits.

Python provides `ies_optimiser.save_bundle(case_path, new_directory,
options=..., config=...)` and `ies_optimiser.read_bundle(directory)`. The former
returns the manifest after writing and verifying; the latter returns it after
verification. Replay with the bundled case and options and pass
`RunConfig(**saved_config)` using `inputs/config.json`. The saved configuration
includes the solver, and verification checks it against result provenance.
Bundles created before solver selection default to GLOP. Verification reads the
saved metadata without initialising a solver. A replay uses the locally installed
backend and may return a different equally optimal dispatch. Bundle creation
requires the packaged thermodynamics executable.

This complete one-hour example checks the portable replay workflow. The
illustrative generator supplies 4 MWh at 3 USD/MWh, so the objective is 12 USD.

<!-- tested -->
```python
import json
from pathlib import Path

import ies_optimiser as ies

case = {
    'format_version': 1,
    'demand': {'e': {'iden': 'electricity', 'total': 4, 'l_ns': [0, 0],
                     'var_cost_ns': 0}, 'x': []},
    'generator': [{'iden': 'g', 'type': 'elec', 'capacity_factor': 1,
                   'c_prod': 10, 'fix_cost_prod': 0, 'var_cost_prod': 3,
                   'var_emis_prod': 0, 'l_prod': [0, 10]}],
    'flex': [], 'p2x': [],
}
Path('one-hour.json').write_text(json.dumps(case), encoding='utf-8')
bundle = Path('one-hour-bundle')
ies.save_bundle('one-hour.json', bundle, config=ies.RunConfig(hours=1))
assert ies.read_bundle(bundle)['outcome'] == 'success'
inputs = bundle / 'inputs'
options = json.loads((inputs / 'options.json').read_text(encoding='utf-8'))
config = ies.RunConfig(**json.loads((inputs / 'config.json').read_text(encoding='utf-8')))
result = ies.solve(inputs / 'case.json', options=options, config=config)
assert result.optimal and result.accounting_ok and result.objective == 12
```

For a battery without inflow, bundle preparation can raise a `KeyError`
when `inflow_profile` is absent. Direct validation and solving accept its
omission. Copy the case and referenced profiles into a fresh study directory
and preserve their relative paths. For example, from a directory holding a
fresh copy of the synthetic examples:

<!-- tested -->
```bash
ies-optimiser validate examples/electricity-storage/case.json --json
ies-optimiser examples/electricity-storage/case.json
```

The output is `examples/electricity-storage/case.ies-optimiser.json` beside
the copied input. Apply identical authorised options to validation and solve.
Keep the input and profile copies, provenance and output to support direct
replay. There is no bundle manifest or bundle verification for this path.
If an empty inflow reference correctly represents the input, use an explicit
`"inflow_profile": ""` in a separate bundle copy and document the change.

---

#### Schemas

The input and result schemas are shipped in the package (`ies_optimiser/data/ies-optimiser-input-1.schema.json`, `ies_optimiser/data/ies-optimiser-result-2.schema.json`; `ies_optimiser.schemas.path(kind)` gives their location, `ies-optimiser schema input|result` prints them). They are generated from the models; do not edit them. In a checkout, regenerate them with:

```bash
python tools/generate_schemas.py            # --check only compares
```

A test fails if they differ from the models. They describe **structure only**: identifiers, references, topology, profile contents and lengths, hourly bounds and thermodynamics are checked by IES Optimiser (`ies-optimiser validate`).

---

#### Hourly electricity coverage floor

`hourly-coverage-floor` is an optional **run option**, not a case field. It sets
`unmet[h] <= (1 - floor[h]) * demand[h]` for each hour of final electricity demand
(`demand.e`), excluding Power-to-X consumption and commodity demands. It tightens
an existing variable bound; it adds no variables, rows or objective terms. The
annual unmet-energy cap and `l_ns` still apply, so the tightest bound controls.
Without this option, the formulation and all numerical results are unchanged.

Python accepts an `int` or `float` (excluding bool), a non-empty `str` CSV path,
or a `list` of numbers. A **string is always a path**: `"0.9"` does not mean a
scalar. Explicit `None`, bool, tuple, NumPy array, path-like object, nested list
and non-number list elements are refused (`value.type`). Omit the option to
leave it absent. Scalars apply to every hour's own demand; lists and CSVs must
have exactly `RunConfig.hours` values (8,760 by default). All values must be
finite and in `[0, 1]`, and are used as given, never normalised or rescaled.
All-zero floors and zero-demand hours, including zero total demand, are valid.

On the command line, classification is in this order: a value accepted by
`float` is a scalar; otherwise a `.csv` suffix (case insensitive), `/` or `\`
means a path; otherwise it is a comma-separated list. Thus `a,b.csv` is a path,
and a file name without `.csv` needs a separator, such as `./floors`.
Malformed list elements name their zero-based position and give `value.type`.

CSVs have one value per row and no header. Relative paths resolve against the
case file's directory (`source` for an in-memory case) or explicit
`--profile-base` / `RunConfig.profile_base`, never the working directory.
An in-memory case without either base needs an absolute path. Resolution runs
**once per operation** (`validate` or `solve`): the file is read once as bytes,
and those same bytes are hashed and parsed. One effective series is shared by
semantic validation, bounds, accounting checks and provenance.

| Diagnostic | Layer and context |
|---|---|
| `option.floor_range` | options for scalar/inline values; semantics for CSV values; hour set for an element/row |
| `option.floor_length` | semantics; wrong list/CSV length; no hour |
| `shortfall.exceeds_floor` | semantics; `l_ns[0]` exceeds the floor's permitted unmet demand; field `l_ns`, case path and hour set; checked after `shortfall.exceeds_demand` |
| `profile.unresolvable`, `profile.not_found`, `profile.unreadable`, `profile.dimensions` | profiles; floor path resolution, reading or column count; field `hourly-coverage-floor`, no case path or hour |

The installed package exposes the accepted forms and ranges directly:

```python
from ies_optimiser.models import SolveOptions
schema = SolveOptions.model_json_schema(by_alias=True, mode="validation")
print(schema['properties']['hourly-coverage-floor'])
```

The field's schema admits number, CSV path string and numeric array, with no
`null` and no null default. `ies-optimiser --help` lists all run options;
`ies-optimiser validate CASE.json hourly-coverage-floor=... --json` exposes
structured diagnostics, with `code`, `field`, `path` and `hour` (null when
inapplicable), in exactly one stdout JSON document.

This public-API example uses scalar and inline forms without an additional file.
It validates and solves with the same options and configuration, and requires
both outcome indicators before reading numerical results.

<!-- tested -->
```python
import ies_optimiser

case = 'examples/electricity-storage/case.json'
config = ies_optimiser.RunConfig()
for floor in (0.9, [0.9] * config.hours):
    options = {'hourly-coverage-floor': floor}
    report = ies_optimiser.validate(case, options=options, config=config)
    if not report.valid:
        for d in report.diagnostics:
            print(d.code, d.field, d.hour)
        raise SystemExit(1)
    result = ies_optimiser.solve(case, options=options, config=config)
    if not result.optimal:
        print('unsuccessful solve:', result.status)
        raise SystemExit(1)
    if not result.accounting_ok:
        print('failed accounting checks')
        raise SystemExit(1)
    print(result.document['system']['cost'])
    origin = result.document['provenance']['hourly_coverage_floor']
    output = ies_optimiser.output_path(case, options, floor_sha256=origin['values_sha256'])
    ies_optimiser.write_result(result, output)
```

`output_path(input_path, options=None, floor_sha256=None)` takes the effective
series SHA-256 from result provenance for a list or CSV floor; without it those
forms raise `ValueError`. It does not read a CSV. A scalar uses
`.hourly-coverage-floor_0.9`; equivalent list and CSV values use the same first
12 hex digest digits. The digest hashes float64 little-endian values, with
signed zero normalised.

**Result format 2** widens `provenance.options` from numbers only to numbers or
numeric lists. The floor is recorded there as the full effective list for every
supplied form. `provenance.hourly_coverage_floor` records `form` (scalar/list/csv),
`declared` (scalar or declared path; null for a list), `resolved` (CSV only),
`file_sha256` (the CSV bytes parsed only), and `values_sha256` (every form).
The origin block and `system.checks.coverage_floor` are absent without the option;
that check participates in `accounting_ok`. The result schema is
`ies-optimiser-result-2.schema.json`. Version-1 results remain valid historical
documents; no converter is added.

**Replay:** `options=result.document['provenance']['options']` reproduces the floor
exactly without its original CSV. Reproducing the whole optimisation also needs
the same case and other referenced profiles, the same configuration (`hours`,
`storage_closes_the_year`, profile base), and a compatible numerical environment;
equally optimal dispatches can differ across solver builds. Replaying a scalar
through its effective list gives the same constraint but a digest-style output
name, rather than `_0.9`.

**Outcomes:** Invalid inputs, an infeasible optimisation and failed accounting
checks are different outcomes; report them distinctly. Do not silently relax
coverage targets, change demand or loosen numerical tolerances to obtain a
successful result. For automation, prefer the Python API: refused input raises
a structured `InputError` (or `ThermoError`); an unsuccessful solve returns a
`SolveResult` with `optimal=False` and a status. On the command line, exit status
1 covers both refused input (nothing written) and a non-optimal solve (result
written). A result file's existence is not enough: a previous or concurrent run
may have written it. Isolate each invocation's output in a fresh directory, or
copy its case into a separate directory so names cannot collide. A timestamp
such as `provenance.run_utc` supports attribution but cannot uniquely identify an
invocation because of timestamp precision and concurrency.
