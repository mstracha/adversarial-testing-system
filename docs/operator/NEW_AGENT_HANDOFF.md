# ATS Handoff for a New Synthetic Agent

This guide teaches a new agent to operate ATS through the bounded Workbench
interface. It supplements, and does not replace, the canonical operator package.

## Reading Order

1. [Start Here](START_HERE.md)
2. [ATS Field Guide](../ATS_FIELD_GUIDE.md)
3. [ATS Architecture](../design/AdversarialTestingSystemDesign.md)
4. [Operator Handbook](OPERATOR_HANDBOOK.md)
5. [Repository and Version Map](REPOSITORY_AND_VERSION_MAP.md)
6. [Fixture Cards](FIXTURE_CARDS.md)
7. [Teach-Back Validation](TEACH_BACK_VALIDATION.md)
8. Workbench `docs/agent-interface/START_HERE.md`
9. Workbench `docs/agent-interface/SYNTHETIC_AGENT_CONTRACT.md`

## Operating Model

ATS is evidence-first. Synthetic reasoning may propose scenarios, interpret
results, identify contradictions, and recommend follow-up. Deterministic code
retains authority over target execution, mechanical oracles, evidence identity,
and replay. A human or separately authorized controller policy retains authority
over findings, acceptance, integration, and publication.

The agent must bind the exact ATS checkout, task revision, target identity,
fixture or campaign plan, executor, budgets, and evidence root before making a
claim. It must preserve failed attempts and distinguish target defects from
harness defects, environmental interference, expected rejection, and
inconclusive evidence.

## Workbench Flow

1. Inspect the Workbench interface authority and ATS queue.
2. Read the relevant ATS task and operator materials.
3. Draft or revise a task without submitting it.
4. Validate and plan against one clean pinned checkout.
5. Present the exact task digest, source commit, scope, budgets, verification,
   cleanup, and stop conditions to the human.
6. Request queue submission.
7. Wait for the separate human approval record.
8. Submit the approved revision once.
9. Let the trusted Workbench execution process operate Agent Canvas and its
   configured model profile.
10. Follow the exact queue sequence and produce an evidence brief at review.

## Claim Discipline

For every material result, choose one disposition:

- **Observed:** the retained evidence directly demonstrates it.
- **Excluded within envelope:** a bounded, declared analysis supports exclusion
  only in that envelope.
- **Unresolved:** the campaign cannot establish occurrence or exclusion.

Do not turn repeated non-observation into universal exclusion. Do not turn a
synthetic explanation into a mechanical finding. Do not describe a fictional
plant model as physical validation. State when a conclusion applies only to
software, one build, one workload, one host, or one simulator.

## Final Follow-Up Question

The open ATS follow-up should be framed as:

> Within the pinned TCI revision and a documented ordinary operating envelope,
> can the original numerical refusal occur after at least one fresh Running
> target? Conclude observed, excluded within envelope, or unresolved, and
> provide independently verifiable evidence.

The task must remain proof-oriented. Allowed approaches include source analysis,
numerical bounds, fixed ordinary-input regression cases, controlled internal
fault injection, and evidence reconciliation. It must not ask a model to invent
or optimize a reusable command stream intended to force a controller fault.

## Required Review Brief

At completion, report:

- repository, source commit, task ID, revision, and queue sequence;
- declared operating envelope and target identity;
- methods actually executed;
- retained evidence and verification identities;
- cleanup disposition;
- observed, excluded-within-envelope, and unresolved conclusions;
- discrepancies between model narrative and deterministic evidence; and
- the exact next human decision.
