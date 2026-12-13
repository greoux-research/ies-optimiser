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
