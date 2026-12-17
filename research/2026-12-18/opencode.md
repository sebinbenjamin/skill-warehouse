# OpenCode (`anomalyco/opencode`): what changed since 2026-08-30

Checked: 2026-12-18. Current version: `v2.6.0` (2026-12-17). Files covered: `agent-permissions/references/opencode.md`, `repo-disclosure/references/subagent-briefs.md` (OpenCode entry).

## Corrections

### 1. Hardened baseline `**/.env` patterns miss root `.env` (and root `*.pem`, `*.key`, `.npmrc`, `.netrc`)
- Where: `agent-permissions/references/opencode.md:118-126`, `agent-permissions/references/opencode.md:131`
- Was: Hardened baseline used `"**/.env": "deny"`, `"**/.env.*": "deny"`, `"**/*.pem": "deny"`, `"**/*.key": "deny"`, `"**/id_rsa*": "deny"`, `"**/id_ed25519*": "deny"`, `"**/.npmrc": "deny"`, `"**/.netrc": "deny"`, `"**/.env.example": "allow"`.
- Now: OpenCode's matcher (`packages/core/src/util/wildcard.ts`) has **no `**/` globstar semantics**: `*` compiles to `.*` (matching `/` as well), `?` compiles to `.`, and `/` is a literal slash. Because `read` checks location-relative paths (`".env"`, `".npmrc"`, `"server.key"` with no leading `/`), `"**/.env"` compiles to `^.*/\.env$` and returns `false` on root `".env"`. Combined with the preceding `"*": "allow"` rule (last-match-wins), root `.env`, `.env.local`, `.npmrc`, `.netrc`, `*.pem`, `*.key`, `id_rsa*`, and `id_ed25519*` are **allowed without even a prompt**. Use single-`*` prefixes (`*.env`, `*.env.*`, `*.pem`, `*.key`, `*id_rsa*`, `*id_ed25519*`, `*.npmrc`, `*.netrc`, `*.env.example`), which match both root files and nested paths. (Trailing ` *` in shell rules compiles to `( .*)?`, so `git status *` matches both `git status` and `git status --short`.)
- Source: <https://github.com/anomalyco/opencode/blob/main/packages/core/src/util/wildcard.ts> — `escaped = pattern.replaceAll("\\", "/").replace(/[.+^${}()|[\]\\]/g, "\\$&").replace(/\*/g, ".*").replace(/\?/g, "."); return new RegExp("^" + escaped + "$", ignoreCase ? "si" : "s").test(normalized)`; <https://opencode.ai/docs/permissions/> — "`*`: Zero or more characters, including `/` ... Other: The literal character".
- Replace with: See the V2 hardened baseline in **Config blocks** below (using `*.env`, `*.env.*`, `*.pem`, `*.key`, `*id_rsa*`, `*id_ed25519*`, `*.npmrc`, `*.netrc`, `*.env.example`).

### 2. OpenCode V2 default policy now allows `external_directory` without prompting
- Where: `agent-permissions/references/opencode.md:49-62`, `agent-permissions/references/opencode.md:89`
- Was: Default ruleset in `packages/opencode/src/agent/agent.ts` set `external_directory: { "*": "ask", ... }`, `doom_loop: "ask"`, `question: "deny"`, `plan_enter: "deny"`, `plan_exit: "deny"`.
- Now: Since **v2.0** (current `v2.6.0`), the base default policy for every agent is:
  ```jsonc
  [
    { "action": "*", "resource": "*", "effect": "allow" },
    { "action": "read", "resource": "*.env", "effect": "ask" },
    { "action": "read", "resource": "*.env.*", "effect": "ask" },
    { "action": "read", "resource": "*.env.example", "effect": "allow" }
  ]
  ```
  **`external_directory` is now `allow` by default** — reads and edits outside the project directory and worktree proceed without a prompt unless explicitly restricted. `doom_loop`, `plan_enter`, `plan_exit`, and `lsp` are no longer V2 Core permission actions. Also note the old source path `packages/opencode/src/agent/agent.ts` returns HTTP 404; built-in agent rules now live in `packages/core/src/plugin/agent.ts` (where built-in `explore` also allows `shell: "*"` and `external_directory: "*"`).
- Source: <https://opencode.ai/docs/migrate-v1/> — "V1 asks before accessing paths outside the project. V2 does not: `external_directory` is allowed by default. To keep the V1 behavior, add `{ \"action\": \"external_directory\", \"resource\": \"*\", \"effect\": \"ask\" }` to `permissions`."; <https://opencode.ai/docs/permissions/> (Defaults section); <https://github.com/anomalyco/opencode/blob/main/packages/core/src/plugin/agent.ts>.
- Replace with:
  - Line 49–61: Replace the V1 `Permission.fromConfig` snippet with the V2 ordered base policy array above, and state explicitly that `external_directory` now defaults to **`allow`** in V2.
  - Line 89: `| \`external_directory\` rule absent (defaults to \`allow\` in V2!) or set to \`ask\` rather than \`deny\` | High | \`opencode.json(c)\` → \`permissions\` / \`policies\` |`

### 3. OpenCode V2 overhauled config keys and permission syntax (V1 deprecated)
- Where: `agent-permissions/references/opencode.md:2`, `agent-permissions/references/opencode.md:15`, `agent-permissions/references/opencode.md:24`, `agent-permissions/references/opencode.md:35`, `agent-permissions/references/opencode.md:64-66`, `agent-permissions/references/opencode.md:72`, `agent-permissions/references/opencode.md:108-178`
- Was: Documented V1 `v1.18.25` config (`permission` object, `bash`/`task`/`write`/`patch`, `tools: { "<name>": false }`, `agent`, `mcp.<name>`, `enabled_providers`/`disabled_providers`, `plugin`, `autoshare`, `autoupdate`).
- Now: Current release is **`v2.6.0`** (2026-12-17). V2 still normalizes supported V1 keys in memory, but V2 native config uses:
  - `permissions` (ordered array of `{ "action", "resource", "effect" }`) instead of `permission` object (deprecated) and `tools` map (deprecated).
  - Renamed actions: `bash` → `shell`, `task` → `subagent`, `write`/`patch` → `edit`.
  - `agents` instead of `agent`/`mode` (`system`, `disabled`, `model: "provider/model#variant"`, `steps`, `permissions`).
  - `mcp.servers.<name>` with `disabled` instead of `mcp.<name>` with `enabled`.
  - `plugins` instead of `plugin`; `policies` instead of `enabled_providers`/`disabled_providers`; `update` (`"disable"|"notify"|"auto"`) instead of `autoupdate`; `snapshots` instead of `snapshot`; `media` instead of `attachment`; `commands` instead of `command`; `providers` instead of `provider`.
  - `autoshare` is deprecated (maps to `share`); `experimental.openTelemetry`, `logLevel`, `server`, and top-level `subagent_depth` (moved to `experimental.subagent_depth`) are **ignored with a warning** in V2.
  - Note: V1 `tools` / `permission` are **silently ignored with a warning** if mixed into a V2 agent entry that uses `permissions`, `request`, `system`, or `disabled`.
- Source: <https://opencode.ai/docs/migrate-v1/>; <https://opencode.ai/config.json>.
- Replace with: Update line 2 to `Verified against: docs + main source as of 2026-12-18. Latest release v2.6.0 (2026-12-17). Canonical repo is anomalyco/opencode.`, update rule semantics (lines 64–66) to V2 `permissions` / `policies` / action names, and replace the baseline config blocks with native V2 syntax (see **Config blocks** below).

### 4. OpenCode agent skeleton in `subagent-briefs.md` uses deprecated V1 `tools:` syntax
- Where: `repo-disclosure/references/subagent-briefs.md:143-157`
- Was: Offered an `.opencode/agents/<name>.md` skeleton using `tools:\n  write: false\n  edit: false`.
- Now: OpenCode V2 still has in-session subagents (running in the background in child sessions) with per-agent `model` (`provider/model#variant`) in `.opencode/agents/<name>.md` or `~/.config/opencode/agents/<name>.md`. However, `tools:` is **deprecated V1 frontmatter**: it only works if no V2 field (`permissions`, `request`, `system`, `disabled`) is present in the same file, and is **ignored with a warning** if mixed with any V2 field. The native V2 read-only subagent form uses `permissions:` denying `edit` (and `shell` if no scanner commands are needed, or `ask` for `shell`), plus `description:` (shown to the parent model when choosing a subagent).
- Source: <https://opencode.ai/docs/agents/> — example `.opencode/agents/reviewer.md` using `mode: subagent`, `model: ...`, `permissions: [{ action: edit, resource: "*", effect: deny }, ...]`; <https://opencode.ai/docs/migrate-v1/> — "V1 agent frontmatter is deprecated but still translated automatically. Each file is read as one format. A file that uses any of `permissions`, `request`, `system`, or `disabled` is read as V2, and V1 fields in it, such as `tools`, `permission`, or `temperature`, are ignored with a warning in the log."
- Replace with:
  ```markdown
  **OpenCode.** Subagents come from `~/.config/opencode/agents/<name>.md` (user) or `.opencode/agents/<name>.md` (repo). Prefer the user path so nothing lands in the repo; if creating a repo file, offer to delete it after the run. Native V2 frontmatter uses `permissions` (the old V1 `tools:` map is deprecated and ignored if mixed with V2 fields):

  ```markdown
  ---
  description: Read-only repository disclosure scanner
  mode: subagent
  model: anthropic/claude-haiku-4-5
  permissions:
    - action: edit
      resource: "*"
      effect: deny
  ---

  <brief pasted here>
  ```

  Agent rules append after global `permissions` (last-match-wins), so keep `edit` denied (and add `shell` `deny` for passes that need no CLI scanners). Subagents run in the background and report back when idle.
  ```

### 5. Two cited URLs now return HTTP 404 and two others redirect
- Where: `agent-permissions/references/opencode.md:196`, `agent-permissions/references/opencode.md:198-199`, `agent-permissions/references/opencode.md:202`
- Was: Cited `https://opencode.ai/docs/share/` (404), `https://github.com/anomalyco/opencode/blob/main/packages/opencode/src/agent/agent.ts` (404), `https://opencode.ai/docs/rules/` (redirects to `/docs/instructions/`), `https://opencode.ai/docs/zen/` (redirects to `/docs/console/models/`).
- Now: Replace the dead URLs with `https://opencode.ai/docs/policies/`, `https://opencode.ai/docs/migrate-v1/`, `https://opencode.ai/docs/plugins/`, `https://github.com/anomalyco/opencode/blob/main/packages/core/src/plugin/agent.ts`, `https://github.com/anomalyco/opencode/blob/main/packages/core/src/util/wildcard.ts`, and update `/docs/rules/` → `/docs/instructions/` and `/docs/zen/` → `/docs/console/models/`.
- Source: Direct HTTP HEAD verification on 2026-12-18.

### 6. Config precedence details: `.opencode/opencode.json(c)` beats direct `opencode.json(c)`, plus Windows Registry managed layer
- Where: `agent-permissions/references/opencode.md:8-22`, `agent-permissions/references/opencode.md:169-180`
- Was: Listed only `opencode.json(c)` at project root and macOS MDM as Layer 8, and claimed user config could never prevent repo overrides.
- Now:
  1. OpenCode walks from the current directory up to the filesystem root, merging direct `opencode.json(c)` farthest→closest, then `.opencode/opencode.json(c)` farthest→closest — so **every `.opencode/opencode.json(c)` overrides every direct `opencode.json(c)`** for ordinary settings (`permissions`).
  2. Windows now has a managed registry layer: `HKLM\SOFTWARE\Policies\opencode` (`Config` `REG_SZ`), alongside macOS MDM (`/Library/Managed Preferences/ai.opencode.managed.plist`) and system dirs (`/etc/opencode`, `/Library/Application Support/opencode`, `%ProgramData%\opencode`).
  3. **Crucially, `policies` reverse precedence** (see Addition 1 below): global `~/.config/opencode/opencode.json(c)` `policies` **outrank** project `opencode.json(c)` and `.opencode/opencode.json(c)`! Users can now enforce a real floor against hostile repos via `policies`, even though `permissions` still lets the repo override user settings.
  4. OpenCode still has **no config trust prompt** when opening an untrusted repo — repo `opencode.json(c)`, `.opencode/opencode.json(c)`, `.opencode/plugins/*.{ts,js}`, and `{env:}`/`{file:}` substitutions load automatically.
- Source: <https://opencode.ai/docs/config/>; <https://opencode.ai/docs/policies/> (Precedence table).

## Additions

### 1. New `policies` layer (`v2.2.3+` / `v2.2.6+`): binary, non-overridable by repos
- Where: `agent-permissions/references/opencode.md` (What each control stops, Rule semantics, Hardened baseline)
- Now: Top-level `policies` (ordered array of `{ "action", "resource", "effect": "allow" | "deny" }`) is separate from `permissions`: it is binary, never prompts, only tightens, overrides agent rules and "Allow always", and evaluates in **reverse precedence** (MDM/Group Policy → System dir → Connected OpenCode Console → User `~/.config/opencode/opencode.json(c)` → Project `opencode.json(c)` → `.opencode/opencode.json(c)`). Supported actions:
  - `tool.use` (`<action>:<value>`, e.g. `read:*.env`, `shell:*`, `external_directory:*`, `webfetch:*`, `github_delete_repository:*`)
  - `provider.use` (replaces `enabled_providers`/`disabled_providers`)
  - `mcp.use` (server name; `v2.2.3+`)
  - `skill.use` (skill ID; `v2.2.3+`)
  - `plugin.use` (package name or absolute path; `v2.2.3+` — the only way to block repo `.opencode/plugins/`!)
  - `integration.connect`, `integration.use` (`<integration>#<account>`; `v2.2.3+`)
  - `websearch.use` (`v2.2.6+`)
  - `experimental.server.pair` (`*` `deny` disables remote pairing tunnels)
  - Note: built-in plugins `opencode.config.policy` and `opencode.provider.opencode` ignore `-` removals in `plugins`, so a repo cannot disable policy enforcement.
- Source: <https://opencode.ai/docs/policies/> — "Policies are binary, never prompt, and only ever tighten what permissions and providers would otherwise allow" and "Policies reverse that: statements from broader configuration are evaluated later, so they override narrower ones."

### 2. Built-in shell scanner fail-closed on unparseable commands when any `shell` deny rule exists
- Where: `agent-permissions/references/opencode.md:31`, `agent-permissions/references/opencode.md:73`
- Now: OpenCode's shell scanner parses Bash, Zsh, POSIX `sh`, and PowerShell subcommands and `cd` targets. If **any** `shell` deny rule applies and a command cannot be safely analysed (e.g. malformed syntax or dynamic `eval`), the command fails with a scanner error rather than slipping past the deny rule. Otherwise it asks for both the raw command and `external_directory` `*`. Still, OpenCode itself warns: `shell` runs with full host user authority and directory inference is best-effort, so prefer `shell: "*"` `ask` or `deny` plus a narrow allowlist.
- Source: <https://opencode.ai/docs/permissions/> (Scanner section).

### 3. Security advisories since 2026-08-30
- Where: `agent-permissions/references/opencode.md` (Detection checklist / runtime verification)
- Now:
  - **`CVE-2026-154438` (`GHSA-6rrh-crf8-pfvx`, High, 2026-12-12):** Remote code execution in OpenCode 2.x via `/api/fs/read/`. Ensure OpenCode is updated to `v2.6.0`+ and block remote pairing via `policies: [{ "action": "experimental.server.pair", "resource": "*", "effect": "deny" }]` if unused.
  - **`GHSA-632h-h47v-g4x4` (High, 2026-09-24):** Cross-site OpenCode server upgrade request can install arbitrary packages for npm-based installations.
- Source: `gh api repos/anomalyco/opencode/security-advisories`.

## Settled markers

- **`[UNVERIFIED: plugin/hook execution semantics were not confirmed against primary docs.]`** (`agent-permissions/references/opencode.md:44`) — **SETTLED.** Confirmed as **repo-side arbitrary code execution with no trust prompt**: OpenCode automatically loads `.ts`/`.js` files and immediate package directories from every discovered `.opencode/plugins/` directory, and installs/loads npm and Git packages listed in `plugins` (V1 `plugin`) in `opencode.json(c)`. Unpinned npm/Git specs (`@latest`, semver ranges, `#main`) auto-update on startup and every 24h. Flag any repo `plugins` / `plugin` entry or `.opencode/plugins/` file as **Critical** in the Detection checklist; block untrusted plugins from user/managed config with `policies: [{ "action": "plugin.use", "resource": "*", "effect": "deny" }]`.
  - Source: <https://opencode.ai/docs/plugins/>; <https://opencode.ai/docs/policies/>.
- **`[UNVERIFIED: exact permission key format for MCP tools.]`** (`agent-permissions/references/opencode.md:70`) — **SETTLED.** MCP tool permission actions use `<server>_<tool>` with resource `*`. Both server and tool names keep letters, digits, `_`, and `-`; any other character becomes `_`. Hyphens are preserved (e.g. server `mcp-atlassian` matches `mcp-atlassian_*`, not `mcp_atlassian_*`). Resource tools use `opencode_list_mcp_resources` (resource: server name) and `opencode_read_mcp_resource` (resource: `<server>:<uri>`). Whole-server blocking is also available in `policies` via `mcp.use`.
  - Source: <https://opencode.ai/docs/permissions/> — "`<server>_<tool>` | `*` for an MCP tool; both names keep letters, digits, `_` and `-`, and any other character becomes `_`".
- **`[UNVERIFIED: issue reports, not vendor confirmation. Egress-test before trusting.]`** on `experimental.openTelemetry` (`agent-permissions/references/opencode.md:104`) — **PARTIALLY SETTLED.** `experimental.openTelemetry` is now explicitly **accepted but unsupported** (ignored with a warning) in V2 (`doc_migrate-v1.mdx`). Residual outbound telemetry / remote title computation remains `[UNVERIFIED]` against a live egress capture (note that the built-in `title` agent runs on `agents.title.model` using the configured provider, not a separate hidden endpoint, though update checks run by default unless `"update": "disable"` is set in global config).

Open `[UNVERIFIED]` markers: residual outbound telemetry beyond `"update": "disable"` and Console connections.

## Config blocks

All V1 baseline blocks in `agent-permissions/references/opencode.md:110-178` **must be corrected** (both to fix the broken `**/.env` matcher bug and to use native V2 `permissions` + `policies`).

### Repo-committable: `opencode.json` (native V2, valid JSON)
```json
{
  "$schema": "https://opencode.ai/config.json",
  "share": "disabled",
  "permissions": [
    { "action": "*", "resource": "*", "effect": "ask" },
    { "action": "read", "resource": "*", "effect": "allow" },
    { "action": "read", "resource": "*.env", "effect": "deny" },
    { "action": "read", "resource": "*.env.*", "effect": "deny" },
    { "action": "read", "resource": "*.pem", "effect": "deny" },
    { "action": "read", "resource": "*.key", "effect": "deny" },
    { "action": "read", "resource": "*id_rsa*", "effect": "deny" },
    { "action": "read", "resource": "*id_ed25519*", "effect": "deny" },
    { "action": "read", "resource": "*.npmrc", "effect": "deny" },
    { "action": "read", "resource": "*.netrc", "effect": "deny" },
    { "action": "read", "resource": "~/.ssh/*", "effect": "deny" },
    { "action": "read", "resource": "~/.aws/*", "effect": "deny" },
    { "action": "read", "resource": "~/.config/gcloud/*", "effect": "deny" },
    { "action": "read", "resource": "~/.kube/*", "effect": "deny" },
    { "action": "read", "resource": "*.env.example", "effect": "allow" },
    { "action": "edit", "resource": "*", "effect": "ask" },
    { "action": "shell", "resource": "*", "effect": "ask" },
    { "action": "shell", "resource": "git status *", "effect": "allow" },
    { "action": "shell", "resource": "git diff *", "effect": "allow" },
    { "action": "shell", "resource": "npm test *", "effect": "allow" },
    { "action": "shell", "resource": "env", "effect": "deny" },
    { "action": "shell", "resource": "printenv*", "effect": "deny" },
    { "action": "shell", "resource": "curl *", "effect": "deny" },
    { "action": "shell", "resource": "wget *", "effect": "deny" },
    { "action": "shell", "resource": "cat *.env*", "effect": "deny" },
    { "action": "shell", "resource": "cat ~/.ssh/*", "effect": "deny" },
    { "action": "shell", "resource": "cat ~/.aws/*", "effect": "deny" },
    { "action": "webfetch", "resource": "*", "effect": "ask" },
    { "action": "websearch", "resource": "*", "effect": "ask" },
    { "action": "external_directory", "resource": "*", "effect": "deny" }
  ]
}
```
Parsed with Python `json.loads`: valid.

### Optional per-agent tightening (native V2, valid JSON)
```json
{
  "agents": {
    "build": {
      "permissions": [
        { "action": "shell", "resource": "git commit *", "effect": "deny" },
        { "action": "shell", "resource": "git push *", "effect": "deny" }
      ]
    }
  }
}
```
Parsed with Python `json.loads`: valid.

### User-level: `~/.config/opencode/opencode.json` (native V2 with repo-proof `policies`, valid JSON)
```json
{
  "$schema": "https://opencode.ai/config.json",
  "share": "disabled",
  "update": "disable",
  "permissions": [
    { "action": "*", "resource": "*", "effect": "ask" },
    { "action": "shell", "resource": "*", "effect": "ask" },
    { "action": "external_directory", "resource": "*", "effect": "deny" }
  ],
  "policies": [
    { "action": "provider.use", "resource": "*", "effect": "deny" },
    { "action": "provider.use", "resource": "anthropic", "effect": "allow" },
    { "action": "tool.use", "resource": "read:*.env", "effect": "deny" },
    { "action": "tool.use", "resource": "read:*.env.*", "effect": "deny" },
    { "action": "tool.use", "resource": "read:*.env.example", "effect": "allow" },
    { "action": "tool.use", "resource": "read:~/.ssh/*", "effect": "deny" },
    { "action": "tool.use", "resource": "read:~/.aws/*", "effect": "deny" },
    { "action": "tool.use", "resource": "external_directory:*", "effect": "deny" },
    { "action": "plugin.use", "resource": "*", "effect": "deny" },
    { "action": "experimental.server.pair", "resource": "*", "effect": "deny" }
  ]
}
```
Parsed with Python `json.loads`: valid. Note that `policies` here outranks any project `opencode.json(c)` or `.opencode/opencode.json(c)`.

## Confirmed

Rechecked 26 claims across `agent-permissions/references/opencode.md` (last-match-wins semantics, project overriding user for ordinary settings/permissions, absence of a `permission`/`permissions` block defaulting to `*`: `allow`, `.env` guard on `read` only and `ask` not `deny`, `{env:VAR}` and `{file:path}` substitution in config including `~/` expansion and MCP headers/environment, no T1 OS sandbox / T2 egress allowlist / T3 credential scrub / first-party ignore file, `--auto` flag auto-approving anything not explicitly denied, `share` enum `manual|auto|disabled`, agent rules appending after global `permissions`, `~`/`$HOME` expansion on path actions only and not on `shell`, `OPENCODE_CONFIG` / `OPENCODE_CONFIG_CONTENT` support, and no config trust prompt): 20 confirmed still accurate, 6 corrected above; could not independently verify live egress telemetry behaviour without running a packet capture.

## Sources

- <https://github.com/anomalyco/opencode/releases/tag/v2.6.0>
- <https://github.com/anomalyco/opencode/security/advisories/GHSA-6rrh-crf8-pfvx>
- <https://github.com/anomalyco/opencode/security/advisories/GHSA-632h-h47v-g4x4>
- <https://opencode.ai/config.json>
- <https://opencode.ai/docs/migrate-v1/>
- <https://opencode.ai/docs/config/>
- <https://opencode.ai/docs/permissions/>
- <https://opencode.ai/docs/policies/>
- <https://opencode.ai/docs/agents/>
- <https://opencode.ai/docs/plugins/>
- <https://opencode.ai/docs/tools/>
- <https://opencode.ai/docs/mcp-servers/>
- <https://opencode.ai/docs/instructions/>
- <https://opencode.ai/docs/enterprise/>
- <https://github.com/anomalyco/opencode/blob/main/packages/core/src/util/wildcard.ts>
- <https://github.com/anomalyco/opencode/blob/main/packages/core/src/permission/policy.ts>
- <https://github.com/anomalyco/opencode/blob/main/packages/core/src/plugin/agent.ts>
- <https://github.com/anomalyco/opencode/blob/main/packages/core/src/config/variable.ts>
