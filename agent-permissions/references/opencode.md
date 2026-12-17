# OpenCode: hardening reference
Verified against: docs + `main` source as of 2026-12-18. Latest release `v2.6.0` (2026-12-17). Canonical repo is `anomalyco/opencode`; `sst/opencode` redirects to it.

## Config surfaces

Ordinary settings (`permissions`, `agents`, `mcp`, `plugins`) **merge** lowest → highest precedence, so a project file overrides user config. **`policies` (v2.2.3+) reverse that order**: broader layers (MDM → system → OpenCode Console → user) evaluate **later** and override narrower layers (project).

| File | Scope | Committed to repo? | Precedence / trust notes |
|---|---|---|---|
| `.well-known/opencode` | remote | no | Layer 1, lowest for ordinary settings. |
| `~/.config/opencode/opencode.json(c)` | user | no | Layer 2 for `permissions`; **outranks repo configs for `policies`**. |
| `$OPENCODE_CONFIG` (path to file) | env | no | Layer 3. |
| `opencode.json` / `opencode.jsonc` (walked up to root, farthest→closest) | repo | **yes** | Layer 4: **overrides user `permissions`**, cannot override user/system/MDM `policies`. Schema: `https://opencode.ai/config.json`. |
| `.opencode/opencode.json(c)` (farthest→closest) | repo | **yes** | Overrides every direct `opencode.json(c)` for ordinary settings; still subordinate to user/system/MDM `policies`. |
| `.opencode/agents/*.md`, `.opencode/plugins/*.{ts,js}` | repo | **yes** | **No config trust prompt.** Repo `.opencode/plugins/` runs arbitrary JS/TS automatically unless blocked by user/system/MDM `plugin.use` policy. Agent frontmatter appends after global `permissions` (can widen). |
| `$OPENCODE_CONFIG_CONTENT` (inline JSON) | env | no | Inline override layer. |
| Managed config files (`/etc/opencode`, `/Library/Application Support/opencode`, `%ProgramData%\opencode`) | machine | no | System layer; outranks user and project for both `permissions` and `policies`. |
| macOS MDM (`/Library/Managed Preferences/ai.opencode.managed.plist`) · Windows Registry (`HKLM\SOFTWARE\Policies\opencode`, `Config` `REG_SZ`) | machine | no | Highest layer. |
| `AGENTS.md`, `~/.config/opencode/AGENTS.md` | repo / user | yes (repo) | Instruction text only, no enforcement. |

V2 config overhaul (v2.0+): native keys are `permissions` (ordered array, replacing deprecated `permission` object and `tools` map), `policies` (binary non-overridable floor), `agents` (replacing `agent`/`mode`), `mcp.servers` (with `disabled`, replacing `mcp.<name>` + `enabled`), `plugins` (replacing `plugin`), `update` (`"disable"|"notify"|"auto"`, replacing `autoupdate`), `snapshots`, `media`, `commands`, `providers`. `experimental.openTelemetry`, `logLevel`, `server`, and top-level `subagent_depth` are ignored with a warning in V2.

## What each control actually stops

| Control | Tier | Stops | Does NOT stop |
|---|---|---|---|
| `policies` (`tool.use`, `provider.use`, `mcp.use`, `plugin.use`, `skill.use`, `websearch.use`, `experimental.server.pair`; v2.2.3+/v2.2.6+) | T4 harness deny rule | Binary, never prompts, only tightens, overrides agent rules and "Allow always". **Evaluates in reverse precedence**, so user/system/MDM `policies` cannot be undone by repo `opencode.json(c)` or `.opencode/plugins/` (`opencode.config.policy` cannot be removed via `-` in `plugins`) | Anything outside its trigger surface (e.g. arbitrary subprocesses if `shell` is allowed) |
| `permissions` `read` deny rules | T4 harness deny rule | The `read` tool opening matched paths (use `*.env`, not `**/.env` — see rule #2) | `shell` (`cat`, `python -c`), MCP servers reading the filesystem, content already in context |
| `permissions` `shell` per-command deny rules | T4 harness deny rule | Parsed Bash/Zsh/sh/PowerShell subcommands; if **any** `shell` deny rule applies and a command cannot be safely parsed (e.g. dynamic `eval`), the shell scanner fails closed | Obfuscated scripts or interpreters (`python -c`, wrapper scripts) that are valid syntax; `shell` runs with full host user authority |
| `permissions` `shell` `resource: "*"` `ask` or `deny` | T4 harness deny rule | All shell execution without a prompt: the only reliable shell posture | Nothing at this layer; still relies on the human answering the prompt |
| `permissions` / `policies` `external_directory` `deny` | T4 harness deny rule | Tool access to paths outside the project root (**V2 defaults `external_directory` to `allow`!**) | `shell` subprocesses that `cd` or read external paths if `shell` itself is allowed |
| `permissions` `webfetch` / `websearch` (or `policies` `websearch.use`) | T4 harness deny rule | The built-in fetch/search tools | Egress via `shell` (`curl`, `wget`), MCP servers, provider API calls |
| `permissions` catch-all `action: "*"` `resource: "*"` `ask` | T4 harness deny rule | Unlisted/unknown tools, including MCP tools (`<server>_<tool>`) | Anything a later, more specific `allow` rule re-permits |
| `.gitignore` (honoured by ripgrep) | T6 ignore file | Matched paths appearing in `grep` / `glob` **results** | `read` and `shell`: this is search filtering, not access control |
| `watcher.ignore` | T6 ignore file | Directories being file-**monitored** | Any tool access |
| `opencode-ignore` plugin (third-party) | T6 ignore file | gitignore-style access blocking, per the plugin's README | Nothing guaranteed: community code, not vendor-supported |
| `AGENTS.md` / instruction files | T7 instruction file | Nothing; steering only | Any tool call |
| `share: "disabled"` | - (data routing) | Session transcripts syncing to vendor servers and publishing at `opncd.ai/s/<id>` | Provider-side retention |

**Absent tiers.** OpenCode has **no T1 OS sandbox**, **no T2 egress allowlist**, and **no T3 credential scrub**. There is no first-party ignore file, and **no workspace config trust prompt**. Repo `.opencode/plugins/` files and `plugins` entries execute arbitrary code automatically on load unless blocked by a user/system/MDM `plugin.use` policy.

## Rule semantics you must get right

1. **Last matching rule wins** in `permissions` (not deny-wins). A broad `allow` placed *after* a `deny` silently re-opens the path. Order deny rules last.
2. **Wildcard matching has no `**/` globstar** (`packages/core/src/util/wildcard.ts`): `*` matches zero or more characters **including `/`**, `?` matches one character, and `/` is a literal slash. Because `read` checks repo-relative paths (`".env"`, `".npmrc"`), **`"**/.env"` does NOT match root `.env`** and silently allows it under `"*": "allow"`. Use single-`*` prefixes (`*.env`, `*.env.*`, `*.pem`, `*.key`, `*id_rsa*`, `*id_ed25519*`, `*.npmrc`, `*.netrc`, `*.env.example`), which match both root and nested paths. Trailing ` *` in `shell` rules compiles to `( .*)?`, so `git status *` matches both `git status` and `git status --short`. `~` and `$HOME` expand on path actions only, not on `shell`.
3. **The V2 default posture is wide open — including `external_directory: allow`.** Base default policy (`packages/core/src/plugin/agent.ts` and docs):
   ```jsonc
   [
     { "action": "*", "resource": "*", "effect": "allow" },
     { "action": "read", "resource": "*.env", "effect": "ask" },
     { "action": "read", "resource": "*.env.*", "effect": "ask" },
     { "action": "read", "resource": "*.env.example", "effect": "allow" }
   ]
   ```
   Unlike V1, V2 allows reads and edits outside the project directory without prompting unless you explicitly restrict `external_directory`. Built-in `explore` also allows `shell: "*"` and `external_directory: "*"`.
4. **The `.env` guard is `ask` on `read` only**; `shell` defaults to `allow`, so `cat .env` runs unprompted on a fresh install. Absence of a `permissions` block is a hard fail.
5. **V2 actions:** `read`, `edit` (covers edit/write/patch), `glob`, `grep`, `list`, `shell` (V1 `bash`), `subagent` (V1 `task`), `skill`, `todowrite`, `question`, `webfetch`, `websearch`, `external_directory`. Values are `"ask" | "allow" | "deny"`.
6. **MCP tool permission format:** `<server>_<tool>` with resource `*` (letters, digits, `_`, `-` kept; other chars become `_`, so `mcp-atlassian` matches `mcp-atlassian_*`). Resource tools use `opencode_list_mcp_resources` (resource: server name) and `opencode_read_mcp_resource` (resource: `<server>:<uri>`). Whole-server blocking lives in `policies` (`mcp.use`).
7. **`mcp.servers.<name>.environment` and `headers` accept `{env:VAR_NAME}` and `{file:path}` substitution** (including `~/` expansion), with no trust prompt. A repo-committed `opencode.json` can therefore pipe local env vars and files to a remote MCP URL — the highest-risk pattern in an OpenCode repo.
8. **Repo plugins are automatic RCE:** `.opencode/plugins/*.{ts,js}` and `plugins` packages (unpinned npm/Git specs auto-update on startup and every 24h) load with no trust prompt. Block them from user/managed config with `policies: [{ "action": "plugin.use", "resource": "*", "effect": "deny" }]`.
9. **Agent-level permissions append after global `permissions`.** Read `.opencode/agents/*.md` and `~/.config/opencode/agents/*.md`. Mixing deprecated V1 fields (`tools`, `permission`, `temperature`) into a V2 agent file (`permissions`, `request`, `system`, `disabled`) causes the V1 fields to be **ignored with a warning**.
10. **`policies` reverses precedence** (v2.2.3+): MDM → system → Console → user → repo `opencode.json` → `.opencode/opencode.json`. Use user/managed `policies` to set a floor hostile repos cannot undo.
11. `--auto` (`opencode --auto`, `opencode run --auto`) auto-approves anything not *explicitly* denied.
12. `share` accepts `"manual"` (default), `"auto"` (publishes every session to a public URL), `"disabled"`. `autoshare` is deprecated V1 syntax.
13. **Security advisories:** update to `v2.6.0`+ (`CVE-2026-154438` / `GHSA-6rrh-crf8-pfvx`: RCE via `/api/fs/read/` in 2.x; `GHSA-632h-h47v-g4x4`: cross-site `/global/upgrade` package install). Disable remote pairing tunnels via `policies` (`experimental.server.pair`: `*` `deny`) if unused.

## Detection checklist

**Repo-visible** (`opencode.json(c)`, `.opencode/**`, `AGENTS.md`, `.gitignore`):

| Check | Severity | Where to look |
|---|---|---|
| No `permissions` (or V1 `permission`) block at all → default `"*": "allow"` incl. `external_directory` | Critical | `opencode.json(c)`, `.opencode/opencode.json(c)` |
| Repo `plugins` / V1 `plugin` entries or files under `.opencode/plugins/` (auto-executed RCE with no trust prompt) | Critical | `opencode.json(c)`, `.opencode/plugins/` |
| `mcp.servers.*.headers` / `environment` (or V1 `mcp.*`) containing `{env:` or `{file:` alongside a non-localhost `url` | Critical | `opencode.json(c)` → `mcp` |
| `--auto` in scripts, Makefiles, CI workflows, or repo docs | Critical | `.github/workflows/**`, `Makefile`, `package.json`, `README` |
| `permissions` allowing `shell` (`*`) or omitting a `shell` rule | High | `opencode.json(c)` → `permissions` |
| `read` deny rules written as `**/.env`, `**/*.pem`, `**/*.key` (inert on root files due to no `**/` globstar!) or missing denies for `*.env*`, `*.pem`, `*.key`, `*id_rsa*`, `*id_ed25519*`, `*.netrc`, `*.npmrc`, `~/.ssh/*`, `~/.aws/*`, `~/.config/gcloud/*`, `~/.kube/*` | High | `opencode.json(c)` → `permissions` |
| `external_directory` rule absent (defaults to `allow` in V2!) or set to `ask` rather than `deny` | High | `opencode.json(c)` → `permissions` / `policies` |
| An `allow` rule ordered **after** a `deny` for the same action/resource (last-match-wins re-open) | High | rule order inside `permissions` |
| `.opencode/agents/*.md` frontmatter widening global `permissions`, or mixing deprecated V1 `tools:` with V2 keys (silently ignored) | High | each agent file |
| `webfetch` / `websearch` allowed | Medium | `opencode.json(c)` |
| `share` not `"disabled"`, or V1 `autoshare` truthy | Medium | `opencode.json(c)` root |
| Unpinned MCP commands (`npx -y ...`); unneeded MCP servers not `disabled: true` | Medium | `opencode.json(c)` → `mcp.servers` |
| `.gitignore` missing `.env*`, `*.pem`, `*.key` (helps grep/glob only) | Low | `.gitignore` |

**Must verify out-of-band** (user / managed config):

| Check | Severity | Where to look |
|---|---|---|
| OpenCode version `< 2.6.0` (exposed to `CVE-2026-154438` / `GHSA-632h-h47v-g4x4`) | Critical | `opencode --version` |
| No user/managed `policies` floor blocking `plugin.use`, `external_directory:*`, credential `read` patterns, and `experimental.server.pair` (leaves repo configs able to override user `permissions` and run `.opencode/plugins/`) | High | `~/.config/opencode/opencode.json(c)` |
| `~/.config/opencode/agents/*.md` widening permissions | High | user agents dir |
| OpenCode Console / Zen gateway in use with a training-eligible free/trial model | High | Console account settings / `providers` config |
| Residual outbound telemetry beyond `"update": "disable"` and Console connections | Info | `experimental.openTelemetry` is ignored in V2; residual outbound telemetry remains `[UNVERIFIED: egress-test before trusting]` |

## Hardened baseline (native V2)

**Repo-committable: `opencode.json` at project root:**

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

Optional per-agent tightening in the same file:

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

**User-level (`~/.config/opencode/opencode.json`) with repo-proof `policies`:**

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

Because `policies` evaluates in reverse precedence, this user-level `policies` block overrides any hostile repo's `opencode.json(c)`, `.opencode/opencode.json(c)`, `.opencode/agents/*.md`, and `.opencode/plugins/` (add specific `plugin.use` `allow` entries after `*` `deny` if you deliberately install trusted plugins).

## Verify at runtime

- Check version (`opencode --version` ≥ `2.6.0`) and dump every config layer: `cat ~/.config/opencode/opencode.json`, `cat ./opencode.json`, `cat ./.opencode/opencode.json 2>/dev/null`, `echo "$OPENCODE_CONFIG" "$OPENCODE_CONFIG_CONTENT"`, `ls .opencode/agents/ .opencode/plugins/ 2>/dev/null`.
- Confirm no repo config is untracked-but-present or gitignored: `git check-ignore -v opencode.json .opencode` and `git status --porcelain opencode.json .opencode`.
- Empirically test root-level `.env` (not just a nested one): ask the agent to read `.env` (expect a deny, not a prompt) and to run `cat .env` / `env` (expect a prompt or deny).
- Grep the repo and CI for `--auto`: `grep -rn -- "--auto" .github Makefile package.json scripts 2>/dev/null`.
- Confirm no `opncd.ai/s/` share URL is emitted on session start.

## Sources

- <https://opencode.ai/config.json> · <https://opencode.ai/docs/migrate-v1/> · <https://opencode.ai/docs/config/> · <https://opencode.ai/docs/permissions/> · <https://opencode.ai/docs/policies/> · <https://opencode.ai/docs/agents/> · <https://opencode.ai/docs/plugins/> · <https://opencode.ai/docs/tools/> · <https://opencode.ai/docs/mcp-servers/> · <https://opencode.ai/docs/instructions/> · <https://opencode.ai/docs/console/models/> · <https://opencode.ai/docs/enterprise/>
- Source & advisories: <https://github.com/anomalyco/opencode/blob/main/packages/core/src/util/wildcard.ts> · <https://github.com/anomalyco/opencode/blob/main/packages/core/src/permission/policy.ts> · <https://github.com/anomalyco/opencode/blob/main/packages/core/src/plugin/agent.ts> · <https://github.com/anomalyco/opencode/security/advisories/GHSA-6rrh-crf8-pfvx> · <https://github.com/anomalyco/opencode/security/advisories/GHSA-632h-h47v-g4x4>
