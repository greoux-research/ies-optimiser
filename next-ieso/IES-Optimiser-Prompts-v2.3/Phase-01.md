# IES Optimiser | Phase 01 only

## Phase 01 — Make the independent checks trustworthy

**Allowed edits** (plus common evidence and verification log). `tools/check_invariants.py`, `tests/test_invariants.py`, `tests/test_coverage_floor.py`, `tests/test_capacity_bounds.py`, `tests/test_conservation.py`, `tests/test_checker.py`. New files in the list are permitted only as needed. Other files may be read or tested.

**Before editing.** Run the standing eight-case baseline block first. It creates runs/reference-p00/. Before freezing that directory, capture all three pinned synthetic scenarios from the same unmodified checkout with this Bash block. Use the same activated environment and start at the repository root. Each output goes beside a byte-for-byte case copy. The profile base stays at the original example. Keep the synthetic results in subdirectories so they cannot be mistaken for members of the eight-case matrix.

```bash
(
  set -eu
  root=runs/reference-p00/examples
  mkdir "$root"
  capture_example() {
    label=$1
    source_dir=$2
    shift 2
    dest="$root/$label"
    mkdir "$dest"
    cp "$source_dir/case.json" "$dest/case.json"
    python -P -m ies_optimiser "$dest/case.json" "$@" --profile-base "$source_dir"
    set -- "$dest"/case.ies-optimiser*.json
    test "$#" -eq 1 && test -f "$1" || exit 1
    python tools/check_invariants.py "$1"
  }
  capture_example electricity-storage examples/electricity-storage
  capture_example electricity-storage-carbon-cap examples/electricity-storage carbon-constraint=150
  capture_example power-to-x-thermal examples/power-to-x-thermal
)
```

Record the three output hashes. The CLI result omits the solver objective. For these three synthetic inputs all capacities are optimised, so reconstruct the objective as system.cost plus shortage_penalty from the accounts of all active demands. Verify the input assumption first. Label this result as reconstructed. For cases with fixed capacities subtract their constant charges, or obtain SolveResult.objective from a matching API run. Compare each result with the matching scenario in examples/expected.json using the installed-test criteria. Check statuses and command exit codes. Include the examples in the reference manifest before marking it read-only. For later comparisons use a fresh candidate directory in place of runs/reference-p00. Do not edit the source cases or overwrite any previous output.

**Known baseline defect.** At 6f38567 the portable bundle command can raise KeyError for a missing optional inflow_profile. The direct solve command above avoids that code path. It does not validate bundle creation or replay. Record the bundle failure separately. Do not change bundle.py in this phase or add dummy fields to the cases. For solver provenance and replay tests in Phase 02 use a valid control fixture with no flexible store as well as an independent reproduction of the existing omission issue. Report unresolved failures explicitly.

**Code.** Strengthen tools/check_invariants.py and its tests only, plus the required verification log. Prioritise result discovery, shortfalls, coverage, closure and availability first. Then complete the remaining checks. Return a status table with a valid test and a corrupted test per rule. Recompute from echoed inputs, profiles and raw series. Check generator and PtX nameplate limits in addition to availability, heat bounds including h ≤ bC, both ends of electricity and active product shortfall bounds, the hourly electricity coverage floor, annual caps, inventory transitions and conditional terminal closure. Check inflow, spillage, charge restrictions, SOC bands and installed capacity ranges. Respect inactive demands and empty supply lists. Resolve profiles from recorded sources and verify identity. If inputs needed to verify a floor or profile are unavailable, report the missing check. Do not silently substitute another file. Defer the new extraction bound until Phase 03.

**Test.** Run tests/test_invariants.py, tests/test_coverage_floor.py, tests/test_capacity_bounds.py and tests/test_conservation.py. Mutate copies of valid small results, one violation at a time, keeping accounting_ok true. Prove that the independent checker detects each defect by name. Include valid open and closed horizons, zero demand and profiles scaled above one. Run the common suite and eight untouched cases.

**Gate.** No production equation or output changes. Supply the immutable starting baseline, the corruption tests and a case-by-case list of checks. Flag historical defects separately.

### Acceptance checklist

- [ ] Untouched p00 preserved with eight distinct annual outputs and all three synthetic results, each hashed?
- [ ] Every rule has positive and corrupted-result evidence?
- [ ] All checker gaps reported by rule?
- [ ] No change to the original LP or results?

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
