# AGENTS.md

## Assessment requests

Only the user starts an assessment, even in a harness that can load skills automatically.

- `repo-disclosure` decides whether a provider may receive repository data.
- `agent-permissions` checks what a local, CI, or cloud agent can read, run, or send.

For an assessment request in prose, [install the requested skill](README.md#install) if missing, then ask the user to [invoke it explicitly](README.md#run-an-assessment). Wait for invocation before scanning. For disclosure, the session and all workers must use an approved provider distinct from the one under review.

## Editing guidance

- Preserve explicit invocation in each skill's `SKILL.md` and `agents/openai.yaml`.
- For `agent-permissions`, use the [target map](agent-permissions/SKILL.md#assessment-target) for harness-specific changes. `controls.md`, `checklist.md`, and `secret-scan.md` apply to every permissions assessment.
- For harness behaviour, cite a primary source or mark the claim `[UNVERIFIED]`. Start each target reference with `Verified against:`, the ISO date, and the product version where available.
- When changing `Data classes` or `Reach` in [repo-disclosure](repo-disclosure/SKILL.md), update the [worker briefs](repo-disclosure/references/subagent-briefs.md) in the same commit. Workers receive standalone prompts.
- Preserve [research snapshots](research/README.md) as recorded. Apply corrections to the maintained skill, reference, or README.

## Before committing

Users paste these examples into security settings. Verify changed keys and their scope against the cited sources. From the repo root with Node on PATH, run `uv run --with pyyaml python -X utf8 scripts/validate.py` and require zero failures.
