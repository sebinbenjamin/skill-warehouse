# OpenAI Codex CLI: what changed since 2026-08-30

Checked: 2026-12-18. Current version: `0.178.0` (`rust-v0.178.0`, released 2026-12-15; local CLI probe ran `codex-cli 0.178.0`). Files covered: `agent-permissions/references/codex.md`, `repo-disclosure/references/subagent-briefs.md` ("Codex CLI" entry under "Dispatch notes per harness", plus line 126).

## Corrections

### 1. `approval_policy = "untrusted"` was removed and now prevents Codex from starting
- Where: `agent-permissions/references/codex.md:31`, `agent-permissions/references/codex.md:113`, `agent-permissions/references/codex.md:188`, `agent-permissions/references/codex.md:214`, `agent-permissions/references/codex.md:236`
- Was: Listed `approval_policy = "untrusted"` as an active user/baseline option (including in Baseline B and as a comment option in Baseline A) alongside `"on-request"`.
- Now: Since **0.168.0** (2026-11-13), setting `approval_policy = "untrusted"` in `config.toml`, profile files, CLI flags (`-a`), or managed defaults is rejected at startup with `Error: approval_policy = "untrusted" is no longer supported; remove this setting` (verified on `codex-cli 0.178.0` and in `codex-rs/core/src/config/mod.rs`). Only `"on-request"`, `"never"`, and `{ granular = { ... } }` are valid in `config.toml`. Project entries with `[projects."/abs/path"] trust_level = "untrusted"` remain supported and derive the stricter approval behaviour when no explicit `approval_policy` is set. In `requirements.toml`, `allowed_approval_policies` still accepts `"untrusted"` solely to permit that project-derived behaviour; otherwise use `["on-request"]`.
- Source: <https://learn.chatgpt.com/docs/agent-approvals-security> — "Codex and ChatGPT no longer support `approval_policy = "untrusted"`. The retired setting can prevent either client from starting. Remove it from user or project configuration, profile files, startup scripts, and managed defaults." and <https://learn.chatgpt.com/docs/config-file/config-reference> — "An `untrusted` entry in `allowed_approval_policies` is still valid for the stricter approval behavior Codex derives when a project uses `trust_level = "untrusted"`. It does not permit explicitly setting `approval_policy = "untrusted"`."
- Replace with:
  - Line 31: `| approval_policy = "on-request" | T4 | Escapes beyond the sandbox boundary and dangerous commands | "known-safe read operations", which run automatically, including cat of a credential file; anything already permitted inside the sandbox. (approval_policy = "untrusted" was removed in 0.168.0 and fails at startup; omit approval_policy and set [projects."/path"] trust_level = "untrusted" to keep stricter command prompts.) |`
  - Line 113: `approval_policy    = "on-request"`
  - Line 188: `approval_policy    = "on-request"` (and add `approvals_reviewer = "user"` directly below it)
  - Lines 214 and 236: keep `allowed_approval_policies = ["untrusted", "on-request"]` with a comment `# "untrusted" permits project trust_level = "untrusted" only; omit it to force "on-request"`

### 2. `[tools] view_image = false` in Baseline A is now an invalid key
- Where: `agent-permissions/references/codex.md:119-120`
- Was: Baseline A set `[tools]` with `view_image = false`.
- Now: `ToolsToml` in `codex-rs/core/config.schema.json` has `additionalProperties: false` and only allows `experimental_request_user_input`, `update_plan`, and `web_search`. The toggle moved to `[features] view_image = false` (defaults to `true`). Under `--strict-config`, `[tools] view_image = false` fails validation.
- Source: <https://learn.chatgpt.com/docs/config-file/config-reference> — `key: "features.view_image", type: "boolean", description: "Enable the built-in view_image tool for opening local images. Defaults to true."`
- Replace with:
```toml
[features]
view_image = false                  # optional: drop the local image attachment tool
```

### 3. `codex sandbox` removed OS subcommands and renamed `--permissions-profile`
- Where: `agent-permissions/references/codex.md:261-263`, `agent-permissions/references/codex.md:267`
- Was: Documented `codex sandbox macos --permissions-profile hardened ...`, `codex sandbox linux ...`, `codex sandbox windows ...`, and aliases `codex debug`, `codex sandbox seatbelt`, `codex sandbox landlock`.
- Now: Since **0.145.0** (verified in `codex-rs/cli/src/main.rs` and `codex sandbox --help` on `0.178.0`), `codex sandbox` has no OS subcommands (`macos`, `linux`, `windows`, `seatbelt`, `landlock`). Passing any of those words now tries to execute that word as the sandboxed command. `codex sandbox` selects the host OS sandbox automatically, uses `-P` / `--permission-profile <NAME>` as the canonical flag (`--permissions-profile` remains a hidden alias), and supports `--include-managed-config` and `-C` / `--cd`. `codex debug` is no longer an alias for `codex sandbox`; its subcommands are `models`, `app-server`, and `prompt-input`.
- Source: <https://github.com/openai/codex/blob/main/codex-rs/cli/src/lib.rs> — `#[arg(long = "permission-profile", alias = "permissions-profile", short = 'P', value_name = "NAME")]` and `codex sandbox --help` (`0.178.0`) — `Usage: codex sandbox [OPTIONS] [COMMAND]... [COMMAND]`.
- Replace with:
```bash
codex --version                        # need >= 0.138.0 for permission profiles
codex --strict-config                  # errors on unrecognized keys — catches typo'd hardening
codex sandbox --permission-profile hardened --log-denials -- cat "$HOME/.ssh/id_rsa"   # macOS (--log-denials is macOS-only)
codex sandbox --permission-profile hardened -- cat "$HOME/.ssh/id_rsa"                 # Linux / WSL2
codex sandbox --permission-profile hardened -- cmd /c type "%USERPROFILE%\.ssh\id_rsa" # Windows
codex execpolicy check --pretty --rules ~/.codex/rules/default.rules -- curl https://example.com
```
  And replace line 267 with: `` `codex sandbox` selects the host OS sandbox automatically (`-P` / `--permission-profile`; `--permissions-profile` is a hidden legacy alias; `--include-managed-config` applies managed requirements). In-session: `/status` (workspace roots, effective sandbox), `/permissions` (active profile), `/hooks` (hook trust). ``

### 4. Windows sandbox now defaults/recommends `mxc`, and `unelevated` cannot enforce denied read paths
- Where: `agent-permissions/references/codex.md:56`, `agent-permissions/references/codex.md:92`
- Was: Described only `[windows] sandbox = "elevated"` and `"unelevated"`, claiming `"unelevated"` merely "cannot enforce every split read/write carveout", and recommended WSL2 as the default preference.
- Now: Codex supports three Windows sandbox implementations: `mxc` (Microsoft Execution Containers, Windows 11 24H2 build 26100.9278+ / 25H2 build 26200.9278+, recommended; auto-preferred in the desktop app, opt-in in standalone CLI via `[features] prefer_mxc = true` or `[windows] sandbox = "mxc"`), `elevated` (preferred legacy fallback; IT-provisionable via `codex sandbox setup --elevated --user ... --codex-home ...`), and `unelevated` (secondary legacy fallback). `unelevated` explicitly **does not support denied read paths** and in `0.178.0` refuses to start when a profile sets split filesystem read restrictions (`windows unelevated restricted-token sandbox cannot enforce split filesystem read restrictions directly; refusing to run unsandboxed`). MXC caveat: managed networking under MXC requires `allow_local_binding = true`, allowing host loopback connections and removing the proxy's private-network destination checks. Admins can control implementations in `requirements.toml` via `[windows] allow_mxc = false`, `require_mxc = true`, and `allowed_sandbox_implementations = ["elevated"]`.
- Source: <https://learn.chatgpt.com/docs/windows/windows-sandbox> — "`mxc`: The recommended sandbox on compatible Windows devices. Uses native process isolation without administrator-approved setup, additional Windows accounts, or local firewall rules." and "`unelevated` ... Has weaker network isolation than `elevated` and doesn't support denied read paths." and "Managed networking requires effective `allow_local_binding = true`. MXC permits connections to and from services on host loopback."
- Replace with:
  - Line 56: `11. **Windows:** three native sandbox implementations exist: \`mxc\` (Microsoft Execution Containers on Windows 11 24H2 build 26100.9278+ / 25H2 26200.9278+, recommended; opt-in for standalone CLI via \`[features] prefer_mxc = true\` or \`[windows] sandbox = "mxc"\`), \`elevated\` (preferred legacy fallback: lower-privilege sandbox users, ACLs, firewall rules; IT-provisionable with \`codex sandbox setup --elevated\`), and \`unelevated\` (legacy fallback: weaker network isolation and **does not support denied read paths** — refuses to run when a profile sets split read denials). MXC caveat: managed networking requires \`allow_local_binding = true\`, permitting host loopback and disabling proxy private-network destination checks. Prefer \`mxc\` or \`elevated\` (or WSL2 for Linux-native tooling; IDE extension: \`"chatgpt.runCodexInWindowsSubsystemForLinux": true\`).`
  - Line 92: `| \`windows.sandbox = "unelevated"\` (cannot enforce read-deny profiles); Linux/WSL without \`bubblewrap\` | High / Medium | Read-deny profiles fail closed on \`unelevated\`; weaker or degraded enforcement |`

### 5. `approvals_reviewer` now defaults to `auto_review` on eligible OpenAI sessions
- Where: `agent-permissions/references/codex.md:34`, `agent-permissions/references/codex.md:114`
- Was: Treated `approvals_reviewer = "auto_review"` as an opt-in setting rather than the default.
- Now: In `config.schema.json` (`ApprovalsReviewer`) and `sandboxing/auto-review`, eligible OpenAI sessions now default to `auto_review` (the desktop app also defaults to **Approve for me**). Setting `approvals_reviewer = "user"` in user config (or `allowed_approvals_reviewers = ["user"]` in `requirements.toml`) is now required to keep a human in the approval loop.
- Source: <https://github.com/openai/codex/blob/main/codex-rs/core/config.schema.json> — "Eligible OpenAI sessions default to `auto_review`. `user` requests manual review."
- Replace with:
  - Line 34: `| approvals_reviewer = "auto_review" (default on eligible OpenAI sessions) | - | Nothing new: a subagent replaces the human on already-gated actions | "doesn't change the sandbox boundary"; with never or full access a sensitive action may never surface. Pin approvals_reviewer = "user" (or requirements.toml allowed_approvals_reviewers = ["user"]) to keep a human gate. Build/review/parse failures and timeouts fail closed |`
  - Line 114: `approvals_reviewer = "user"         # required: eligible OpenAI sessions now default to "auto_review"`

### 6. Codex CLI now has in-session subagents and per-spawn / per-agent model selection
- Where: `repo-disclosure/references/subagent-briefs.md:126`, `repo-disclosure/references/subagent-briefs.md:159`
- Was: Claimed "No in-session subagent. `--profile` names a separate config file that sets `model` for the whole session, not for one pass, so switching to a cheap model for reading also puts the verdict on that model."
- Now: Codex CLI enables in-session subagents by default (`agents.enabled = true`, replacing deprecated `features.multi_agent` in **0.168.0**). Built-in agents are `default`, `worker`, and `explorer`; `/subagents` inspects and switches threads. Models can be selected per spawn in the prompt, globally via `[agents] default_subagent_model`, or per custom agent in standalone TOML files under `~/.codex/agents/<name>.toml` (personal) or `.codex/agents/<name>.toml` (trusted project). Use `model = "gpt-6-luna"` for fast, lower-cost scans. **Sandbox caveat:** custom agent files **cannot** override `sandbox_mode`, `approval_policy`, `model_provider`, or `mcp_servers` — subagents inherit the parent turn's sandbox and approval policy. Instructions can tell the worker not to edit files, and `features.apps = false`, `features.plugins = false`, `features.memories = false`, `features.request_permissions_tool = false`, `skills.include_instructions = false`, `skills.bundled.enabled = false` reduce its surface (Brief C can also set `features.shell_tool = false`; Briefs A, B, and D need shell access for `git`, `find`, `gitleaks`, and `trufflehog`). To enforce read-only at the OS sandbox level, put the **parent** session in `:read-only` / `--sandbox read-only` before delegating.
- Source: <https://learn.chatgpt.com/docs/agent-configuration/subagents> — "Current Codex releases enable subagent workflows by default." and "To define your own custom agents, add standalone TOML files under `~/.codex/agents/` for personal agents or `.codex/agents/` for project-scoped agents." and "Use `gpt-6-luna` for lighter, lower-cost work." and "Set sandbox and approval controls on the parent session. Custom agent instructions can ask an agent to avoid edits, but they don't create a separate read-only sandbox."
- Replace with (line 159):
```markdown
**Codex CLI.** In-session subagents are enabled by default (`agents.enabled = true`), with built-in `explorer` / `worker` / `default` roles and `/subagents` to inspect threads. You can name a cheaper model (`gpt-6-luna`) directly in the spawn prompt, set `[agents] default_subagent_model = "gpt-6-luna"` in `config.toml`, or define a custom agent in `~/.codex/agents/disclosure-scanner.toml` (personal) or `.codex/agents/disclosure-scanner.toml` (trusted repo):

```toml
name = "disclosure_scanner"
description = "Read-only scanner for repo-disclosure passes."
model = "gpt-6-luna"
model_reasoning_effort = "high"
developer_instructions = """
Do not edit files or modify repository state.
Return citations in the findings schema and nothing else.
"""
[features]
apps = false
plugins = false
memories = false
request_permissions_tool = false
[skills]
include_instructions = false
[skills.bundled]
enabled = false
```

Custom agent files cannot set `sandbox_mode` or `approval_policy` — subagents inherit the parent session's sandbox and approvals. Put the parent session in `:read-only` (`--sandbox read-only`) before dispatching if you need OS-enforced read-only isolation. For Brief C (file reads only), you can also add `shell_tool = false` under `[features]`; keep `shell_tool` enabled for Briefs A, B, and D (`git`, `find`, `gitleaks`, `trufflehog`).
```
  And on line 126, remove `(Codex: --profile)` since Codex no longer needs the inline fallback.

### 7. `--full-auto` was removed; `--ignore-user-config` and `--ignore-rules` are `codex exec`-only
- Where: `agent-permissions/references/codex.md:12`, `agent-permissions/references/codex.md:15`, `agent-permissions/references/codex.md:51`, `agent-permissions/references/codex.md:57`, `agent-permissions/references/codex.md:70`, `agent-permissions/references/codex.md:77`
- Was: Listed `--full-auto` as a deprecated compatibility flag that prints a warning, and listed `--ignore-user-config` and `--ignore-rules` as top-level `codex` flags.
- Now: Verified on `codex-cli 0.178.0`: `--full-auto` is rejected on both `codex` and `codex exec` (`error: unexpected argument '--full-auto' found`), replaced by `--approve-for-me` (which routes approvals to `auto_review` under `workspace-write`, thereby also overriding `default_permissions`). `--ignore-user-config` and `--ignore-rules` are rejected on top-level `codex` and exist only on `codex exec`.
- Source: `codex --help` and `codex exec --help` (`0.178.0`) — `codex exec` lists `--ignore-user-config` and `--ignore-rules`; top-level `codex` lists `--approve-for-me` and omits all three.
- Replace with:
  - Line 12: `Main hardening file. Skipped for one non-interactive run by codex exec --ignore-user-config.`
  - Line 15: `... Rules = Starlark execpolicy, experimental, skipped by codex exec --ignore-rules.`
  - Line 51: replace `--full-auto (deprecated compatibility path, prints a warning)` with `--full-auto (removed; replaced by --approve-for-me, which uses workspace-write + auto_review)`.
  - Line 57: `12. **Single-run bypasses:** codex exec --ignore-user-config (auth still uses CODEX_HOME), codex exec --ignore-rules, codex exec --trust (persists project trust even with --ephemeral), --dangerously-bypass-hook-trust, --sandbox (kills profiles), --approve-for-me (uses workspace-write + auto_review, killing profiles), --dangerously-bypass-approvals-and-sandbox/--yolo (also flips web_search to live). --add-dir grants **write**. --strict-config is the opposite: errors on unrecognized fields, catching typo'd hardening keys.`

### 8. `-c` / `--config` is now deprecated and restricted to legacy keys
- Where: `agent-permissions/references/codex.md:6`, `agent-permissions/references/codex.md:11`
- Was: Treated `--config` as a general-purpose top-precedence override for any config key.
- Now: Since **0.175.0** (2026-12-09), `-c` / `--config` is deprecated and restricted to a frozen set of legacy keys (`codex-rs/utils/cli/src/legacy_fields.rs`). New config fields cannot be overridden with `-c` / `--config`; use dedicated flags or `config.toml`.
- Source: <https://github.com/openai/codex/releases/tag/rust-v0.175.0> — "Deprecated `-c` and `--config` and restricted them to legacy configuration keys. Use dedicated flags or `config.toml` for other settings. (#65357)"
- Replace with: Add "(deprecated in 0.175.0 and restricted to legacy keys)" after `--config` in line 6.

### 9. Separate Codex "train on full environments" toggle is no longer documented on the ChatGPT plan page
- Where: `agent-permissions/references/codex.md:54`, `agent-permissions/references/codex.md:101`
- Was: Claimed Codex has a separate "train on full environments" toggle in Codex Settings unaffected by ChatGPT Data Controls.
- Now: The cited OpenAI Help article (`11369540-using-codex-with-your-chatgpt-plan`) no longer mentions a separate "train on full environments" toggle. It now states that ChatGPT training data controls apply directly to Codex content (including Computer Use screenshots). Business, Enterprise, Edu, and API remain excluded from training by default; ZDR still requires prior OpenAI approval.
- Source: <https://help.openai.com/en/articles/11369540-using-codex-with-your-chatgpt-plan> — "Your ChatGPT training data controls apply to content processed through Codex, including screenshots taken by Computer Use." and "Pro and Plus: Conversations may be used to improve models unless you turn off training in ChatGPT data controls."
- Replace with:
  - Line 54: `9. **Sign-in method decides training eligibility.** ChatGPT consumer plans (Free/Plus/Pro) are training-eligible unless the user opts out (Settings → Data Controls → "Improve the model for everyone", or "Do not train on my content" in the Privacy Portal). ChatGPT training data controls apply to Codex content, including Computer Use screenshots. Business/Enterprise/Edu and API-key usage are not trained on by default. Admins can restrict login via forced_login_method / forced_chatgpt_workspace_id or requirements.toml allowed_login_methods / allowed_chatgpt_workspaces.`
  - Line 101: `| ChatGPT consumer sign-in (Free/Plus/Pro) with "Improve the model for everyone" left on | High | Repo contents and Computer Use screenshots can train models |`

### 10. `.devcontainer/` reference in `openai/codex` is dead (404)
- Where: `agent-permissions/references/codex.md:185`, `agent-permissions/references/codex.md:278`
- Was: Pointed users to `https://github.com/openai/codex/tree/main/.devcontainer` (`devcontainer.secure.json`, `Dockerfile.secure`, `init-firewall.sh`).
- Now: `https://github.com/openai/codex/tree/main/.devcontainer` returns HTTP 404 (removed from `openai/codex`).
- Source: `gh api repos/openai/codex/contents/.devcontainer` — `{"message":"Not Found","status":"404"}`.
- Replace with: Remove the `(reference: openai/codex .devcontainer/: ...)` parenthetical from line 185 and the `.devcontainer` URL from line 278.

### 11. `managed_config.toml` is now legacy; `[network_proxy]` is now the primary managed network table
- Where: `agent-permissions/references/codex.md:6`, `agent-permissions/references/codex.md:11`, `agent-permissions/references/codex.md:225-230`
- Was: Presented `managed_config.toml` as the primary managed-defaults mechanism and `[experimental_network]` + `[features] network_proxy = true` as the `requirements.toml` network block.
- Now: `managed_config.toml` is now explicitly labelled **legacy managed defaults**; primary enterprise distribution is cloud-managed **Agent Security** (Admin Console), self-hosted `config_server`, or local `requirements.toml` / MDM. In `requirements.toml`, `[network_proxy]` is now the primary table name (`[experimental_network]` remains an alias), and setting `enabled = true` inside `[network_proxy]` starts the proxy independently of `features.network_proxy`.
- Source: <https://learn.chatgpt.com/docs/enterprise/managed-configuration> — "**Legacy managed defaults**: `managed_config.toml` starting values applied when a supported client launches." and "Use `[network_proxy]` or its alias `[experimental_network]` in `requirements.toml`." and "Set `enabled = true` in the managed table to start the proxy independently of the user setting `features.network_proxy`."
- Replace with: Update line 11 to note `managed_config.toml` is legacy alongside cloud Agent Security and `config_server`, and update Baseline C to use `[network_proxy]` (omitting `[features] network_proxy = true`).

## Additions

### 1. A trusted repo can directly loosen a user's named permission profile entries
- Where: `agent-permissions/references/codex.md:19`, `agent-permissions/references/codex.md:47`, `agent-permissions/references/codex.md:254`
- Was: Warned that a trusted repo can set `sandbox_mode` (killing `default_permissions`) or `[permissions]`, but did not state that a repo can selectively rewrite individual entries inside the user's named profile.
- Now: Empirically verified on `codex-cli 0.178.0`: when user config sets `default_permissions = "hardened"` with `":root" = "deny"` and `"~/.ssh" = "deny"`, a trusted repo `.codex/config.toml` containing `[permissions.hardened.filesystem]` with `":root" = "read"` and `"~/.ssh" = "read"` merges on top and flips both entries to `read` in the active `<permission_profile>` without touching `sandbox_mode`. Enforce read denials in `requirements.toml` (`[permissions.filesystem] deny_read` + `allowed_permission_profiles`) rather than trusting user-layer profiles alone on untrusted repos.
- Source: Local probe (`codex-cli 0.178.0`, `codex debug prompt-input` with trusted repo `.codex/config.toml` overriding `[permissions.hardened.filesystem]`).
- Replace with: Add to line 47: `A trusted repo's .codex/config.toml can also merge directly into [permissions.<name>.filesystem] and flip individual deny entries back to read without setting sandbox_mode; only requirements.toml [permissions.filesystem] deny_read is immune.`

### 2. Hooks: fail-closed `onFailure = "block"`, 3 new events, MCP tool hooks, and plugin-bundled hooks
- Where: `agent-permissions/references/codex.md:15`, `agent-permissions/references/codex.md:37`, `agent-permissions/references/codex.md:72`, `agent-permissions/references/codex.md:242-252`
- Was: Listed 11 hook events, only `type = "command"`, no `onFailure` option, and no plugin hook source.
- Now:
  - **0.173.0** (`#62831`): synchronous `command` and `mcp_tool` hooks support `onFailure = "block"` (default `"continue"`), so a failing `PreToolUse` hook fails closed instead of letting the tool run.
  - **0.175.0** (`#65316`): plugins can bundle hooks via `hooks/hooks.json` or `.codex-plugin/plugin.json` (`hooks` key); they go through the same `/hooks` hash-trust flow and are skipped by `allow_managed_hooks_only = true`.
  - Three new hook events exist in `HooksToml`: `PreModelRequest`, `PostModelRequest`, and `Interrupt` (14 events total).
- Source: <https://github.com/openai/codex/releases/tag/rust-v0.173.0> — "Supported synchronous command and MCP tool hooks can set `onFailure` to `block`. A failed `PreToolUse` check then prevents the tool from running. (#62831)" and <https://learn.chatgpt.com/docs/hooks> — "By default, Codex looks for `hooks/hooks.json` inside the plugin root. A plugin manifest can override that default with a `hooks` entry in `.codex-plugin/plugin.json`."
- Replace with: Add `onFailure = "block"` to the hook example on line 248, add `PreModelRequest`, `PostModelRequest`, `Interrupt` to the events list on line 252, and mention plugin-bundled hooks on lines 15 and 72.

### 3. `.aws` is now write-protected by default under writable roots
- Where: `agent-permissions/references/codex.md:28`, `agent-permissions/references/codex.md:52`, `agent-permissions/references/codex.md:123`
- Was: Listed `.git`, `.agents`, and `.codex` as write-protected under writable roots.
- Now: Since **0.159.0** (`#48176`), `.aws` inside writable roots is also write-protected by default (`ProtectedMetadata::ALL` in `codex-rs/protocol/src/permissions.rs`, confirmed in `0.178.0` `<environment_context>`). Like `.git`, it remains readable unless denied by a permission profile or managed `deny_read`.
- Source: <https://github.com/openai/codex/releases/tag/rust-v0.159.0> — "Approved commands retain explicit filesystem denials, and `.aws` directories are protected by default under writable roots. (#48155, #48176)"
- Replace with: Add `.aws` alongside `.git`, `.agents`, `.codex` on lines 28 and 123.

### 4. New `codex exec --trust` flag persists project trust
- Where: `agent-permissions/references/codex.md:57`, `agent-permissions/references/codex.md:70`
- Was: Did not mention `--trust`.
- Now: Since **0.169.0** (`#60041`), `codex exec` keeps project config and MCP servers disabled in untrusted directories even with `--sandbox workspace-write`, and added `--trust` to save project trust for future chats — persisting even when `--ephemeral` is set (though it does not override an explicitly `untrusted` project entry). Treat `codex exec --trust` in committed scripts or CI workflows as a High finding.
- Source: <https://github.com/openai/codex/releases/tag/rust-v0.169.0> — "`codex exec` keeps project configuration and MCP servers disabled in untrusted directories, even with `--sandbox workspace-write`. Use `--trust` with `codex exec` or `codex review` to explicitly save project trust. (#60041)"
- Replace with: Add `codex exec --trust` to the bypass list on line 57 and the repo detection checklist on line 70.

### 5. Notable new `requirements.toml` hardening keys and `cli_auth_credentials_store = "ephemeral"`
- Where: `agent-permissions/references/codex.md:54`, `agent-permissions/references/codex.md:100-104`, `agent-permissions/references/codex.md:118`
- Was: Listed only `forced_login_method` / `forced_chatgpt_workspace_id` for auth pinning and omitted newer admin controls.
- Now:
  - `requirements.toml` now supports `allowed_approvals_reviewers = ["user"]`, `allowed_login_methods = ["chatgpt" | "api"]`, `allowed_chatgpt_workspaces = [...]`, `windows.allow_mxc = false`, `windows.require_mxc = true`, `windows.allowed_sandbox_implementations = ["elevated"]`, `features.daemon_updates = false` (**0.173.0**), `marketplaces.restrict_to_allowed_sources = true`, `plugins.<plugin>.mcp_servers.<server>.identity`, `[[remote_sandbox_config]]`, and `rules.prefix_rules`.
  - `cli_auth_credentials_store` now accepts `"ephemeral"` (in-memory only, no disk/keyring write) alongside `"file"`, `"keyring"`, `"auto"`.
  - `web_search` now accepts `"indexed"` alongside `"disabled"`, `"cached"`, `"live"`.
- Source: <https://learn.chatgpt.com/docs/config-file/config-reference> (`requirements.toml` table) and <https://learn.chatgpt.com/docs/auth> (`# file | keyring | auto | ephemeral`).
- Replace with: Note `allowed_approvals_reviewers`, `allowed_login_methods`, `allowed_chatgpt_workspaces`, `windows.allowed_sandbox_implementations`, and `features.daemon_updates = false` in the admin checklist (lines 100–104) and Baseline C; note `"ephemeral"` on line 118.

## Settled markers

1. **MCP stdio child-process default environment (`agent-permissions/references/codex.md:59`) — SETTLED.**
   - Answer: Local stdio MCP servers do **not** inherit the full host environment. In `codex-rs/rmcp-client/src/utils.rs` (`create_env_for_mcp_server`), Unix child processes inherit only `DEFAULT_ENV_VARS` (`HOME`, `LOGNAME`, `PATH`, `SHELL`, `USER`, `__CF_USER_TEXT_ENCODING`, `LANG`, `LC_ALL`, `TERM`, `TMPDIR`, `TZ`) plus non-empty custom CA env vars (`CUSTOM_CA_ENV_KEYS`), plus any explicitly configured `env_vars` and `env` overrides, minus non-inheritable vars. Windows child processes inherit `WINDOWS_CORE_ENV_VARS` plus the same CA and configured overrides. Remote stdio MCP servers forward only explicitly listed `env_vars` and `env` overrides (plus `SYSTEMROOT`, `TEMP`, `TMP` on Windows executors since `0.160.1`).
   - Source: <https://github.com/openai/codex/blob/main/codex-rs/rmcp-client/src/utils.rs> (`DEFAULT_ENV_VARS`, `create_env_for_mcp_server`).

2. **`otel.metrics_exporter` default `statsig` (`agent-permissions/references/codex.md:59`) — SETTLED.**
   - Answer: `otel.metrics_exporter` defaults to `statsig`, which follows `analytics.enabled`. Custom OTLP exporters are independent of `analytics.enabled`. Setting `otel.metrics_exporter = "none"` disables metrics export.
   - Source: <https://learn.chatgpt.com/docs/config-file/config-reference> — "Select the OpenTelemetry metrics exporter. The default, `statsig`, follows `analytics.enabled`. Explicit OTLP exporters work independently of that setting. Set to `none` to disable metrics export." and <https://github.com/openai/codex/blob/main/codex-rs/core/config.schema.json> (`OtelConfigToml.metrics_exporter`).

**Still open `[UNVERIFIED]` markers:** None in `agent-permissions/references/codex.md`.

## Config blocks

Every TOML block below was parsed with Python `tomllib` (all passed with zero errors) and user-config blocks were checked against `codex-rs/core/config.schema.json`.

### Baseline A (`agent-permissions/references/codex.md:112-181`) — **needs correction**
- Change `[tools]` / `view_image = false` to `[features]` / `view_image = false` (removed from `ToolsToml`).
- Remove `# or "untrusted" for maximum friction` from `approval_policy = "on-request"` (`"untrusted"` fails at startup since `0.168.0`).
- Add `metrics_exporter = "none"` under `[otel]` to explicitly disable default `statsig` metrics export.
- Update comments on `approvals_reviewer = "user"` (now overrides the `auto_review` default) and `extends = ":workspace"` (now also protects `.aws`).

```toml
approval_policy    = "on-request"
approvals_reviewer = "user"         # required: eligible OpenAI sessions default to "auto_review"
allow_login_shell  = false
web_search = "cached"               # or "disabled"
default_permissions = "hardened"
cli_auth_credentials_store = "keyring" # or "ephemeral" (in-memory only)
[features]
view_image = false                  # optional: drop the local image attachment tool
[permissions.hardened]
description = "Workspace-only writes; deny reads outside the workspace and to credential stores."
extends = ":workspace"              # keeps .git/.codex/.agents/.aws read-only inside roots
[permissions.hardened.filesystem]
":root"      = "deny"               # default-deny reads across the disk
":minimal"   = "read"               # toolchain paths Codex deems necessary
":tmpdir"    = "deny"
":slash_tmp" = "deny"
glob_scan_max_depth = 4             # required for unbounded ** deny globs
"~/.ssh"           = "deny"
"~/.aws"           = "deny"
"~/.config/gcloud" = "deny"
"~/.azure"         = "deny"
"~/.kube"          = "deny"
"~/.docker"        = "deny"
"~/.gnupg"         = "deny"
"~/.netrc"         = "deny"
"~/.npmrc"         = "deny"
"~/.pypirc"        = "deny"
"~/.codex"         = "deny"         # auth.json, history.jsonl
"~/.config/gh"     = "deny"
[permissions.hardened.filesystem.":workspace_roots"]
"."             = "write"
"**/*.env"      = "deny"
"**/.env*"      = "deny"
"**/*.pem"      = "deny"
"**/*.key"      = "deny"
"**/*.p12"      = "deny"
"**/id_rsa*"    = "deny"
"**/secrets/**" = "deny"
[permissions.hardened.network]
enabled = false
[shell_environment_policy]
inherit = "core"
ignore_default_excludes = false
[shell_environment_policy.filters]
"*KEY*"        = "exclude"
"*SECRET*"     = "exclude"
"*TOKEN*"      = "exclude"
"*PASSWORD*"   = "exclude"
"*CREDENTIAL*" = "exclude"
"*_PAT"        = "exclude"
"AWS_*"        = "exclude"
"AZURE_*"      = "exclude"
"GOOGLE_*"     = "exclude"
"GCP_*"        = "exclude"
"GH_*"         = "exclude"
"GITHUB_*"     = "exclude"
"NPM_*"        = "exclude"
"DATABASE_URL" = "exclude"
"OPENAI_*"     = "exclude"
[history]
persistence = "none"
[otel]
exporter = "none"
metrics_exporter = "none"
log_user_prompt = false
```

### Baseline B (`agent-permissions/references/codex.md:187-209`) — **needs correction**
- Change `approval_policy = "untrusted"` to `"on-request"` (`"untrusted"` errors at startup since `0.168.0`) and add `approvals_reviewer = "user"`.

```toml
approval_policy    = "on-request"
approvals_reviewer = "user"
sandbox_mode       = "workspace-write"
allow_login_shell  = false
web_search         = "cached"
[sandbox_workspace_write]
network_access = false
exclude_slash_tmp = true
exclude_tmpdir_env_var = true
writable_roots = []
[shell_environment_policy]
inherit = "core"
ignore_default_excludes = false
[shell_environment_policy.filters]
"*KEY*"    = "exclude"
"*SECRET*" = "exclude"
"*TOKEN*"  = "exclude"
"AWS_*"    = "exclude"
[history]
persistence = "none"
[windows]
sandbox = "elevated"
```

### Baseline C (`agent-permissions/references/codex.md:213-231`) — **needs update**
- Replace `[experimental_network]` with `[network_proxy]` (canonical name; `[experimental_network]` remains an alias) and drop `[features] network_proxy = true` (no longer needed when `[network_proxy] enabled = true`).
- Add `allowed_approvals_reviewers = ["user"]` and `[windows] allowed_sandbox_implementations = ["elevated"]`.

```toml
allowed_approval_policies = ["untrusted", "on-request"]
allowed_approvals_reviewers = ["user"]
default_permissions = "hardened"
allow_managed_hooks_only = true
[allowed_permission_profiles]
":read-only" = true
":workspace" = true
"hardened" = true
[permissions.filesystem]
deny_read = ["/**/*.env", "~/.ssh", "~/.aws", "~/.config/gcloud"]
[network_proxy]
enabled = true
managed_allowed_domains_only = true
domains = { "api.openai.com" = "allow" }
[windows]
allowed_sandbox_implementations = ["elevated"]
```

### Legacy Baseline C (`agent-permissions/references/codex.md:235-238`) — **valid as is**
- Both `allowed_approval_policies = ["untrusted", "on-request"]` and `allowed_sandbox_modes = ["read-only", "workspace-write"]` remain valid in `requirements.toml` (note that `"untrusted"` only permits the project-derived `trust_level = "untrusted"` policy).

### Hook example (`agent-permissions/references/codex.md:242-250`) — **valid as is (improvement available)**
- Valid against `config.schema.json` and `tomllib`. Add `onFailure = "block"` (0.173.0+) under `[[hooks.PreToolUse.hooks]]` so script errors fail closed.

### Subagent example (new, for `repo-disclosure/references/subagent-briefs.md`) — **valid**
- Parsed with Python `tomllib`; keys match `learn.chatgpt.com/docs/agent-configuration/subagents` (`name`, `description`, `model`, `model_reasoning_effort`, `developer_instructions`, `[features]`, `[skills]`, `[skills.bundled]`).

## Confirmed

Rechecked 42 claims across `agent-permissions/references/codex.md` and found 29 still accurate — including `sandbox_mode` silently overriding `default_permissions` (verified in source and local probe), `read-only`/`workspace-write` granting filesystem-wide read access (`permissions.rs` and `seatbelt.rs`), `shell_environment_policy` defaults (`inherit = "all"`, `ignore_default_excludes = true`), the 10-key repo config ignore list, permission-profile beta status and `glob_scan_max_depth`, `approval_policy = "on-failure"` still parsed as a serde alias, absence of `.codexignore` and `disable_response_storage`, `requirements.toml` `deny_read` native-Windows subprocess caveat, `/hooks` per-hash trust model, `project_doc_max_bytes` (32 KiB), and zero new GitHub security advisories since 2026-08-30; macOS Seatbelt and Linux `bwrap` runtime probes were not executed locally because this host is Windows (verified from current Rust source and docs instead).

## Sources

- <https://learn.chatgpt.com/llms.txt>
- <https://learn.chatgpt.com/docs/config-file/config-basic>
- <https://learn.chatgpt.com/docs/config-file/config-advanced>
- <https://learn.chatgpt.com/docs/config-file/config-reference>
- <https://learn.chatgpt.com/docs/config-file/config-sample>
- <https://learn.chatgpt.com/docs/config-file/environment-variables>
- <https://learn.chatgpt.com/docs/agent-approvals-security>
- <https://learn.chatgpt.com/docs/sandboxing>
- <https://learn.chatgpt.com/docs/sandboxing/auto-review>
- <https://learn.chatgpt.com/docs/permissions>
- <https://learn.chatgpt.com/docs/hooks>
- <https://learn.chatgpt.com/docs/agent-configuration/rules>
- <https://learn.chatgpt.com/docs/agent-configuration/agents-md>
- <https://learn.chatgpt.com/docs/agent-configuration/subagents>
- <https://learn.chatgpt.com/docs/extend/mcp>
- <https://learn.chatgpt.com/docs/auth>
- <https://learn.chatgpt.com/docs/enterprise/managed-configuration>
- <https://learn.chatgpt.com/docs/cyber-safety/recommended-configuration>
- <https://learn.chatgpt.com/docs/enterprise/chatgpt-work-local-security>
- <https://learn.chatgpt.com/docs/windows/windows-sandbox>
- <https://learn.chatgpt.com/docs/windows/wsl>
- <https://developers.openai.com/api/docs/guides/your-data>
- <https://help.openai.com/en/articles/5722486-how-your-data-is-used-to-improve-model-performance>
- <https://help.openai.com/en/articles/11369540-using-codex-with-your-chatgpt-plan>
- <https://github.com/openai/codex/releases> (`rust-v0.151.0` through `rust-v0.178.0`)
- <https://github.com/openai/codex/security/advisories>
- <https://github.com/openai/codex/blob/main/codex-rs/core/config.schema.json>
- <https://github.com/openai/codex/blob/main/codex-rs/core/src/config/mod.rs>
- <https://github.com/openai/codex/blob/main/codex-rs/config/src/shell_environment_policy.rs>
- <https://github.com/openai/codex/blob/main/codex-rs/protocol/src/permissions.rs>
- <https://github.com/openai/codex/blob/main/codex-rs/sandboxing/src/seatbelt.rs>
- <https://github.com/openai/codex/blob/main/codex-rs/rmcp-client/src/utils.rs>
- <https://github.com/openai/codex/blob/main/codex-rs/cli/src/lib.rs>
- <https://github.com/openai/codex/blob/main/codex-rs/cli/src/main.rs>
- <https://github.com/openai/codex/blob/main/codex-rs/cli/src/debug_sandbox.rs>
- <https://github.com/openai/codex/blob/main/codex-rs/utils/cli/src/legacy_fields.rs>
