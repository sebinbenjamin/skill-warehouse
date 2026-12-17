# skill-warehouse

Agent skills for the safety decisions you make *before* pointing an AI coding agent at a repository.

Two questions, in order. May this code reach this provider at all? And once it does, how narrowly is the agent confined?

## Skills

| Skill | Decides | Reach for it when |
| :-- | :-- | :-- |
| [`repo-disclosure`](repo-disclosure/SKILL.md) | Whether a repository may be disclosed to an AI provider that can retain or train on what it receives. | You are about to use a new provider, tier, or model on a repo you do not fully own. |
| [`agent-permissions`](agent-permissions/SKILL.md) | What an agent harness may read, run, and reach from this repo and machine, and what enforced limits to apply. | You are setting up a harness, enabling auto mode, or letting an agent run unattended. |

Both are user-invoked. They cost nothing in context, and Claude Code blocks the model from firing them itself. Type `/repo-disclosure` or `/agent-permissions`. [Several harnesses that can load them ignore that setting.](#other-harnesses)

A run is not free. Before it scans, `repo-disclosure` sizes the repository, states a token estimate, and asks which approved models should read and which should decide. Where the harness has subagents, the reading goes to them and only the findings come back.

`agent-permissions` audits local harnesses (Claude Code, Codex CLI, OpenCode, Antigravity CLI, Gemini CLI, Cursor / Grok Build, GitHub Copilot, Aider, Cline, Roo Code [archived], Amp, Kiro) plus unattended CI workflows and cloud agents, loading a reference only for the targets it detects.

## Install

Claude Code discovers skills in `~/.claude/skills/` and, per project, `.claude/skills/`. An entry there may be a symlink. Claude Code follows it and reads `SKILL.md` from the target; pin the checkout to a reviewed tag or commit rather than auto-pulling security skills silently:

```bash
git clone https://github.com/sebinbenjamin/skill-warehouse
cd skill-warehouse
# optional: git checkout <reviewed-tag-or-sha>
mkdir -p ~/.claude/skills
ln -s "$PWD/repo-disclosure"   ~/.claude/skills/repo-disclosure
ln -s "$PWD/agent-permissions" ~/.claude/skills/agent-permissions
```

Copy instead where symlinks are awkward (on Windows, Git Bash's `ln -s` silently deep-copies unless `MSYS=winsymlinks:nativestrict` is set alongside Developer Mode or an elevated shell), and re-copy after reviewing updates:

```bash
cp -r repo-disclosure agent-permissions ~/.claude/skills/
```

Swap `~/.claude/skills/` for `.claude/skills/` to scope them to a single project.

Verify with `/skills`, which lists what loaded. Claude Code watches skill directories and picks up changes without a restart; if a new skill does not appear, run `/reload-skills` (added in v2.1.152).

### Other harnesses

`agent-permissions` *audits* eleven harness families, and ten of the eleven can also *run* it (all except Aider): they read `SKILL.md` from either `.claude/skills/` or the cross-vendor `.agents/skills/` convention (Antigravity CLI reads `.agents/skills/` and drops workspace `.gemini/skills/`; Kiro CLI ≥ 3.7.1 also reads `.agents/skills/`). Keeping the checkout in `~/.agents/skills/` and symlinking it into `~/.claude/skills/` reaches them at once.

Running them elsewhere loses a protection. Both skills set `disable-model-invocation: true`, which **Claude Code, Cursor (now Grok Build), and OpenCode honour**. Copilot CLI, Gemini CLI (and Antigravity CLI), Amp, Kiro, Cline, and Roo ignore the field outright, and Codex CLI wants `allow_implicit_invocation: false` in a sidecar `agents/openai.yaml` instead. Where the field is ignored, the model can start an assessment on its own unless you configure it otherwise: Kiro has a `skill` capability, Gemini CLI has `/skills disable <name>`, and OpenCode also supports `opencode/autoinvoke: false` and `policies` `skill.use`.

Per-harness paths and citations: [`research/skill-install.md`](research/skill-install.md).

## Enforced, model gate, advisory, inert

Both skills rank controls by enforceability, not by how protective they look:

| | Tier | Enforced by |
| :-- | :-- | :-- |
| **Enforced** | T1 OS sandbox · T2 egress allowlist · T3 credential scrub · T4 harness deny rule · T5 hook | Outside the model: the OS, the network, or the harness's rule engine |
| **Model gate** | M classifier reviewer (Claude Code `auto`, Codex `auto_review`, Copilot assisted, Kiro `approve-for-me`) | A classifier model judging calls; reduces click fatigue on contained actions, never closes a finding |
| **Advisory** | T6 ignore file · T7 instruction file | The model choosing to comply |

A model cannot separate instructions from data, so anything that depends on it obeying is not a control. A line in `AGENTS.md` saying "never read `.env`" stops nothing adversarial; `.cursorignore` does not cover the agent's terminal (and Grok Build's Terminal UI ignores it entirely). Both skills report which tier is doing the work, treat advisory-only and model-gate protections as unclosed, and complement dedicated scanners such as `gitleaks`, `trufflehog`, and Snyk Agent Scan.

The other failure is inert config: a key placed in a scope the harness ignores, a policy tier that was never implemented, a rule written against a tool name that is never consulted. It is worse than absent config, because someone believes it works.

## Layout

```
repo-disclosure/SKILL.md          the disclosure decision
repo-disclosure/references/       sizing commands and the briefs pasted into worker subagents
agent-permissions/SKILL.md        the hardening decision
agent-permissions/references/     shared controls, reworked checklist, redacted scan commands,
                                  per-harness references (incl. Antigravity CLI), and ci-and-cloud.md
scripts/validate.py               config parser, frontmatter, parity, and link validator (run in CI)
research/                         dated investigation snapshots (2026-08-30 baseline + 2026-12-18 refresh)
```

`references/` is the maintained guidance; `research/` holds the dated investigation snapshots (2026-08-30 baseline and `research/2026-12-18/` refresh), left unedited as recorded. [`research/README.md`](research/README.md) maps one to the other and lists known defects.

## Staleness

Every harness reference opens with a `Verified against:` line naming the docs date and product version it was checked against. Harness security behaviour moves fast, and several findings here are version-gated. Re-check that line against the vendor's current docs before relying on a specific key, and treat anything marked `[UNVERIFIED]` as needing a test on your own machine.

[MIT licensed](LICENSE).
