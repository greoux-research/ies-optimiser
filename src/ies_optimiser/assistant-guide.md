# IES Optimiser modelling guide

IES Optimiser builds and solves a continuous linear model of hourly investment
and dispatch. Use it for exploratory comparisons of electricity, storage,
electrolysis, desalination and coupled electricity and heat. The installed
engine determines feasibility and the optimum. A modelling assistant can
prepare inputs, execute authorised commands and explain verified results.

## Agree on the study

Confirm the decision, scenario comparison, geography, time horizon and calendar.
Record supplied facts, owner-approved assumptions and missing information
separately. Ask only about gaps that can materially affect the study. Keep study
files local unless sharing is authorised. In a session without access to files
or an engine, label the work **Preparation only** and list the files, commands
and checks still needed.

Minimum inputs for a reproducible study:

- Final electricity and product demand totals, units and hourly shapes where
  supplied. Record time zone, treatment of daylight saving and the calendar
  alignment of demand and weather.
- Technologies, efficiencies and resource availability, fixed or optimisable
  capacities and limits, storage efficiencies and initial stocks, and any
  turbine conditions needed for heat extraction.
- Fixed and variable costs, emission factors, source, currency and price year.
  Use one price basis before comparing costs. Record which assumptions are
  illustrative.
- Carbon and reliability policy, shortage penalties and any hourly coverage
  floor. Record the base scenario and keep unrelated assumptions identical.
- A case JSON and the profile files it references. Preserve the originals and
  put each variant in a fresh directory.

The default horizon is 8,760 one-hour steps. Profiles supply shape and are
scaled to the declared demand total or capacity factor. CSV profiles and floor
files contain one number per line with no header. The model does not realign
calendars. Relative paths resolve from the case file or a declared
`--profile-base DIR`. An explicit profile base changes file discovery.

## Validate, run and keep evidence

Replace the capitalised paths below with actual local paths. The discovery
commands work in any directory with the package installed.

```bash
ies-optimiser --version
ies-optimiser --help
ies-optimiser guide
ies-optimiser schema input
ies-optimiser schema options
ies-optimiser schema result
```

The canonical case uses `format_version: 1`. Its schema describes structure.
Run options use `name=value` on the CLI or a mapping in Python. For example,
`carbon-constraint=50` limits total system emissions to 50 kg CO₂eq per MWh
of annual primary electricity demand. `non-served-power-constraint=0.05`
allows at most 5% of that demand to go unserved across the year.
`hourly-coverage-floor=0.9` requires at least 90% of final electricity demand
to be served in each hour. It accepts a scalar, a CSV path or hourly values.
Review the options schema before using these example settings in a real study.

Use the same options for validation and solving. This path template uses
default policy options. `NEW_BUNDLE` must be a new directory.

```bash
ies-optimiser validate CASE.json --json
ies-optimiser run CASE.json --output NEW_BUNDLE --json
ies-optimiser verify NEW_BUNDLE --json
```

- **Validation refusal.** Read diagnostic `code`, `layer`, `path`, `field`
  and zero-based `hour` when present. A missing file needs the actual data,
  or an authorised correction to its reference. Validation can check profile
  contents and thermodynamics without solving.
- **Non-optimal solve.** Distinguish infeasible, unbounded and numerical or
  other solver failure using the recorded status. Retain the diagnostics and
  failed run. Make any proposed change to policy, data or solver explicit and
  obtain approval before rerunning a changed case.
- **Accounting failure.** Check `system.accounting_ok` and every applicable
  `system.checks` entry. Withhold estimates when feasibility or accounting
  remains unresolved.
- **Successful run.** Check status, accounting, expected input/profile hashes,
  solver identity and version, horizon, options and native executable in
  provenance. Independently reconcile hourly electricity, heat, product and
  storage balances where applicable. Aggregate demand, unmet energy or
  product, emissions, capacity limits and costs using raw output. Show which
  checks were independently calculated and which used the engine's own checks.

A bundle keeps the original and replay case, consumed profile bytes, effective
options, configuration, result and a file-hash manifest. `verify` checks saved
integrity and consistency. An independent numerical check needs the actual
balances and accounts, or a separately verified rerun. Replay with a new
destination and the recorded settings. In Python, read `inputs/options.json`
and `inputs/config.json` and pass their values to
`solve("NEW_BUNDLE/inputs/case.json", options=options, config=RunConfig(**config))`.
Review both paths and source data before sharing evidence.

### Direct solve on a fresh copy

Bundle preparation can raise a `KeyError` on a battery whose
`inflow_profile` is omitted even though direct validation and solving accept
the case. To preserve the supplied input bytes, copy the case and all its
referenced profiles into a fresh study folder, keeping relative paths. For
absolute paths, verify the files being referenced. Run this template from any
directory after creating the copy. Add the same authorised options to both
commands.

```bash
ies-optimiser validate STUDY_COPY/case.json --json
ies-optimiser STUDY_COPY/case.json
```

The result file is written beside the copy. Its name depends on the options.
Direct solve retains provenance but produces no bundle manifest, packaged
profile copies or bundle-verification result. Keep the case, profile files,
hashes, options and commands for replay. If an explicit empty
`"inflow_profile": ""` correctly describes a battery without inflow, use it
in a separate, owner-approved bundle copy and record that representation.

## Interpret and report

GLOP is the default solver. The accepted checkout also supports CLP through
the Python API's `RunConfig(solver="CLP")`. Check the installed version and
Python API before requesting it. Use one engine and environment for a matched
scenario comparison. Different solver builds can select different equally
optimal hourly dispatches.

Storage closes at its starting level by default. When an open boundary is
explicitly chosen through the supported Python configuration, optimisable
storage that can have positive capacity requires zero opening stock. Specify
a fixed existing capacity when modelling known opening inventory. For coupled
heat, the accepted model limits steam extraction by turbine throughput.
`steam_share` defaults to one. Confirm a lower value against independent data
and compare it as a separate scenario.

Report power in MW, energy in MWh, emissions in kg CO₂eq, and cost in USD
with the price basis. Track the denominator for each ratio:

- Use `system.cost` for system resource cost. Report unmet demand and
  modelled shortage penalties separately. `accounts.resource_cost` and
  `kpis.cost` allocate pooled system cost by electricity-equivalent use.
- In a paired product study, subtract system resource costs and divide by
  additional units actually delivered to final demand, after subtracting
  unmet demand. Exclude surplus from delivery. If that difference in delivery
  is zero, the ratio is undefined. Flag materially different electricity
  service as a comparability limitation.
- Read duals as local sensitivities to model changes. They can differ at
  breakpoints and do not establish tariffs. Compare capacity and policy
  activity against the applicable limits and distinguish a binding constraint
  from its marginal value. Surplus measures a balance residual. Commissioned
  renewable capacity that did not generate is a different quantity.

Return a short decision summary, the question and assumptions, a scenario
table with units, methods and checks, interpretation and uncertainty, unresolved
issues, and commands and file identifiers needed to reproduce the runs.
Add a clearly labelled chart when it makes a comparison easier. State which
scenarios were executed and flag results that are preparation only.

## Reusable prompts

- “Inspect the installed version and schemas. List any consequential missing
  inputs before preparing these scenarios. Keep my original files intact.”
- “Run the two supplied scenarios under the same options. Record commands,
  return codes, status, accounting and independent checks before comparing.”
- “Recalculate the cost difference per additional unit delivered. Show both
  system costs, the denominator, electricity service and any binding limits.”
