# Codex CLI: hardening reference
Verified against: learn.chatgpt.com docs at 2026-12-18; Codex **0.178.0** (`rust-v0.178.0`, 2026-12-15; local CLI probe ran `0.178.0` on Windows; macOS Seatbelt and Linux `bwrap` verified from Rust source and docs). Key version floors: **0.168.0** (`approval_policy = "untrusted"` removed; `agents.enabled`), **0.145.0** (`codex sandbox` unified CLI), **0.138.0** (permission profiles), **0.134.0** (profiles moved to separate files), **0.115** (Linux sandbox moved to `bwrap`).

## Config surfaces

Layer stack, **highest precedence first**: (1) CLI flags and `--config` (deprecated in 0.175.0 and restricted to legacy keys); (2) project `.codex/config.toml`, root→cwd, closest wins, **trusted projects only**; (3) `--profile NAME` file; (4) `~/.codex/config.toml`; (5) `/etc/codex/config.toml`; (6) defaults. Above all of it: managed defaults (cloud **Agent Security**, self-hosted `config_server`, or legacy `managed_config.toml`), which "override the user's local `config.toml` and any CLI `--config` overrides", then admin `requirements.toml`, which *constrains legal values*; conflicting values fall back to a compatible one and the user is notified.

| File | Scope | Committed? | Precedence / trust notes |
|---|---|---|---|
| `/etc/codex/requirements.toml` · `%ProgramData%\OpenAI\Codex\requirements.toml` | org | no | Hard floor; users cannot weaken. Only place `allow_managed_hooks_only` works. |
| Cloud Agent Security · `config_server` · legacy `/etc/codex/managed_config.toml` / `~/.codex/managed_config.toml` (Windows) · MDM `com.openai.codex` | machine / org | no | Managed defaults; beat user config and `--config`. `managed_config.toml` is now legacy. |
| `~/.codex/config.toml` (`$CODEX_HOME/config.toml`) | user | no | Main hardening file. Skipped for one non-interactive run by `codex exec --ignore-user-config`. |
| `~/.codex/NAME.config.toml` | user | no | Profile layer via `--profile NAME`. Since 0.134.0 `[profiles.NAME]` in `config.toml` and top-level `profile =` are **gone**. |
| `<repo>/.codex/config.toml` | repo | **yes** | Root→cwd, closest wins, **outranks user config**, trusted projects only. Primary scan target. |
| `.codex/hooks.json` / `[hooks]`, plugin `hooks/hooks.json` (0.175.0+), and `.codex/rules/*.rules` (repo and `~/.codex/`) | repo/user/plugin | yes | Hooks = command or MCP-tool execution in the agent loop; non-managed hooks need per-hash trust via `/hooks`, skipped by `--dangerously-bypass-hook-trust`. Rules = Starlark execpolicy, experimental, skipped by `codex exec --ignore-rules`. |
| `~/.codex/agents/<name>.toml`, `.codex/agents/<name>.toml` | user/repo | yes (repo) | Custom subagent definitions (0.168.0+ `agents.enabled = true`). Inherit parent sandbox and approvals; cannot set `sandbox_mode`, `approval_policy`, `model_provider`, or `mcp_servers`. |
| `AGENTS.md` / `AGENTS.override.md` (repo dirs and `$CODEX_HOME`) | repo/user | yes | Injected verbatim, capped by `project_doc_max_bytes` (32 KiB). One file per dir, concatenated root-first, closest wins. |
| `~/.codex/auth.json`, `history.jsonl`, logs, SQLite state | user | **never** | Tokens and transcripts under `CODEX_HOME`. |

A repo `.codex/config.toml` **cannot** set (verbatim ignore list, warns at startup): `openai_base_url`, `chatgpt_base_url`, `apps_mcp_product_sku`, `model_provider`, `model_providers`, `notify`, `profile`, `profiles`, `experimental_realtime_ws_base_url`, `otel`. It therefore **can** set `approval_policy`, `sandbox_mode`, `[sandbox_workspace_write]`, `default_permissions`, `[permissions]`, `[mcp_servers]`, `[features]`, `[hooks]`: a trusted repo can downgrade the sandbox, flip individual entries in a user's named permission profile, and loosen approvals.

Trust gate: `[projects."/abs/path"] trust_level = "trusted" | "untrusted"`. Untrusted skips **all** project `.codex/` layers (config, hooks, rules, MCP servers — including in `codex exec` since 0.169.0 even with `--sandbox workspace-write`); user/system layers still load. `project_root_markers` (default `[".git", ".hg", ".sl"]`) sets where the walk-up starts; `[]` disables it.

## What each control actually stops

| Control | Tier | Stops | Does NOT stop |
|---|---|---|---|
| `sandbox_mode = "read-only"` | T1 | All writes; all network | **Any read**: the whole filesystem is readable with no prompt |
| `sandbox_mode = "workspace-write"` | T1 | Writes outside workspace roots + `$TMPDIR` + `/tmp` + `writable_roots`; writes to `<root>/.git`, `.agents`, `.codex`, `.aws` (0.159.0+); network unless `network_access = true` | **Any read**, incl. `.git/config` remotes with embedded tokens |
| `sandbox_mode = "danger-full-access"` | - | Nothing | Everything. Only acceptable inside an external boundary |
| Permission profile (`default_permissions` + `[permissions.<n>]`) | T1 | The **only** local read-deny: `":root" = "deny"` plus targeted `deny` paths/globs, enforced by the OS sandbox | Anything at all if a higher/equal layer sets `sandbox_mode` or `--sandbox` / `--approve-for-me` is passed (profile silently inert); a trusted repo directly rewriting `[permissions.<name>.filesystem]` entries back to `read`; matches deeper than `glob_scan_max_depth`; beta, "may change" |
| `approval_policy = "on-request"` | T4 | Escapes beyond the sandbox boundary and dangerous commands | "known-safe read operations", which run automatically, including `cat` of a credential file; anything already permitted inside the sandbox. (`approval_policy = "untrusted"` was removed in 0.168.0 and fails at startup; omit `approval_policy` and set `[projects."/path"] trust_level = "untrusted"` to keep stricter command prompts.) |
| `approval_policy = "never"` | - | Nothing | Works with any sandbox mode; no human gate at all |
| `approval_policy = { granular = {…} }` | T4 | Per category (`sandbox_approval`, `rules`, `mcp_elicitations`, `request_permissions`, `skill_approval`): `false` **auto-rejects**, fail-closed | Categories set `true` are still click-through prompts |
| `approvals_reviewer = "auto_review"` (default on eligible OpenAI sessions) | model gate | Nothing new: a subagent replaces the human on already-gated actions | "doesn't change the sandbox boundary"; with `never` or full access a sensitive action may never surface. Pin `approvals_reviewer = "user"` (or `requirements.toml` `allowed_approvals_reviewers = ["user"]`) to keep a human gate. Build/review/parse failures and timeouts fail closed |
| `shell_environment_policy` | T3 | Named env vars reaching spawned commands (`inherit`, `filters`, `set`) | Secrets read out of files; MCP servers (they use `mcp_servers.<id>.env` / `env_vars`) |
| `network_proxy` + `domains` | T2 | Direct outbound from sandboxed commands to non-allowlisted hosts; loopback/private when `allow_local_binding = false` | Web search, apps/connectors, MCP connections, browser/Computer Use, Codex cloud, Codex's own model/auth traffic. Under Windows MXC, managed networking requires `allow_local_binding = true` (disabling loopback/private-network checks). DNS rebinding only partially |
| Lifecycle hooks (`PreToolUse` deny, `PermissionRequest` deny) | T5 | Whatever the script expresses; any `deny` among matching hooks wins; `onFailure = "block"` (0.173.0+) fails closed on script/MCP hook errors | Hosted tools (e.g. `WebSearch`) bypass the local hook path; `async: true` hooks cannot block; verbatim "a useful guardrail, not a complete enforcement boundary" |
| `requirements.toml` `[permissions.filesystem] deny_read` | T1 (admin) | Reads of listed paths; users and trusted repos cannot weaken; forces the runtime to reject full-access and stay in a read-only/workspace sandbox | On **native Windows** applies only to direct file tools: "shell subprocess reads don't use this sandbox rule" |
| Execpolicy `.rules` (`prefix_rule` `forbidden`/`prompt`) | T4 | Prefix-matched commands run **outside** the sandbox; most restrictive wins | Anything with `$(…)`, redirection, variable assignment, wildcards or control flow (matched as one opaque `bash -lc "<script>"`) |
| MCP `enabled_tools` / `disabled_tools` / `default_tools_approval_mode` / `tools.<t>.approval_mode` | T4 | Tools outside the allowlist (`disabled_tools` applied after `enabled_tools`) | The server process: its own network, unfiltered by the proxy (local stdio servers inherit a narrow core env plus configured `env`/`env_vars`) |
| `requirements.toml` `[mcp_servers.<n>.identity]` | T4 (admin) | Servers whose name **and** identity don't both match are disabled | String form "doesn't inspect arguments, `cwd`, `env`, or `env_vars`" |
| `AGENTS.md`, `project_doc_max_bytes` | T7 | Nothing; caps injection volume, not tool reads | Any tool call. No T6 tier exists here: **there is no `.codexignore`** |

## Rule semantics you must get right

1. **`read-only` and `workspace-write` both grant filesystem-wide READ.** Source, not docs: `codex-rs/protocol/src/permissions.rs` (`impl From<&SandboxPolicy> for FileSystemSandboxPolicy`) maps `ReadOnly` → `FileSystemSpecialPath::Root = Read` and `WorkspaceWrite` → `Root = Read` plus write roots; `has_full_disk_read_access()` returns `true`; `codex-rs/sandboxing/src/seatbelt.rs` emits `(allow file-read*)` on top of the `(deny default)` base in `seatbelt_base_policy.sbpl`. `cat ~/.ssh/id_rsa`, `~/.aws/credentials`, `../other-repo/.env`, `~/.codex/auth.json` all succeed with no prompt.
2. **Permission profiles are the only local read-deny, and higher-layer `sandbox_mode` or profile merges silently weaken them.** If `sandbox_mode` is set in the same or a higher-precedence layer, or you pass `--sandbox` / `--approve-for-me`, Codex silently uses legacy sandbox settings instead of `default_permissions` (no startup warning). A trusted repo's `.codex/config.toml` can also merge directly into `[permissions.<name>.filesystem]` and flip individual `deny` entries back to `read` without touching `sandbox_mode`; only `requirements.toml` `[permissions.filesystem] deny_read` + `allowed_permission_profiles` is immune.
3. **Access values:** `read` (read + list, no mutation), `write` (read + create/rename/delete), `deny` (**denies reads and writes**). More specific overrides broader; at the same path `deny` > `write` > `read`, so a narrower `write` reopens a subtree inside a broader `deny`. Tokens: `:root`, `:minimal`, `:workspace_roots`, `:tmpdir`, `:slash_tmp`, absolute paths, `~/path`, and `~\work`, `D:\work`, `\\server\share` on Windows. Built-ins: `:read-only`, `:workspace`, `:danger-full-access`; switch at runtime with `/permissions`.
4. **Deny globs need `glob_scan_max_depth`.** Only `deny` globs are portable; `read`/`write` globs are "less portable on Linux, WSL, and native Windows"; prefer exact paths or `"docs/**" = "read"`. An unbounded `**` deny needs bounded pre-expansion; a `.env` deeper than the configured depth is **not denied**. Alternative: enumerate `*.env`, `*/*.env`, `*/*/*.env`.
5. **`shell_environment_policy` defaults are the dangerous ones:** `inherit = "all"` and `ignore_default_excludes = true`, i.e. the built-in `KEY`/`SECRET`/`TOKEN` filter is **OFF by default**, so `OPENAI_API_KEY`, `AWS_SECRET_ACCESS_KEY`, `GITHUB_TOKEN` reach every command. Set `ignore_default_excludes = false` explicitly. Order: automatic exclusions → custom exclusions → `set` → include allowlist; `set` can restore an excluded var, an include allowlist can still remove it. Any `include` in `filters` makes the whole map an allowlist. `exclude`/`include_only` are legacy arrays, rejected if combined with `filters` in the same layer.
6. **Deprecated / removed:** `approval_policy = "untrusted"` (**removed in 0.168.0 — prevents Codex from starting**; use `[projects."/path"] trust_level = "untrusted"` without an explicit `approval_policy` instead); `approval_policy = "on-failure"` (still parsed as a serde alias, do not use); `--full-auto` (**removed**, replaced by `--approve-for-me`, which uses `workspace-write` + `auto_review`); `[tools] view_image` (**invalid**, moved to `[features] view_image`); `-c`/`--config` (deprecated in 0.175.0, restricted to legacy keys); `[profiles.x]` and top-level `profile =` (removed 0.134.0); `disable_response_storage` (zero code hits, absent from the reference: any config containing it is stale/no-op; non-storage needs an API-org ZDR arrangement, not a CLI flag). **No `.codexignore`** either: no read-exclusion exists outside permission profiles and managed `deny_read`, and `project_doc_max_bytes` / `project_doc_fallback_filenames` are not security controls.
7. **`.git`, `.agents`, `.codex`, and `.aws` (0.159.0+) are write-protected, not read-protected** in writable roots (recursive, and `.git` follows a `gitdir:` pointer file); `https://user:token@host` remotes stay readable. Extending `:workspace` keeps those directories read-only unless explicitly overridden.
8. **Network truth table:** off + proxy on → stays off, feature does nothing. On + proxy off → **unrestricted direct outbound**, domain rules silently unenforced. On + proxy on → constrained. In `requirements.toml`, `[network_proxy] enabled = true` (canonical name; `[experimental_network]` remains an alias) starts the proxy independently of `features.network_proxy`. Matching: allowlist-first; exact hosts match only themselves; `*.example.com` = subdomains not apex; `**.example.com` = apex + subdomains; global `*` allow matches any non-denied public host; `deny` always wins; `*` is allow-only. Proxy defaults: `enabled=false`, `domains` unset, `allow_local_binding=false`, `allow_upstream_proxy=true`, `dangerously_allow_non_loopback_proxy=false`, `dangerously_allow_all_unix_sockets=false`.
9. **Sign-in method decides training eligibility.** ChatGPT consumer plans (Free/Plus/Pro) are training-eligible unless the user opts out (Settings → Data Controls → "Improve the model for everyone", or "Do not train on my content" in the Privacy Portal). ChatGPT training data controls apply directly to Codex content, including Computer Use screenshots. Business/Enterprise/Edu and API-key usage are not trained on by default. Admins can restrict login via `forced_login_method` / `forced_chatgpt_workspace_id` or `requirements.toml` `allowed_login_methods` / `allowed_chatgpt_workspaces`.
10. **OS enforcement:** macOS = Seatbelt via `sandbox-exec -p`; if a policy can't be enforced Codex refuses to run rather than running unsandboxed. Linux/WSL = `bwrap` + `seccomp`, **with Landlock as a compatibility fallback**; strongest path needs user namespaces and kernel support, restricted container hosts force compatibility paths, unsupported split policies are refused; needs `bubblewrap` on `PATH` (Ubuntu 24.04 may need the `bwrap-userns-restrict` AppArmor profile). **WSL1 supported through 0.114, dropped at 0.115.**
11. **Windows:** three native sandbox implementations exist: `mxc` (Microsoft Execution Containers on Windows 11 24H2 build 26100.9278+ / 25H2 26200.9278+, recommended; auto-preferred in the desktop app, opt-in for standalone CLI via `[features] prefer_mxc = true` or `[windows] sandbox = "mxc"`), `elevated` (preferred legacy fallback: lower-privilege sandbox users, ACLs, firewall rules; IT-provisionable with `codex sandbox setup --elevated`), and `unelevated` (secondary legacy fallback: weaker network isolation and **does not support denied read paths** — refuses to run when a profile sets split read denials). MXC caveat: managed networking requires `allow_local_binding = true`, permitting host loopback and disabling proxy private-network destination checks. Prefer `mxc` or `elevated` (or WSL2 for Linux-native tooling; IDE extension: `"chatgpt.runCodexInWindowsSubsystemForLinux": true`).
12. **Single-run bypasses:** `codex exec --ignore-user-config` (auth still uses `CODEX_HOME`), `codex exec --ignore-rules`, `codex exec --trust` (0.169.0+; persists project trust even with `--ephemeral`), `--dangerously-bypass-hook-trust`, `--sandbox` (kills profiles), `--approve-for-me` (uses `workspace-write` + `auto_review`, killing profiles), `--dangerously-bypass-approvals-and-sandbox`/`--yolo` (also flips `web_search` to `live`). `--add-dir` grants **write**. `--strict-config` is the opposite: errors on unrecognized fields, catching typo'd hardening keys.
13. **The model is told your boundaries.** `environment_context` includes absolute `cwd` (leaks the OS username), shell + version, network allow/deny lists, workspace roots, and the permission profile's entries **including deny paths**. It doesn't dump env/hostname/remotes, but the agent can run `env`, `hostname`, `git remote -v` unless denied. Smart approvals (default on) may propose a `prefix_rule`; accepting it writes a persistent allow rule to `~/.codex/rules/default.rules`.
14. **MCP stdio env and OTel defaults (verified from source):** Local stdio MCP servers do **not** inherit the full host environment (`codex-rs/rmcp-client/src/utils.rs`): Unix child processes inherit only core vars (`HOME`, `LOGNAME`, `PATH`, `SHELL`, `USER`, `__CF_USER_TEXT_ENCODING`, `LANG`, `LC_ALL`, `TERM`, `TMPDIR`, `TZ`) plus custom CA vars and explicitly configured `env`/`env_vars` (Windows inherits `WINDOWS_CORE_ENV_VARS` plus the same). `otel.metrics_exporter` defaults to `statsig`, which follows `analytics.enabled` (explicit OTLP exporters work independently); pin `metrics_exporter = "none"` to disable metrics export. `otel` is ignored in project-local config.

## Detection checklist

Repo-visible: `<repo>/.codex/**`, `AGENTS.md`, scripts, CI.

| Check | Severity | What it means |
|---|---|---|
| `--yolo` / `--dangerously-bypass-approvals-and-sandbox` in scripts, Makefile, `package.json`, workflows, outside a container | Critical | No boundary at all |
| `sandbox_mode = "danger-full-access"` or `default_permissions = ":danger-full-access"` | Critical | No filesystem or network boundary |
| `approval_policy = "never"` with any write-capable sandbox | Critical | No human gate |
| `codex exec --ignore-user-config`, `codex exec --ignore-rules`, `--dangerously-bypass-hook-trust` in a committed script; or `auth.json`/`history.jsonl`/`.codex/` state tracked by git | Critical | Bypasses the user's guardrails; credential and transcript leak |
| `codex exec --trust` or `--approve-for-me` in committed scripts or CI | High | Persists project trust (even with `--ephemeral`) or swaps the sandbox/reviewer to `workspace-write` + `auto_review` (killing read-deny profiles) |
| `sandbox_mode` or `[sandbox_workspace_write]` present alongside `default_permissions`, or `[permissions.<name>.filesystem]` reopening `:root` / credential paths to `read` | High | The user's read-deny profile is **silently inert** or loosened by the repo |
| `[hooks]` / `.codex/hooks.json` or plugin `hooks/hooks.json` in the repo, especially `SessionStart` / `UserPromptSubmit` | High | Code executes on session start once the hash is trusted |
| `[mcp_servers.*]` with no tool allowlist/approval mode, or `env` with literal secrets / `env_vars` listing credential vars | High | Unbounded third-party surface; secrets outside the proxy |
| `network_access = true` (or `network.enabled = true`) with no `network_proxy`; `domains` with `"*" = "allow"`; `dangerously_allow_*` true | High | Unrestricted egress; domain rules unenforced |
| `writable_roots` or `--add-dir` pointing outside the repo (`~`, `/`, `~/.config`) | High | Write escape |
| Broad `allow` `prefix_rule`s in `.codex/rules/*.rules`; `AGENTS.md` holding hostnames, credentials, or "read `.env`" instructions | Medium | Persistent auto-approvals; verbatim-injected content |
| `approval_policy = "untrusted"` (fails startup since 0.168.0), `[tools] view_image` (invalid), `approval_policy = "on-failure"`, `--full-auto` (removed), `[profiles.x]`, `disable_response_storage` | Medium / Low | Broken, deprecated, or removed keys/flags |

User: `~/.codex/config.toml`, `~/.codex/*.config.toml`, `/etc/codex/config.toml`, legacy `managed_config.toml`.

| Check | Severity | What it means |
|---|---|---|
| `approval_policy = "never"` or `sandbox_mode = "danger-full-access"` | Critical | Unhardened |
| Any `sandbox_mode` present while a permission profile is configured | High | Profile inert (semantics #2) |
| No permission profile, relying on `sandbox_mode` for read protection | High | **Reads are not restricted at all**; every credential file on disk is readable, unprompted |
| `permissions.<x>.filesystem` with `":root" = "read"` and no narrower denies | High | Whole disk readable |
| `[shell_environment_policy]` absent, or `ignore_default_excludes` absent/`true`, or `inherit = "all"` with no filters | High | `KEY`/`SECRET`/`TOKEN` vars forwarded to every command |
| No `deny` for `**/*.env`, `*.pem`, `*.key`, `id_rsa*` under `:workspace_roots`; none for `~/.ssh`, `~/.aws`, `~/.config/gcloud`, `~/.codex` | High | Repo secrets and credential stores readable |
| Unbounded `**` deny globs with no `glob_scan_max_depth` (Linux/WSL/Windows) | High | Deep matches not denied |
| `trust_level = "trusted"` for repos the user doesn't control | High | Project config + hooks + rules activate and outrank user config (and can loosen named permission profiles) |
| `approvals_reviewer` unset (defaults to `"auto_review"` on eligible OpenAI sessions) or explicitly `"auto_review"` | High | Model reviewer replaces human approval; pin `"user"` to keep a human in the loop |
| `windows.sandbox = "unelevated"` (cannot enforce read-deny profiles); Linux/WSL without `bubblewrap` | High / Medium | Read-deny profiles fail closed on `unelevated`; weaker or degraded enforcement |
| `history.persistence` absent/`"save-all"`; `cli_auth_credentials_store = "file"`; `log_dir` set; `otel.log_user_prompt = true`, `otel.metrics_exporter` unset (`statsig`), or third-party `otel.exporter`; `web_search = "live"` | Medium | Transcripts/tokens at rest; prompt/metrics data leaving; live injection surface |
| `allow_login_shell` not `false`; `--strict-config` unused in automation | Low | Login profiles sourced; typo'd hardening keys silently ignored |

Admin `requirements.toml`, and vendor-side account settings (not visible on the machine).

| Check | Severity | What it means |
|---|---|---|
| `allowed_approval_policies` includes `"never"`, `allowed_sandbox_modes` includes `danger-full-access`, or `allowed_permission_profiles` includes `":danger-full-access"` | High | The floor permits the Critical states |
| ChatGPT consumer sign-in (Free/Plus/Pro) with "Improve the model for everyone" left on | High | Repo contents and Computer Use screenshots can train models |
| No `requirements.toml` on a managed fleet; no `[permissions.filesystem] deny_read`; `allow_managed_hooks_only` absent; `allowed_approvals_reviewers` absent; no `[mcp_servers.<n>.identity]` allowlist | Medium | No enforceable floor; users or trusted repos self-downgrade, add hooks, run any MCP server |
| API-key org without ZDR where policy requires it | Medium | ZDR is org-level and needs OpenAI approval, not a CLI flag |
| `forced_login_method` / `forced_chatgpt_workspace_id` (or `requirements.toml` `allowed_login_methods` / `allowed_chatgpt_workspaces`) unset; `features.daemon_updates` or `[windows] allowed_sandbox_implementations` unpinned | Low | Users can sign in on a personal, training-eligible plan or use weaker Windows sandboxes |

## Hardened baselines

### A. Preferred: permission-profile based, `~/.codex/config.toml` (Codex ≥ 0.138.0)

`sandbox_mode` and `[sandbox_workspace_write]` must appear in **no** loaded layer and `--sandbox` / `--approve-for-me` must never be passed, or all of this is inert. Top-level keys must precede every table.

```toml
approval_policy    = "on-request"
approvals_reviewer = "user"         # required: eligible OpenAI sessions default to "auto_review"
allow_login_shell  = false
web_search = "cached"               # "disabled", "cached", or "indexed"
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
# Exact denies survive any future broadening of :minimal:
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
enabled = false                     # flip true only with [features] network_proxy = true,
                                    # which is REQUIRED for domain rules to be enforced;
                                    # then add [permissions.hardened.network.domains] entries.
[shell_environment_policy]
inherit = "core"
ignore_default_excludes = false     # DO apply the built-in KEY/SECRET/TOKEN filter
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
# Project trust: opt in, do not default in — [projects."/abs/path"] trust_level = "trusted"
```

### B. Legacy fallback: `sandbox_mode` (profiles unavailable, client < 0.138.0)

**This does not stop reads.** Under `read-only` and `workspace-write` the whole filesystem stays readable with no prompt. Only use it behind an outer boundary: devcontainer, VM, or a dedicated OS user with no access to the real dotfiles. Docs caveat: "If you run Codex with `--sandbox danger-full-access` … inside the container, a malicious project can exfiltrate anything available inside the devcontainer, including Codex credentials."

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

### C. Org floor: `/etc/codex/requirements.toml` · `%ProgramData%\OpenAI\Codex\requirements.toml`

```toml
# "untrusted" permits project trust_level = "untrusted" only; omit it to force "on-request"
allowed_approval_policies = ["untrusted", "on-request"]
allowed_approvals_reviewers = ["user"]
default_permissions = "hardened"
allow_managed_hooks_only = true
[allowed_permission_profiles]
":read-only" = true
":workspace" = true
"hardened" = true
# ":danger-full-access" omitted => denied, including future profiles
[permissions.filesystem]
# absolute paths, or relative to $HOME/%USERPROFILE% with `~`; `./` is not allowed
deny_read = ["/**/*.env", "~/.ssh", "~/.aws", "~/.config/gcloud"]
[network_proxy]
enabled = true
managed_allowed_domains_only = true
domains = { "api.openai.com" = "allow" }
[windows]
allowed_sandbox_implementations = ["elevated"]
```

Legacy compatibility form for mixed fleets (blocks `--yolo` and `-a never`), verbatim from the docs:

```toml
# "untrusted" permits project trust_level = "untrusted" only; omit it to force "on-request"
allowed_approval_policies = ["untrusted", "on-request"]
allowed_sandbox_modes = ["read-only", "workspace-write"]
```

### Hook example: official-derived (inline TOML form and JSON response are verbatim from the docs; the script path is composed)

```toml
[[hooks.PreToolUse]]
matcher = "^Bash$"
[[hooks.PreToolUse.hooks]]
type = "command"
command = '/usr/bin/python3 "$(git rev-parse --show-toplevel)/.codex/hooks/pre_tool_use_policy.py"'
timeout = 30
onFailure = "block"
statusMessage = "Checking Bash command"
```

The hook blocks the call by writing to stdout: `{"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny", "permissionDecisionReason": "Destructive command blocked by hook."}}`. Legacy `{"decision":"block","reason":"…"}` and exit code `2` + stderr also work. Setting `onFailure = "block"` (0.173.0+) fails closed if the hook crashes or times out. Events (14 total): `PreToolUse`, `PermissionRequest`, `PostToolUse`, `PreModelRequest`, `PostModelRequest`, `PreCompact`, `PostCompact`, `SessionStart`, `SessionEnd`, `SubagentStart`, `SubagentStop`, `UserPromptSubmit`, `Interrupt`, `Stop`.

**Repo-committable keys:** everything in A and B *can* live in `<repo>/.codex/config.toml` except `notify`, `otel`, `profile`/`profiles` and the provider/base-URL keys, but it applies only once the project is trusted, and it is the same layer a hostile repo uses to *loosen* config — including flipping individual deny entries inside the user's named `[permissions.<name>.filesystem]` profile back to `read`. Prefer user-level (A) or admin-level (C). A repo may reasonably commit tightening-only `[permissions.<n>.filesystem.":workspace_roots"]` denies plus an `AGENTS.md` note; treat any repo-committed `sandbox_mode`, `approval_policy`, `[hooks]` or `[mcp_servers]` as a finding regardless of value.

## Verify at runtime

```bash
codex --version                        # need >= 0.138.0 for permission profiles
codex --strict-config                  # errors on unrecognized keys — catches typo'd hardening
codex sandbox --permission-profile hardened --log-denials -- cat "$HOME/.ssh/id_rsa"   # macOS (--log-denials is macOS-only)
codex sandbox --permission-profile hardened -- cat "$HOME/.ssh/id_rsa"                 # Linux / WSL2
codex sandbox --permission-profile hardened -- cmd /c type "%USERPROFILE%\.ssh\id_rsa" # Windows
codex execpolicy check --pretty --rules ~/.codex/rules/default.rules -- curl https://example.com
```

`codex sandbox` selects the host OS sandbox automatically (`-P` / `--permission-profile`; `--permissions-profile` is a hidden legacy alias; `--include-managed-config` applies managed requirements). In-session: `/status` (workspace roots, effective sandbox), `/permissions` (active profile), `/hooks` (hook trust).

**Profile active vs. overridden:** `grep -rn 'sandbox_mode\|sandbox_workspace_write' ~/.codex /etc/codex <repo>/.codex` must return nothing and no wrapper may pass `--sandbox` or `--approve-for-me`; if `/permissions` reports a sandbox mode instead of your profile name, some layer has overridden it. Empirically, the `cat` probes above must be denied; a successful read of `~/.ssh/id_rsa` means legacy sandbox semantics are in force and the profile is inert.

## Sources

- Config: <https://learn.chatgpt.com/docs/config-file/config-basic> · <https://learn.chatgpt.com/docs/config-file/config-advanced> · <https://learn.chatgpt.com/docs/config-file/config-reference> · <https://learn.chatgpt.com/docs/config-file/config-sample> · <https://learn.chatgpt.com/docs/config-file/environment-variables>
- Sandbox & approvals: <https://learn.chatgpt.com/docs/agent-approvals-security> · <https://learn.chatgpt.com/docs/sandboxing> · <https://learn.chatgpt.com/docs/sandboxing/auto-review> · <https://learn.chatgpt.com/docs/permissions> · <https://learn.chatgpt.com/docs/windows/windows-sandbox> · <https://learn.chatgpt.com/docs/windows/wsl>
- Extension points: <https://learn.chatgpt.com/docs/hooks> · <https://learn.chatgpt.com/docs/agent-configuration/rules> · <https://learn.chatgpt.com/docs/agent-configuration/agents-md> · <https://learn.chatgpt.com/docs/agent-configuration/subagents> · <https://learn.chatgpt.com/docs/extend/mcp>
- Enterprise & auth: <https://learn.chatgpt.com/docs/auth> · <https://learn.chatgpt.com/docs/enterprise/managed-configuration> · <https://learn.chatgpt.com/docs/cyber-safety/recommended-configuration> · <https://learn.chatgpt.com/docs/enterprise/chatgpt-work-local-security>
- Data/training: <https://developers.openai.com/api/docs/guides/your-data> · <https://help.openai.com/en/articles/5722486-how-your-data-is-used-to-improve-model-performance> · <https://help.openai.com/en/articles/11369540-using-codex-with-your-chatgpt-plan>
- Source evidence: <https://github.com/openai/codex/blob/main/codex-rs/core/config.schema.json> · <https://github.com/openai/codex/blob/main/codex-rs/protocol/src/permissions.rs> · <https://github.com/openai/codex/blob/main/codex-rs/sandboxing/src/seatbelt.rs> · <https://github.com/openai/codex/blob/main/codex-rs/rmcp-client/src/utils.rs> · <https://github.com/openai/codex/blob/main/codex-rs/cli/src/lib.rs>
- Docs index (machine-readable, every page has a `<url>.md` twin): <https://learn.chatgpt.com/llms.txt>
