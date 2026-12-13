
I would use the AI assistants in **two distinct roles** throughout the project, separating implementation from independent verification.

## 1. Assign clear responsibilities

| Participant | Responsibility |
|---|---|
| **You** | Project owner, scientific direction, decisions and final acceptance |
| **Claude Sonnet or ChatGPT Sol** | Implementation, coding, testing and preparation of evidence |
| **ChatGPT (this conversation)** | Independent technical and mathematical review |
| **Leo** | Second independent review, counter-expertise and numerical verification |

Ideally, the assistant implementing a phase should not be responsible for independently approving its work.

## 2. Prepare your local working environment

Keep the following separately on your computer:

- Your original, unchanged repository.
- A local working copy of IES Optimiser under Git version control.
- The extracted v2.3 instruction package.
- A directory containing the evidence from each phase.

Give the coding assistant access to the working copy and the instructions.

## 3. Start with Phase 01

Open a dedicated coding session in Claude Sonnet or ChatGPT Sol.

Attach **only `Phase-01.md`** and provide the following initial instruction.

> You are the coding assistant responsible for implementing a controlled, phased improvement of IES Optimiser.
>
> IES Optimiser must remain a simple, transparent, open-source, continuous linear optimisation tool for integrated energy system modelling.
>
> Work exclusively on the local copy of the repository provided to you.
>
> I authorise Phase 01 only. Read and follow the attached Phase-01.md instructions in full.
>
> Before making any changes, inspect the repository, confirm the starting state, explain your understanding of the task and identify the files you intend to modify.
>
> Proceed with the authorised implementation and testing. Prepare the complete evidence packet required by the instructions.
>
> Do not undertake unrelated improvements, modify mathematical assumptions, weaken tests, commit changes, push to GitHub or initiate another phase.
>
> When finished, stop. I will arrange an independent review before accepting your work.

Let the assistant complete its work autonomously within these boundaries.

## 4. Conduct the independent review

Once the coding assistant finishes, bring the following back to me:

- The relevant phase instructions.
- The coding assistant's final report.
- The complete evidence packet.
- The code changes, preferably as a Git patch.
- The updated source files where necessary.

You can simply write:

> Please conduct an independent review of the implementation of Phase 01 against the attached instructions. Verify the code, mathematical correctness, test coverage, numerical evidence and compliance with the original philosophy of IES Optimiser. Identify any deviations, unsupported claims or outstanding issues. Recommend acceptance, revision or rejection. Do not modify the code.

Give Leo the same material independently, preferably before sharing my conclusions with him.

This reduces the risk of one review influencing the other.

## 5. Decide whether to accept the phase

There are three possible outcomes.

| Outcome | Action |
|---|---|
| **Accepted** | Commit and tag the accepted phase locally |
| **Revision required** | Return the findings to the coding assistant and repeat the tests |
| **Rejected** | Preserve the evidence and return to the last accepted state |

For revisions, use the same coding session and a message such as:

> Phase 01 has undergone independent review. Please address the attached findings within the existing Phase 01 scope. Repeat all necessary tests and provide a revised evidence packet. Do not proceed to Phase 02.

Once satisfied, personally commit and tag the accepted version.

For example, after staging only the reviewed files:

```bash
git commit -m "Phase 01: strengthen independent verification"
git tag -a ies-review-p01-r1 -m "Phase 01 independently reviewed and accepted"
```

## 6. Move to the next phase

I recommend **a fresh coding session for each new phase**, supplying:

- The next standalone phase instruction file.
- The accepted Git tag.
- The previous accepted numerical reference.
- Any decisions relevant to the new phase.

This limits context accumulation and reduces the likelihood of an assistant carrying forward obsolete assumptions.

For Phase 02, for example:

> Phase 01 has been independently reviewed and accepted. The accepted baseline is Git tag ies-review-p01-r1.
>
> I now authorise Phase 02 only, following the attached Phase-02.md instructions.
>
> GLOP remains the default. CLP is the alternative candidate. PDLP is restricted to diagnostic probes. The approved cross-solver objective tolerance is 1e-8 relative. Existing regression and physical feasibility tolerances remain unchanged.
>
> Complete the implementation, testing and evidence preparation, then stop for independent review.

## 7. Recommended overall workflow

```mermaid
flowchart TD
    A[You authorise one phase] --> B[Coding assistant]
    B --> C[Implementation and testing]
    C --> D[Evidence packet]
    D --> E[ChatGPT independent review]
    D --> F[Leo independent review]
    E --> G[Your assessment]
    F --> G
    G --> H{Accept?}
    H -->|Revision required| B
    H -->|Reject| I[Return to accepted baseline]
    H -->|Yes| J[Local Git commit and tag]
    J --> K[Authorise next phase]
```

## 8. Once development is complete

The role of the AI assistant changes substantially. It becomes your **energy system modelling environment**.

You should be able to give it natural-language instructions such as:

> Using IES Optimiser, investigate the least-cost electricity system for an island with an annual electricity demand of 5.69 TWh. Compare carbon intensity constraints of 200, 100, 50 and 25 kg CO₂/MWh. Investigate the value of introducing hydrogen production and seawater desalination. Identify binding investment constraints, verify all results and prepare a comparative technical report with charts.

The assistant should then manage input preparation, validation, execution, scenario comparisons, results interpretation and reporting, asking you only for missing data or consequential modelling decisions.

That is precisely what Phase 11 is intended to establish.

---

**My practical recommendation:** use one AI assistant as your software engineer, two independent AI assistants as your technical reviewers, and retain scientific and managerial control yourself. Once the tool is ready, use the AI assistant as your modelling analyst, with IES Optimiser remaining the authoritative numerical engine.
