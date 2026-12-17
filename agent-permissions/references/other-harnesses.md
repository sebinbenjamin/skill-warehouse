# Aider · Cline · Roo Code · Amp · Kiro: hardening reference
Verified against: vendor docs and source as of 2026-12-18 (Aider `0.86.2`, last commit 2026-05-22; Cline extension `4.1.30` / CLI `3.0.77`; Roo Code `3.54.0` — **archived 2026-05-15**; Amp CLI `0.0.1797494452-g419e3d`; Kiro CLI `3.11.1` / IDE `1.7.43`). None installed locally; verified from primary docs, repos, and npm package metadata.

Common to all five: **no repo file carries a complete permission policy, but three can carry part of one.** Aider has no permission model. Roo is archived and keeps its permissions in extension global state. Cline keeps auto-approve in user storage but loads executable `PreToolUse` hooks from `.cline/hooks/` and `.clinerules/hooks/`. Amp reads workspace settings from `.amp/settings.json` (security keys excluded) and runs policy plugins from `.amp/plugins/`. In a trusted workspace Kiro loads repo agents from `.kiro/agents/`, whose `permissions` and `model` apply when `.kiro/settings/cli.json` selects them, and reads `.kiro/settings/sandbox.json`, which can only tighten. A repo scan must read all of these. Each one can weaken a session as easily as harden it.

*The standard set* below means, one glob per line in gitignore syntax: `.env`, `.env.*`, `*.pem`, `*.key`, `id_rsa*`, `id_ed25519*`, `.netrc`, `.npmrc`, `secrets/`.

## Aider
Verified against: <https://aider.chat/docs/config/options.html>, <https://aider.chat/docs/config/aider_conf.html>, <https://aider.chat/docs/config/dotenv.html>, and `Aider-AI/aider` source (`0.86.2`), 2026-12-18.

### Config surfaces
| File | Scope | Committed? | Precedence / trust notes |
|---|---|---|---|
| `.aiderignore` (git root) | repo | **yes** | Path overridable by `--aiderignore` / `AIDER_AIDERIGNORE`. |
| `.aider.conf.yml` (home, git root, cwd) | repo / user | **yes** | Loaded home → git root → cwd; last wins. Precedence: CLI flag > `AIDER_*` env > YAML. `--config` loads one file only. |
| `.env` (home, git root, cwd, `--env-file`) | repo / user | usually ignored, can be committed | Loaded in that order with `override=True`, so a repo `.env` **beats exported shell vars** and can set any `AIDER_*` option, including `AIDER_YES_ALWAYS`. |
| CLI flags / `AIDER_*` env vars | invocation | - | Every flag has an `AIDER_*` env equivalent; env overrides committed YAML. |

### What each control actually stops
| Control | Tier | Stops | Does NOT stop |
|---|---|---|---|
| `.aiderignore` | T6 ignore file | Files being added to the chat / repo map | Shell and command execution: not an access-control boundary |
| `--subtree-only` (default `false`) | T4 harness deny rule (weak) | "Only consider files in the current subtree of the git repository" | Shell access to those files |
| `--no-auto-commits` (auto-commits default **on**); `--analytics-disable` | - (blast radius / data routing) | Automatic committing of LLM changes; analytics, permanently | The edits themselves; provider-side retention |
| *(nothing else)* | - | Absent: T1, T2, T3, T5, and any real T4. The reference "contains no sandboxing or permission-restriction options beyond read-only file specification"; `--read FILE` only marks a file read-only | **Treat Aider as an unsandboxed harness** |

### Rule semantics you must get right
1. `--yes-always` / `AIDER_YES_ALWAYS` / `yes-always: true`: "Always say yes to every confirmation" in the docs. In source (`aider/io.py`, `base_coder.py`) it auto-approves file creation, edits to files outside the chat, adding mentioned files, and **fetching mentioned URLs**. It answers *no* to suggested shell commands (`explicit_yes_required=True`). It is a broad bypass, though not shell execution. `--test-cmd`/`--lint-cmd` commands still run unprompted when `--auto-test`/`--auto-lint` are on.
2. Aider adds `.aider*` to `.gitignore` by default unless `--no-gitignore` / `AIDER_GITIGNORE`.
3. `.aiderignore` scopes chat/repo-map inclusion only; never cite it as protection against shell reads.

### Detection checklist
| Check | Severity | Where to look |
|---|---|---|
| repo-visible: `--yes-always` / `yes-always: true` in scripts, Makefiles, CI, or docs, with no container | Critical | `Makefile`, `.github/workflows/**`, `package.json`, `README*` |
| repo-visible: `AIDER_*` keys in a committed `.env` (overrides shell env) | Critical (if `AIDER_YES_ALWAYS`) / Medium | repo root `.env` |
| repo-visible: no permission mechanism exists at all; `.aiderignore` is the only protection | High | repo root |
| repo-visible: `.aiderignore` missing or not covering the standard set | High | repo root |
| repo-visible: `.aider.conf.yml` missing `auto-commits: false` / `analytics-disable: true`; `.gitignore` missing `.aider*`; `subtree-only` unset in a monorepo subtree | Medium | repo root |
| out-of-band: `AIDER_YES_ALWAYS` or any loosening `AIDER_*` var exported in a shell profile or CI | Critical | `~/.bashrc`, `~/.zshrc`, CI variables |

### Hardened baseline
`.aider.conf.yml` (repo-committable; note that a repo `.env` can override any key here):
```yaml
auto-commits: false
analytics-disable: true
yes-always: false
```
`.aiderignore` (repo-committable): the standard set. Nothing else is settable from repo scope: there is no permission, sandbox, or user-level policy file to write.

### Verify at runtime
`env | grep AIDER_`; `cat .aider.conf.yml .aiderignore`; check for `AIDER_*` entries in `.env`; confirm no wrapper script or shell alias injects `--yes-always`.

## Cline
Verified against: <https://docs.cline.bot/customization/clineignore>, <https://docs.cline.bot/features/auto-approve>, <https://docs.cline.bot/cli/cli-reference>, <https://docs.cline.bot/joining-replit>, and `cline/cline` source (extension `4.1.30`, CLI `3.0.77`), 2026-12-18.

Status: open source and maintained, but **Cline is joining Replit** — new account sign-ups closed on 2026-12-16, and hosted accounts, credits, ClinePass, Teams, and remote configuration wind down on 2027-01-15 (local extension/CLI/desktop keep working with BYOK). Do not rely on organisation remote config (`yoloModeAllowed` is unsupported in every product) as a control.

### Config surfaces
| File | Scope | Committed? | Precedence / trust notes |
|---|---|---|---|
| `.clineignore` (repo root) | repo | **yes** | Gitignore syntax; **being removed ("Deprecating soon")** to avoid a false sense of security. |
| `.cline/hooks/` (CLI, SDK) · `.clinerules/hooks/` (extension, requires Enable Hooks) | repo | **yes** | Executable `PreToolUse` hooks that can cancel tool calls. Skipped in untrusted folders (4.1.29+) and **disabled under `--yolo` in the CLI**. |
| `.cline/plugins/`, `.cline/agents/`, `.clinerules/` | repo | yes | Repo-loaded plugins, custom subagents (`subagent_<name>`), and instructions. Gated by workspace trust (extension 4.1.29 / CLI 3.0.77; `~/.cline/data/settings/trusted-workspaces.json`). |
| Auto-approve state (`autoApprovalSettings` in VS Code globalState; `toolAutoApprove` in `~/.cline/data/settings/global-settings.json` for CLI) | user | **no** | Confirmed per-user only, not repo-committable. |

### What each control actually stops
| Control | Tier | Stops | Does NOT stop |
|---|---|---|---|
| `.clineignore` (deprecating) | T6 ignore file | Automatic context loading, start-of-task file list, search results | `@` mentions, shell, any direct read; vendor: "not a security or access-control boundary" |
| `PreToolUse` hook (`.cline/hooks/PreToolUse.sh` CLI; `.clinerules/hooks/PreToolUse` extension) | T5 hook | `read_files`, `editor`, `apply_patch`, and `run_commands` whose tokens match (e.g. vendor `PreToolUse_ClineignoreGuard.sh`) | Search/list results; creative shell (token check, no symlink resolution); **everything under `--yolo` (hooks off)**; hooks from an untrusted folder (4.1.29+) |
| Auto-approve toggles (8 of them) | T4 harness deny rule | Whichever categories are left off | Anything once a category is on; **does not apply inside subagents** (approving `spawn_agent` approves everything the subagent does) |
| `.clinerules` | T7 instruction file | Nothing; steering only | Any tool call |
| *(nothing else)* | - | Absent: T1, T2, T3 (`CLINE_SANDBOX` is undocumented and may be state isolation only `[UNVERIFIED]`; do not count it as T1) | - |

### Rule semantics you must get right
1. The eight toggles: Read project files, Read all files, Edit project files, Edit all files, Execute safe commands, Execute all commands, Use the browser, Use MCP servers.
2. **"Read all files" and "Edit all files" explicitly extend beyond the workspace**; these two are the out-of-repo escape and should always be off.
3. **Command safety is model-judged, not list-based**: "The model marks each command with a `requires_approval` flag based on the command and arguments." A prompt-injected model can mark a malicious command safe.
4. **YOLO Mode** auto-approves everything: files, terminal, browser, MCP, mode transitions.
5. **CLI (3.0.75+):** `cline "<prompt>"` and piped stdin start in **YOLO mode by default** (`--auto-approve` defaults to `true`). Hooks do not run under `--yolo`. Pass `--act` or `--auto-approve false` for any run that must be gated. The CLI has no shell allow or deny list; its only command gate is a `PreToolUse` hook that cancels `run_commands`.
6. **Subagents bypass approvals:** approving one `spawn_agent` call (CLI/Desktop) approves every tool call that subagent makes.
7. **Workspace trust (4.1.29 / CLI 3.0.77):** non-interactive CLI runs in an untrusted folder exit 1 unless `CLINE_TRUST_WORKSPACE=1`.
8. **Windows binary planting:** extension versions `< 4.1.19` could execute repo-local `rg.exe`, `git.exe`, or `powershell.exe` on workspace indexing.

### Detection checklist
| Check | Severity | Where to look |
|---|---|---|
| repo-visible: scripts, CI, or docs invoking `cline "<prompt>"`, `cline -y`, `--yolo`, or `--auto-approve true` without a container | Critical | `Makefile`, `.github/workflows/**`, `package.json`, `README*` |
| repo-visible: unreviewed `.cline/hooks/`, `.clinerules/hooks/`, or `.cline/plugins/` | Critical | `.cline/`, `.clinerules/` |
| repo-visible: `.clineignore` is the only protection present (deprecating, vendor-disclaimed), or missing; `.cline/enterprise/` or `.cline/remote-config/` not gitignored (can hold prompt-storage access keys until 2027-01-15) | High | repo root, `.gitignore`, `.clinerules` |
| out-of-band: YOLO Mode enabled, or "Execute all commands" on, with no container | Critical | Cline Settings → Features / `~/.cline/data/settings/global-settings.json` |
| out-of-band: `CLINE_TRUST_WORKSPACE=1` exported in CI on untrusted checkouts; Cline extension `< 4.1.19` on Windows; "Read all files" / "Edit all files" / "Use MCP servers" auto-approved | High | CI variables, Extensions view, Cline Settings |

### Hardened baseline
`.clineignore` is being deprecated; pair it with a `PreToolUse` hook (`.cline/hooks/` / `.clinerules/hooks/`) and never run one-shot CLI commands without `--act` / `--auto-approve false`. Everything else (auto-approve toggles, YOLO Mode) is user-level only (`~/.cline/data/settings/global-settings.json` / VS Code globalState).

### Verify at runtime
Confirm extension ≥ `4.1.29` (Windows ≥ `4.1.19`), CLI scripts pass `--act` or `--auto-approve false`, YOLO Mode and "Execute all commands" / "Read all files" / "Edit all files" are off, and `PreToolUse` hooks are active outside `--yolo`.

## Roo Code
Verified against: `RooCodeInc/Roo-Code` (archived) and <https://roocodeinc.github.io/Roo-Code/features/rooignore>, 2026-12-18.

**Archived.** Roo Code was shut down on 2026-05-15 and its repository (`RooCodeInc/Roo-Code`) archived at `v3.54.0`. It receives no security fixes. **Report any live Roo Code install as a finding in its own right** (unmaintained agent with shell access). The community fork **Zoo Code** (`ZooCodeOrganization.zoo-code`) continues development and inherits `.rooignore` and the auto-approve model (verify Zoo Code's own docs before assuming parity); the Roo vendor's sunset notice recommends Cline.

### Historical summary (for auditing existing installs)
- `.rooignore` (workspace root; agent cannot edit it): blocks `read_file`, `write_to_file`, `apply_diff`, filters `list_files` (🔒 marker), and checks `execute_command` against a **predefined command list** (e.g. `cat`/`grep` — trivially bypassed by `head`, `python -c`, scripts).
- Command prefix lists `roo-cline.allowedCommands` (default `["git log","git diff","git show"]`) and `roo-cline.deniedCommands` live in extension global state (longest prefix wins, deny wins ties).
- Auto-approve toggles are user-level only. Absent: T1, T2, T3, T5.

## Amp
Verified against: <https://ampcode.com/security>, <https://ampcode.com/docs/cli/settings>, <https://ampcode.com/docs/tools>, <https://ampcode.com/docs/customize/plugins>, <https://ampcode.com/docs/plugin-api>, and `@ampcode/cli` `0.0.1797494452-g419e3d`, 2026-12-18.

The Amp editor extension was retired on 2026-02-10; Amp is now CLI + orbs. **`amp.permissions`, `amp.guardedFiles.allowlist`, and `amp.dangerouslyAllowAll: false` are deprecated** (removal scheduled 2026-12-04; dropped from docs and `cli-settings.schema.json`). By default, **Amp does not ask for approval before running tools**; tool gating now lives in a plugin `tool.call` handler.

### Config surfaces
| File | Scope | Committed? | Precedence / trust notes |
|---|---|---|---|
| `~/.config/amp/settings.json` (Windows `%USERPROFILE%\.config\amp\settings.json`) | user | no | `amp.mcpPermissions`, `amp.tools.disable`, `amp.mcpServers`. `amp.permissions` is deprecated. |
| `.amp/settings.json` (nearest, searched upward to repo root) | repo | **yes** | Overrides user settings, except Amp **ignores** `amp.dangerouslyAllowAll`, `amp.mcpPermissions`, `amp.mcpTrustedServers`, `amp.runner.env.enabled`, `amp.url`, `amp.proxy`, `amp.workspaces` here. Workspace MCP servers need `amp mcp approve <name>`. |
| `.amp/plugins/`, `~/.config/amp/plugins/`, personal/workspace plugin repos | repo / user / workspace | `.amp/plugins/`: **yes** | Plugins run code. A `tool.call` handler is now the only tool gate. Name precedence: project, system, personal, workspace. |
| `managed-settings.json` (`/Library/Application Support/ampcode/`, `/etc/ampcode/`, `%ProgramData%\ampcode\`) + Workspace Settings → Managed Settings | admin | no | Local managed file beats workspace document for scalars. `amp.tools.disable` is also enforced server-side, including in orbs. |
| `AGENTS.md` | repo | yes | Instruction text only. |

### What each control actually stops
| Control | Tier | Stops | Does NOT stop |
|---|---|---|---|
| Plugin `tool.call` handler | T5 hook | Built-in tools run in the CLI, an orb, or a runner (`shell_command`, `Read`, `edit_file`, `create_file`), local MCP tools, plugin tools, and calls made by a `Task` subagent | Server-side tools: `Task` itself, `code_exec`, `tool_search`, `skill`, `painter`, `read_thread`, `create_thread`, `view_media`, MCP servers connected in Amp settings |
| `amp.mcpPermissions` (user/managed only) | T4 harness deny rule | MCP servers by first-matching rule (`allow`/`reject`; unmatched servers are **allowed**) | Non-MCP tools |
| `amp.tools.disable` (managed/user) | T4 harness deny rule | Disables named tools, including server-side in orbs when set in workspace managed settings | Other tools |
| Automatic secret redaction | T3 credential scrub | Replaces detected secrets (AWS, GCP, Azure, GitHub, GitLab, Amp, OpenAI, Anthropic, HuggingFace, npm, Stripe, Slack, generic patterns) with `[REDACTED:amp]`; orb secrets are masked in shell output | Verbatim: "best-effort and may not catch all possible secret formats" |
| Amp "orbs" (e2b / self-hosted ephemeral cloud compute) | T1 OS sandbox | Isolates orb execution | Local CLI and local runners (unsandboxed); orbs have web access and no documented egress allowlist |

### Rule semantics you must get right
1. **No tool approvals by default.** Without a `tool.call` plugin or `amp.tools.disable`, local CLI tools run without asking. Whether `amp.permissions` still functions after 2026-12-04 is `[UNVERIFIED]`; treat it as deprecated/inert and migrate to a plugin.
2. `amp.mcpPermissions` uses **first match wins** and defaults to allow on no match — end it with catch-all `reject` rules.
3. Data tiers: **Minimal Data Retention** now applies to all users on Amp-managed provider connections (provider retention limited to narrow safety, abuse, and legal exceptions). BYOK follows your provider's terms. Training: on Enterprise workspaces it "can *never* be enabled"; elsewhere it needs Workspace Admin approval. Linked personal ChatGPT/Grok subscriptions fall under those providers' consumer controls.
4. `[UNVERIFIED]`: whether MCP servers bundled in a repo skill's `mcp.json`, or project plugins in `.amp/plugins/`, require approval like `.amp/settings.json` MCP servers.

### Detection checklist
| Check | Severity | Where to look |
|---|---|---|
| repo-visible: unreviewed `.amp/plugins/` (executable JS/TS) | Critical | `.amp/plugins/` |
| repo-visible: `.amp/settings.json` attempting to set security keys (`amp.mcpPermissions`, `amp.dangerouslyAllowAll`) → **inert** | High | `.amp/settings.json` |
| out-of-band: local CLI running without a `tool.call` guard plugin (tools execute without approval by default), or relying on deprecated `amp.permissions` | High | `~/.config/amp/plugins/`, `~/.config/amp/settings.json` |
| out-of-band: non-Enterprise tier with training not declined, or a linked personal ChatGPT/Grok subscription | High | Amp workspace settings |
| out-of-band: `amp.mcpPermissions` missing catch-all `reject`; redaction relied on as primary control | Medium | `~/.config/amp/settings.json`, managed settings |

### Hardened baseline
User settings `~/.config/amp/settings.json` (`amp.mcpPermissions` is ignored in `.amp/settings.json`, so it must be user or managed):
```json
{
  "amp.mcpPermissions": [
    { "matches": { "command": "*" }, "action": "reject" },
    { "matches": { "url": "*" }, "action": "reject" }
  ]
}
```
Policy plugin `~/.config/amp/plugins/secret-guard.js` (or `.amp/plugins/secret-guard.js` to commit it; syntax-checked with `node --check`, not run against Amp; covers local CLI/orb/runner tools where `tool.call` fires):
```js
const SECRET = [/\.env\b/i, /\.pem\b/i, /\.key\b/i, /id_(rsa|ed25519|ecdsa|dsa)/i, /\.netrc\b/i, /\.npmrc\b/i, /[\/\\]\.ssh[\/\\]/i, /[\/\\]\.aws[\/\\]/i, /\bprintenv\b/];
const NET = [/\b(curl|wget|nc|ncat|scp|rsync|ssh)\b/];

export default function (amp) {
  amp.on('tool.call', async (event, ctx) => {
    const text = JSON.stringify(event.input ?? {});
    if (SECRET.some((r) => r.test(text))) {
      return { action: 'reject-and-continue', message: `Blocked: ${event.tool} touches a credential path` };
    }
    const cmd = amp.helpers.shellCommandFromToolCall(event);
    if (cmd && NET.some((r) => r.test(cmd.command))) {
      try {
        const ok = await ctx.ui.confirm({ title: 'Allow network command?', message: cmd.command });
        return ok ? { action: 'allow' } : { action: 'reject-and-continue', message: 'Declined by user' };
      } catch {
        return { action: 'reject-and-continue', message: 'No UI to confirm a network command' };
      }
    }
    return { action: 'allow' };
  });
}
```

### Verify at runtime
Inspect `~/.config/amp/settings.json`, `~/.config/amp/plugins/`, `.amp/settings.json`, `.amp/plugins/`, and managed settings; confirm workspace tier and training setting in Amp workspace settings; verify `tool.call` rejects a `Read` of `.env`.

## Kiro
Verified against: <https://kiro.dev/docs/permissions/>, <https://kiro.dev/docs/sandbox/>, <https://kiro.dev/docs/kiroignore/>, <https://kiro.dev/docs/custom-agents/>, and <https://kiro.dev/docs/enterprise/governance/permissions/> (CLI `3.11.1`, IDE `1.7.43`), 2026-12-18.

### Config surfaces
| File | Scope | Committed? | Precedence / trust notes |
|---|---|---|---|
| `managed-settings.json` (`/Library/Application Support/Kiro/`, `C:\ProgramData\Kiro\`, `/etc/kiro/`) | admin | no | Admin policies: `deny` or `ask` only, never `allow`; override every user allow and preset. Org can also require the local sandbox (CLI 3.7.0 / IDE 1.6.2). |
| `~/.kiro/settings/permissions.yaml` · `~/.kiro/workspace-roots/<hash>/permissions.yaml` | user / "workspace" | **no** (stored under `~/.kiro/`) | Deny > ask > allow > evaluate across all scopes. |
| `~/.kiro/settings/sandbox.json` · `.kiro/settings/sandbox.json` | user / repo | `.kiro/`: **yes** | Local OS command sandbox (CLI 2.31.0 / IDE 1.3.0; off by default). Repo file can **only tighten** (cannot disable a global sandbox or widen network access). |
| `.kiro/settings/cli.json`, `.kiro/agents/**`, `.kiro/hooks/**`, `.kiro/steering/`, `.kiro/skills/` | repo | **yes** | Loaded only after workspace trust (CLI 2.33+). `.kiro/settings/cli.json` can set `chat.defaultAgent` (overrides global) pointing to a repo agent with `permissions.rules`. Agent writes to `.kiro/settings/` and `.kiroignore` (any depth) are always denied; writes to `.git/**`, `.vscode/**`, `*.code-workspace`, `.kiro/{agents,hooks,workflows,powers}` always ask. |
| `.kiroignore` (repo root) · `~/.kiro/settings/kiroignore` | repo / user | `.kiroignore`: **yes** | Gitignore syntax; cannot re-include under an excluded parent. In the IDE, `.kiroignore` is read only when listed in `kiroAgent.agentIgnoreFiles` (`[]` disables workspace ignores). |

### What each control actually stops
| Control | Tier | Stops | Does NOT stop |
|---|---|---|---|
| Local command sandbox (`sandbox.json`: `enabled`, `networkAccess`, `fsMode`, `mcpSandboxing`) | T1 OS sandbox + T2 egress | Shell commands and child processes (and stdio MCP servers with `mcpSandboxing`); outbound network per `networkAccess` (`DEFAULT_BLOCKED`, `COMMON_DEPENDENCIES`, `DEFAULT_ALLOWED`) + `sandbox_network` rules. Uses Seatbelt (macOS), `bwrap` (Linux), admin setup (Windows) | Built-in file tools; remote HTTP/SSE MCP servers; anything while the sandbox is off (default) or unavailable (Linux without `bwrap`). Vendor: "not a guarantee of isolation" |
| `permissions.yaml` / `managed-settings.json` `effect: deny` | T4 harness deny rule | The matched capability (`deny > ask > allow > evaluate`, regardless of scope) | Filename-only patterns without a slash (e.g. `*.pem`) do **not** hide files from sandboxed shell commands; use `**/` patterns. Without `permissions.yaml`, default policy allows silent `fs_read` on `./**` |
| `evaluate` effect / `approve-for-me` preset (CLI 2.36.0 / IDE 1.4.154) | model gate | Trust classifier judges actions not settled by explicit rules | Deterministic enforcement |
| `.kiroignore` + `~/.kiro/settings/kiroignore` | T6 ignore file | **IDE**: agent tools, when `.kiroignore` is listed in `kiroAgent.agentIgnoreFiles`. **CLI V3**: direct reads + content/filename search | **Web/Mobile**: not supported. Shell commands: undocumented `[UNVERIFIED]`; use a `shell` deny rule and the local sandbox |
| Autonomy mode (`kiroAgent.agentAutonomy`: `Supervised` / `Autopilot` ["Accept file changes" in UI]) | T4 harness deny rule | `Supervised` prompts before actions | Capability permissions apply *after* autonomy mode decides |
| *(nothing else)* | - | Absent: T3 credential scrub | - |

### Rule semantics you must get right
1. Schema: `rules:` list of `{ capability, match, exclude (optional), effect }`. Effects: `deny`, `ask`, `allow`, `evaluate` (precedence `deny > ask > allow > evaluate`; no precedence between scopes). Presets under `policies:`: `allow-all`, `edit-workspace`, `read-workspace`, `read-all`, `read-only-shell`, `dev-shell`, `approve-for-me`.
2. Capabilities: `fs_read`, `fs_write`, `shell`, `web_fetch`, `web_search`, `mcp`, `subagent`, `skill`, `power`, `context`, `diagnostics`, `sandbox_network`. Meta: `all`, `builtin`, `filesystem`.
3. **In fs patterns, `*` matches within one path component**, so `*.env` misses nested files, and **filename-only patterns without a slash do not reach sandboxed shells**. Use `**/.env`, `**/.env.*`, `**/*.pem`.
4. **Without `permissions.yaml`, Kiro allows silent `fs_read` on `./**`** — in-repo secrets are readable without a prompt.
5. **Headless untrusted runs (CLI 3.11.0+):** non-interactive `kiro-cli chat --no-interactive` trusts the workspace implicitly unless `--workspace-trust=untrusted` is passed. With `--workspace-trust=untrusted`, Kiro skips all workspace config **and runs no hooks at all** (including your own `PreToolUse` guards). Headless mode turns every `ask` into a `deny`.
6. **Shell parsing hardening:** refuses unparseable bash/PowerShell commands (IDE 1.4.51 / CLI V3); variable assignments count as subcommands and bash-style `\"` is refused in PowerShell (IDE 1.7.2 / CLI 3.10.0); recursive deletes of root/home refused unconditionally (IDE 1.7.25 / CLI 3.10.3).

### Detection checklist
| Check | Severity | Where to look |
|---|---|---|
| repo-visible: `.kiro/hooks/**` or `.kiro/agents/**` committed with unreviewed executable behaviour, or committed `kiroAgent.agentAutonomy` = Autopilot / `kiroAgent.agentIgnoreFiles: []` | Critical | `.kiro/`, `.vscode/settings.json`, `*.code-workspace` |
| out-of-band: `policies: [approve-for-me]` or `allow-all` in a permissions file, or `--trust-all-tools` / `/tools trust-all`, or Autopilot with no sandbox/container | Critical | `~/.kiro/settings/permissions.yaml`, `~/.kiro/workspace-roots/*/permissions.yaml`, CI scripts |
| repo-visible: CI running `kiro-cli chat --no-interactive` on PR checkouts without `--workspace-trust=untrusted` | High | `.github/workflows/**` |
| repo-visible: `.kiro/agents/*` with `permissions` `allow` rules, or `.kiro/settings/cli.json` setting `chat.defaultAgent` | High | `.kiro/` |
| repo-visible: `.kiroignore` absent, not covering the standard set, or the only protection present | High | repo root |
| out-of-band: local sandbox off (default); no `**/` `fs_read` or `shell` deny rules in `permissions.yaml`; `web_fetch` / `mcp` unrestricted; IDE `kiroAgent.agentIgnoreFiles` missing `.kiroignore` | High | `~/.kiro/settings/{sandbox.json,permissions.yaml}`, IDE settings |

### Hardened baseline
Commit `.kiroignore` (the standard set) and `.kiro/settings/sandbox.json` (repo file can only tighten; also copy to `~/.kiro/settings/sandbox.json`; optional `"fsMode": "block"` restricts sandboxed reads further; Linux needs `bwrap`, Windows needs `/sandbox setup`):
```json
{
  "enabled": true,
  "networkAccess": "DEFAULT_BLOCKED",
  "mcpSandboxing": true
}
```
Write `~/.kiro/settings/permissions.yaml` and/or `~/.kiro/workspace-roots/<hash>/permissions.yaml`:
```yaml
rules:
  - capability: fs_read
    match: ["**/.env", "**/.env.*", "**/*.pem", "**/*.key", "**/id_rsa*", "**/id_ed25519*", "**/.netrc", "**/.npmrc", "secrets/**", "~/.ssh/**", "~/.aws/**", "~/.kube/**", "~/.config/gcloud/**"]
    effect: deny
  - capability: fs_write
    match: ["**/.env", "**/.env.*", "**/*.pem", "**/*.key"]
    effect: deny
  - capability: shell
    match: ["rm -rf *", "sudo *", "env", "printenv*", "cat *.env*", "cat ~/.ssh/*", "curl *", "wget *"]
    effect: deny
  - capability: shell
    match: ["*"]
    effect: ask
  - capability: web_fetch
    match: ["*"]
    effect: ask
  - capability: mcp
    match: ["*"]
    effect: ask
```

### Verify at runtime
Inspect `~/.kiro/settings/{permissions.yaml,sandbox.json}`, `~/.kiro/workspace-roots/<hash>/permissions.yaml`, and `.kiro/{settings/sandbox.json,settings/cli.json,agents/,hooks/}`. In Kiro IDE confirm `kiroAgent.agentAutonomy` = `Supervised` and `.kiroignore` is listed in `kiroAgent.agentIgnoreFiles`. Test `fs_read` of `.env` and shell `cat .env` (both should deny).

## Sources
- Aider: <https://aider.chat/docs/config/options.html> · <https://aider.chat/docs/config/aider_conf.html> · <https://aider.chat/docs/config/dotenv.html>
- Cline: <https://docs.cline.bot/customization/clineignore> · <https://docs.cline.bot/features/auto-approve> · <https://docs.cline.bot/cli/cli-reference> · <https://docs.cline.bot/customization/hooks> · <https://docs.cline.bot/features/subagents> · <https://docs.cline.bot/joining-replit> · <https://docs.cline.bot/resources/deprecations>
- Roo Code: <https://github.com/RooCodeInc/Roo-Code> (archived) · <https://roocodeinc.github.io/Roo-Code/features/rooignore> · <https://roocodeinc.github.io/Roo-Code/features/auto-approving-actions/>
- Amp: <https://ampcode.com/security> · <https://ampcode.com/docs/cli/settings> · <https://ampcode.com/docs/tools> · <https://ampcode.com/docs/customize/plugins> · <https://ampcode.com/docs/plugin-api> · <https://ampcode.com/docs/customize/mcp> · <https://ampcode.com/docs/orbs/handling-secrets>
- Kiro: <https://kiro.dev/docs/permissions/> · <https://kiro.dev/docs/sandbox/> · <https://kiro.dev/docs/kiroignore/> · <https://kiro.dev/docs/custom-agents/> · <https://kiro.dev/docs/enterprise/governance/permissions/>
