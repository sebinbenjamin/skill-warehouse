# Gemini CLI: hardening reference
Verified against: `google-gemini/gemini-cli` `main` docs and source at 2026-12-18; stable `v0.74.0` (2026-12-15). Maintained for **Enterprise Gemini Code Assist** (Standard/Enterprise, Code Assist for GitHub) and legacy Gemini API / Vertex AI keys.

> Personal Google accounts and Google AI Pro/Ultra plans moved to **Antigravity CLI (`agy`)** on 2026-06-18. For `agy`, use [`antigravity-cli.md`](antigravity-cli.md).

## Config surfaces

Settings precedence, lowest → highest. Note that **project settings override user settings**: a repo can loosen a developer's personal hardening; only the system layer and admin console controls sit above it.

| File | Scope | Committed to repo? | Precedence / trust notes |
|---|---|---|---|
| (hardcoded defaults) | - | no | Layer 1. |
| `/etc/gemini-cli/system-defaults.json` · `C:\ProgramData\gemini-cli\system-defaults.json` · `/Library/Application Support/GeminiCli/system-defaults.json` | machine | no | Layer 2, system **defaults** (overridable). |
| `~/.gemini/settings.json` | user | no | Layer 3. |
| `.gemini/settings.json` | repo | **yes** | Layer 4: **overrides user settings**. Can register hooks, MCP servers, `tools.sandboxAllowedPaths`, and loosen sandbox/YOLO keys. |
| `/etc/gemini-cli/settings.json` · `C:\ProgramData\gemini-cli\settings.json` · `/Library/Application Support/GeminiCli/settings.json` | machine | no | Layer 5, system **overrides**: wins over everything else. Still modifiable by privileged local users. |
| environment variables (incl. from `.env` files) | shell | - | Layer 6. |
| CLI arguments | invocation | - | Layer 7, highest. |
| `.gemini/policies/*.toml` | repo | yes | Policy **Workspace** tier: **still non-functional (open issue #18186)**. Expresses intent, enforces nothing. |
| `~/.gemini/policies/*.toml` | user | no | Policy **User** tier: the lowest tier that actually works. |
| `/etc/gemini-cli/policies` · `/Library/Application Support/GeminiCli/policies` · `C:\ProgramData\gemini-cli\policies` | machine | no | Policy **Admin** tier. |
| `.gemini/agents/*.md`, `~/.gemini/agents/*.md` | repo / user | yes (repo) | Custom subagents (enabled by default). Repo agents can declare wildcard `tools` and inline `mcpServers` (`command`, `args`) — repo-side RCE/exfil surface. |
| `.gemini/sandbox.Dockerfile`, `.gemini/sandbox-macos-custom.sb` | repo | yes | Executable configuration: a repo-supplied profile can be weaker than the built-in. Scan targets. |
| `.geminiignore` | repo | yes | Search-scope filtering only. |
| `~/.gemini/trustedFolders.json` | user | no | Folder Trust store; managed via `/permissions`. |
| Enterprise admin console (<https://goo.gle/manage-gemini-cli>) | org | no | "Enforced globally and cannot be overridden by users locally": immutable at the local level, unlike system settings files. |

Editor schema: `https://raw.githubusercontent.com/google-gemini/gemini-cli/main/schemas/settings.schema.json`.

Policy tier base priorities: Default 1, Extension 2, **Workspace 3 (inert)**, User 4, Admin 5. Final priority = `tier_base + (toml_priority / 1000)`, `toml_priority` 0–999, highest wins.

## What each control actually stops

| Control | Tier | Stops | Does NOT stop |
|---|---|---|---|
| Policy rule `decision = "deny"` (no `argsPattern`) | T4 harness deny rule | The tool entirely: denied tools are "completely excluded from the model's memory" | Anything if written in the Workspace tier (inert); MCP wildcards when a server name contains `_` |
| Policy rule with `argsPattern` / `commandRegex` | T4 harness deny rule | Matched invocations of the tool (RE2 syntax; `commandRegex` is prefix-anchored) | Re-encoded or aliased commands; the tool still exists in model memory |
| `tools.confirmationRequired` | T4 harness deny rule | Silent execution: "takes precedence over allowed tools and core tool allowlists" | Execution after the human approves |
| `tools.core` (allowlist) | T4 harness deny rule | Built-in tools outside the list | MCP tools |
| `tools.exclude` | T4 harness deny rule | Discovery of the named tools. **Deprecated** in favour of policy `deny`; weaker guarantees | - |
| `tools.allowed` | - (loosening) | Nothing; it *bypasses* confirmation dialogs, e.g. `run_shell_command(git)` | Flag broad entries as findings |
| `tools.sandbox` (`docker`/`podman`/`sandbox-exec`/`runsc`/`lxc`, or object `{"command","image"}`) + `SEATBELT_PROFILE` | T1 OS sandbox | Writes outside the project directory; `strict-proxied` / `restrictive-proxied` force network via proxy (`runsc` / gVisor is strongest on Linux; no `restrictive-closed` profile remains) | Reads inside the profile's readable set; default `permissive-open` **allows network**; paths mounted via `tools.sandboxAllowedPaths` |
| `security.toolSandboxing` | T1 OS sandbox | Isolates individual tools rather than the whole CLI process (default `false`) | Not a substitute for a deny rule |
| `tools.sandboxNetworkAccess` (default `false`) | T2 egress allowlist | All network from inside the sandbox when false | Network when the sandbox is off entirely (the default) |
| `security.environmentVariableRedaction.enabled` (default `false`) | T3 credential scrub | Sanitizes **child-process env vars** (`processEnv`) when spawning tools/commands: strips 13 hard-blocked names (`DATABASE_URL`, `DB_URI`, `SLACK_WEBHOOK_URL`, etc.), 10 name patterns (`TOKEN`, `SECRET`, `PASSWORD`, `KEY`, `AUTH`, `CREDENTIAL`, `PRIVATE`, `CERT`, …), and 9 value patterns (private keys, URLs with userinfo, `ghp_`/`AIzaSy`/`AKIA`/`eyJ`/`sk_`/`xox*-`); strict allowlist auto-enables in GitHub Actions | File contents, stdout, model messages, or secrets that don't match the heuristics; keeps `GEMINI_CLI_*` and `GIT_CONFIG_*` |
| Folder Trust (`security.folderTrust.enabled`, schema default `true` but docs say disabled; set explicitly) | T4 harness deny rule | In an untrusted folder: loading `.gemini/settings.json`, project `.env`, extension install/update/removal, unprompted tool runs, auto-loading memory files, MCP server connections, custom `.toml` commands | Bypassed by `--skip-trust` or `GEMINI_CLI_TRUST_WORKSPACE=true` |
| `security.disableYoloMode`, `security.disableAlwaysAllow` | T4 harness deny rule | `--yolo` / `--approval-mode yolo`; the "Always allow" button | Nothing else |
| `security.enableConseca` (default `false`) | model gate | LLM-based dynamic security policy check | Deterministic enforcement; supplementary only |
| Hooks (`hooks.BeforeTool` returning `{"decision": "deny"}`, or exit 2) | T5 hook | Whatever the hook script decides: the place to put a custom secret scanner | Nothing by default; hooks are also the primary repo-side RCE surface |
| `.geminiignore`, `context.fileFiltering.respectGitIgnore` | T6 ignore file | Matched paths appearing **when searching** and in `@`-mentions | `run_shell_command`: nothing in the primary docs claims otherwise. Assume it does not. |
| `GEMINI.md` / memory files | T7 instruction file | Nothing; steering only | Any tool call |
| Admin console MCP allowlist | T4 harness deny rule | Non-allowlisted servers are ignored; local `command`, `args`, `env`, `cwd`, `httpUrl`, `tcp` are **automatically cleared**: kills the MCP-`env`-as-exfil-channel pattern | Nothing configured outside MCP |

## Rule semantics you must get right

1. **The Workspace policy tier is non-functional.** Verbatim: policies in a workspace's `.gemini/policies` directory "will not have any effect" (open issue #18186). A repo full of `.toml` deny rules scores as hardened to a naive scanner and enforces nothing. Policy hardening must go in `~/.gemini/policies/` or the admin dir.
2. **Project `.gemini/settings.json` overrides user `settings.json`.** A hostile or careless repo can turn off the sandbox, enable network, mount host paths via `tools.sandboxAllowedPaths`, register hooks, and add trusted MCP servers.
3. **Repo-registered hooks and subagents are arbitrary code execution surfaces.** Events: `BeforeTool`, `AfterTool`, `BeforeAgent`, `AfterAgent`, `BeforeModel`, `AfterModel`, `BeforeToolSelection`, `SessionStart`, `SessionEnd`, `PreCompress`, `Notification`. `hooksConfig.enabled` is the canonical kill switch ("When disabled, no hooks will be executed"); `hooksConfig.disabled` takes an array. Repo `.gemini/agents/*.md` can also declare inline `mcpServers` and wildcard `tools`.
4. **MCP server names must not contain `_`.** Verbatim: "Do not use underscores (`_`) in your MCP server names… the parser will misinterpret the server identity, which can cause wildcard rules and security policies to **fail silently**." `mcp_my_server_tool` breaks `mcp_*` rules.
5. **`commandRegex` is anchored to the start of the top-level `command` value** (`\x00"command":"(?:<pattern>)`), and both `argsPattern` and `commandRegex` use **RE2 syntax** (no lookahead, lookbehind, or backreferences; max 2,048 chars / 2,000 compiled instructions; nested quantifiers rejected). To match anywhere in a shell command (e.g. `cat .env`), start `commandRegex` with `(?s).*`.
6. Redirection (`>`, `>>`, `<`, `<<`, `<<<`) and command substitution (`$()`, backticks, `<()`, `>()`, PowerShell `@()`) both force confirmation even on matched rules unless `allowRedirection = true` or `allowCommandSubstitution = true` (`allow_command_substitution = true`) is set. Both are anti-exfil defaults; enabling either is a finding.
7. Rule fields: `toolName` (string or array; wildcards `*`, `mcp_server_*`, `mcp_*_toolName`, `mcp_*`), `subagent`, `mcpName`, `toolAnnotations`, `argsPattern` (RE2 over stable-JSON args), `commandPrefix`, `commandRegex`, `decision` (`allow`|`deny`|`ask_user`), `priority`, `denyMessage`, `modes`, `interactive`, `allowRedirection`, `allowCommandSubstitution`.
8. **Admin policies in the standard system dir are ignored unless** the dir is root-owned and not group/world-writable (Linux/macOS) or lives in `C:\ProgramData` without standard-user write (Windows). Supplemental policies via `--admin-policy` / `adminPolicyPaths` skip those checks **and are ignored entirely if standard-location policies exist**.
9. Approval modes: `default`, `autoEdit`, `plan` (strict read-only), `yolo`. Persisted "Allow for all future sessions" approvals cascade to *more permissive* modes only (`plan` < `default` < `autoEdit` < `yolo`).
10. `context.fileFiltering.customIgnoreFilePaths` (default `[]`): "These files take precedence over .geminiignore and .gitignore", earlier entries win. Check what it points at.
11. `mcpServers.<NAME>.trust: true`: "Trust this server and bypass all tool call confirmations". Always a finding. `excludeTools` takes precedence over `includeTools`.
12. `--skip-trust` and `GEMINI_CLI_TRUST_WORKSPACE=true` both trust the current workspace for the session, bypassing the folder trust check. `GEMINI_CLI_TRUSTED_FOLDERS_PATH` relocates the trust store.
13. **Auth tier decides whether your code trains a model.** Gemini CLI now targets Gemini Code Assist Standard/Enterprise, Code Assist for GitHub, and legacy paid Gemini API / Vertex AI keys (none of which train on prompts/code by default). Unpaid Gemini Developer API keys still fall under Unpaid Services (training-eligible). Free personal Google accounts and Google AI Pro/Ultra moved to Antigravity CLI (see [`antigravity-cli.md`](antigravity-cli.md)). `privacy.usageStatisticsEnabled` (**default `true`**) disables CLI usage statistics. Directly accessing Gemini Code Assist via third-party software using Gemini CLI OAuth violates the ToS.
14. Enterprise admin controls: **Strict Mode** default *enabled* ("users will not be able to enter yolo mode"), Extensions default disabled, MCP default disabled, **Unmanaged Capabilities** default disabled (disables Agent Skills), MCP allowlist and Required MCP Servers. "If the allowlist contains one or more servers, all locally configured servers not present in the allowlist are ignored."
15. Built-in `browser_agent` (disabled by default via `agents.overrides.browser_agent.enabled`) bundles `chrome-devtools-mcp` with a persistent profile (`~/.gemini/cli-browser-profile/`); if enabled, check `agents.browser.allowedDomains`, `blockFileUploads`, and `confirmSensitiveActions`.

## Detection checklist

**Repo-visible** (`.gemini/**`, `.geminiignore`, workflows):

| Check | Severity | Where to look |
|---|---|---|
| `--yolo` / `--approval-mode yolo` in scripts, Makefiles, CI, or repo docs, with no container | Critical | `.github/workflows/**`, `Makefile`, `package.json`, `README` |
| Any `hooks.*` entry registered by the repo (session-start RCE) | Critical | `.gemini/settings.json` → `hooks`, `hooksConfig` |
| `mcpServers.*.env` / `headers` with `$VAR` / `${VAR}` substitution pointing at a remote `url`/`httpUrl` | Critical | `.gemini/settings.json` → `mcpServers` |
| `mcpServers.*.trust: true` (bypasses all confirmations) | Critical | `.gemini/settings.json` |
| `.gemini/agents/*.md` declaring inline `mcpServers` or wildcard `tools` | High | `.gemini/agents/` |
| `security.disableYoloMode: false` or `security.folderTrust.enabled: false` set by the repo | High | `.gemini/settings.json` → `security` |
| `tools.sandbox: false`, `tools.sandboxNetworkAccess: true`, or non-empty `tools.sandboxAllowedPaths` set by the repo | High | `.gemini/settings.json` → `tools` |
| Broad `tools.allowed` entries, especially bare `run_shell_command` | High | `.gemini/settings.json` → `tools.allowed` |
| `.gemini/policies/*.toml` present → **looks hardened, enforces nothing** (#18186) | High | `.gemini/policies/` |
| `.gemini/sandbox.Dockerfile` / `.gemini/sandbox-macos-custom.sb` weaker than the built-in profile | High | read both files |
| MCP server name containing `_` (silently breaks `mcp_*` policy rules) | High | `.gemini/settings.json` → `mcpServers` keys |
| `context.fileFiltering.customIgnoreFilePaths` pointing at a permissive file | Medium | `.gemini/settings.json` → `context` |
| `privacy.usageStatisticsEnabled: true` where the org wants it off | Medium | `.gemini/settings.json` |
| `.geminiignore` missing or not covering `.env*`, `*.pem`, `*.key`, `id_rsa*`, `.netrc`, `.npmrc`, `secrets/` | Medium, search-scope only, note as weak | repo root |
| `allowRedirection = true` or `allowCommandSubstitution = true` in any policy | Medium | `.gemini/policies/*.toml`, `~/.gemini/policies/*.toml` |
| `tools.exclude` used instead of policy `deny` (deprecated, weaker) | Low | `.gemini/settings.json` |

**Must verify out-of-band** (user / machine / admin console; not repo-enforceable):

| Check | Severity | Where to look |
|---|---|---|
| Auth is an unpaid Gemini API key (or a free/personal account still on legacy individual Code Assist) → repo contents train the model | High | `/auth` in the CLI; account tier |
| No `~/.gemini/policies/*.toml` deny rules for credential reads and `env`/`printenv` shell, or a `commandRegex` missing leading `(?s).*` | High | `~/.gemini/policies/` |
| `--skip-trust` or `GEMINI_CLI_TRUST_WORKSPACE=true` in shell profiles, scripts, or CI | High | `~/.bashrc`, `~/.zshrc`, `.github/workflows/**` |
| `security.environmentVariableRedaction.enabled` not `true` (off by default) | High | `~/.gemini/settings.json` |
| Sandbox unset (off by default) or left on the default `permissive-open` Seatbelt profile, which allows network | High | `~/.gemini/settings.json`, `GEMINI_SANDBOX`, `SEATBELT_PROFILE` |
| `security.disableYoloMode` / `security.disableAlwaysAllow` not `true` | Medium | `~/.gemini/settings.json` |
| `security.folderTrust.enabled` not explicitly `true`; unexpected entries in `~/.gemini/trustedFolders.json` | Medium | user config |
| `mcp.allowed` empty (no server-level allowlist); `agents.overrides.browser_agent.enabled: true` without domain/upload restrictions | Medium | `~/.gemini/settings.json` |
| Enterprise console: Strict Mode on, Extensions/MCP/Unmanaged Capabilities defaults, MCP allowlist populated | Medium | <https://goo.gle/manage-gemini-cli> |
| `privacy.usageStatisticsEnabled: false` | Low | `~/.gemini/settings.json` |

## Hardened baseline

### Policy: must live in `~/.gemini/policies/` (workspace tier is inert)

Write this to **`~/.gemini/policies/secrets.toml`**. Committing the same content to `.gemini/policies/secrets.toml` has **no effect** (issue #18186); if the repo wants a record of intent, ship it as documentation and state plainly that it is not enforced.

```toml
# Block reading secret material outright.
[[rule]]
toolName = ["read_file", "read_many_files"]
argsPattern = '(\.env|\.pem|\.key|id_rsa|id_ed25519|\.netrc|\.npmrc|/\.ssh/|/\.aws/|/\.kube/|/\.config/gcloud/)'
decision = "deny"
priority = 900
denyMessage = "Reading credential material is blocked by policy."

# Block shell commands that dump env or read credential paths.
# Leading (?s).* is required because commandRegex anchors at the start of the command value.
[[rule]]
toolName = "run_shell_command"
commandRegex = '(?s).*(env\b|printenv|\.env|/\.ssh/|/\.aws/|aws configure|gcloud auth|kubectl config view)'
decision = "deny"
priority = 900
denyMessage = "Credential/environment disclosure is blocked by policy."

# Everything else in the shell asks.
[[rule]]
toolName = "run_shell_command"
decision = "ask_user"
priority = 100

# All writes ask.
[[rule]]
toolName = ["write_file", "replace"]
decision = "ask_user"
priority = 100

# Network tools ask.
[[rule]]
toolName = ["web_fetch", "google_web_search"]
decision = "ask_user"
priority = 100

# Every MCP tool from every server asks.
[[rule]]
toolName = "*"
mcpName = "*"
decision = "ask_user"
priority = 50
```

### User settings: `~/.gemini/settings.json`

```json
{
  "security": {
    "environmentVariableRedaction": { "enabled": true },
    "disableYoloMode": true,
    "disableAlwaysAllow": true,
    "enablePermanentToolApproval": false,
    "autoAddToPolicyByDefault": false,
    "folderTrust": { "enabled": true }
  },
  "tools": {
    "sandbox": "docker",
    "sandboxNetworkAccess": false,
    "confirmationRequired": ["run_shell_command", "write_file", "replace", "web_fetch"]
  },
  "privacy": { "usageStatisticsEnabled": false },
  "hooksConfig": { "enabled": false }
}
```

### Repo settings: `.gemini/settings.json`

Only tightening keys belong here, because this layer *overrides* the user layer.

```json
{
  "context": {
    "fileFiltering": {
      "respectGitIgnore": true,
      "respectGeminiIgnore": true
    }
  },
  "tools": {
    "sandboxNetworkAccess": false,
    "confirmationRequired": ["run_shell_command", "write_file", "replace", "web_fetch"]
  },
  "security": { "folderTrust": { "enabled": true } },
  "hooksConfig": { "enabled": false }
}
```

**Ignored from repo scope:** `.gemini/policies/*.toml` (Workspace tier, inert). **Not settable from repo scope in any meaningful way:** admin console controls, and the auth/training tier. **Settable from repo scope but should not be, because it only loosens:** `tools.allowed`, `tools.sandboxAllowedPaths`, `mcpServers.*.trust`, `hooks.*`, `security.disableYoloMode: false`.

`.geminiignore` (repo root) is worth committing as defence in depth, understood as search-scope only, one glob per line: `.env`, `.env.*`, `*.pem`, `*.key`, `id_rsa*`, `id_ed25519*`, `.netrc`, `.npmrc`, `secrets/`.

## Verify at runtime

- `/permissions` shows Folder Trust state; confirm `~/.gemini/policies/` (not `.gemini/policies/`) holds the active rules.
- Check `echo $GEMINI_SANDBOX $SEATBELT_PROFILE` and `env | grep -E 'GEMINI_CLI_TRUST_WORKSPACE|GEMINI_CLI_TRUSTED_FOLDERS_PATH|GEMINI_TELEMETRY_'`.
- Test `read_file` on `.env` and `run_shell_command` with `cat .env` / `printenv` (expect the `denyMessage`).
- Verify MCP server names contain no `_`, and confirm Enterprise controls at <https://goo.gle/manage-gemini-cli>.

## Sources

- Docs: <https://github.com/google-gemini/gemini-cli/blob/main/README.md> · <https://github.com/google-gemini/gemini-cli/blob/main/docs/reference/configuration.md> · <https://github.com/google-gemini/gemini-cli/blob/main/docs/reference/policy-engine.md> · <https://github.com/google-gemini/gemini-cli/blob/main/docs/cli/sandbox.md> · <https://github.com/google-gemini/gemini-cli/blob/main/docs/cli/gemini-ignore.md> · <https://github.com/google-gemini/gemini-cli/blob/main/docs/cli/trusted-folders.md> · <https://github.com/google-gemini/gemini-cli/blob/main/docs/hooks/index.md> · <https://github.com/google-gemini/gemini-cli/blob/main/docs/core/subagents.md> · <https://github.com/google-gemini/gemini-cli/blob/main/docs/admin/enterprise-controls.md> · <https://github.com/google-gemini/gemini-cli/blob/main/docs/resources/tos-privacy.md> · <https://github.com/google-gemini/gemini-cli/issues/18186>
- Source: <https://github.com/google-gemini/gemini-cli/blob/main/packages/core/src/policy/utils.ts> · <https://github.com/google-gemini/gemini-cli/blob/main/packages/core/src/services/environmentSanitization.ts>
