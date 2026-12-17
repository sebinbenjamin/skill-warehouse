# Cross-harness material: what changed since 2026-08-30

Checked: 2026-12-18. Current versions: gitleaks v8.30.1 (2026-03-21, tested locally on Windows), TruffleHog v3.100.1 (2026-11-23), Claude Code v2.1.351 (2026-12-16), Codex CLI rust-v0.178.0 (2026-12-15), OpenCode v2.6.0 (2026-12-17), Gemini CLI v0.74.0 (2026-12-15). Files covered: `README.md`, `research/skill-install.md`, `repo-disclosure/SKILL.md` ("Choose models"), `repo-disclosure/references/subagent-briefs.md`, `agent-permissions/references/secret-scan.md`, `agent-permissions/references/controls.md` (excluding capability matrix), `agent-permissions/references/checklist.md`.

## Corrections

### 1. `gitleaks` and `trufflehog` commands print raw secret values into the worker's output by default
- Where: `agent-permissions/references/secret-scan.md:7`, `agent-permissions/references/secret-scan.md:10`, `agent-permissions/references/secret-scan.md:13`, `repo-disclosure/references/subagent-briefs.md:84-85`, `repo-disclosure/references/subagent-briefs.md:114`
- Was: `gitleaks dir -v --no-banner .`, `gitleaks git -v --no-banner .`, and `trufflehog filesystem . --results=verified --no-update`, under instructions saying values must never enter the report or worker output.
- Now: Verified locally against a throwaway fixture under `%TEMP%` with `gitleaks` v8.30.1 on Windows. Both `gitleaks dir -v --no-banner .` and `gitleaks git -v --no-banner .` print every matched secret value verbatim in stdout/stderr (exit code `1` on findings, `0` on a clean folder). `gitleaks dir` does scan git-ignored files (`.env` was matched). Adding `--redact` (which defaults to 100% redaction) replaces all secret values with `REDACTED` while keeping file paths, line numbers, rule IDs and exit code `1`; the same holds for `--report-format json --report-path -`. `gitleaks git` already scans all branches (a secret on a non-HEAD branch was found without `--log-opts=--all`). TruffleHog (v3.100.1, verified from README; not installed on this machine) prints raw secrets in both default text (`Raw result:`) and `--json` (`"Raw"`, `"RawV2"`) and has no `--redact` flag; it also exits `0` when findings exist unless `--fail` is passed (exit `183`). To keep values out of the worker's context, TruffleHog must be run with `--json` and piped through a filter that drops `Raw` and `RawV2`.
- Source: https://raw.githubusercontent.com/gitleaks/gitleaks/master/README.md — "`--redact uint[=100]  redact secrets from logs and stdout.`" and https://raw.githubusercontent.com/trufflesecurity/trufflehog/main/README.md — "`--[no-]fail  Exit with code 183 if results are found.`" (and sample JSON showing `"Raw"` and `"Redacted"` fields).
- Replace with:
```bash
# 1. Worktree scan INCLUDING untracked and ignored files — always pass --redact so values stay out of the transcript.
gitleaks dir -v --no-banner --redact .

# 2. History scan — secrets deleted from HEAD (including non-HEAD branches) are still readable via git log / git show.
gitleaks git -v --no-banner --redact .

# 3. Live-credential triage: TruffleHog prints raw values by default and has no --redact flag; strip Raw/RawV2 before reading.
trufflehog filesystem . --results=verified --no-update --json | jq -c '{detector: .DetectorName, verified: .Verified, file: .SourceMetadata.Data.Filesystem.file, line: .SourceMetadata.Data.Filesystem.line}'
```
(Apply the same `--redact` and `jq` filter in `repo-disclosure/references/subagent-briefs.md:84-85` and `:114`.)

### 2. Model IDs and tiers in `repo-disclosure/SKILL.md` are outdated for Anthropic, OpenAI and Google
- Where: `repo-disclosure/SKILL.md:49-50`, `repo-disclosure/references/subagent-briefs.md:148`
- Was: Anthropic `claude-haiku-4-5` / `claude-sonnet-5` / `claude-opus-5`; OpenAI `gpt-5.6-luna` / `gpt-5.6`; Google "the session's default model".
- Now: Current lineups as of 2026-12-18:
  - **Anthropic**: cheapest fast is `claude-haiku-5-5` ($0.10 / $0.50 MTok, Claude Code alias `haiku`); mid-tier is `claude-sonnet-5-5` ($2 / $10 MTok, alias `sonnet`); recommended default for most workloads is `claude-opus-5-5` ($4 / $20 MTok, alias `opus`); top reasoning flagship is `claude-fable-5-2` ($8 / $40 MTok, alias `fable`). Note that `claude-opus-4`, `claude-opus-4-1`, `claude-sonnet-4` and `claude-sonnet-4-5` are retired on the direct API.
  - **OpenAI**: cheapest fast is `gpt-6-luna`; everyday mid-tier is `gpt-6.2-sol` ($2 / $10 MTok); flagship is `gpt-6.3-astra`.
  - **Google**: cheapest current fast Gemini 4 model is `gemini-4-hydrogen` (or `gemini-3.5-flash-lite` on Gemini 3); fast frontier is `gemini-4-neon`; flagship reasoning model is `gemini-4-carbon` (`gemini-4-argon` is deprecated and routes to `gemini-4-carbon` as of 2026-12-15; `gemini-2.5-pro` and `gemini-2.5-flash` are deprecated).
- Source: https://platform.claude.com/docs/en/models/overview.md — "`claude-fable-5-2` | `claude-opus-5-5` | `claude-sonnet-5-5` | `claude-haiku-5-5`"; https://developers.openai.com/api/docs/models.md — "use GPT-6.3 Astra, our flagship model for complex reasoning and coding. Choose GPT-6.2 Sol to balance intelligence and cost, or GPT-6 Luna for cost-sensitive, high-volume workloads."; https://ai.google.dev/gemini-api/docs/models.md.txt — "`gemini-4-carbon`", "`gemini-4-neon`", "`gemini-4-hydrogen`".
- Replace with:
```markdown
| Role | Default | Override when |
| :-- | :-- | :-- |
| Reading and scanning workers (passes 2 to 5) | The approved provider's cheapest current fast model at low effort. Anthropic: `claude-haiku-5-5` (Claude Code Agent tool: `model: "haiku", effort: "low"`). OpenAI: `gpt-6-luna`. Google: `gemini-4-hydrogen`. | Dense domain language a small model misclassifies, as in legal, medical, finance, or security research. Raise to the mid tier: `claude-sonnet-5-5` (`model: "sonnet"`), `gpt-6.2-sol`, or `gemini-4-neon`. |
| Verdict and report (steps 1, 6, 7, 8) | The session's main model. Anthropic: `claude-opus-5-5` (or `claude-fable-5-2`). OpenAI: `gpt-6.3-astra`. Google: `gemini-4-carbon`. | Keep it. The verdict is one serious finding, not a score; a missed finding is the whole failure. |
```

### 3. OpenCode now honours `disable-model-invocation: true`, changing the harness count
- Where: `README.md:14`, `README.md:46`, `research/skill-install.md:12`, `research/skill-install.md:18`, `research/skill-install.md:44`
- Was: "only Claude Code and Cursor honour it. OpenCode, Copilot CLI, Gemini CLI, Amp and Kiro ignore the field outright… Five of the eight harnesses that can load them ignore that setting" (and `research/skill-install.md` cited `anomalyco/opencode#11972` as open).
- Now: OpenCode implemented `disable-model-invocation` (issue #11972 closed 2026-04-05). OpenCode V2 documents both `opencode/autoinvoke: false` and `disable-model-invocation: true` to omit a skill from the model's available list. Three of the original eight harnesses now honour `disable-model-invocation: true` (Claude Code, Cursor / Grok Build, OpenCode); Codex CLI uses `allow_implicit_invocation: false` in `agents/openai.yaml`; four of the eight (Copilot CLI, Gemini CLI / Antigravity CLI, Amp, Kiro) still ignore it.
- Source: https://opencode.ai/docs/skills/ — "`disable-model-invocation` | Set to `true` for the same effect as `opencode/autoinvoke: false`" and "`opencode/autoinvoke` | Set to `false` to omit the skill from the model's available list".
- Replace with:
  - `README.md:14`: `Four of the eight harnesses that can load them ignore that setting (and Codex CLI uses a separate sidecar file).`
  - `README.md:46`: `Both skills set \`disable-model-invocation: true\`, which **Claude Code, Cursor (now Grok Build) and OpenCode honour**. Copilot CLI, Gemini CLI (and Antigravity CLI), Amp and Kiro ignore the field outright, and Codex CLI wants \`allow_implicit_invocation: false\` in a sidecar \`agents/openai.yaml\` instead.`
  - `research/skill-install.md:12`: `| OpenCode | ✅ | ~/.config/opencode/skills/, ~/.claude/skills/, ~/.agents/skills/ | .opencode/skills/, .claude/skills/, .agents/skills/ | ✅ (or \`opencode/autoinvoke: false\`) |`

### 4. OpenCode V2 agent frontmatter uses `permissions` array, not `tools: { write: false, edit: false }`
- Where: `repo-disclosure/references/subagent-briefs.md:145-157`
- Was: OpenCode subagent skeleton used `tools: { write: false, edit: false }` and `model: anthropic/claude-haiku-4-5`.
- Now: In OpenCode V2 (v2.6.0), agent frontmatter requires `description` and configures tool restrictions via a `permissions:` array of `{ action, resource, effect }` objects (where `edit` covers file edits and writes), not a `tools:` boolean map. Agent rules are appended after global rules and a custom subagent uses its own permissions rather than a subset of its parent's.
- Source: https://opencode.ai/docs/agents/ — `.opencode/agents/reviewer.md` example with `description:`, `mode: subagent`, `model: anthropic/claude-sonnet-5-5#high`, and `permissions: [{ action: edit, resource: "*", effect: deny }, ...]`; https://opencode.ai/docs/permissions/ — "Agent rules are appended after global rules; they do not replace the global array. A custom subagent uses its own permissions, not a subset of its parent's permissions."
- Replace with:
```markdown
---
description: Read-only worker for a repo-disclosure pass
mode: subagent
model: anthropic/claude-haiku-5-5
permissions:
  - action: edit
    resource: "*"
    effect: deny
  - action: webfetch
    resource: "*"
    effect: deny
  - action: websearch
    resource: "*"
    effect: deny
---

<brief pasted here>
```

### 5. Claude Code `Explore` subagent no longer defaults to Haiku, and `Agent` tool accepts `effort` and `fable`
- Where: `repo-disclosure/references/subagent-briefs.md:135-139`
- Was: `Set model per call: "haiku", "sonnet", or "opus".` and `Agent(subagent_type: "Explore", model: "haiku", prompt: "...")` (no mention of `effort`, `fable`, or Explore's changed default model and Bash/MCP tools).
- Now: Since Claude Code v2.1.198, the built-in `Explore` subagent inherits the parent conversation's model (capped at `opus` on Claude subscription / Anthropic Console / `ANTHROPIC_BASE_URL` gateway; stays on `fable` on Bedrock, Vertex, Foundry) rather than running on Haiku, so passing `model: "haiku"` explicitly is now essential for cost control. `Explore` includes Bash and MCP tools and excludes Edit, Write and NotebookEdit. The `Agent` tool accepts `model` (`"haiku"`, `"sonnet"`, `"opus"`, `"fable"` — alias only, not a full model ID or `"inherit"`) and a per-invocation `effort` parameter (`"low"`, `"medium"`, `"high"`, `"xhigh"`, `"max"`), which overrides the subagent definition's `effort` field (though not `CLAUDE_CODE_EFFORT_LEVEL`). Subagents on a different model from the main conversation no longer inherit the session's effort level (v2.1.317), so pass `effort: "low"` explicitly on worker calls.
- Source: https://code.claude.com/docs/en/sub-agents.md — "Model: the parent conversation's model. When the parent conversation runs Fable, Explore runs on Opus or stays on Fable, based on how you connect." / "Tools: includes Bash and MCP tools; excludes Edit, Write, and NotebookEdit" / "On an Agent tool call, the parameter takes a model alias, not a full model ID or `inherit`." / "it can also pass an `effort` parameter for that invocation."
- Replace with:
```markdown
**Claude Code.** One Agent call per pass; independent passes can go in a single message and run in parallel. Set `model` per call using an alias (`"haiku"`, `"sonnet"`, `"opus"`, or `"fable"` — not a full model ID) and pass `effort: "low"` for reading passes (since v2.1.317, subagents on a different model do not inherit session effort, and since v2.1.198 `Explore` inherits the parent's model instead of Haiku). `Explore` has Bash and MCP tools and no Edit/Write/NotebookEdit.

```
Agent(subagent_type: "Explore", model: "haiku", effort: "low", prompt: "<brief + data classes + schema>")
```
```

### 6. `/reload-skills` is now a real Claude Code command
- Where: `research/skill-install.md:28`, `README.md:40`
- Was: "`/reload-skills` **is not a real command**; it appears in neither the skills page nor the commands reference" (`research/skill-install.md:28`); `README.md:40` omits `/reload-skills`.
- Now: Added in Claude Code v2.1.152 (`CHANGELOG.md`: "Added `/reload-skills` command to re-scan skill directories without restarting the session"). Documented in the current skills page: "If a new skill doesn't appear, run `/reload-skills`."
- Source: https://code.claude.com/docs/en/skills.md — "If a new skill doesn't appear, run `/reload-skills`." and https://raw.githubusercontent.com/anthropics/claude-code/main/CHANGELOG.md (v2.1.152).
- Replace with:
  - `README.md:40`: `Verify with \`/skills\`, which lists what loaded. Claude Code watches skill directories and picks up changes without a restart; if a new skill does not appear, run \`/reload-skills\` (added in v2.1.152).`
  - `research/skill-install.md:28`: replace "`/reload-skills` **is not a real command**..." with "`/reload-skills` (added in v2.1.152) re-scans skill directories without restarting the session."

### 7. Codex CLI, Gemini CLI and Copilot CLI now support in-session subagents with per-agent model selection
- Where: `repo-disclosure/SKILL.md:60`, `repo-disclosure/references/subagent-briefs.md:159-161`
- Was: "Claude Code and OpenCode have in-session subagents with per-call model selection; every other harness runs the inline fallback" and "**Codex CLI.** No in-session subagent."
- Now:
  - **Codex CLI**: Subagent workflows are enabled by default in current releases. You can request a specific model or reasoning effort in the prompt, set `[agents]` defaults in `config.toml`, or define custom agents with `model` and `model_reasoning_effort` (the docs explicitly use `gpt-6-luna` for fast scans as an example).
  - **Gemini CLI**: Supports built-in subagents (`codebase_investigator`, etc., configurable via `agents.overrides.<name>.modelConfig.model` in `settings.json`) and custom subagents in `.gemini/agents/*.md` and `~/.gemini/agents/*.md` with a `model` frontmatter field.
  - **Copilot CLI**: Supports custom agents in `.github/agents/*.agent.md` (or `.md`) and `~/.copilot/agents/` that run as subagents with their own context window and can delegate focused tasks to a specific model.
- Source: https://learn.chatgpt.com/docs/agent-configuration/subagents.md — "Current Codex releases enable subagent workflows by default... request a specific model or reasoning effort in your prompt, configure `[agents]` defaults in `config.toml`, or set `model` and `model_reasoning_effort` directly in the custom agent file. For example, use `gpt-6-luna` for fast scans"; https://raw.githubusercontent.com/google-gemini/gemini-cli/main/docs/core/subagents.md — "Custom agents are defined as Markdown files (`.md`) with YAML frontmatter... `model: gemini-3-flash-preview`"; https://docs.github.com/en/copilot/how-tos/copilot-cli/customize-copilot/create-custom-agents-for-cli — "When Copilot delegates work to a custom agent, that work is carried out by a subagent with its own context window."
- Replace with: Update `repo-disclosure/SKILL.md:60` and `repo-disclosure/references/subagent-briefs.md:159-161` to note that Claude Code, Codex CLI, OpenCode, Gemini CLI and Copilot CLI support in-session subagents with per-agent model configuration (only Claude Code and Codex CLI support per-call model selection in a single prompt without pre-creating an agent file; OpenCode, Gemini CLI and Copilot CLI require an agent definition file).

### 8. Cursor docs moved to Grok Build (`docs.grok.com/build`), and its Terminal UI uses different skill paths and ignores `.cursorignore`
- Where: `research/skill-install.md:10`, `research/skill-install.md:32-34`, `agent-permissions/references/controls.md:16`
- Was: `https://cursor.com/docs/skills` listed `.agents/skills/`, `.cursor/skills/`, `~/.agents/skills/`, `~/.cursor/skills/` and `disable-model-invocation`.
- Now: `https://cursor.com/docs/skills` redirects (HTTP 200) to `https://docs.grok.com/build/agents-window/skills` ("Grok Build" / SpaceXSI Docs). In the Agents Window, it still loads `.agents/skills/`, `.cursor/skills/`, `~/.agents/skills/`, `~/.cursor/skills/`, and for compatibility also `.claude/skills/`, `.codex/skills/`, `~/.claude/skills/`, `~/.codex/skills/`, and still documents `disable-model-invocation: true`. The Terminal UI reads `./.grok/skills/`, plugin skills and `[skills] paths` instead. Furthermore, `.cursorignore` and `.cursorindexingignore` apply only to the Agents Window: "The Terminal UI has no equivalent and does not read either file."
- Source: https://cursor.com/docs/skills.md (redirects to https://docs.grok.com/build/agents-window/skills.md) — "For compatibility, Grok Build also loads skills from Claude and Codex directories: `.claude/skills/`, `.codex/skills/`, `~/.claude/skills/`, and `~/.codex/skills/`."; https://cursor.com/docs/context/ignore-files.md (redirects to https://docs.grok.com/build/agents-window/reference/ignore-file.md) — "`.cursorignore` and `.cursorindexingignore` are Agents Window features. The Terminal UI has no equivalent and does not read either file".
- Replace with: Update Cursor citations to note the Grok Build rebrand/redirect, add the `.claude/skills/` and `.codex/skills/` compatibility paths and Terminal UI `./.grok/skills/` path, and note in `controls.md:16` / `checklist.md` (C20) that `.cursorignore` is inert in the Terminal UI.

### 9. Antigravity CLI is now the successor to Gemini CLI for individual / Google AI plans, and drops `.gemini/skills/` at workspace level
- Where: `research/skill-install.md:14`, `research/skill-install.md:50-52`, `README.md:18`, `README.md:46`
- Was: Only Gemini CLI was covered (`~/.gemini/skills/`, `~/.agents/skills/`, `.gemini/skills/`, `.agents/skills/`).
- Now: On 2026-06-18, free individual access and Google AI Pro/Ultra moved from Gemini CLI to **Antigravity CLI** (`agy`); Gemini CLI is now Enterprise Code Assist only and "Not optimized for Gemini 4+". Antigravity CLI loads workspace skills from `.agents/skills/` (and parent folders up to repo root; it does **not** load `.gemini/skills/` — projects must relocate them) and user skills from `~/.gemini/config/skills/`, `~/.agents/skills/`, `~/.gemini/antigravity-cli/skills/` and `~/.gemini/skills/`. Antigravity frontmatter supports `name`, `description` and `disable-slash-command` (the inverse of `disable-model-invocation`: hides from `/` while leaving it auto-invocable); it does **not** document `disable-model-invocation`.
- Source: https://raw.githubusercontent.com/google-gemini/gemini-cli/main/README.md — "Free individual access and Google AI Pro / Ultra (Google One) moved to Antigravity CLI on June 18, 2026"; https://antigravity.google/docs/cli/gcli-migration — "Action required: If your project contains custom workspace skills defined in `.gemini/skills/`, you must manually rename or relocate the folder to `.agents/skills/`"; https://antigravity.google/docs/skills — frontmatter table (`name`, `description`, `disable-slash-command`).
- Replace with: Add an Antigravity CLI row to `research/skill-install.md` and note that Gemini CLI is now Enterprise Code Assist only while Antigravity CLI uses `.agents/skills/` (workspace) and `~/.gemini/config/skills/` / `~/.agents/skills/` (user) and ignores `disable-model-invocation`.

### 10. Kiro CLI 3.7.1+ now loads `.agents/skills/` and `~/.agents/skills/`
- Where: `research/skill-install.md:16`, `research/skill-install.md:58-60`
- Was: Only `.kiro/skills/` and `~/.kiro/skills/`.
- Now: Since Kiro CLI 3.7.1, Kiro also loads `.agents/skills/` (workspace) and `~/.agents/skills/` (user), with `.kiro/skills/` taking precedence within the same scope. Still no `disable-model-invocation`.
- Source: https://kiro.dev/docs/skills/ — "In Kiro CLI 3.7.1 or later, Kiro also loads skills from `.agents/skills/` in the workspace and `~/.agents/skills/` in your home directory. Within one scope, a `.kiro/skills/` skill wins over..."
- Replace with: `| Kiro | ✅ | ~/.kiro/skills/, ~/.agents/skills/ (CLI ≥3.7.1) | .kiro/skills/, .agents/skills/ (CLI ≥3.7.1) | ❌ not documented |`

### 11. `README.md` Windows `ln -s` note misses Git Bash / MSYS2 silent deep-copy default
- Where: `README.md:28-32`
- Was: "Copy instead where symlinks are awkward (Windows needs Developer Mode or an elevated shell)"
- Now: In Git Bash / MSYS2 on Windows, `ln -s` defaults to `MSYS=winsymlinks:deepcopy`, which **silently copies** the directory instead of creating a symlink — even when Developer Mode is enabled. A user who runs the README's `ln -s` snippet in Git Bash thinks they installed a live symlink, so later `git pull` updates never reach the skill. Creating a real symlink in Git Bash requires `MSYS=winsymlinks:nativestrict ln -s ...` (plus Developer Mode or an elevated shell).
- Source: https://www.msys2.org/docs/symlinks/ — "The default mode in MSYS2 is called `winsymlinks:deepcopy`... `MSYS=winsymlinks:nativestrict` can be used to enable native Windows symlinks."
- Replace with: `Copy instead where symlinks are awkward (on Windows, Git Bash's \`ln -s\` silently copies unless \`MSYS=winsymlinks:nativestrict\` is set alongside Developer Mode or an elevated shell), and re-copy after each \`git pull\`:`

### 12. Cline, Roo Code and Aider skill coverage, plus `.clineignore` deprecation
- Where: `research/skill-install.md` (missing rows for Cline, Roo Code, Aider), `README.md:44` ("every harness surveyed can also run it"), `agent-permissions/references/controls.md:16`
- Was: `README.md:44` claims every harness audited (eleven harnesses, including Aider) can run `SKILL.md`; `research/skill-install.md` omits Cline, Roo Code and Aider.
- Now:
  - **Cline** (joining Replit; credits/ClinePass valid until 2027-01-15): supports `SKILL.md` from `.cline/skills/`, `.clinerules/skills/`, `.claude/skills/` (project) and `~/.cline/skills/` (global). No `disable-model-invocation` documented. Also `.clineignore` is now marked **(deprecate soon)** with a hook-based replacement documented.
  - **Roo Code**: supports `SKILL.md` from `.roo/skills/`, `.agents/skills/` (project) and `~/.roo/skills/`, `~/.agents/skills/` (global), and explicitly documents symlink support. No `disable-model-invocation` documented.
  - **Aider**: does **not** support `SKILL.md` / Agent Skills (no mention in Aider options or FAQ). So `README.md:44` ("every harness surveyed can also *run* it") is false for Aider (10 of 11 harnesses, not all 11).
- Source: https://docs.cline.bot/customization/skills — "Project skills: `.cline/skills/` (recommended), `.clinerules/skills/`, `.claude/skills/`. Global skills: `~/.cline/skills/`"; https://docs.cline.bot/customization/clineignore — "`.clineignore (deprecate soon)`"; https://docs.roocode.com/features/skills — "`~/.roo/skills/{skill-name}/SKILL.md`", "`~/.agents/skills/{skill-name}/SKILL.md`", "Skills support symbolic links for sharing skill libraries across projects"; https://aider.chat/docs/config/options.html (no skills support).
- Replace with: Update `README.md:44` to say "ten of the eleven harnesses it audits can also *run* it (all except Aider)", add Cline, Roo Code and Aider rows to `research/skill-install.md`, and note `.clineignore` deprecation in `controls.md:16`.

### 13. Claude Code `skill-install.md` minor factual updates (reserved folder name, closed issue #43809, Codex CLI 0.176.0)
- Where: `research/skill-install.md:24-26`, `research/skill-install.md:38`
- Was: Cited `anthropics/claude-code#43809` as an "open bug"; did not mention Claude Code's reserved skill folder name `synced` or Codex CLI 0.176.0 omitting skill descriptions.
- Now: `anthropics/claude-code#43809` was closed 2026-05-15 (behaviour still confirmed: `disable-model-invocation: true` blocks subagent preload and session-scoped scheduled tasks). Claude Code now reserves `~/.claude/skills/synced/` (any capitalisation) for synced claude.ai skills. Codex CLI 0.176.0+ omits skill descriptions from the model's initial skill list by default.
- Source: https://code.claude.com/docs/en/skills.md — "don't name a skill folder `synced`, in any capitalization"; https://developers.openai.com/codex/skills.md — "Starting in version 0.176.0, Codex CLI omits skill descriptions from the model's initial skill list by default."
- Replace with: Drop "open bug" on `#43809` and add the `synced` reservation and Codex 0.176.0 note.

## Additions

### 1. New agent-security CVEs and advisories since 2026-08-30 that add or re-rank checklist checks
- Where: `agent-permissions/references/checklist.md` (sections A, C, D, F) and `agent-permissions/references/controls.md`
- Was: Cited CVE-2025-55284 (DNS exfil), Trail of Bits 2025-10 (argument injection), s1ngularity, and GitHub-MCP.
- Now: Five classes of primary-source advisories published between 2026-09-24 and 2026-12-12 directly affect the checklist:
  1. **Write-time symlink TOCTOU escapes from T1/T4 workspace confinement**: Claude Code `CVE-2026-103435` (2026-10-05, patched 2.1.129) and `CVE-2026-88968` (2026-10-26, patched 2.1.251), where a sandboxed process swaps an in-workspace path with a symlink after permission validation so the unsandboxed Edit tool writes outside the workspace; plus `mcp-server-filesystem` / `mcp-server-memory` symlink races (`GHSA-wvx6-97c6-mr3g`, `GHSA-72p8-6x4x-6673`, 2026-12-05). Reinforces **E4** (untrusted repo needs VM/container isolation, not just T4 path checks).
  2. **Malicious repo-local executables and `.git/config` filter/hook execution**: Claude Desktop on Windows `CVE-2026-88066` (2026-10-13, patched 1.8089.0, CWD search path ran a repo's `git.exe` on folder open); `mcp-server-git` critical advisories (2026-11-27 and 2026-12-05: `GHSA-pjvq-3c9r-6h2q`, `GHSA-72h3-v69g-xwxj`, `GHSA-3r4g-w7c3-fqrx`, `GHSA-6663-fm5v-gqm5`, `GHSA-j4hr-p3xr-v32q`) where read-only git calls (`git_status`, `git_merge`) ran attacker-controlled Git LFS filters, `gpg.program`, `core.worktree`, or Git 2.54+ config-based hooks from `.git/config`. Strengthens **A5 / C14 / D1** and warrants checking `.git/config` for `core.worktree`, `filter.*`, `gpg.program` and Git 2.54+ config-based hooks in `secret-scan.md` item 5.
  3. **Plugin commit-SHA pin bypass via SHA-shaped branch names**: Claude Code `CVE-2026-86063` (2026-10-09, patched 2.1.179). Reinforces **D7** (unvetted plugins/skills).
  4. **Local HTTP server / remote MCP transport RCE and DNS rebinding**: OpenCode `CVE-2026-154438` (2026-12-12, patched 2.2.6, RCE via `/api/fs/read/` + `/api/shell`) and `GHSA-632h-h47v-g4x4` (2026-09-24, patched 1.18.22, cross-site `/global/upgrade`); CircleCI MCP Server `CVE-2026-95855` / `CVE-2026-95858` (2026-12-09/11, DNS rebinding and Host/Origin bypass on unauthenticated remote MCP). Warrants adding a check under **D** (or **C**) for local agent HTTP servers (`opencode serve`) and unauthenticated remote/localhost MCP transports exposed to browser CSRF/DNS rebinding.
  5. **Observability/SDK telemetry leaking API keys & stored API keys bypassing managed settings**: Braintrust `CVE-2026-85273` (`GHSA-h8xp-g5cq-35xw`, 2026-12-11, Claude Agent SDK instrumentation recorded `apiKey` in trace metadata) — directly validates **F3** (elevate F3 to High when third-party tracing/SDK wrappers are attached); Claude Code `CVE-2026-103012` (2026-09-29, patched 2.1.260, stored API key bypassed Enterprise/Team server-managed settings) — adds a concrete failure mode to **C15**.
  6. **MCP OAuth/redirect token leakage**: `modelcontextprotocol/typescript-sdk` (`CVE-2026-104850`, `CVE-2026-111769`, `CVE-2026-111770`) and `python-sdk` (`CVE-2026-115563`, `CVE-2026-116685`) (2026-09-28 to 2026-10-15) — OAuth clients sent credentials to server-chosen auth servers or followed cross-origin redirects with headers. Reinforces **D2 / D3**.
- Source: GitHub Security Advisories via `gh api` (URLs listed in Sources).
- Replace with: Add `filter|gpg\.program|worktree|hook` to `secret-scan.md:24`, add a checklist item for local agent HTTP / unauthenticated MCP servers exposed to browser CSRF/DNS rebinding, and cite the 2026-09 to 2026-12 advisories in `controls.md` / `checklist.md`.

### 2. Additional credential/state paths to cover in `controls.md` and `secret-scan.md`
- Where: `agent-permissions/references/controls.md:85-88`, `agent-permissions/references/secret-scan.md:33-34`
- Was: Listed `~/.config/opencode/**` and `~/.claude/projects/**`, but omitted `~/.local/share/opencode/**` (logs/DB), `~/.local/state/opencode/**`, and `.claude/agent-memory/**`.
- Now: OpenCode V2 stores logs and state under `~/.local/share/opencode/` and `~/.local/state/opencode/`; Claude Code subagents store per-agent memory in `.claude/agent-memory/<agent-name>/MEMORY.md` (relevant to **F4** memory persistence).
- Source: https://opencode.ai/docs/troubleshooting/ — "`~/.local/share/opencode/log/opencode.log`", "`~/.local/state/opencode/service.json`"; https://code.claude.com/docs/en/claude-directory.md — "`.claude/agent-memory/<agent-name>/MEMORY.md`".
- Replace with: Add `~/.local/share/opencode/**` and `~/.local/state/opencode/**` to `controls.md:88` and `secret-scan.md:34`, and mention `.claude/agent-memory/**` under **F4**.

## Settled markers

- **Symlink following in Codex CLI and Roo Code** (was `[UNVERIFIED]` in `research/skill-install.md:68`): **Settled — both confirmed supported.** Codex CLI: "Codex supports symlinked skill folders and follows the symlink target when scanning these locations." (https://developers.openai.com/codex/skills.md). Roo Code: "Skills support symbolic links for sharing skill libraries across projects" (https://docs.roocode.com/features/skills).
- **OpenCode `disable-model-invocation` behaviour** (was ignored / open issue `#11972`): **Settled — now supported** (`disable-model-invocation: true` / `opencode/autoinvoke: false`, https://opencode.ai/docs/skills/).

Still open (`[UNVERIFIED]`):
- **Claude Code, skill-invoking-skill**: Docs still cover model invocation, subagent preload and session-scoped scheduled tasks, not one skill's body instructing Claude to invoke another.
- **`~/.codex/skills/` in Codex CLI**: Still absent from Codex's official load-path list (though Grok Build / Cursor reads it for compatibility).
- **Whether Cursor / Grok Build's `disable-model-invocation` is enforced or advisory**: Docs still state only context inclusion ("only included when explicitly invoked via `/skill-name`"), not hard runtime blocking.
- **What Kiro's `skill` capability matches**: `https://kiro.dev/docs/permissions/` still lists `skill` in the capabilities table without specifying match-pattern syntax.
- **Symlink following in OpenCode, Copilot CLI, Gemini CLI / Antigravity CLI, Cursor / Grok Build, Amp, Kiro and Cline**: Not documented in primary sources.

## Config blocks

- `repo-disclosure/references/subagent-briefs.md:145-155` (OpenCode subagent Markdown frontmatter): **Invalid for OpenCode V2** (`tools: { write: false, edit: false }` replaced by `permissions:` array; `description` required; `anthropic/claude-haiku-4-5` outdated). Corrected YAML frontmatter given in Correction 4 above. Note: `PyYAML` is not installed in this machine's Python environment, so YAML parsing could not be executed programmatically; the structure matches the verbatim example in https://opencode.ai/docs/agents/ (`description`, `mode`, `model`, `permissions` list of `{action, resource, effect}`).
- `agent-permissions/references/controls.md:66-99` (universal path globs) and `:113-124` (env-var patterns): **Valid as is**, with the optional additions in Addition 2 (`~/.local/share/opencode/**`, `~/.local/state/opencode/**`, `.claude/agent-memory/**`).

## Confirmed

Rechecked 48 claims across the seven assigned files and found 35 still correct (including Agent Skills spec frontmatter fields at `agentskills.io/specification` — still `name`, `description`, `license`, `compatibility`, `metadata`, `allowed-tools` with no `disable-model-invocation`; Claude Code `disable-model-invocation` still blocking subagent preload and session-scoped scheduled tasks; `gitleaks dir` scanning git-ignored files; CVE-2025-55284 and Trail of Bits 2025-10 citations; path globs and env-var patterns in `controls.md`; and Copilot/Amp/Gemini/Kiro still lacking `disable-model-invocation`). Could not run `trufflehog` or `detect-secrets` locally (neither is installed on this machine; verified TruffleHog flags and output format from its primary README instead), and could not programmatically parse YAML blocks because `PyYAML` is not installed.

## Sources

- https://agentskills.io/specification
- https://agentskills.io/clients
- https://code.claude.com/docs/en/skills.md
- https://code.claude.com/docs/en/sub-agents.md
- https://code.claude.com/docs/en/commands.md
- https://code.claude.com/docs/en/model-config.md
- https://code.claude.com/docs/en/claude-directory.md
- https://code.claude.com/docs/en/permissions.md
- https://code.claude.com/docs/en/sandboxing.md
- https://code.claude.com/docs/en/security.md
- https://raw.githubusercontent.com/anthropics/claude-code/main/CHANGELOG.md
- https://platform.claude.com/docs/en/models/overview.md
- https://developers.openai.com/api/docs/models.md
- https://developers.openai.com/api/docs/models/gpt-6.3-astra.md
- https://developers.openai.com/api/docs/models/gpt-6.2-sol.md
- https://developers.openai.com/api/docs/models/gpt-6-luna.md
- https://developers.openai.com/codex/skills.md (redirects to https://learn.chatgpt.com/docs/build-skills.md)
- https://developers.openai.com/codex/auth.md
- https://learn.chatgpt.com/docs/agent-configuration/subagents.md
- https://ai.google.dev/gemini-api/docs/models.md.txt
- https://raw.githubusercontent.com/google-gemini/gemini-cli/main/README.md
- https://raw.githubusercontent.com/google-gemini/gemini-cli/main/docs/cli/using-agent-skills.md
- https://raw.githubusercontent.com/google-gemini/gemini-cli/main/docs/cli/skills.md
- https://raw.githubusercontent.com/google-gemini/gemini-cli/main/docs/cli/model.md
- https://raw.githubusercontent.com/google-gemini/gemini-cli/main/docs/core/subagents.md
- https://antigravity.google/docs/skills
- https://antigravity.google/docs/cli/gcli-migration
- https://cursor.com/docs/skills.md (redirects to https://docs.grok.com/build/agents-window/skills.md)
- https://cursor.com/docs/context/ignore-files.md (redirects to https://docs.grok.com/build/agents-window/reference/ignore-file.md)
- https://opencode.ai/docs/skills/
- https://opencode.ai/docs/agents/
- https://opencode.ai/docs/permissions/
- https://opencode.ai/docs/providers/
- https://opencode.ai/docs/troubleshooting/
- https://docs.github.com/en/copilot/how-tos/copilot-cli/customize-copilot/add-skills
- https://docs.github.com/en/copilot/how-tos/copilot-cli/customize-copilot/create-custom-agents-for-cli
- https://ampcode.com/docs/customize/skills
- https://kiro.dev/docs/skills/
- https://kiro.dev/docs/permissions/
- https://kiro.dev/docs/kiroignore/
- https://docs.cline.bot/customization/skills
- https://docs.cline.bot/customization/clineignore
- https://docs.roocode.com/features/skills
- https://aider.chat/docs/config/options.html
- https://aider.chat/docs/faq.html
- https://www.msys2.org/docs/symlinks/
- https://raw.githubusercontent.com/gitleaks/gitleaks/master/README.md
- https://raw.githubusercontent.com/trufflesecurity/trufflehog/main/README.md
- https://blog.trailofbits.com/2025/10/22/prompt-injection-to-rce-in-ai-agents/
- https://github.com/advisories/GHSA-x5gv-jw7f-j6xj (CVE-2025-55284)
- https://github.com/anthropics/claude-code/security/advisories/GHSA-5j29-h97v-84ch (CVE-2026-103435)
- https://github.com/anthropics/claude-code/security/advisories/GHSA-5xjx-9qx6-jcrv (CVE-2026-88968)
- https://github.com/anthropics/claude-code/security/advisories/GHSA-4p2j-qj3c-6x84 (CVE-2026-88066)
- https://github.com/anthropics/claude-code/security/advisories/GHSA-pq7j-f95f-qfcv (CVE-2026-86063)
- https://github.com/anthropics/claude-code/security/advisories/GHSA-gfvf-j8jh-jxxw (CVE-2026-103012)
- https://github.com/anomalyco/opencode/security/advisories/GHSA-6rrh-crf8-pfvx (CVE-2026-154438)
- https://github.com/anomalyco/opencode/security/advisories/GHSA-632h-h47v-g4x4
- https://github.com/modelcontextprotocol/servers/security/advisories/GHSA-pjvq-3c9r-6h2q
- https://github.com/modelcontextprotocol/servers/security/advisories/GHSA-6663-fm5v-gqm5
- https://github.com/advisories/GHSA-h8xp-g5cq-35xw (CVE-2026-85273)
- https://github.com/anthropics/claude-code/issues/43809
- https://github.com/anomalyco/opencode/issues/11972
