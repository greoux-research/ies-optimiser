# IES Optimiser | Phase 04 only

## Phase 04 — Represent the CCGT steam-cycle share

**Allowed edits** (plus common evidence and verification log). `src/ies_optimiser/models.py`, `src/ies_optimiser/formats.py`, `src/ies_optimiser/chk.py`, `src/ies_optimiser/eqs_gen.py`, `src/ies_optimiser/results.py`, `src/ies_optimiser/data/ies-optimiser-input-1.schema.json`, `src/ies_optimiser/data/ies-optimiser-result-2.schema.json`, `tools/check_invariants.py`, `tests/test_cogeneration.py`, `tests/test_models.py`, `tests/test_api.py`, `tests/test_invariants.py`, `tests/test_schemas.py`, `tests/test_bundle.py`, `docs/ies-optimiser-api.md`, `docs/ies-optimiser-modelling-approach.md`, `docs/ies-optimiser-io-file-structure.md`. New files in the list are permitted only as needed. Other files may be read or tested.

**Code.** Extend the Phase 03 constraint to H ≤ σb(E + aH), where σ is the share of the no-extraction electrical output produced by the steam cycle. Add a validated, dimensionless optional generator field steam_share with 0 < σ ≤ 1 and default 1. Preserve the original b and record σ separately. No identifier-based technology inference. Specify handling of irrelevant fields on electric-only units. Cover models.py, formats.py, results.py, schemas, API documentation, checker and any source-of-truth transformations. Preserve the legacy default. The heat ceiling σb min(f,1)C is implied. Do not apply σ twice or modify a. Keep thermodynamics and fuel coefficients unchanged.

Use a separate local sensitivity copy of the MED case with σ = 1/3 (JSON 0.3333333333333333, never 0.3333 for this run) for the CCGT and 1 for coal and nuclear. Treat 1/3 as an illustrative assumption. Do not change the bundled dataset, generator defaults or dataset builder to force this value without a separate owner decision.

**Test.** Missing share and explicit 1 must reproduce Phase 03 economics and dispatch under the same solver. Check invalid values including zero, negatives, values above 1, non-finite input and booleans. Verify the input survives validation, canonical conversion, solve, serialisation and bundle replay. With a = 0.1, b = 2, σ = 0.5 and F = 100, maximum H = 100 and E = 90 there. Test multiple independent suppliers and the full annual base and capped variants. Run the default matrix and compare the sensitivity with each approved solver separately. Record any abnormal status even if another engine succeeds.

**Solver evidence.** Solve both sensitivities through ies.solve with explicit RunConfig for every approved engine, including CLP if qualified. Save solver identity, exact input hashes, constraint counts and statuses. GLOP previously returned abnormal on the capped variant. Report what actually happens. An exported matrix can support investigation but cannot pass this gate. At least one approved engine must reach a verified package-level optimum for each sensitivity. Otherwise stop as blocked. If GLOP fails and CLP succeeds, report the GLOP failure explicitly for the owner's decision. A separate optimal solution cannot convert it to success.

Controlled tests explain the earlier gaps. Leo's USD 758,540,444.04 (steam share) and 758,409,332.89 (control) came from a model written with ExportModelAsMpsFormat, which rounds coefficients to six significant digits. At full precision through the package, CLP gave USD 758,540,518.466 for the steam share (GLOP-internal 758,540,518.467) and 758,409,409.402 for the control (GLOP 758,409,409.402), within 7 × 10⁻¹³ and 4 × 10⁻¹⁴. Keeping the implied heat ceiling as an explicit row did not change the optimum. Use the full-precision figures as investigation aids only. Record differences in inputs, coefficients, versions, objective definitions and row sets. Treat review figures as context only. For cross-engine checks use the Phase 02 owner-approved policy with the same model on both sides.

**Gate.** Compare heat by generator, installed capacities, cost, emissions and demand served. Earlier independent capped runs found roughly USD 758.54m/year, 275.7 GWh CCGT heat and 2,235.8 GWh nuclear heat. A matching objective cannot rescue an abnormal status. If the stress case fails, present residuals and request an explicit owner decision on a separate numerical investigation. No hidden scaling or automatic retry.

### Acceptance checklist

- [ ] Missing and unit shares preserve accepted behaviour?
- [ ] Invalid inputs refused and share survives round-trip?
- [ ] Full-precision study copy verified?
- [ ] Both sensitivities optimal through at least one approved package engine each?
- [ ] All solver failures and historical discrepancies disclosed?

## Standing instructions for the coding assistant

Work on the owner's **local copy of IES Optimiser**. Carry out only the phase the owner explicitly authorises. Reading this plan, a successful test run, reviewer comments or acceptance of a previous phase alone never authorises the next one. If the owner requests discussion, review or a plan, make no edits. If the phase or local copy is ambiguous, ask for that missing detail.

Keep IES Optimiser a small, transparent, continuous linear programme for exploratory annual capacity planning and dispatch. Preserve hourly chronology, the public Python API, the existing solver interface, the C++ thermodynamics contract and the standard installation. Keep GLOP as the default. No integer decisions, artificial costs, automatic solver fallback, new runtime dependencies, general solver framework, native HiGHS integration, broad renaming, unrelated refactoring or new study assumptions.

An explicitly authorised phase overrides a preservation instruction only for the item it changes. Before editing, list proposed paths against the phase allowlist. All phases may append evidence to docs/baseline-verification.md and write new ignored runs, separate evidence, temporary builds and test outputs. For any other path outside the list, explain the need and request an owner scope decision first. Only the owner commits or tags accepted work.

### Work sequence for every phase

1. **Establish the starting point.** Read local AGENTS.md, the applicable parts of docs/baseline-verification.md, docs/ies-optimiser-modelling-approach.md and docs/ies-optimiser-api.md. Check the actual code and tests. The review used version 2026.10.1 at commit 6f38567e3ceaad20a41658672975182945fed8c4. Record any divergence. Do not reset the local copy. Identify the last owner-accepted state by commit plus local changes or a file manifest. Record git status, existing diffs and untracked files. Preserve unrelated work and previous accepted edits. If concurrent changes conflict, pause on those files.
2. **Reproduce and bound the issue.** Record a small counterexample or a hand-derived expected result. Identify the files, behaviour and numerical outputs allowed to change in this phase. Before the first edit, capture the relevant baseline. If the issue is already fixed, show the evidence and propose only missing regression coverage. Do not manufacture a change.
3. **Code or recode.** Make the smallest coherent local change. Include directly affected documentation and tests. Preserve public diagnostics, zero-based hours, units and input immutability. Keep structural checks in models.py and semantic checks in chk.py where applicable. Use the existing schema, example and dataset generators for generated files. Inspect generated diffs. Never edit generated files by hand, replace historical results, or re-record expected answers to conceal a failure.
4. **Test after coding.** Run the phase tests and the common checks below. If a fix is needed, retest the changed code and dependent paths. Never weaken a test, loosen a tolerance, relabel solver failure as success or silently skip a failing case. Separate baseline failures, new regressions, intended differences and unresolved issues. If a later-phase defect blocks a test, preserve the reproducer, finish independent checks and stop at this gate.
5. **Hand off and stop.** Supply the review packet below. Leave changes local and inspectable. Do not stage, commit, switch branches, push, publish, open a pull request, change release metadata or begin another phase unless the owner explicitly requests that action. Do not discard work on rejection. Revise only the same phase when instructed.

### Common checks and evidence

Use an isolated environment for the local checkout. Confirm which package and thermo binary actually run. Record Python, NumPy, OR-Tools, raw SolverVersion() string where available, OS, compiler and paths. Use the repository's supported versions. Python 3.12 and OR-Tools 9.15.6755 are the earlier review environment, not mandatory pins. These commands illustrate a POSIX shell in the repository root with the environment active. Use platform equivalents where necessary.

```bash
git status --short
git rev-parse HEAD
python -m pip install -e ".[dev]"
python -P -c "import ies_optimiser as i; print(i.__version__, i.__file__)"
python -m pytest
python -m mypy
git diff --check
```

Install once and rebuild if the build inputs change. Run focused tests first, then the development suite and type checks after each phase. Record exact commands, exit codes, test counts and reasons for skips. The earlier review saw 668 passes and 10 skips. That count is context, never a target. If models.py or results.py changes, follow the schema regeneration instructions and run schema, serialisation and legacy compatibility tests. Test installed artifacts from outside the checkout for distribution changes and at final integration.

### Comparison chain and annual runs

Before Phase 01 edits, create the annual matrix first, then add all three synthetic results following Phase 01. Capture the unchanged checkout, development test log, synthetic examples and all eight GLOP results under a new runs/reference-p00/. Record the exact start identifier, package location, input and profile hashes, engine, binary, versions, options, platform and file checksums. Verify completeness and preserve this reference read-only. Never regenerate over it. The published results/ directory is historical evidence only. Its older version, machine, file suffix and dispatch may differ. Never use it to test same-machine identity.

Use runs/candidate-pNN-rR/ for a fresh revision. After acceptance the owner associates a verified, immutable copy or manifest at runs/reference-pNN/ with the accepted commit or snapshot. For report-only phases that provably leave the solve path unchanged, point the manifest to the previous verified matrix and append the new report evidence. The next phase uses the most recently accepted reference in actual execution order, including after any swap or deferral. Preserve every earlier revision. If environment or source identity changes, reproduce the accepted source first in a separate location and document differences before attributing any change to the phase.

Run the annual matrix before Phase 01 edits and after its checker changes, after every result-affecting phase and at final integration. For a tool-only change rerun that tool against frozen raw files and explain why no new optimisation is needed. Use base and capped electricity, hydrogen, RO and MED. The capped options are carbon-constraint=50 and non-served-power-constraint=0.05. Use the runner below for default GLOP. For other engines use ies.solve with RunConfig, the same profiles and options and separate directories. Preserve the label and current result suffix when writing outputs. Limit each annual solve to 30 minutes using an external process supervisor or a temporary timed launcher for individual invocations. Do not apply a single 30-minute cap to the entire matrix. Allow at most one retry per failed case with identical settings in a fresh directory. Log both attempts. Do not tune the solver. Keep a partial or failed run out of the accepted reference. Never compare numbers from a model written with ExportModelAsMpsFormat: OR-Tools writes its coefficients to six significant digits, which shifted an annual objective by about USD 75 in an earlier review. If a model must leave the process for diagnosis, export it with ExportModelToProto and first show that it reproduces the package objective.

Example for the initial GLOP baseline. For candidates substitute a new unused directory. Run from the repository root in an isolated Bash subshell. Where a timed launcher is needed, set PYTHON to its absolute executable path for the runner. Preserve command output, stderr and status. Re-run the checker on successful individual cases for diagnosis if the matrix fails.

```bash
(
  set -eu
  mkdir -p runs
  out=runs/reference-p00
  mkdir "$out"
  PYTHON="$(command -v python)" bash tools/run_cases.sh "$out"
  python - "$out" <<'ENDPY'
from pathlib import Path
import sys
files = sorted(Path(sys.argv[1]).glob("*.ies-optimiser*.json"))
labels = sorted(f.name.split(".ies-optimiser", 1)[0] for f in files)
expected = sorted(f"{k}-{v}" for k in ("eg","h2","ro","med") for v in ("base","cn"))
if labels != expected:
    raise SystemExit(f"Missing, extra or duplicate result labels: {labels}")
print("Verified eight distinct output labels", labels)
ENDPY
  python tools/check_invariants.py "$out"/*.ies-optimiser*.json
)
```

The runner also saves input JSON copies. Never pass all JSON files to the checker. A zero-file invocation may give false confidence. Inspect _summary.txt and the individual statuses. For each label, compare its single candidate and reference output using `python tools/compare_outputs.py NEW OLD`. Preserve the full report. Read the current Step 1 comparison contract before interpreting the result. Unchanged cases in the same environment must be IDENTICAL under the comparator. For comparable unchanged formulations across environments require optimal status, accounting success, independent invariants, identical problem size, objective within 1e-10 relative, capacity within 1e-6 absolute plus 1e-7 relative, binding-cap emissions within 1e-9 relative and thermo coefficients within one unit of the sixth significant digit. Apply the repository's actual comparator for edge cases.

For an intentional equation, output or problem-size change, keep the original comparison and itemise every expected difference. Verify the new result independently. Repeat the candidate run for reproducibility. Never describe a changed baseline as identical or promote it without owner approval. Apply existing regression thresholds within the same engine. Different engines require the owner-approved separate comparison policy from Phase 02. Report every difference against both criteria. Distinguish alternate optima from infeasibility using independent balances and objective checks. Dual values at breakpoints can differ. Do not assume every differing dispatch is legitimate. Keep old results read-only. Append verification evidence to docs/baseline-verification.md as required locally. Retain raw output in the fresh run directory.

### Pinned thermal example and review status

From the extraction change onwards, tests_installed/test_numerics.py::test_scenario_meets_the_contract[power-to-x-thermal] can fail at problem size, objective or capacity. Never edit examples/expected.json, skip the test, mark it xfail, replace the assertion or run --record-expected as the coding assistant. Keep the failing log, compare every pinned field independently even if pytest stops at the first one, and save candidate values outside the fixture. Run all remaining tests, including the independent thermal invariants and unaffected pins. An isolated, fully explained mismatch can go to owner review as an open exception. It is not a pass. Carry it through all later phases until the owner regenerates in the designated reference environment and the clean wheel checks pass. Any other unexpected mismatch must be investigated. No final sign-off with unresolved pins.

### Fixed handoff

Write a new evidence/phase-NN-rR/ outside the checkout or under its ignored runs/ directory. Use these nine files at the packet root. Put supporting raw logs, scripts, manifests and outputs in a linked evidence subdirectory. Document genuinely inapplicable entries. Never include secrets.

| File | Required contents |
|---|---|
| 00-summary.md | Phase, revision, owner decisions, starting tag, candidate digest, scope, risks, failed or deferred items and review questions |
| 01-environment.md | Installation, package paths, machine and tool versions, hashes, invocation settings and accepted reference path |
| 02-changes.patch | Reversible phase-only diff including new files, relative to the captured start, plus rollback guidance in the summary |
| 03-commands.log | Exact commands, working directories, exit codes, test counts, skips and pointers to full stdout and stderr including failed attempts |
| 04-tests.md | Counterexample, independently derived expectations, before/after, per-test verdict, coverage gaps and reproduction steps |
| 05-results.csv | Case and engine, status, accounting, problem size, objective, fixed costs, resource cost, penalties, emissions, capacities, unmet demand, surplus, residuals, runtime, differences and evidence paths |
| 06-claims.csv | Claim ID, statement, verified/inferred/unchecked, file and line or command ID and log location, derivation and units. Include every factual claim and number. |
| 07-checklist.md | Answer each phase question YES or NO with evidence, record exceptions, identify changed paths and confirm scope compliance |
| 08-checksums.txt | SHA-256 of the other files, patch and raw evidence, including input and output manifests. Exclude the checksum file itself. |

Separate hand calculations, prior review estimates and measured results. Record calculations in a reproducible script or logged command. A number from a review cannot stand in for a measurement. No unsupported claim can satisfy a checklist item. A NO requires a disclosed exception or blocker. Finish independent work before stopping.

End with **READY FOR INDEPENDENT REVIEW — PHASE NN** or **BLOCKED — PHASE NN**, substituting the phase ID. Neither status is acceptance. Stop and wait for the owner.
