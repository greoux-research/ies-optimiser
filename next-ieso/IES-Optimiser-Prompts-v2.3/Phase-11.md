# IES Optimiser | Phase 11 only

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
