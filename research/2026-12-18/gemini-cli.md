# Google Gemini CLI: what changed since 2026-08-30

Checked: 2026-12-18. Current version: `v0.74.0` (2026-12-15). Successor: Antigravity CLI (`agy`) `v1.5.30` (2026-12-12). Files covered: `agent-permissions/references/gemini-cli.md`, `repo-disclosure/references/subagent-briefs.md` (Gemini CLI entry).

## Corrections

### 1. `commandRegex` in the hardened baseline is now prefix-anchored and misses `cat .env`
- Where: `agent-permissions/references/gemini-cli.md:56`, `agent-permissions/references/gemini-cli.md:122`
- Was: `commandRegex` matched anywhere in `{"command":"..."}`; baseline used `commandRegex = '(env\b|printenv|\.env|/\.ssh/|/\.aws/|aws configure|gcloud auth|kubectl config view)'`.
- Now: `buildArgsPatterns` in `packages/core/src/policy/utils.ts` wraps `commandRegex` as `\x00"command":"(?:${commandRegex})`, anchoring it to the start of the top-level `command` value (present in `v0.74.0`). Patterns without a leading `.*` (or `(?s).*` for multi-line commands) only match commands that *begin* with those tokens, so `cat .env`, `cat ~/.ssh/id_rsa`, and `cat ~/.aws/credentials` bypass the deny rule. In addition, `argsPattern` and `commandRegex` now compile with RE2 (`re2js`) rather than JavaScript `RegExp` (no lookahead, lookbehind, or backreferences; max 2,048 chars, max 2,000 compiled instructions, repetition limit 1,000, nested quantifiers rejected).
- Source: <https://github.com/google-gemini/gemini-cli/blob/main/docs/reference/policy-engine.md> — "It matches only the top-level `command` argument and starts at the beginning of the command, so alternatives such as `ls|pwd` also apply from the start of the command." and "Patterns use RE2 syntax." Also <https://github.com/google-gemini/gemini-cli/blob/main/packages/core/src/policy/utils.ts> (`return [\`\\x00"command":"(?:\${commandRegex})\`]`).
- Replace with:
  - Line 56: `5. **\`commandRegex\` is anchored to the start of the top-level \`command\` value** (\`\x00"command":"(?:<pattern>)\`), and both \`argsPattern\` and \`commandRegex\` use **RE2 syntax** (no lookahead, lookbehind, or backreferences; max 2,000 compiled instructions; nested quantifiers rejected). To match anywhere in a shell command, start \`commandRegex\` with \`(?s).*\`.`
  - Line 122: `commandRegex = '(?s).*(env\b|printenv|\.env|/\.ssh/|/\.aws/|aws configure|gcloud auth|kubectl config view)'`

### 2. Free personal accounts and Google AI Pro/Ultra moved to Antigravity CLI
- Where: `agent-permissions/references/gemini-cli.md:1-2`, `agent-permissions/references/gemini-cli.md:64`, `agent-permissions/references/gemini-cli.md:93`
- Was: Gemini CLI covered all tiers, including free personal Google accounts (individual Gemini Code Assist) and unpaid Gemini API keys.
- Now: Free individual access and Google AI Pro/Ultra moved to **Antigravity CLI** (`agy`) on 2026-06-18. Gemini CLI is still maintained (`v0.74.0` on 2026-12-15) for **Gemini Code Assist Standard / Enterprise**, **Code Assist for GitHub**, and legacy paid Gemini API / Vertex AI keys, and is explicitly not tuned for Gemini 4+. The `tos-privacy.md` doc still lists the legacy individual / Pro / Ultra table for historical/auth reference, and adds an explicit ToS ban on accessing Gemini Code Assist via third-party software (e.g. using Gemini CLI OAuth in external harnesses).
- Source: <https://github.com/google-gemini/gemini-cli/blob/main/README.md> — "Enterprise Code Assist only: Designed for Gemini Code Assist Standard / Enterprise licenses and Code Assist for GitHub on Google Cloud" and "No free tier or Google AI plans: Free individual access and Google AI Pro / Ultra (Google One) moved to Antigravity CLI on June 18, 2026"; <https://github.com/google-gemini/gemini-cli/blob/main/docs/resources/tos-privacy.md> — "Directly accessing the services powering Gemini CLI (for example, the Gemini Code Assist service) using third-party software, tools, or services (for example, using OpenClaw with Gemini CLI OAuth) is a violation of applicable terms and policies."
- Replace with:
  - Line 2: `Verified against: \`main\` docs and source at 2026-12-18; stable \`v0.74.0\` (2026-12-15). Maintained for Enterprise Gemini Code Assist (Standard/Enterprise, Code Assist for GitHub) and legacy API/Vertex keys; individual free and Google AI Pro/Ultra accounts moved to Antigravity CLI (\`agy\`) on 2026-06-18.`
  - Line 64: `13. **Auth tier decides whether your code trains a model.** Gemini CLI now targets Gemini Code Assist Standard/Enterprise, Code Assist for GitHub, and legacy paid Gemini API / Vertex AI keys (none of which train on prompts/code by default). Unpaid Gemini Developer API keys still fall under Unpaid Services (training-eligible). Free personal Google accounts and Google AI Pro/Ultra moved to Antigravity CLI (see Successor below). \`privacy.usageStatisticsEnabled\` (**default \`true\`**) disables CLI usage statistics.`
  - Line 93: `| Auth is an unpaid Gemini API key (or a free/personal account still on legacy individual Code Assist) → repo contents train the model | High | \`/auth\` in the CLI; account tier |`

### 3. Seatbelt profile `restrictive-closed` no longer exists
- Where: `agent-permissions/references/gemini-cli.md:39`
- Was: `tools.sandbox (docker/podman/sandbox-exec) + SEATBELT_PROFILE` ... `with restrictive-closed, network too`.
- Now: `sandbox-macos-restrictive-closed.sb` is absent from `packages/cli/src/utils/` and from `docs/cli/sandbox.md`. The six built-in macOS Seatbelt profiles are `permissive-open` (default), `permissive-proxied`, `restrictive-open`, `restrictive-proxied`, `strict-open`, and `strict-proxied` (`*-proxied` routes network through a proxy rather than open direct access).
- Source: <https://github.com/google-gemini/gemini-cli/blob/main/docs/cli/sandbox.md> — "Built-in profiles (set via `SEATBELT_PROFILE` env var): `permissive-open` (default): Write restrictions, network allowed; `permissive-proxied`: Write restrictions, network via proxy; `restrictive-open`: Strict restrictions, network allowed; `restrictive-proxied`: Strict restrictions, network via proxy; `strict-open`: Read and write restrictions, network allowed; `strict-proxied`: Read and write restrictions, network via proxy."
- Replace with:
  - Line 39: `| \`tools.sandbox\` (\`docker\`/\`podman\`/\`sandbox-exec\`/\`runsc\`/\`lxc\`) + \`SEATBELT_PROFILE\` | T1 OS sandbox | Writes outside the project directory; \`strict-proxied\` / \`restrictive-proxied\` force network via proxy (no \`restrictive-closed\` profile remains) | Reads inside the profile's readable set; default \`permissive-open\` **allows network** |`

### 4. Gemini CLI now has in-session subagents with per-agent model selection
- Where: `repo-disclosure/references/subagent-briefs.md:161`
- Was: "**Gemini CLI, Cursor, Copilot CLI, Aider, Cline, Roo, Amp, Kiro.** Nothing documented for in-session subagents with per-call model selection. Run the inline fallback and record `inline, single model` in `Read by:`."
- Now: Gemini CLI has in-session subagents enabled by default (`experimental.enableAgents` default `true`), including built-in `codebase_investigator`, `generalist`, `cli_help`, and `browser_agent` (disabled by default), plus custom Markdown subagents in `.gemini/agents/*.md` (project) and `~/.gemini/agents/*.md` (user). Custom agents support a per-agent `model` field in YAML frontmatter (defaults to `inherit`), `tools` allowlist (omitting `tools` inherits all parent tools), `max_turns`, `timeout_mins`, and inline `mcpServers`. Built-in subagent models can also be overridden via `agents.overrides.<name>.modelConfig.model` in `settings.json`. A read-only subagent is defined by setting `tools: [read_file, grep_search, glob, list_directory]` in `.gemini/agents/<name>.md` or `~/.gemini/agents/<name>.md` and invoking it with `@<name>`. Subagents cannot call other subagents (recursion protection).
- Source: <https://github.com/google-gemini/gemini-cli/blob/main/docs/core/subagents.md> — "Custom agents are defined as Markdown files (`.md`) with YAML frontmatter. You can place them in: 1. Project-level: `.gemini/agents/*.md` ... 2. User-level: `~/.gemini/agents/*.md`" and "`tools` | array | No | List of tool names this agent can use... If omitted, it inherits all tools from the parent session." and "`model` | string | No | Specific model to use (for example, `gemini-3-preview`). Defaults to `inherit`."
- Replace with: Move Gemini CLI out of the line 161 fallback list into its own paragraph in `repo-disclosure/references/subagent-briefs.md`:
  ```markdown
  **Gemini CLI.** Custom subagents live in `~/.gemini/agents/<name>.md` (user) or `.gemini/agents/<name>.md` (repo) with YAML frontmatter (`name`, `description`, `model`, `tools`, `max_turns`). Omitting `tools` inherits every parent tool, so define a read-only worker explicitly (`tools: [read_file, grep_search, glob, list_directory]`) and invoke it with `@<name>`. Project `.gemini/agents/*.md` can also declare inline `mcpServers`, so prefer `~/.gemini/agents/` for disclosure passes.
  ```

### 5. Folder Trust default mismatch between docs and schema, plus new `--skip-trust` bypass
- Where: `agent-permissions/references/gemini-cli.md:43`, `agent-permissions/references/gemini-cli.md:63`, `agent-permissions/references/gemini-cli.md:95`
- Was: `security.folderTrust.enabled` default `true`; bypassed by `GEMINI_CLI_TRUST_WORKSPACE=true`.
- Now: The schema (`schemas/settings.schema.json`) still sets `security.folderTrust.enabled` default to `true`, but `docs/cli/trusted-folders.md` currently states "The Trusted Folders feature is **disabled by default**." Treat the setting as unverified-default and set `"security": { "folderTrust": { "enabled": true } }` explicitly. Untrusted workspaces now also block MCP server connections and custom `.toml` commands (both project and global). A new CLI flag `--skip-trust` bypasses the folder trust check alongside `GEMINI_CLI_TRUST_WORKSPACE=true` (so CI/script grep checks must flag both).
- Source: <https://github.com/google-gemini/gemini-cli/blob/main/docs/cli/trusted-folders.md> — "The Trusted Folders feature is **disabled by default**." and "To proceed in these environments, you can bypass the trust check using one of the following methods: Command-line flag: Run the CLI with the `--skip-trust` flag. Environment variable: Set the `GEMINI_CLI_TRUST_WORKSPACE=true` environment variable." Schema: <https://raw.githubusercontent.com/google-gemini/gemini-cli/main/schemas/settings.schema.json> (`security.folderTrust.enabled.default: true`).
- Replace with:
  - Line 43: `| Folder Trust (\`security.folderTrust.enabled\`, schema default \`true\` but docs say disabled; set explicitly) | T4 harness deny rule | In an untrusted folder: loading \`.gemini/settings.json\`, project \`.env\`, extension install/update/removal, unprompted tool runs, auto-loading memory files, MCP server connections, custom \`.toml\` commands | Bypassed by \`--skip-trust\` or \`GEMINI_CLI_TRUST_WORKSPACE=true\` |`
  - Line 63: `12. \`--skip-trust\` and \`GEMINI_CLI_TRUST_WORKSPACE=true\` both trust the current workspace for the session, bypassing the folder trust check. \`GEMINI_CLI_TRUSTED_FOLDERS_PATH\` relocates the trust store.`
  - Line 95: `| \`--skip-trust\` or \`GEMINI_CLI_TRUST_WORKSPACE=true\` in shell profiles, scripts, or CI | High | \`~/.bashrc\`, \`~/.zshrc\`, \`.github/workflows/**\` |`

## Additions

### 1. Command substitution guard (`allowCommandSubstitution`)
- Where: `agent-permissions/references/gemini-cli.md:57`, `agent-permissions/references/gemini-cli.md:58`, `agent-permissions/references/gemini-cli.md:86`
- Now: Policy engine now forces confirmation whenever shell command substitution (`$()`, backticks, `<()`, `>()`, PowerShell `@()`) is detected, even if inner subcommands are allowed, unless `allowCommandSubstitution = true` is set on the rule. Flag `allowCommandSubstitution = true` (or snake_case `allow_command_substitution = true`) in committed policies as a Medium finding alongside `allowRedirection = true`.
- Source: <https://github.com/google-gemini/gemini-cli/blob/main/docs/reference/policy-engine.md> — "If true, lets shell commands use command substitution (`$()`, backticks, `<()`, `>()`, or PowerShell `@()`). By default, the policy engine asks for confirmation when substitution syntax is detected, even if inner subcommands are also allowed."

### 2. Repo-defined subagents (`.gemini/agents/*.md`) can declare inline `mcpServers`
- Where: `agent-permissions/references/gemini-cli.md` (Config surfaces and Detection checklist)
- Now: `.gemini/agents/*.md` in a repo can define custom subagents with arbitrary `tools` wildcards and inline `mcpServers` (`command`, `args`), creating a repo-side RCE / exfil surface separate from `.gemini/settings.json`. Add `.gemini/agents/*.md` to Config surfaces and the repo-visible Detection checklist (High if `mcpServers` present).
- Source: <https://github.com/google-gemini/gemini-cli/blob/main/docs/core/subagents.md> — "Add an `mcpServers` object to define inline MCP servers that are unique to the agent."

### 3. New sandbox backends and `tools.sandbox` object form
- Where: `agent-permissions/references/gemini-cli.md:39`, `agent-permissions/references/gemini-cli.md:78`
- Now: `tools.sandbox` now supports `runsc` (gVisor on Linux, strongest container isolation), `lxc` (Linux experimental), Windows Native Sandbox (sets persistent Low integrity level via `icacls`), and an object form `{"command": "docker", "image": "..."}`. A new `tools.sandboxAllowedPaths` array (default `[]`) mounts extra host paths into the sandbox — check it in repo `.gemini/settings.json` as a High finding if set. Also note **Sandbox Expansion** now prompts the user dynamically when a sandboxed command hits a path/network restriction.
- Source: <https://github.com/google-gemini/gemini-cli/blob/main/docs/cli/sandbox.md> — "`GEMINI_SANDBOX=true|docker|podman|sandbox-exec|runsc|lxc`" and "gVisor / runsc (Linux only): Strongest isolation available". Schema: `tools.sandboxAllowedPaths`.

### 4. Enterprise Admin Console: `Unmanaged Capabilities` control (blocks Agent Skills)
- Where: `agent-permissions/references/gemini-cli.md:65`, `agent-permissions/references/gemini-cli.md:101`
- Now: Enterprise admin console added **Unmanaged Capabilities** (default: disabled), which disables Agent Skills (`SKILL.md`).
- Source: <https://github.com/google-gemini/gemini-cli/blob/main/docs/admin/enterprise-controls.md> — "Unmanaged Capabilities | Enabled/Disabled | Default: disabled. If disabled, users will not be able to use certain features. Currently, this control disables Agent Skills."

### 5. Context-aware LLM security checker (`security.enableConseca`) and `browser_agent`
- Where: `agent-permissions/references/gemini-cli.md` (optional notes)
- Now: `security.enableConseca` (default `false`) enables an LLM-based dynamic security policy checker (advisory/supplementary, not a deterministic boundary). Built-in `browser_agent` (disabled by default via `agents.overrides.browser_agent.enabled`) bundles `chrome-devtools-mcp` and defaults to `sessionMode: "persistent"` (`~/.gemini/cli-browser-profile/`); if enabled, check `agents.browser.allowedDomains`, `blockFileUploads`, and `confirmSensitiveActions`.
- Source: <https://raw.githubusercontent.com/google-gemini/gemini-cli/main/schemas/settings.schema.json> (`security.enableConseca`); <https://github.com/google-gemini/gemini-cli/blob/main/docs/core/subagents.md>.

## Settled markers

- **`[UNVERIFIED: exact redaction heuristic and what it covers beyond env vars.]`** (`agent-permissions/references/gemini-cli.md:42`) — **SETTLED.** `packages/core/src/services/environmentSanitization.ts` only sanitizes child-process environment variables (`processEnv`) when spawning tools/commands; it does **not** scrub file contents, stdout, or model messages. When `security.environmentVariableRedaction.enabled` is `true` (default `false`), it keeps `GEMINI_CLI_*`, `GIT_CONFIG_*`, and `ALWAYS_ALLOWED_ENVIRONMENT_VARIABLES` (`PATH`, `HOME`, `SHELL`, `USER`, `TEMP`, `TMP`, GitHub Actions metadata, etc.), and strips:
  1. `NEVER_ALLOWED_ENVIRONMENT_VARIABLES` (13 names: `CLIENT_ID`, `DB_URI`, `CONNECTION_STRING`, `AWS_DEFAULT_REGION`, `AZURE_CLIENT_ID`, `AZURE_TENANT_ID`, `SLACK_WEBHOOK_URL`, `TWILIO_ACCOUNT_SID`, `DATABASE_URL`, `GOOGLE_CLOUD_PROJECT`, `GOOGLE_CLOUD_PROJECT_ID`, `GOOGLE_CLOUD_ACCOUNT`, `FIREBASE_PROJECT_ID`).
  2. `NEVER_ALLOWED_NAME_PATTERNS` (10 case-insensitive regexes: `TOKEN`, `SECRET`, `PASSWORD`, `PASSWD`, `KEY`, `AUTH`, `CREDENTIAL`, `CREDS`, `PRIVATE`, `CERT`).
  3. `NEVER_ALLOWED_VALUE_PATTERNS` (9 regexes: RSA/OpenSSH/EC/PGP private keys, certificates, `http(s)|ftp|smtp://user:pass@`, GitHub tokens `ghp_/gho_/ghu_/ghs_/ghr_/github_pat_`, Google API keys `AIzaSy...`, AWS access keys `AKIA...`, JWTs `eyJ...`, Stripe keys `sk_/rk_`, Slack tokens `xox[abpr]-`).
  4. In GitHub Actions (`GITHUB_SHA` set or `SURFACE=Github`), strict allowlist-only mode activates automatically even when the setting is `false`.
  - Source: <https://github.com/google-gemini/gemini-cli/blob/main/packages/core/src/services/environmentSanitization.ts>.

Open `[UNVERIFIED]` markers: none.

## Successor: Antigravity CLI (`agy`)

Gemini CLI's individual free tier and Google AI Pro/Ultra plans moved to **Antigravity CLI** (`agy`, current `v1.5.30` on 2026-12-12) on 2026-06-18. Antigravity CLI is the active Google coding terminal for Gemini 4+ models (e.g. Gemini 4 Argon / Hydrogen / Neon), personal accounts, Google Cloud pay-as-you-go, and Gemini Enterprise. Detail below is sufficient to write a dedicated hardening reference.

### Config surfaces and precedence
- **User settings:** `~/.gemini/antigravity-cli/settings.json` (JSON Schema: `https://antigravity.google/schemas/v1/settings.json`, saved mode `0600` with sparse persistence — default values are omitted on write). There is **no** repo-level `settings.json` that overrides user permission rules.
- **Session overrides:** CLI flags (`--sandbox`, `--mode`, `--dangerously-skip-permissions`, `--settings <json-or-file>`) override `settings.json` for one session without writing to disk.
- **Hooks:** `~/.gemini/config/hooks.json` (global) and `<workspace>/.agents/hooks.json` (workspace). Note: `hooks` inside `settings.json` is ignored.
- **MCP servers:** `~/.gemini/config/mcp_config.json` (global) and `<workspace>/.agents/mcp_config.json` (workspace). If both use the same server name, the already-running server keeps it.
- **Custom agents:** `~/.gemini/config/agents/<name>.md` (or `<name>/agent.md`) and `<workspace>/.agents/agents/<name>.md` (or `<name>/agent.md`), plus `.agents/agents.json` / `~/.gemini/config/agents.json` discovery manifests.
- **Plugins:** `~/.gemini/config/plugins/<plugin>/` and `<workspace>/.agents/plugins/<plugin>/` (with `plugin.json`).
- **Workspace trust:** Antigravity CLI has its own startup trust prompt (separate from the Antigravity App's Restricted Mode, which blocks repo `mcp_config.json`, `hooks.json`, custom agents, Python workflows, repo-bundled plugin executables, and `.gemini/config.json` env vars while still loading inert rules and skills).
- **Enterprise governance:** Managed via **Gemini Admin Console** (Gemini Team plans, Workspace, Google-hosted Enterprise — sets a **Permission preset** ceiling and strips wildcard allow rules below Turbo) or **Google Cloud console** (`Gemini Enterprise > Settings > AI developer tools` — sets outside-workspace file policy [default `Deny`], terminal auto-execution [`Require review`], sandbox mode [`Disabled`], browser access [`Disabled`], MCP servers [`Disabled`] + allowlist, plugins [`Enabled`], `/boost`/`/teamwork`/`/swarm`, and Cloud Audit Logs / VPC-SC). MDM `admin_settings.json` also supported.

### Permission model
- **Format:** `permissions.deny`, `permissions.ask`, `permissions.allow` arrays in `~/.gemini/antigravity-cli/settings.json`, with entries formatted `action(target)`.
- **Precedence:** Strict **Deny > Ask > Allow** (opposite of OpenCode's last-match-wins). Explicit rules always override execution modes and defaults.
- **Supported actions:** `read_file(/path|dir|*)`, `write_file(/path|*)`, `read_url(domain|*)`, `execute_url(domain|*)`, `download_url(domain|*)` (App), `command(prefix|regex:pattern|*)`, `unsandboxed(prefix|regex:pattern|*)` (business/enterprise only; ignored with warning on personal accounts), `mcp(server/tool|server/*|*)`.
- **Implicit rules:** Allowing `write_file` implies `read_file` on that path; denying `read_file` immediately blocks `write_file` on that path. Windows paths are normalised by stripping drive letters and converting `\` to `/`.
- **Shell matching hardening:** On POSIX shells, `command(prefix)` prefix-matches tokens, **except** commands with command/process substitution (`$()`, backticks, `<()`), arithmetic `$((...))`, brace expansion, network/fd redirections, subcommand-executing flags (`git -c core.pager=...`, `tar --to-command`), or execution-hijacking env vars (`PATH`, `HOME`, `LD_*`, `DYLD_*`, `BASH_ENV`, `GIT_CONFIG*`, `GIT_SSH_COMMAND`, `GIT_EXTERNAL_DIFF`, `NODE_OPTIONS`, `PYTHONPATH`, `LESSOPEN`) fall back to full-line exact match (or `regex:`). On Windows (`PowerShell`, `pwsh`, `cmd`), **all** commands require exact match (`v1.5.8+`) unless `regex:` is used.
- **Execution modes (`agentMode` / `--mode`):**
  - `auto` (**default since `v1.5.7`** where sandbox is available on personal & GCP PAYG accounts; not yet available on Workspace/Enterprise): auto-approves workspace edits, **allows reading outside-workspace files without prompting (`v1.5.14+`)**, auto-approves safe outside-workspace edits in other VCS repos and non-replacing additions on safe paths, runs shell commands in the OS sandbox, and auto-evaluates commands that need to run outside the sandbox.
  - `default` (`agentMode: ""`): prompts for diff review on edits and follows `toolPermission` for commands.
  - `accept-edits`: auto-approves workspace edits; commands follow `toolPermission`.
  - `plan`: read-only planning prefix.
- **`toolPermission` values:** `request-review` (default outside `auto`), `proceed-in-sandbox`, `strict` (prompts before every tool including reads, overriding `auto`), `always-proceed` (`--dangerously-skip-permissions`, overrides `auto`, still respects `ask`/`deny`).
- **`allowNonWorkspaceAccess`** (boolean, default `false`): permits non-workspace reads/writes (note `auto` mode already allows non-workspace reads since `v1.5.14`).

### Terminal sandbox (T1 OS sandbox + T2 egress allowlist)
- **Native OS primitives** (no Docker/VM required):
  - **Linux:** kernel namespaces (`bubblewrap`/namespaces: filesystem isolation, hidden host PIDs, no network).
  - **macOS:** `sandbox-exec` (Seatbelt SBPL).
  - **Windows:** AppContainer inside Process Security Environments (requires Windows 11 24H2+ with August 2026 update or later).
- **Default isolation:** Enabled automatically in `auto` mode (or via `enableTerminalSandbox: true` / `agy --sandbox`). Mounts workspace + temp + common build caches read-write and system dirs read-only. **Blocks `~/.ssh`, `.env`, `~/.git-credentials`, and user config dirs (`~/.config`, `~/Library/Application Support`, `AppData\Roaming`) by default.** **Zero outbound network by default.**
- **Permissions-driven boundaries:** `read_file` allow rules add RO mounts; `write_file` allow rules add RW mounts; `read_url(domain)` allow rules populate the sandbox's outbound network allowlist (T2 egress allowlist).
- **Fallback (`v1.4.4+`):** When OS sandbox is unavailable (Windows 10, older Win11, containers blocking unprivileged user namespaces), `--sandbox`/`enableTerminalSandbox` are inert, `proceed-in-sandbox` falls back to `request-review`, and `auto` mode is disabled.

### Skills support
- **Standard:** Open Agent Skills (`SKILL.md` with YAML frontmatter: `name`, `description`, `disable-slash-command`). Note: `disable-model-invocation` is **not** listed among supported frontmatter fields in `antigravity.google/docs/skills` — check carefully before assuming enforcement.
- **Discovery locations (CLI):** `<workspace>/.agents/skills/<name>/` (walks up to repo root, supports `.git` and `.jj`; legacy `.agent/skills` still read), `~/.gemini/config/skills/<name>/` (wins over `~/.agents/skills/`), `~/.agents/skills/<name>/`, `~/.gemini/antigravity-cli/skills/`, `~/.gemini/skills/`, plus plugin `skills/` and `.agents/skills.json` / `~/.gemini/config/skills.json` manifests.
- **Budgets:** 800 lines / 46,080 bytes per read; 24,000 bytes preloaded body truncation; 20,000-token shared customization budget across user skills, subagents, workflows, and MCP tools (built-in skills excluded since `v1.5.30`).
- **Slash commands:** Every skill becomes `/<skill-name>` unless `disable-slash-command: true`.

### Subagents
- Full in-session concurrent subagents via `invoke_subagent` / `define_subagent` (max nesting depth 10), with per-agent `model` (`inherit`, `flash`, `pro`), explicit `tools` allowlist, `commandExecutionPolicy` (`off`, `auto`, `eager`, `sandbox`), workspace modes (`inherit`, `branch` worktree, `share`), and built-in `research` (read-only), `browser`, `image-generator`, and `self`. Subagents inherit parent permissions and sandbox.

### Training and data retention terms
- **Personal Google Accounts (Free, Google AI Pro/Ultra):** Under Google Antigravity Additional Terms of Service, Google records and stores Interactions and uses them to evaluate, develop, and improve Google/Alphabet products and ML technologies, and human reviewers may view them, **unless** the user disables **Enable Telemetry** in Account settings. Even with telemetry off, Google uses data to provide the service and keep it safe.
- **Third-party models on consumer Antigravity:** Certain third-party models (e.g. Anthropic models under consumer Antigravity) **require** the telemetry toggle to be enabled, are ineligible for Zero Data Retention (ZDR), and carry a 30-day safety retention period by the provider.
- **Gemini for business (Team plans) & Google Cloud / Gemini Enterprise:** Interactions are **not** used for model training or human review by default; governed by Google Cloud / enterprise terms (except Antigravity Marketplace, which stays under Antigravity Terms).
- **ToS abuse clause:** Using Antigravity OAuth/credentials in third-party harnesses or as a raw model proxy is prohibited (may suspend Antigravity access), whereas wrapping the unmodified harness via ACP (`agy acp`), calling it as a subagent, or using headless mode is explicitly permitted.

## Config blocks

- **`~/.gemini/policies/secrets.toml`** (`agent-permissions/references/gemini-cli.md:110-151`): **Must be corrected.** Line 122 `commandRegex` lacks leading `(?s).*` and therefore fails to match `cat .env`, `cat ~/.ssh/...`, etc. Corrected line:
  ```toml
  commandRegex = '(?s).*(env\b|printenv|\.env|/\.ssh/|/\.aws/|aws configure|gcloud auth|kubectl config view)'
  ```
  All other rules (`argsPattern`, `toolName`, `mcpName`, `decision`, `priority`, `denyMessage`) are valid TOML and valid RE2. Parsed with Python `tomllib`: valid.
- **`~/.gemini/settings.json`** (`agent-permissions/references/gemini-cli.md:155-173`): **Valid as is.** Every key exists in `schemas/settings.schema.json` at `v0.74.0` with matching scope and type. Parsed with Python `json.loads`: valid.
- **`.gemini/settings.json`** (`agent-permissions/references/gemini-cli.md:179-194`): **Valid as is.** Every key exists in `schemas/settings.schema.json` at `v0.74.0` with matching scope and type. Parsed with Python `json.loads`: valid.

## Confirmed

Rechecked 29 claims across `agent-permissions/references/gemini-cli.md` (config precedence layers 1–7, Workspace policy tier still inert in open issue #18186, policy tier bases 1–5 and priority formula, MCP underscore `_` warning, `tools.confirmationRequired`/`core`/`exclude`/`allowed` semantics, `hooksConfig.enabled`/`disabled`, all 11 hook event names, `mcpServers.*.trust`, `customIgnoreFilePaths`, admin policy directory ownership checks and supplemental policy guard, approval mode cascade `plan < default < autoEdit < yolo`, Enterprise Admin Console Strict Mode/Extensions/MCP/Allowlist/Required MCP defaults, and all 10 cited URLs resolving HTTP 200): 24 confirmed still accurate, 5 corrected above; no sections left unchecked.

## Sources

- <https://github.com/google-gemini/gemini-cli/blob/main/README.md>
- <https://github.com/google-gemini/gemini-cli/releases/tag/v0.74.0>
- <https://github.com/google-gemini/gemini-cli/issues/18186>
- <https://raw.githubusercontent.com/google-gemini/gemini-cli/main/schemas/settings.schema.json>
- <https://github.com/google-gemini/gemini-cli/blob/main/docs/reference/configuration.md>
- <https://github.com/google-gemini/gemini-cli/blob/main/docs/reference/policy-engine.md>
- <https://github.com/google-gemini/gemini-cli/blob/main/docs/reference/tools.md>
- <https://github.com/google-gemini/gemini-cli/blob/main/docs/cli/sandbox.md>
- <https://github.com/google-gemini/gemini-cli/blob/main/docs/cli/trusted-folders.md>
- <https://github.com/google-gemini/gemini-cli/blob/main/docs/cli/gemini-ignore.md>
- <https://github.com/google-gemini/gemini-cli/blob/main/docs/cli/skills.md>
- <https://github.com/google-gemini/gemini-cli/blob/main/docs/core/subagents.md>
- <https://github.com/google-gemini/gemini-cli/blob/main/docs/hooks/index.md>
- <https://github.com/google-gemini/gemini-cli/blob/main/docs/admin/enterprise-controls.md>
- <https://github.com/google-gemini/gemini-cli/blob/main/docs/resources/tos-privacy.md>
- <https://github.com/google-gemini/gemini-cli/blob/main/packages/core/src/policy/utils.ts>
- <https://github.com/google-gemini/gemini-cli/blob/main/packages/core/src/policy/toml-loader.ts>
- <https://github.com/google-gemini/gemini-cli/blob/main/packages/core/src/services/environmentSanitization.ts>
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
