# Changelog

## 2026.12.0

- Strengthen independent result checking and qualify opt-in CLP through the
  Python API while keeping GLOP as the default.
- Limit cogeneration steam extraction by turbine inlet throughput and optional
  steam share. Validate opening stock in open storage horizons.
- Report direct and allocated product costs, adjusted storage flows and
  capacity bounds with available reduced costs.
- Reconcile the guides with the accepted behaviour, add a reproducible
  electricity and hydrogen comparison, and expand the installed study guide
  and its verification.
- Results retain `result_format_version: 2` and add optional fields such as
  capacity reduced costs. Validators using the schema shipped with `2026.10.1`
  can reject these fields. Use `ies-optimiser schema result` from `2026.12.0`
  to validate results from this release.
- Portable bundle creation still requires an explicit `inflow_profile` for
  batteries. Cases that omit it can be validated and solved directly.

## 2026.10.1 — released

- Add a modelling guide available from an installed package with
  `ies-optimiser guide`.
- Ship an options JSON Schema and expose it with `ies-optimiser schema options`.
- Add `ies-optimiser run` / `verify` and `save_bundle` / `read_bundle` for
  portable, consistency-checked run bundles, with JSON command outcomes.
- Keep the original solve command and its output format unchanged.

## 2026.10.0 — 2026-10-07

- Add the optional `hourly-coverage-floor` run option: scalar, CSV or inline list
  bounds the unmet share of final electricity demand in every hour, without
  adding variables or rows. Include its bound slope in demand marginal values
  and its constraint in accounting checks.
- Result format 2 widens `provenance.options` to numbers or numeric lists and
  records effective floor values with a new `hourly_coverage_floor` origin block.
  Equivalent list/CSV floors use a digest in output names; scalar names remain
  readable. Version-1 results remain historical documents.
- Numerical behaviour without the option is unchanged.
- Follow repository profile conventions; floor file diagnostics additionally
  state the resolution basis and `--profile-base` / `RunConfig.profile_base`.


## 2026.9.0 — 2026-09-27: first packaged release

The first release installable with pip: `python -m pip install ies-optimiser`. Versions now follow the calendar scheme `YEAR.MONTH.PATCH` (earlier tags: `v26.05`, `v25.10`); release candidates are `2026.9.0rcN`. The candidate `2026.9.0rc1` was published to TestPyPI and verified from it on every supported platform.

### Installation and interface
- IES Optimiser is a Python package, `ies_optimiser` (Python 3.11 or later), with an `ies-optimiser` command (`python -m ies_optimiser` is the same). Wheels for Linux x86_64 (manylinux_2_28), macOS arm64 and x86_64, and Windows x86_64 include the compiled thermodynamics executable; see [Supported Platforms](docs/support-matrix.md).
- An import-safe Python API: `ies_optimiser.solve`, `ies_optimiser.validate`, `ies_optimiser.load_input`, `ies_optimiser.parse_case`, `ies_optimiser.to_canonical`, `ies_optimiser.write_result`. Importing has no side effects, inputs are never modified, nothing is written unless asked, and refusals are exceptions (`InputError`, `ThermoError`) rather than exits.
- `ies-optimiser validate CASE.json [--json]` checks a case completely without solving it; `ies-optimiser schema input|result` prints JSON Schemas generated from typed input and result models.
- Refusals carry structured diagnostics: a stable code, a JSON Pointer path, the entity, the field and a zero-based hour.

### Model and results (since v26.05)
- Unmet demand is bounded by each hour's demand; capacity bounds and operating bounds are separate; output is held to nameplate where a rescaled profile exceeds one.
- Thermal topologies the formulation cannot represent are refused; dispatched heat is attributed; cost components are separated; caps are one-sided.
- Results report surplus explicitly, accounting checks (`system.checks`, `accounting_ok`) and provenance identifying the code, the executable, the inputs and profiles consumed, and the environment.
- The bundled illustrative cases were rebuilt as four self-contained island datasets.

### Compatibility changes
- **Project rename**: `ieso` becomes `ies-optimiser` on GitHub and in distribution metadata and the CLI; Python imports use `ies_optimiser`. The base exception is `IesOptimiserError`. New output files use `.ies-optimiser.json`, provenance uses `ies_optimiser_version` and Git scope `ies_optimiser`, and schema annotations use `x-ies-optimiser-format`. Existing input values and the optimisation formulation are unchanged. Historical result files, verification records and previously built artifacts retain their original names.
- **Profile paths** resolve against the input file's own directory, never the working directory. Inputs written with paths relative to another directory run unchanged with `--profile-base DIR` (`RunConfig(profile_base=...)` in Python).
- **Input formats**: canonical inputs carry `"format_version": 1` and hold inputs only. Unversioned (legacy) inputs are still read: their documented output placeholders are removed. Unknown fields are now refused rather than ignored, and a result given as an input is refused.
- **Results of unsuccessful solves** hold the inputs, the solver status and provenance only (no output placeholders). Provenance gains `installation`, `thermo_binary_origin`, `input_format`, `result_format_version`, and `case_sha256` with `source_matches_case`, which identify the case actually solved when it differs from its source file.
- **`RunConfig`** checks its fields when created and raises `InputError` (`config.invalid`) for a malformed setting — for instance `storage_closes_the_year='false'`, which used to read as true.
- **Command**: `ies-optimiser ...` replaces `python ies_optimiser.py ...`; in a source checkout `python ies_optimiser.py` still works as a launcher for the installed package.
- **Thermodynamics executable**: installed with the package (`ies_optimiser/_bin/ies-optimiser-thermo`) instead of being built by hand in `thermo/`.
- Numerical results of the bundled configurations are unchanged by the packaging work: identical to the stored reference results under the project's comparison contract ([Baseline Verification](docs/baseline-verification.md)).

### Known limitations
- Linux on ARM, Windows on ARM, musl Linux, 32-bit platforms and free-threaded Python are not supported.
- Equally optimal solutions can differ in hourly dispatch between solver builds and platforms; objective, capacities and accounts are what is held fixed.
- The illustrative datasets (CC BY-NC 4.0 profiles) and the synthetic examples are in the repository, not in the installed package.
- Concurrent solves in one process are untested.

Report issues at https://github.com/greoux-research/ies-optimiser/issues.
