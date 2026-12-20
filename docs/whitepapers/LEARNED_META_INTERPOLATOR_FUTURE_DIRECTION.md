# Future Direction: ATS-Guided Learned Meta-Interpolation

**Status:** Research concept; not implemented, validated, adopted, or approved for hardware use \
**Relationship to the current campaign:** Proposed follow-on work after the present ATS, TCI, and
semantic-cache publication set is frozen \
**Authority boundary:** A learned result would remain advisory unless it passed deterministic
mechanical validation and an explicitly authorized deployment qualification process

## 1. Motivation

The ATS-over-TCI campaign identified an operational acceptance problem rather than a simple runtime
speed problem. TCI estimates boundary derivatives from incoming command messages and uses those
estimates to construct quintic motion segments. Under the retained software profile, small
inconsistencies in the estimated boundary derivatives could receive approximately `10^5`
reconstruction gain in the dominant boundary-velocity channel. The trajectory validator could then
reject an otherwise modest command stream.

The campaign evaluated committed end-point projection (CEP) as a bounded correction. CEP preserved
commanded positions and committed starting derivatives while adjusting ending velocity and
acceleration estimates. The frozen replay showed that CEP did not meet its preregistered
effectiveness targets, so it was rejected.

That negative result suggests that the problem may be architectural. Rather than continuing to add
corrections around one quintic reconstruction path, a follow-on study could compare several simpler
and differently structured interpolation methods. ATS could then use the combined evidence to train
and challenge a learned system that selects or synthesizes the most appropriate solution for each
operating condition.

## 2. Candidate Deterministic Teachers

The first stage would implement several independently attributable interpolation strategies. Each
strategy would receive the same command history and produce a candidate motion segment under the
same units, timing assumptions, limits, and evidence identity.

| Candidate | Intended contribution | Important tradeoff |
| --- | --- | --- |
| Existing quintic TCI | Preserves the current position, velocity, and acceleration continuity model and supplies the comparison baseline. | Sensitive to estimated boundary derivatives under short intervals. |
| Linear interpolation | Eliminates derivative estimation and high-order reconstruction. | Position can remain continuous while velocity changes abruptly at segment boundaries. |
| Cubic Hermite interpolation | Uses position and velocity but does not require boundary acceleration. | Reduces one estimated derivative layer, but acceleration can be discontinuous. |
| Jerk-limited S-curve generation | Builds motion from explicit velocity, acceleration, and jerk limits. | Requires a different planning formulation and careful handling of short or infeasible moves. |
| Constrained cubic spline or B-spline | Uses lower-order, locally supported pieces while retaining useful smoothness. | Causal online fitting and bounded execution cost require separate qualification. |
| Kalman-filtered derivative estimation | Retains a classical interpolator while replacing raw finite-difference estimates with a timestamp-aware state estimate. | Filter delay, process assumptions, initialization, and covariance tuning become part of the contract. |

Additional candidates could be admitted later, but the initial comparison should remain small enough
to preserve independent attribution and understandable failure analysis.

## 3. ATS as a Comparative Evidence Generator

ATS would operate each teacher over an identical, versioned corpus containing:

- ordinary command streams;
- short-interval and numerical-boundary cases;
- timing jitter, message reordering, stale messages, and bounded catch-up;
- state transitions, Hold and recovery behavior, and cleanup;
- seeded defects and matched controls;
- configurations near position, velocity, acceleration, and jerk limits; and
- held-out and out-of-distribution scenarios not used during training.

Every candidate output would be evaluated by deterministic oracles before it could become training
evidence. At minimum, the evidence would retain:

1. request, implementation, executable, profile, schema, and corpus identities;
2. admission or refusal outcome and exact reason;
3. position, velocity, acceleration, jerk, and continuity checks;
4. state-machine and cleanup results;
5. execution-time measurements under the qualified software profile;
6. comparison with the current TCI baseline; and
7. whether the scenario belongs to training, validation, frozen test, or adversarial holdout data.

A candidate would not be considered superior merely because it accepted more commands. Feasibility
and safety constraints would take precedence over acceptance, smoothness, and computational cost.

## 4. Learned Selector Before Learned Trajectory Generation

The safest first learned system would be a **selector**, or gating model, rather than a model that
directly invents actuator trajectories. Given a bounded representation of recent command history and
current controller state, the selector would predict which deterministic teacher is most likely to
produce the best valid candidate.

The selected teacher would still generate the trajectory. The deterministic validator would still
decide whether the result is admissible. If the model abstained, selected an invalid candidate, or
encountered an out-of-distribution input, the system would fall back to a specified conservative
teacher or refuse the command explicitly.

This stage would test whether different regions of the operating envelope genuinely favor different
interpolation methods. It would also produce an interpretable map of where each method succeeds,
fails, or becomes expensive.

## 5. Distillation into a Learned Meta-Interpolator

If the selector demonstrated a repeatable advantage, a later experiment could train a single learned
meta-interpolator from the validated outputs of the deterministic teachers. The training target could
be one of the following:

- the identity of the best teacher;
- bounded interpolation parameters for a selected deterministic family;
- a sampled reference trajectory subsequently fitted by a deterministic representation; or
- a direct candidate trajectory that remains subject to complete deterministic validation.

The model could therefore learn from different teachers in different parts of the operating
envelope. Linear or cubic solutions might dominate sparse or poorly conditioned inputs. A Kalman
state estimate might improve noisy or irregular timing. A jerk-limited planner might dominate near
dynamic limits. Quintic interpolation might remain appropriate where its boundary estimates are
well-conditioned.

Distillation would be treated as a new hypothesis, not as a foregone replacement for TCI. A simpler
classical method could ultimately outperform the learned system and would remain a successful
research result.

## 6. Closed-Loop ATS Refinement

ATS could challenge each learned checkpoint and feed newly discovered counterexamples into a later
training generation. This would create a bounded scientific feedback loop:

1. generate or select candidate scenarios;
2. run all deterministic teachers and the learned candidate;
3. evaluate every output with mechanical oracles;
4. identify disagreements, refusals, unsafe proposals, and weakly covered regions;
5. retain the counterexamples with immutable identities;
6. revise the dataset or model under a new version; and
7. evaluate the revision against untouched frozen and adversarial holdouts.

This process should never revise thresholds or test partitions after seeing a final result. Training
generations, frozen evaluations, and accepted findings must remain separately identified.

## 7. Deterministic Authority and Deployment Boundary

The learned model would not own mechanical truth. At every research stage:

- deterministic checks would enforce position, velocity, acceleration, jerk, timing, state, and
  continuity contracts;
- the learned model could propose or select but could not waive a failed check;
- out-of-distribution detection and explicit abstention would be required;
- a deterministic fallback or explicit refusal would remain available;
- training and evaluation evidence would be separated;
- no result would imply hard-real-time, hardware, or safety qualification; and
- hardware execution would require a later, separately authorized simulation, hardware-in-the-loop,
  and deployment qualification program.

The initial study should remain entirely within isolated software fixtures and virtual-time or
otherwise qualified test environments.

## 8. Research Questions

The follow-on campaign should answer questions that can be falsified:

1. Does a lower-order deterministic interpolator reduce validator over-refusal without introducing
   unacceptable discontinuity or limit violations?
2. Does timestamp-aware Kalman estimation improve the accepted operating envelope relative to raw
   finite-difference derivatives?
3. Are there stable regions in which different teachers are consistently superior?
4. Can a learned selector outperform the best single teacher on frozen holdout data while retaining
   deterministic validation and fallback?
5. Can a distilled model preserve that advantage on adversarial and out-of-distribution inputs?
6. Does the learned system add enough computational or evidentiary complexity to outweigh its
   measured benefit?

## 9. Suggested Evaluation Measures

The campaign should preregister at least:

- accepted valid commands and refused valid commands;
- acceptance of seeded-invalid controls;
- position, velocity, acceleration, jerk, and continuity violations;
- recovery, state-transition, and cleanup behavior;
- execution-time distribution and deadline headroom;
- teacher-selection accuracy and regret relative to the best valid teacher;
- abstention and fallback frequency;
- performance on frozen and out-of-distribution holdouts; and
- model, dataset, oracle, executable, profile, and result identities.

Success should require improvement over the strongest deterministic baseline, not merely improvement
over the current quintic implementation.

## 10. Proposed Relationship to Hermes and Agent Workbench

Hermes running an appropriately capable model could coordinate the isolated research tasks through
Agent Workbench. Each teacher, corpus generation, selector, distillation experiment, and independent
review should remain a separate task with explicit paths, acceptance criteria, and retained evidence.

Hermes could use ATS to plan follow-up experiments and interpret failures, but it should not accept
its own findings, alter frozen evaluation criteria, or authorize deployment. Human review and
deterministic verification would remain the publication and integration gates.

## 11. Candidate Campaign-Paper Passage

> The rejected correction also suggests a broader refinement path. Future work could compare the
> current quintic reconstruction with simpler linear and cubic methods, explicit jerk-limited
> planning, constrained splines, and timestamp-aware Kalman derivative estimation. ATS could run
> each method over the same versioned scenarios and deterministic oracles, producing a comparative
> evidence corpus. A learned selector could then choose among validated deterministic candidates,
> with mechanical checks and a conservative fallback remaining authoritative. If that selector
> proved useful on frozen and out-of-distribution tests, a later study could distill the validated
> outputs into a learned meta-interpolator. This is a proposed research direction, not an adopted TCI
> design or a hardware-qualified control method.

## 12. Publication Decision Deferred

This concept should be reviewed during the campaign-paper edit. The final publication can include
the short passage above, a shorter version, or no learned-system proposal. Inclusion should depend on
whether the paper needs a concrete future direction and whether the distinction between demonstrated
results and speculative design work remains unmistakable.
