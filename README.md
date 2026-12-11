# PromptEvolvingALM

A minimal reporting snapshot of research on evolving task instructions for audio-language models.

## Research purpose

The project studies how prompt evolution changes audio question-answering performance, and how outcomes vary with the initial prompt set, random seed, optimization method, and target backbone. Audio provides the evidence; the question and answer options are separate text inputs.

## Current scope

- **MMAR:** an experimental design spanning four backbones (Qwen2-Audio, Qwen2.5-Omni, AF3, SALMONN), eight initial prompt sets, four methods, and five seeds: 640 logical cells. This describes the design, not a claim that all cells have completed or passed audit.
- **Methods:** EvoPrompt-style genetic search, OPRO, GEPA, and `minimal_pb`, a deliberately limited Promptbreeder-inspired implementation. Their distinct initialization and search procedures are retained.
- **Development protocol:** fixed, disjoint search32 and selection32 roles. Selection is used adaptively and is **not** an untouched final test set. A separate 936-item MMAR evaluation is tracked independently.
- **Budget control:** 2,048 additional target evaluations after the initial representative, stopping at native iteration boundaries. Initialization and later observation costs are accounted for separately; final selection and actual boundary overshoot remain visible. Checkpoints record the first normal boundary reaching 0/512/1024/2048 and the final representative.
- **Proposal policy:** request small, general edits with a 40-word task-instruction limit and the MMAR option-verbatim output sentence. These are requests and diagnostics, not response truncation or rejection filters. Promptbreeder mutation-prompt requests remain distinct from task-instruction requests.
- **MMAU-Pro:** a separate data and interface-validation track; it is not an additional completed benchmark result in this snapshot.

## Included code

These four files are **verbatim excerpts of the managed research source**, selected to show core controls rather than package the full project.

| File | Responsibility |
| --- | --- |
| `src/boundary_budget.py` | Normal-boundary termination, cost coordinates, stagnation/proposal-limit failures, and final-representative recording. |
| `src/shared_development_policy.py` | Fixed development-manifest integrity and cross-role ID/group/audio-hash isolation checks. |
| `src/proposal_policy.py` | Method-specific edit requests, diagnostics, and preservation of raw generated responses. |
| `src/request_kinds.py` | Explicit method/request-kind classification, including PB task versus mutation-prompt boundaries. |

The source location within the research project is `src/adopted_runtime/code/src/alm_prompt_evolution/`. Native engines, model adapters, serving transports, call journals, checkpoint capture, and benchmark loaders are intentionally omitted. Consequently, these excerpts are **not a standalone runnable package**; imports such as `run_support`, `call_journal`, `mmau_closed`, and upstream engine modules require the full research environment. The shown boundary controller is specific to the approved protocol version, not a general-purpose budget library.

## Reporting boundaries

This repository contains no benchmark data, model weights, generated prompts, experiment results, credentials, environment files, logs, runtime images, or deployment information. It does not report performance gains or turn validation calls into research results. Full runs and results require separate provenance and completion audits.

The `.gitignore` uses an explicit allowlist to keep this reporting repository small. This snapshot adds no experiment-submission or server-control scripts.
