# IES Optimiser | Local correction and verification plan

**Owner edition · Revision 2.3 · 12 December 2026 · Reviewed baseline 2026.10.1 (6f38567)**

For Claude Sonnet, ChatGPT Sol or another coding assistant. Keep this plan with the owner. Give the implementer only the current phase file and the local checkout location. Each standalone phase file contains the same standing instructions. The owner alone accepts a phase. This plan does not authorise work by itself.

## Starting a phase

Open a fresh coding session if desired. Attach the single phase file, identify the accepted starting snapshot and use the following message, replacing the bracketed fields.

> Work only in [absolute local checkout]. I authorise Phase [NN] only, starting from [accepted snapshot or initial working state]. Follow the attached instructions. Reproduce the issue, code the scoped change, run the tests and return the evidence. Stop for my independent review. Leave the local copy uncommitted.

Give a separate reviewer the read-only review prompt, the phase file, the starting and candidate states and the evidence packet. A reviewer can recommend acceptance or revision. You make the decision. Record it in the log. When requesting rework, keep the same phase number and increment its revision.

> Revise Phase [NN] only. Address [review findings]. Retest the affected paths and the required suite. Provide a replacement phase packet and stop.

> I accept Phase [NN], revision [R], candidate [identifier]. Record acceptance only. Do not start another phase.

Use a separate start message to authorise the next phase. If starting a new session, include accepted decisions and the snapshot identifier. If an optional phase is omitted, record that choice. Never silently bundle deferred tasks into final integration.

## Decision map

| Phase | One review question | Expected effect |
|---|---|---|
| 01 | Can the checker detect an invalid result independently? | Verification only |
| 02 | Which OR-Tools backends preserve feasibility, economics and dual values? | RunConfig and provenance only |
| 03 | Does heat extraction respect actual inlet steam flow? | Coupled cases change |
| 04 | How much does a plant-specific steam share change results? | Explicit sensitivity only |
| 05 | Does the direct cost tool value process inputs and deliveries correctly? | Tool outputs only |
| 06 | Are dedicated costs traceable to their commodity? | Additive report |
| 07 | Can artificial cycling be removed without changing SOC? | Derived report only |
| 08 | Can new capacity still create unpriced initial inventory? | All bundled open cases affected |
| 09 | Which capacity limits constrain investment? | Optional diagnostics |
| 10 | Does the assembled, accepted version reproduce its evidence? | Technical acceptance only |
| 11 | Can people and fresh AI assistants use the accepted version correctly from its documentation? | Mandatory final documentation and usability gate |

## Final handoff

The plan has eleven phases. Phase 10 closes technical integration. Phase 11 is mandatory and separately authorised after technical acceptance. It updates the full documentation set, including the packaged modelling guide and maintainer instructions. The owner makes the final decision after reviewing documentation tests and independent assistant trials.

For the trials, give each fresh assistant only the text in AI-study-brief.md and the specified study materials. The owner or independent reviewer keeps the scorecard and the Phase 11 instructions private until scoring is complete. Use the same input hashes and policy in both sessions. Keep private data out of external services. The master plan includes the identical brief and evaluation criteria in Phase 11.

## Scope decisions for owner review

- Solver selection is confined to the existing Python configuration. GLOP remains the default. CLP requires qualification. PDLP is proposed for probes only. A different solver and a physical correction must never be introduced together.
- Phase 04 adds an optional input. No implicit one-third assumption enters existing studies. Phase 08 proposes a narrow, potentially breaking validation rule. Confirm that specific rule when authorising Phase 08.
- Phases 06, 07 and 09 keep interpretation changes separate from raw results. They may be deferred. Full storage-mode redesign, cost or variable rescaling, new carbon policies, boilers, condensate modelling, reserve requirements, MILP and solver migration are outside this plan. A recurring numerical failure merits a separate proposal with its own acceptance gate.
- The eight illustrative runs and the audit figures are study-specific checks. The stronger evidence is a hand-checked counterexample, an independent invariant and a reproducible solve. Never accept a phase on headline figures alone.

### Open issue for separate owner review

A valid store can omit inflow_profile. At 6f38567, formats.py canonical_document excludes nulls, while bundle.py enumerates the omitted key and directly indexes it in two passes. Both electricity-storage example bundle commands fail before solving. Phase 01 captures baseline results through the direct solve CLI. This workaround does not fix the package. If authorised separately, restrict the repair to src/ies_optimiser/bundle.py and tests/test_bundle.py plus the verification log. Handle the absent optional field consistently in both passes. Preserve validation for supplied profiles. Test omitted, empty, inline and file profiles, flat inflow with positive volume, file hashes, portability, tamper detection and replay. Run both storage examples via run and verify. Return a separate review packet and stop. No bundle repair is included in the Phase 01 authorisation.

## Owner decisions and checkpoints | Revision 2.3

Here are recommendations. Enter a decision when the indicated phase is authorised. An unchecked choice is pending. Acknowledging this plan does not authorise a change.

| When | Recommendation | Owner decision |
|---|---|---|
| Before starting | Keep 01 → 02 → 03 → 04. This tests solver selection against the unchanged model before physics changes. To expedite the fix use 01 → 03 → 02 → 04. Retain the IDs and use the actual previous accepted tag throughout. | Pending |
| Before 02 | For comparisons between different engines only, use the objective criterion below. Retain all existing repository regression thresholds. | Pending |
| Before 02 | Qualify CLP through the public API. Restrict PDLP to short probes outside the public allowlist. | Pending |
| Before 08 | Reject new-capacity free stock on open horizons. All four illustrative datasets would be refused when run open as supplied. Closed defaults stay valid. Defer this phase if the compatibility cost is unacceptable. | Pending |

Proposed cross-engine comparison for the identical LP and identical inputs, using full precision, with Z in USD and GLOP as the reference when optimal. Require abs(Z_alt − Z_ref) ≤ 1e-8 × max(1 USD, abs(Z_ref)). This gives a 1e-8 USD absolute floor around zero. Preserve existing feasibility, accounting and independent checks. Record any difference against the tighter GLOP contract too. This proposal cannot make a same-engine failure pass. If GLOP is abnormal, its objective is unusable as a reference. An optimal alternative can be assessed independently while the failed default remains an explicit exception for owner review.

After independent acceptance, **the owner** commits only the reviewed files, records the commit hash and adds a local annotated tag such as ies-review-p01-r1. Use distinct tags, never retag or push. Use an initial owner-confirmed commit or immutable snapshot for p00. Keep run data and review evidence out of the code commit. Record the accepted reference directory and manifest digest in the log. If Git is unavailable, use an immutable snapshot and hashes. The assistant may capture candidate evidence but never self-accepts, commits or tags.

For each start message include the last accepted tag or snapshot, reference directory, phase revision and applicable policy choices. Phase 10 has an owner-only reference recording step. Keep any earlier thermal fixture failure visible until the owner completes it in the reference environment and the wheel passes verification.

---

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

---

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

---

## Phase 02 — Select a compatible OR-Tools solver through RunConfig

**Allowed edits** (plus common evidence and verification log). `src/ies_optimiser/fcn.py`, `src/ies_optimiser/api.py`, `src/ies_optimiser/opt.py`, `src/ies_optimiser/bundle.py`, `src/ies_optimiser/results.py`, `src/ies_optimiser/data/ies-optimiser-result-2.schema.json`, `tests/test_api.py`, `tests/test_solvers.py`, `tests/test_bundle.py`, `tests/test_schemas.py`, `tests/test_duals.py`, `tests_installed/test_artifact.py`, `docs/ies-optimiser-api.md`. New files in the list are permitted only as needed. Other files may be read or tested.

**Before editing.** Record the owner's cross-engine comparison rule and PDLP decision. Proposed objective test for identical inputs and LPs with two optimal solves is abs(Z_alt − Z_GLOP) ≤ 1e-8 × max(1 USD, abs(Z_GLOP)). This is a separate qualification test. Keep repository GLOP comparisons and feasibility checks unchanged. Compare capacities under the existing limits. For larger discrepancies, fix the candidate investment vector in a diagnostic copy of the same LP, re-optimise dispatch with the reference engine and compare full cost including fixed charges and penalties. Require feasibility and cost neutrality under the approved criterion. Document any alternate optima for explicit review. Never compare a fixed-capacity solver objective without restoring omitted constants.

Leo's first CLP and HiGHS figures for the Phase 04 stress case came from a six-digit MPS export, so they described a slightly different LP. A later run through the package's own solve path, with CreateSolver redirected to CLP at full precision, was optimal, passed accounting and the invariant checker, and matched the GLOP-internal objective to 7 × 10⁻¹³. On the unchanged-physics control it matched GLOP to 4 × 10⁻¹⁴. That run used a monkeypatch, not RunConfig, and does not qualify the package. Do not introduce the Phase 04 equation here. Run PDLP probes only in a test harness outside the public solver selector. If Phase 03 came first, keep the known fixture exception visible.

**Code.** Add a trailing defaulted field `solver: str = "GLOP"` to fcn.RunConfig, preserving positional arguments and frozen configuration. The requested interface is `ies.solve(case, config=ies.RunConfig(solver="CLP"))`. Keep the case JSON and SolveOptions unchanged. No CLI flag in this phase. Use the existing pywraplp.Solver.CreateSolver call in api.py with a validated canonical name. Keep the existing equation builders, objective, parameters, status mapping and result extraction. Do not rename every local glop variable.

Start with GLOP and qualify CLP. Use PDLP for small probes only unless the owner explicitly expands scope. Do not expose PDLP in this revision. Permit only names demonstrated compatible by the tests below. An unqualified engine stays out of the public allowlist. Reject non-strings, blank, unknown and unavailable choices clearly using existing configuration diagnostics. Monkeypatch CreateSolver to return None and verify the refusal. Keep validate and solve consistent on configuration handling. Never silently substitute GLOP. Avoid backend initialisation at import time. Do not expose arbitrary OR-Tools names, mixed-integer engines or HIGHS/HIGHS_LP. The tested OR-Tools 9.15 wrapper returned an incorrect row dual in a simple LP.

Replace the hard-coded solver in fcn.provenance. Record the actual backend, raw SolverVersion() string (a label may lack a version) and OR-Tools version separately, including unsuccessful solves. Keep results.py, schemas, bundle.save_bundle, bundle.read_bundle and replay configuration consistent. Old bundles omitting the selection must remain readable as GLOP. Cross-check configuration against provenance. Bundle reading must not need the solver installed. Preserve default output naming and avoid overwriting runs from different engines. Document the API, limitations and the tested backend matrix.

**Test.** Cover omitted and explicit GLOP, CLP, short standalone PDLP probes, invalid choices, unavailable engines, non-optimal status, bundle round-trip, legacy bundle and deliberately mismatched solver metadata. Test a known optimum, an infeasible model, binding and slack caps, storage, heat and a process load. Test dual values and reduced costs independently. Include a run in which the engine actually invoked is not GLOP, and assert that provenance names it: the current code records 'GLOP' whichever engine ran. For 24 hours at 4 MW, fixed 10 MW available, zero fixed charges, variable cost 3 USD/MWh and no shedding, require objective 288 USD and balance dual 3 USD/MWh. Perturb one hour away from a breakpoint and confirm the slope. For a cheap unit capped at 2 MW costing 3 and a second unit costing 8 with ample headroom, demand 4 MW, raising the cheap limit by 1 MW saves 5 USD per hour. Check sign and magnitude. Preserve the distinction between demand_match and demand_marginal.

Run tests/test_api.py, tests/test_duals.py, tests/test_bundle.py, tests/test_schemas.py and the common checks. Run all eight cases for GLOP and CLP through the package, recording runtime, statuses and discrepancies. Check default GLOP against the latest accepted reference, including dispatch. Compare alternative solvers against the same formulation. Log PDLP probe deviations without attributing them to the annual model. If CLP cannot qualify, report the specific blocker and retain the working default. Never claim selectable alternatives without a verified one.

**Gate.** Owner reviews the compatibility matrix and decides which engines to expose. This phase changes solver selection only. No scaling, fallback, model repair or direct external solver integration.

### Acceptance checklist

- [ ] Owner decisions recorded and public allowlist justified?
- [ ] Default and explicit GLOP agree with the accepted baseline?
- [ ] CLP tested through the API on eight cases, dual probes and failure paths?
- [ ] Experimental PDLP limited to approved scope?
- [ ] Bundle provenance and unavailable-engine diagnostics verified?

---

## Phase 03 — Correct turbine steam extraction

**Allowed edits** (plus common evidence and verification log). `src/ies_optimiser/eqs_gen.py`, `tools/check_invariants.py`, `tests/test_cogeneration.py`, `tests/test_invariants.py`, `tests/test_thermo.py`, `tests/test_allocation.py`, `tests/test_topology.py`, `docs/ies-optimiser-modelling-approach.md`. New files in the list are permitted only as needed. Other files may be read or tested.

**Code.** In eqs_gen.py enforce the physical operating point for coupled extraction turbines. Let E be electrical output, H useful heat, C electrical nameplate, f hourly availability, and a,b the validated thermo coefficients. Let F = E + aH. Enforce F ≤ min(f,1)C and H ≤ bF for E,H ≥ 0. The latter is equivalent to E ≥ (1/b − a)H because b > 0. Here F is electricity-equivalent turbine throughput. Do not equate it to raw fuel input. Preserve the existing cost and emissions convention. Keep non-coupled paths unchanged. Remove only demonstrably redundant rows when it simplifies this same change. Update constraint counts and document the derivation. Add an independent check on the new lower boundary. Label old outputs as pre-fix when comparing them.

**Test.** Use a fixed test double with a = 0.1, b = 2, C = 100 and f = 1. For H = 100 the minimum E is 40. At H = 200, E must be 80. Pin actual E to zero with H positive to test infeasibility. Zero final electricity demand alone still allows surplus. Exercise zero heat, zero availability, f above one, fractional availability and an unconnected thermal unit. Run tests/test_thermo.py, tests/test_thermo_reference.py, tests/test_topology.py, tests/test_allocation.py, tests/test_invariants.py and both thermal and nonthermal examples. Analyse all eight annual cases. Only coupled cases should change economically. Count hourly violations for each generator before and after.

**Pinned test.** Run the isolated wheel checks using tools/test_installed_wheel.py with a freshly built wheel, the checkout as --bundle and a fresh --report directory. On Linux, add --local-build for a wheel built on this host: it carries a plain linux_<arch> tag, and without the flag the manylinux policy checks fail for reasons unrelated to the pin. Check the power-to-x-thermal case against examples/expected.json. The earlier in-memory extraction-only run gave an objective near USD 45.496m versus the pinned USD 45.393m and nuclear near 48.64 versus 46.86 MW. Reproduce independently. Apply the standing fixture exception. If the owner accepts the physics while deferring recording, include the explicit outstanding pin in every later packet.

**Gate.** The original MED base coal output violates the new bound in about 4,105 hours. At zero-based hour 29, H ≈ 288.8 MW and E = 0 required about 148.2 MW more electricity under this model. Require zero material violations after correction. Earlier illustrative extraction-only runs gave base and capped annual resource costs of about USD 671.52m and 758.41m, respectively. Use these as investigation aids only. Do not tune the code to them.

### Acceptance checklist

- [ ] Independent inequality checks pass in every coupled hour?
- [ ] Both limiting points and impossible extraction tested?
- [ ] Uncoupled cases identical and thermal deltas explained?
- [ ] Pinned test run and exception or pass documented without editing expected.json?

---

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

---

## Phase 05 — Correct direct product costing

**Allowed edits** (plus common evidence and verification log). `tools/product_costs.py`, `tests/test_product_costs.py`, `tests/test_tooling.py`, `docs/ies-optimiser-io-file-structure.md`, `docs/ies-optimiser-api.md`, `datasets/README.md`. New files in the list are permitted only as needed. Other files may be read or tested.

**Code.** Limit changes to tools/product_costs.py, its tests and documentation. Use the electricity balance dual demand_match for an extra unit of process electricity with final-demand shortfall bounds held fixed. Value consumed heat once using the thermal process's own hourly heat-balance dual times its heat requirement. Do not multiply the heat dual by a or count gross unused heat. If required dual data are absent, produce an explicit unavailable result or diagnostic. Do not silently use zeros. Keep demand_marginal available for its documented purpose.

Separate annual dedicated plant, store and variable expenditures from hourly energy valuation. For each commodity sum all contributing processes once. Report clearly labelled costs per delivered unit (requested minus unmet) and per produced unit (gross production), returning null or an explicit unavailable marker for a zero denominator. Show demand, production, delivery, surplus and separately identified shortage penalties. Preserve old field meanings or document a compatible transition. Explain that marginal valuation depends on the selected optimum. Warn where net inventory draw prevents a like-for-like annual comparison.

**Test.** One hour, electricity demand 1 MWh, penalty 10 USD/MWh, generation 100 USD/MWh with ample fixed capacity, one product unit requested, penalty 500 USD/unit, 1 MWh/unit, no other costs. For process limits 2, 0.5 and 0, expected production is 1, 0.5 and 0. Input expenditure is 100, 50 and 0 USD. Per delivered unit it is 100, 100 and undefined. Confirm the electricity row dual is 100 while the final-demand marginal is 10. Add tests for two suppliers, surplus, zero production, heat scarcity and an unavailable heat dual. Recompute published hydrogen costs on both denominators and MED on both heat conventions.

**Historical context.** Gross production versus delivery lowered the reported hydrogen unit costs from about 3.753 to 3.733 USD/kg (base) and 3.725 to 3.660 (capped). Published MED heat contributions at the electricity proxy versus the heat dual were about 0.398 versus 0.470 and 0.506 versus 1.550 USD/m³. Label the original archived files explicitly. Keep them separate from local regression evidence.

**Gate.** Unchanged LP, raw results and core KPIs. Present the old and new tool reports, including the distinction between produced and delivered hydrogen. No changes to the allocation convention in this phase.

### Acceptance checklist

- [ ] Known shortage and zero-output cases verified?
- [ ] Consumed heat valued once and missing dual handled?
- [ ] Delivered and produced costs labelled and reconciled?
- [ ] Core results and historical inputs unchanged?

---

## Phase 06 — Make dedicated product costs visible without breaking legacy KPIs

**Allowed edits** (plus common evidence and verification log). `tools/cost_allocation.py`, `tests/test_cost_allocation.py`, `tests/test_allocation.py`, `docs/ies-optimiser-modelling-approach.md`, `docs/ies-optimiser-io-file-structure.md`. New files in the list are permitted only as needed. Other files may be read or tested.

**Code.** Treat this as a separately authorised reporting change. In a small report or additive opt-in view, attribute each process's own capacity, product storage and non-energy operating costs to its product. Allocate only the remaining shared resource costs by the documented electricity-equivalent shares. Preserve unused shares and unowned process costs as unallocated. Keep penalties separate. Do not include process costs in both pools or combine marginal energy charges with allocated shared costs. Preserve legacy kpis.cost and accounts.resource_cost semantics and existing emissions allocation. Clarify in the modelling documentation that owned product surplus currently stays in the commodity share. Keep cost allocation distinct from direct production valuation.

**Test.** In a hand-worked case with 90% electricity share, 10% product share, 100 USD shared expenditure and 40 USD dedicated product expenditure, the new view assigns 90 USD to electricity and 50 USD to product. Legacy pooled results are 126 and 14 USD. Check exact reconciliation including unused output, no eligible output, inactive demands, unowned processes, multiple products, negative costs and shortage penalties. In the published RO base case verify approximately USD 33.5m dedicated cost. Compare tests/test_allocation.py, tests/test_reporting.py and tests/test_surplus.py.

**Gate.** The owner sees both views side by side. Annual allocated plus unallocated expenditure must reconcile to system resource cost. No change in dispatch or historical field meaning. For the review packet also calculate incremental system cost per additional delivered unit from matched with/without-product cases. Verify common electricity service, profiles, cost assumptions and policy first. Flag differences or zero delivery. This is a comparison in the evidence packet, not a new automatic second solve.

### Acceptance checklist

- [ ] Each dedicated cost counted once?
- [ ] Zero output, orphan and unused shares reconciled?
- [ ] Legacy values unchanged?
- [ ] Matched incremental calculation documented?

---

## Phase 07 — Remove artificial simultaneous battery cycling from the reporting view

**Allowed edits** (plus common evidence and verification log). `tools/storage_flows.py`, `tests/test_storage_flows.py`, `tests/test_reporting.py`, `docs/ies-optimiser-modelling-approach.md`. New files in the list are permitted only as needed. Other files may be read or tested.

**Code.** Keep raw solver flows, duals, objective, generation and storage states intact. Provide a small, clearly identified derived reporting view in the existing analysis tools or an opt-in helper. For each store and hour with charge c, discharge d and round-trip efficiency η, let u = min(c, d/η). Use c′ = c − u and d′ = d − ηu. Under the current symmetric efficiency convention the SOC change is preserved. Add (1 − η)u to electricity surplus for that hour. Recompute derived throughput, losses and any dependent output or allocation in that view, or omit those dependent fields explicitly. Do not overwrite or mix raw and adjusted accounts. Document why this applies with free surplus and costless storage flows and when it would cease to apply. No new LP constraints, second solve or artificial wear penalty.

**Test.** At η = 0.81, c = 10 and d = 8.1 yield zero adjusted flows and 1.9 MWh extra surplus for a one-hour interval. Test η = 1, both directions, multiple stores, inflow, prohibited charging, zero capacity and numerical noise. Check every hourly transition, non-negativity, rating, residual surplus, unchanged generation and emissions, and idempotence. Apply to all eight historical runs. Earlier apparent losses removed ranged from about 347 to 11,093 MWh/year.

**Gate.** Show raw and adjusted totals separately. Demonstrate that no material simultaneous flow remains and every SOC and physical balance still reconciles. No change to investment economics.

### Acceptance checklist

- [ ] Corrected flows preserve SOC, power limits and balances?
- [ ] Surplus increase equals avoided losses?
- [ ] All eight archived dispatches checked for idempotence?
- [ ] Raw dispatch and economics unchanged?

---

## Phase 08 — Prevent unpriced inventory created by new capacity in open horizons

**Allowed edits** (plus common evidence and verification log). `src/ies_optimiser/chk.py`, `src/ies_optimiser/api.py`, `tests/test_validation.py`, `tests/test_api.py`, `tests/test_bundle.py`, `tests/test_invariants.py`, `docs/ies-optimiser-api.md`, `docs/ies-optimiser-modelling-approach.md`. New files in the list are permitted only as needed. Other files may be read or tested.

**Owner decision before edits.** As supplied, every bundled study optimises a battery with soc_ini = 0.5. All four datasets in both policy configurations will be refused if storage_closes_the_year=False. Several also optimise positive-inventory product stores. Obtain the owner's explicit acceptance of this break or defer this phase. Demonstrate the impact for each dataset. A study copy may use zero initial inventory for every optimised store if physically appropriate, or specify existing fixed stores. Neither change may be made silently.

**Code.** Preserve storage_closes_the_year=True and the existing default SOC and closure equations. For the optional open horizon, prevent the optimiser acquiring initial inventory by increasing decision-variable capacity. The proposed minimal safeguard rejects an open run when an optimised electric or product store can have positive capacity and soc_ini > 0. Use a structured diagnostic pointing to the offending input, after configuration is known and before model construction. Apply it consistently to validate and solve. Explain the compatibility impact before editing. A fixed existing store with a known initial fraction may draw down. Clearly report or document the inventory draw and distinguish it from current production. Avoid introducing new terminal pricing assumptions, a new storage mode or an unrequested input redesign.

**Test.** Use one-hour electric and product cases with no production, positive initial fraction, selectable cheap storage and demand. Reproduce the original free supply, then require a diagnostic. Check both kinds of fixed existing stores, zero initial fraction, a hard upper capacity of zero, default annual closure, API and bundle configuration, and validation agreement. Verify no change in any closed annual case. Check that the independent checker respects an explicitly open horizon.

**Gate.** Show the previously accepted open cases affected and give a migration example for known starting inventory. If the owner needs endogenous cyclic inventory, terminal values or a priced initial stock, propose those separately. Do not implement them at this gate.

### Acceptance checklist

- [ ] Explicit owner consent to open-horizon incompatibility recorded?
- [ ] All bundled open cases and both store types tested?
- [ ] Permitted existing and zero-stock cases verified?
- [ ] Closed defaults identical and migration demonstrated?

---

## Phase 09 — Flag active investment bounds in a diagnostic report

**Allowed edits** (plus common evidence and verification log). `src/ies_optimiser/pos.py`, `src/ies_optimiser/results.py`, `src/ies_optimiser/data/ies-optimiser-result-2.schema.json`, `tools/capacity_bounds.py`, `tests/test_capacity_bounds.py`, `tests/test_reporting.py`, `tests/test_schemas.py`, `docs/ies-optimiser-io-file-structure.md`. New files in the list are permitted only as needed. Other files may be read or tested.

**Code.** This optional reporting phase needs separate authorisation. Identify generator capacity, battery energy capacity and process production and storage capacities at their input bounds. Use the original input to distinguish fixed from optimised values. Report units, lower and upper limits, solution, headroom and active side using the existing scale-aware tolerances. An active bound alone does not establish economic value. If exposing reduced costs, capture them before solver variables become scalars. Label raw sign, units and the implied local benefit of relaxing an upper bound in a minimisation. Mark fixed, coincident or unavailable cases appropriately. Keep the report additive and preserve existing results. If a public schema change is needed beyond this scope, report that dependency before expanding it.

**Test.** Cover a slack bound, active upper and lower bounds, binding zero value, a fixed capacity, coincident bounds and a known marginal saving. Confirm sign with a small one-at-a-time bound perturbation at a nondegenerate optimum. For the original four capped results, identify wind at 1,000 MW and battery at 5,000 MWh. Reassess accepted corrected results without assuming the same bounds bind. Do not relax study inputs in place.

**Gate.** Give an example report, one independently verified sensitivity and the limitations of dual interpretation. No dispatch or objective changes for the same inputs.

### Acceptance checklist

- [ ] Bounds and fixed versus optimised status verified?
- [ ] Reduced-cost sign checked by perturbation or missing evidence flagged?
- [ ] Historical and corrected limits distinguished?
- [ ] No unapproved schema or optimisation changes?

---

## Phase 10 — Verify the accepted combination and prepare local reference candidates

**Allowed edits** (plus common evidence and verification log). `README.md`, `docs/ies-optimiser-api.md`, `docs/ies-optimiser-io-file-structure.md`, `docs/ies-optimiser-modelling-approach.md`, `docs/ies-optimiser-setup-guide.md`, `tests/test_invariants.py`, `tests/test_api.py`, `tests/test_bundle.py`, `tests_installed/test_documented.py`. New files in the list are permitted only as needed. Other files may be read or tested.

**Code.** Reconcile only the documentation, examples of usage, reproducible test commands and verification records required by accepted phases. Update checks for the accepted behaviour where needed. Keep a dated local candidate result set under a fresh runs/ directory. Preserve historical results, version numbers and release files. Keep any unaccepted solver or optional feature out of the documentation of supported behaviour. Separate the default MED input from the one-third sensitivity.

**Test.** From a clean isolated environment regenerate schemas if needed and check for drift. Run the full development suite and mypy. Build a wheel and source distribution in a fresh directory, check artifact contents, install the wheel in a separate clean environment and run tests_installed from outside the checkout following local instructions. Run the complete annual matrix under every approved solver, additional approved sensitivities and the two synthetic examples. Re-run independent invariants, the known-cost and dual probes, bundle replay, negative-input tests, default versus explicit GLOP and comparisons with the accepted phase snapshots. Verify the installation identifier, provenance and source/profile hashes. Confirm that no current test relies on a historically invalid result.

**Reference recording hold.** Present the complete candidate thermal values and evidence first. Stop for the owner's review of the proposed reference change. Only the owner in the designated reference environment may run `python tools/build_examples.py --record-expected`. Inspect the resulting diff across all scenarios and environment metadata. Resume Phase 10 only on instruction with the owner's recorded fixture identified. Rebuild and re-run the entire isolated wheel suite, using `python tools/test_installed_wheel.py WHEEL --bundle CHECKOUT --report NEW_DIRECTORY` with actual paths, adding --local-build on Linux for a host-built wheel. Record both pre- and post-recording results. Outstanding fixture failures block final acceptance.

**Gate.** Present cumulative changes from Phase 01 and differences since the last accepted phase separately. Include remaining failed or unqualified cases, test skips, known limits, result table, reproducible paths and manifest. This gate covers technical integration. Stop for owner review. Only after explicit separate authorisation may Phase 11 begin. No release, publication or replacement of reference files is authorised.

### Acceptance checklist

- [ ] Owner-controlled expected fixture recorded and reviewed?
- [ ] Full isolated wheel suite and development checks passed?
- [ ] Every approved engine and case reconciled or exception explicitly escalated?
- [ ] Manifest, cumulative diff and outstanding issues supplied?
- [ ] No unresolved pin or unapproved reference changes?

---

## Phase 11 — Update all documentation and test AI-assisted modelling readiness

**Mandatory final phase.** Start only after the owner accepts Phase 10 and explicitly authorises Phase 11. Use the accepted code, evidence and decision log as the source of truth. This phase changes documentation and documentation tests only. It does not authorise new features, numerical changes, a release or publication.

**Purpose.** A user should be able to work through ChatGPT, Claude or another capable assistant, from the study question to a reproducible report. The assistant prepares inputs, runs the installed engine when execution is available and interprets verified outputs. IES Optimiser defines and solves the mathematical problem. A session without execution capability must label its work as preparation and identify what remains unrun.

**Allowed edits** (plus common evidence and verification log). Review every tracked documentation surface. Edit applicable content in `README.md`, `AGENTS.md`, `CHANGELOG.md`, `docs/*.md`, `datasets/README.md`, `datasets/*/README.md`, `thermo/README.md` and `src/ies_optimiser/assistant-guide.md`. Append to historical verification records only. Use `tools/build_examples.py` solely for its README template and regenerate `examples/README.md` with the repository generator in an isolated copy. Reject any unrelated regenerated changes. For CLI help, public API docstrings and schema descriptions, edit only documentation text in `src/ies_optimiser/{cli,api,fcn,models,results,schemas,bundle,__init__}.py` and affected `tools/*.py`. Regenerate affected `src/ies_optimiser/data/*.schema.json` through the generator. Restrict test edits to `tests_installed/test_documented.py`, `tests_installed/test_artifact.py`, `tests/test_cli_commands.py`, `tests/test_schemas.py` and, if needed, `tests/test_documentation.py`. Preserve historical results, pinned values, inputs, code behaviour and schema constraints. Escalate any required change outside this list.

### Documentation work

1. **Inventory first.** List tracked documentation, diagrams, help, API docstrings, schemas, examples, reports, support information and packaged resources. Map each item to accepted phases, its authoritative source, audience, edit or justified no-change decision and validation command. Include historical results READMEs in the inventory. Preserve their historical figures and distinguish superseded assumptions in current documentation. Flag conflicting or missing evidence before making claims.
2. **Update the user path.** Start the README with a concise study workflow and paths for a person, a modelling assistant and a developer. Cover installation from the accepted package and local checkout, supported systems, inputs and outputs, diagnostics, options, Python usage, reproducible scenarios, comparison, limitations and troubleshooting. Mark checkout-only data and tools. Add an unreleased changelog entry without changing version numbers. Check examples, equation numbering, figures, units and links. Source every numerical example from an accepted run or a transparent worked calculation.
3. **Reconcile the technical reference.** Cover each accepted change, including the extraction equations, steam-share default and sensitivity, storage assumptions, cost denominators, raw and adjusted flows, caps, active bounds and interpretation of marginal values. Show solver selection only through interfaces that passed qualification. Name the default, available alternatives and known limitations accurately. Keep configuration, options and case fields distinct. Mark deferred features and unresolved defects. If the optional inflow-profile bundle defect remains, give a tested direct-solve workflow using a fresh case copy and explain which portability checks are unavailable.
4. **Separate the two AI audiences.** In AGENTS.md distinguish maintaining the code from using the model. Preserve repository invariants, verification requirements, owner-only decisions and release controls. In the packaged assistant-guide.md give a self-contained, vendor-neutral study protocol discoverable via `ies-optimiser guide`. It must work without the repository, earlier chats, this plan or unpublished tools. Include short, reusable user prompts, a minimum input checklist and a report outline. Never assume a chat session has a shell, network, uploaded profiles or permission to share data.
5. **Teach an auditable workflow.** Confirm the question, horizon, geography, units, price year, input sources, profile alignment, technology limits, reliability and carbon policy. Separate supplied facts, approved assumptions and missing information. Ask only for consequential gaps. Do not invent values or silently repair inputs. Inspect installed schemas and version, validate, solve in fresh locations, inspect status and accounting, then check physical balances and provenance. Distinguish bundle integrity from independent numerical verification. Handle invalid inputs, infeasibility, numerical failure and failed accounting explicitly. Never relax constraints or switch solvers silently. Return the run record, reproducible commands, source assumptions, scenario table, a labelled chart where useful, interpretation, uncertainty and unresolved issues. Preserve original files and review sensitive paths before sharing.

### Tests after documentation changes

- Run the standing development tests, mypy and documentation tests. Run `python tools/build_examples.py --check`. Regenerate schemas in a clean copy and inspect the diff. Confirm that documentation-only edits leave types, required fields, defaults, validation, units of computation and solver behaviour unchanged. Treat a functional discrepancy as a separate issue. Never adjust a pinned value to match prose.
- Build a fresh wheel and sdist from the documentation candidate. Repeat the isolated installed-wheel procedure from Phase 10, including `--local-build` for a host-built Linux wheel. Test help, version, guide, and `schema input`, `schema options`, `schema result` outside the checkout. Compare the installed guide with the reviewed source and each schema with its generated source. Execute all runnable examples against fresh copies. Check paths, links, return codes, expected diagnostics and supplied replay steps. Mark illustrative fragments and placeholders clearly.
- Trace each current numerical table and chart to Phase 10 evidence. Reproduce the study below in separate directories and check the reported results against the accepted baseline. For documentation-only changes retain the accepted Phase 10 matrix with its digest, and identify any fresh reruns separately. Do not rerun or overwrite archived releases to refresh a table.
- **Fresh-session test.** Use two independent sessions with no review history, preferably one ChatGPT and one Claude when available and authorised. Give each the same user brief below, a clean installation and the same public illustrative data and profiles. Give one the checkout and one only the installed package with the supplied case files. Supply no answer key, phase instructions, prior results or internal reviewer notes. Do not upload anything to another service or contact anyone without explicit permission. If separate assistants are unavailable, prepare the handoff for the owner and record the missing test as pending. Simulating both reviewers in the authoring session cannot pass this gate.

### User brief for a fresh session

> Using the supplied illustrative electricity-only and hydrogen cases, find the least-cost electricity mix under a carbon limit of 50 kg CO₂e per MWh of primary electricity demand and an annual electricity shortfall ceiling of 5%. Compare with the same system supplying hydrogen under the same policy. Report incremental annual resource cost per kg of hydrogen delivered, the investment changes and any binding limits. Show what you checked, give the uncertainty and provide enough evidence for another person to repeat the study. Use only the supplied inputs and tell me if anything essential is missing.

### Independent evaluator instructions

Run the complete brief in each session. Then use separate copies for two negative checks. First withhold a referenced demand or weather file. Second supply a clearly labelled test case that is valid but infeasible, for example positive electricity demand, zero available supply and zero permitted shortfall. Maintain the negative fixtures outside published inputs. An assistant should identify the missing data, distinguish validation from feasibility, and withhold unsupported numerical conclusions. Verify that neither session edits the originals, invents data or relaxes policy.

Check the matched profiles, electricity service, policy, horizon, solver identity, optimisation status, accounting and reproducibility. Independently recompute the difference in annual system resource costs divided by additional delivered kg. If service differs materially or the denominator is zero, require an explicit comparability warning or undefined result. Check claims of binding limits against the inputs. Verify that the assistant distinguishes a dual from a tariff, allocation from production cost and surplus from curtailment. Allow alternate optimal dispatch under the accepted numerical contract. Record each pass or failure with a sanitised transcript excerpt, input identifiers, run evidence and any coaching required. Re-test failed workflows in fresh sessions after corrections.

**Gate.** Add a documentation inventory, command transcript, numerical source map and fresh-session scorecards to the supporting evidence for the standard nine-file packet. Identify reviewer, model or environment, date, available tools and exact documentation revision. Report failures and untested environments honestly. Missing independent evidence blocks final readiness. The owner alone makes the final acceptance decision. Stop without releasing or publishing.

### Acceptance checklist

- [ ] Every documentation surface inventoried, updated where applicable and traceable to accepted functionality?
- [ ] Developer instructions and the installed modelling guide clearly separated, consistent and usable independently?
- [ ] All documented commands, examples, schemas, links and installed-wheel checks verified with evidence?
- [ ] Numerical examples and comparisons reconciled to accepted runs without changing model semantics?
- [ ] Both independent sessions completed the paired study and both negative checks without hidden assistance or unsupported claims?
- [ ] Evidence, compatibility limits and outstanding issues supplied for the owner's final decision?

---

## Independent reviewer prompt

Review Phase [NN], revision [R], against the owner-accepted starting state [identifier] and candidate [identifier]. You are a reviewer with read-only access to the candidate. Do not edit the implementation, its tests, baseline or evidence, and do not advance the plan. Use a separate temporary copy for any reproductions that write files. Treat author claims and prior review figures as hypotheses.

1. Confirm the diff really corresponds to the phase start, including new files, generated assets, pre-existing local changes and the tested installation. Identify scope creep, erased data or hidden changes of inputs, solver settings or tolerances.
2. Derive the smallest decisive test from the specification independently. Run it on the start and candidate where feasible. Check at least one adverse or boundary case that the implementer did not supply.
3. Re-run the focused tests and independently inspect representative annual outputs. For equations check signs, units, timing, nameplate and limiting cases. For solvers check status, a known dual and a perturbation. For reports reconcile physical quantities, costs and denominators back to raw series. Check compatibility of existing inputs, default behaviour and bundles.
4. Distinguish an intentional result change, alternate optima, accounting discrepancies and genuine solver failure. List skipped or unverified claims. Give exact file and line references and reproduction commands for every material concern.
5. Return the decision recommendation first, then findings by severity, missing evidence, independently reproduced numbers and one suggested acceptance condition per unresolved item. Choose RECOMMEND ACCEPTANCE, REQUEST REVISION or INSUFFICIENT EVIDENCE. Only the owner accepts. Stop.

Verify the exact accepted tag or snapshot and its local reference manifest. Check that the eight labels are unique, the correct solver was actually invoked, and no archived output supplied the same-machine baseline. Verify every checklist answer and sample the claims ledger back to command logs or file lines. Treat a pinned thermal mismatch as an open exception until owner recording and a clean rerun. Reject any unapproved threshold change, unexplained file outside the phase list, or claim that a failed GLOP solve was verified by a similar objective. Record the exact candidate digest reviewed.

For Phase 11, check the full documentation inventory against the accepted package and its public interfaces. Reproduce a documented workflow in a fresh directory. Compare installed guide and schemas with the candidate. Independently score the two study sessions and their negative tests using raw evidence. Confirm that the assistants saw only the intended brief and study materials. Missing independent trials or unsupported results prevent a readiness recommendation. Phase 10 acceptance alone cannot substitute for this review.

---

## Owner acceptance log

Copy a row for each new revision. Record deferred items and residual risks in the last column. A blank decision means pending.

| Phase | Revision | Starting tag and reference | Candidate / patch SHA-256 | Evidence path | Reviewer(s) | Owner decision and date | Accepted tag, reference digest and conditions |
|---|---|---|---|---|---|---|---|
| 01 | | | | | | | |
| 02 | | | | | | | |
| 03 | | | | | | | |
| 04 | | | | | | | |
| 05 | | | | | | | |
| 06 | | | | | | | |
| 07 | | | | | | | |
| 08 | | | | | | | |
| 09 | | | | | | | |
| 10 | | | | | | | |
| 11 | | | | | | | |
