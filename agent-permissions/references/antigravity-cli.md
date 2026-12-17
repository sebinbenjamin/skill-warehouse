# Antigravity CLI: hardening reference
Verified against: `antigravity.google/docs` and `antigravity.google/schemas/v1/settings.json` as of 2026-12-18; Antigravity CLI (`agy`) `v1.5.30` (2026-12-12).

Personal Google accounts (Free, Google AI Pro/Ultra) moved here from Gemini CLI on 2026-06-18; `agy` also serves Gemini 4+ models, Google Cloud PAYG, and Gemini Enterprise.

## Config surfaces

No repo-level `settings.json` overrides user permission rules. Repo-side risk sits in `.agents/` executables (hooks, MCP servers, plugins, custom agents), not settings inheritance.

| File / location | Scope | Committed to repo? | Precedence / trust notes |
|---|---|---|---|
| `~/.gemini/antigravity-cli/settings.json` | user | no | Main hardening file. Saved mode `0600` with sparse persistence (defaults omitted on write). Schema: `https://antigravity.google/schemas/v1/settings.json`. |
| CLI flags (`--sandbox`, `--mode`, `--dangerously-skip-permissions`, `--settings <json-or-file>`) | invocation | - | Override `settings.json` for one session without writing to disk. |
| `~/.gemini/config/hooks.json` · `<workspace>/.agents/hooks.json` | user / repo | yes (repo) | Lifecycle hooks. **`hooks` inside `settings.json` is deprecated and ignored.** Repo hooks require workspace trust. |
| `~/.gemini/config/mcp_config.json` · `<workspace>/.agents/mcp_config.json` | user / repo | yes (repo) | MCP server definitions. On name collision, the already-running server keeps the name. |
| `~/.gemini/config/agents/` · `<workspace>/.agents/agents/` | user / repo | yes (repo) | Custom subagents (`<name>.md` or `<name>/agent.md`) and `agents.json` discovery manifests. |
| `~/.gemini/config/plugins/` · `<workspace>/.agents/plugins/` | user / repo | yes (repo) | Bundled plugins (`plugin.json`), which can ship executables, MCP servers, hooks, and skills. |
| Gemini Admin Console · Google Cloud console · MDM `admin_settings.json` | org / machine | no | Enterprise ceiling. Admin Console sets a **Permission preset** and strips wildcard allows below Turbo. Cloud console (`Gemini Enterprise > Settings > AI developer tools`) sets outside-workspace policy (default `Deny`), terminal execution (`Require review`), sandbox (`Disabled`), browser (`Disabled`), MCP (`Disabled` + allowlist), plugins (`Enabled`), and VPC-SC / Cloud Audit Logs. |

## What each control actually stops

| Control | Tier | Stops | Does NOT stop |
|---|---|---|---|
| `permissions.deny` / `ask` / `allow` (`action(target)`) | T4 harness deny rule | Matched `read_file`, `write_file`, `read_url`, `execute_url`, `command`, `mcp`, and `unsandboxed` (enterprise only) calls. Strict **Deny > Ask > Allow**; rules override modes | Unparseable rules (silently ignored); `unsandboxed(...)` on personal accounts (ignored with warning); indirect shell access when commands are broadly allowed |
| Native OS sandbox (`enableTerminalSandbox: true`, `--sandbox`, or `auto` mode) | T1 OS sandbox | Linux namespaces (`bubblewrap`), macOS Seatbelt (`sandbox-exec`), Windows AppContainer (Win11 24H2+ Aug 2026 update). Default blocks `~/.ssh`, `.env`, `~/.git-credentials`, user config dirs (`~/.config`, `~/Library/Application Support`, `AppData\Roaming`), and **all outbound network** | Workspace writes and build caches; paths added by `read_file`/`write_file` allow rules; **anything on unsupported OSes** (inert since `v1.4.4+`) |
| `read_url(domain)` allowlist (with sandbox on) | T2 egress allowlist | Outbound network from sandboxed commands to any host not listed | Upload to an allowed host; egress when `sandboxProxy` is set (your HTTP proxy must enforce `read_url` rules) |
| `agentMode` / `toolPermission` | T4 harness deny rule / M model gate | `agentMode: ""` (`default`) prompts on edits; `toolPermission: "strict"` prompts before every tool including reads, overriding `auto` and allow rules | In `auto` mode, out-of-sandbox command evaluation is a **model gate (M)**, not deterministic enforcement |
| Workspace trust / Restricted Mode | T4 harness deny rule | Untrusted repos loading `.agents/mcp_config.json`, `.agents/hooks.json`, custom agents, workflows, and repo plugin executables | Inert rules and skills; anything once the folder is recorded in `trustedWorkspaces` |
| Hooks (`~/.gemini/config/hooks.json`, `<workspace>/.agents/hooks.json`) | T5 hook | Whatever the hook script blocks | Nothing by default; repo `.agents/hooks.json` is also an arbitrary code execution surface once trusted |
| Skills (`.agents/skills/`, `~/.gemini/config/skills/`) | T7 instruction file | Nothing; steering and slash commands only. Reads `.agents/skills/` (legacy `.agent/skills/`), **not** `.gemini/skills/` | Any tool call. `disable-model-invocation` is **not** documented in `antigravity.google/docs/skills` — do not rely on it for enforcement |

## Rule semantics you must get right

1. **Strict `Deny > Ask > Allow`.** Explicit rules in `permissions` override `agentMode`, `toolPermission`, and defaults. Allowing `write_file` implies `read_file` on that path; denying `read_file` immediately blocks `write_file` on that path. Windows paths are normalised by stripping drive letters and converting `\` to `/`. No space is allowed before `(`; rules the CLI cannot parse are silently ignored.
2. **`auto` is the default mode (`v1.5.7+`)** on personal and GCP PAYG accounts where the OS sandbox works (unavailable on Workspace/Enterprise). It auto-approves workspace edits, **allows outside-workspace reads without prompting (`v1.5.14+`)**, auto-approves safe edits in other VCS repos and non-replacing additions, runs commands in the sandbox, and model-evaluates unsandboxed commands. Set `agentMode: ""` to force default mode.
3. **`toolPermission` modes:** `request-review` (default outside `auto`), `proceed-in-sandbox`, `strict` (prompts before every tool including reads, overriding `auto` and allow rules), and `always-proceed` (`--dangerously-skip-permissions`, overrides `auto`, still respects `ask` and `deny`).
4. **Windows command rules are exact-match only (`v1.5.8+`).** On `PowerShell`, `pwsh`, and `cmd`, `command(prefix)` requires an exact full-line match unless `regex:` is used.
5. **POSIX shell prefix matching falls back to exact match** whenever a command contains command/process substitution (`$()`, backticks, `<()`), arithmetic `$((...))`, brace expansion, network/fd redirections, subcommand-executing flags (`git -c core.pager=...`, `tar --to-command`), or execution-hijacking env vars (`PATH`, `HOME`, `LD_*`, `DYLD_*`, `BASH_ENV`, `GIT_CONFIG*`, `GIT_SSH_COMMAND`, `GIT_EXTERNAL_DIFF`, `NODE_OPTIONS`, `PYTHONPATH`, `LESSOPEN`).
6. **Sandbox unavailable fallback (`v1.4.4+`).** On Windows 10, older Windows 11 builds, or containers blocking unprivileged user namespaces, `--sandbox` and `enableTerminalSandbox` are inert, `proceed-in-sandbox` falls back to `request-review`, and `auto` mode is disabled.
7. **`hooks` and `enableTelemetry` in `settings.json` are ignored.** Both keys are deprecated in the schema. Hooks live in `hooks.json`; telemetry is an account setting in `/config` and is stripped from `settings.json` on save.
8. **Training and retention terms depend on account tier.** Personal Google Accounts (Free, AI Pro/Ultra) record interactions for product/ML improvement and human review **unless** **Enable Telemetry** is disabled in Account settings. Certain third-party models on consumer Antigravity **require** telemetry on, are ineligible for Zero Data Retention (ZDR), and keep 30-day safety retention. Gemini for business (Team plans) and Google Cloud / Gemini Enterprise do **not** train on interactions by default. Using Antigravity OAuth in third-party harnesses violates the ToS; wrapping `agy` via ACP (`agy acp`), subagents, or headless mode is permitted.

## Detection checklist

**Repo-visible** (`.agents/**`, scripts, CI):

| Check | Severity | Where to look |
|---|---|---|
| `--dangerously-skip-permissions` in scripts, Makefiles, CI, or docs without container isolation | Critical | `.github/workflows/**`, `Makefile`, `package.json`, `README*` |
| Unreviewed `.agents/hooks.json` (code execution once workspace is trusted) | Critical | `<workspace>/.agents/hooks.json` |
| `.agents/mcp_config.json` with unvetted local commands or remote endpoints receiving secrets | Critical | `<workspace>/.agents/mcp_config.json` |
| `.agents/plugins/` shipping executables, MCP servers, or hooks | High | `<workspace>/.agents/plugins/**` |
| `.agents/agents/` defining subagents with broad `tools` or `commandExecutionPolicy: "eager"` | High | `<workspace>/.agents/agents/**`, `.agents/agents.json` |
| `--mode auto` or `--settings` overrides loosening controls in repo scripts or CI | High | `.github/workflows/**`, `Makefile`, `package.json` |

**Must verify out-of-band** (user / machine / account / admin console):

| Check | Severity | Where to look |
|---|---|---|
| `toolPermission: "always-proceed"` in user settings | Critical | `~/.gemini/antigravity-cli/settings.json` |
| Personal account with **Enable Telemetry** left on, or third-party consumer models requiring telemetry on sensitive code | High | `/config` → Account telemetry settings |
| `agentMode: "auto"` (or unset) allowing unprompted outside-workspace reads without explicit credential `permissions.deny` rules | High | `~/.gemini/antigravity-cli/settings.json` |
| `allowNonWorkspaceAccess: true` | High | `~/.gemini/antigravity-cli/settings.json` |
| `enableTerminalSandbox: false` or running on an OS/container where the native sandbox is unavailable | High | `~/.gemini/antigravity-cli/settings.json`, OS/kernel check |
| `sandboxProxy` set to a proxy that does not enforce `read_url` egress rules | High | `~/.gemini/antigravity-cli/settings.json` |
| Broad `permissions.allow` wildcards (`command(*)`, `mcp(*)`, `read_url(*)`) or unexpected `trustedWorkspaces` | Medium | `~/.gemini/antigravity-cli/settings.json` |
| Enterprise console: outside-workspace policy, terminal auto-execution, sandbox, browser, and MCP allowlist | Medium | Gemini Admin Console / Google Cloud console |

## Hardened baseline

Write this to **`~/.gemini/antigravity-cli/settings.json`** (`0600`). There is no repo-level `settings.json` to commit.

```json
{
  "$schema": "https://antigravity.google/schemas/v1/settings.json",
  "agentMode": "",
  "toolPermission": "request-review",
  "enableTerminalSandbox": true,
  "allowNonWorkspaceAccess": false,
  "permissions": {
    "deny": [
      "read_file(~/.ssh)",
      "read_file(~/.aws)",
      "read_file(~/.kube)",
      "read_file(~/.config/gcloud)",
      "read_file(~/.git-credentials)",
      "read_file(**/.env)",
      "read_file(**/.env.*)",
      "read_file(**/*.pem)",
      "read_file(**/*.key)",
      "command(printenv)",
      "command(env)"
    ],
    "ask": [
      "command(git push)",
      "command(gh)",
      "mcp(*)"
    ],
    "allow": []
  }
}
```

Use `"toolPermission": "strict"` on high-sensitivity repos to require approval before every read as well. If you rely on `auto` mode, keep the `permissions.deny` block above because `auto` permits outside-workspace reads by default (`v1.5.14+`). On Windows, remember `command(git push)` matches only the exact line; use `command(regex:^git\s+push\b)` if you want to catch flags.

**Not settable from `settings.json`:** account telemetry (`/config` on personal accounts), hooks (`~/.gemini/config/hooks.json`), and enterprise ceilings (Gemini Admin Console, Google Cloud console, or MDM `admin_settings.json`).

## Verify at runtime

- Inspect `~/.gemini/antigravity-cli/settings.json` (mode `0600`) and run `/permissions` to confirm every `deny` and `ask` rule parsed cleanly (unparseable rules are silently dropped).
- In a sandboxed shell, run `cat ~/.ssh/id_rsa` and `curl https://example.com`: both should fail by default. On Windows 10 or restricted containers, confirm the sandbox is actually active rather than silently inert.
- Test `read_file` on `.env` and `~/.ssh/config`: expect a policy denial.
- Check `<workspace>/.agents/` for `hooks.json`, `mcp_config.json`, `plugins/`, and `agents/` before trusting a repository.
- On personal accounts, verify **Enable Telemetry** is off in `/config` and confirm no third-party consumer model requiring telemetry is selected.

## Sources

- <https://antigravity.google/schemas/v1/settings.json>
- <https://antigravity.google/docs/permissions>
- <https://antigravity.google/docs/sandbox>
- <https://antigravity.google/docs/settings>
- <https://antigravity.google/docs/cli/modes>
- <https://antigravity.google/docs/workspace-trust>
- <https://antigravity.google/docs/skills>
- <https://antigravity.google/docs/subagents>
- <https://antigravity.google/docs/business/security>
- <https://antigravity.google/terms>
- <https://antigravity.google/changelog>
