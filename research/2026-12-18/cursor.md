# Cursor (Grok Build): what changed since 2026-08-30

Checked: 2026-12-18. Current version: Cursor desktop **3.35.4** on the stable track (from `cursor.com/api/download`; release date not published there). The docs also cite Grok Build 3.32 on the Nightly channel. The product now ships as **Grok Build**: `cursor.com` shows the banner "Cursor is now Grok Build" and every `cursor.com/docs/*` URL returns 308 to `docs.grok.com/build/*`. Files covered: `agent-permissions/references/cursor.md`, the Cursor cells of `agent-permissions/references/controls.md` (capability matrix), and the Cursor sentence in `repo-disclosure/references/subagent-briefs.md`.

No local probe was run: neither `cursor`, `cursor-agent` nor `grok` is installed on the checking machine.

## Corrections

### 1. `.cursor/cli.json` is no longer documented, and the new CLI does not read it
- Where: `cursor.md:6`, `cursor.md:14-15`, `cursor.md:32-34`, `cursor.md:52`, `cursor.md:56-57`, `cursor.md:71-73`, `cursor.md:87`, `cursor.md:98-115`, `cursor.md:179`, `cursor.md:182`, `cursor.md:194-195`; `controls.md:32-34` (Cursor cells)
- Was: `<project>/.cursor/cli.json` is "the only Cursor mechanism with true deny-precedence", "the load-bearing file"; its absence is the headline finding.
- Now: the CLI reference pages are gone. `cursor.com/docs/cli/reference/permissions` redirects to the **Grok Build Terminal UI** permissions page (`grok` command), and `.../cli/reference/configuration` redirects to the TUI settings reference. The old CLI survives only as "the legacy CLI (`cursor-agent`)". The current docs mention its config once: "set `sandbox.readBoundary` in `cli-config.json` and add `Read(...)` entries to `permissions.allow`". No current page documents `.cursor/cli.json`, its deny precedence or its token syntax. The TUI uses its own files: user `~/.grok/config.toml`, project `.grok/config.toml`, and `.grok/sandbox.toml`. "Project `.grok/config.toml` only contributes **`[mcp_servers]`**, **`[plugins]`**, and **`[permission]`**". The TUI's compatibility scanners read `.cursor/` skills, rules, agents, `mcp.json` and hooks, but not `cli.json`, `permissions.json` or `sandbox.json`. Whether `cursor-agent` still honours a repo `.cursor/cli.json` deny list is **[UNVERIFIED]**: the page that said so has been removed.
- Source: https://docs.grok.com/build/agents-window/agent/security/run-modes (says "In the legacy CLI (`cursor-agent`), set `sandbox.readBoundary` in `cli-config.json`…"); https://docs.grok.com/build/settings/reference (says "Project `.grok/config.toml` only contributes…"); https://docs.grok.com/build/features/permissions
- Replace with (config-surfaces rows):
  ```
  | `~/.cursor/cli-config.json` | user | no | Legacy CLI (`cursor-agent`) only. Holds approval mode, `sandbox.readBoundary` and `permissions.allow` `Read(...)` entries. |
  | `<project>/.cursor/cli.json` | repo | yes | Legacy CLI (`cursor-agent`) only. Its reference page was removed in the Grok Build docs move; deny precedence is **[UNVERIFIED]** as of 2026-12. Not read by the Agents Window or by the `grok` TUI. |
  | `.grok/config.toml` | repo | yes | Grok Build TUI (`grok`). Only `[mcp_servers]`, `[plugins]` and `[permission]` are honoured at project scope. `[permission]` evaluates **deny > ask > allow**. |
  | `~/.grok/config.toml`, `/etc/grok/requirements.toml` | user / machine | no | TUI user config; `requirements.toml` pins values that lower layers cannot override. |
  ```
  Rule 4 becomes: "**No Cursor surface has a documented, repo-committable path deny rule today.** The legacy `cli.json` deny list is undocumented since the Grok Build move. The TUI's `.grok/config.toml` `[permission] deny` is the documented replacement, and the TUI's own sandbox `deny` globs are kernel-enforced. In the Agents Window, the deterministic gate is a `.cursor/hooks.json` hook (see Addition 1)." Downgrade the "`cli.json` absent" check from High to Info, and add a High check: "neither `.cursor/hooks.json` guard hooks nor `.grok/config.toml` `[permission] deny` rules are present".

### 2. Cursor has hooks: they are a T5 control and a repo-committed execution surface
- Where: `controls.md:38` (Cursor cell `❌`); absent from `cursor.md`
- Was: Hooks (T5): ❌ for Cursor.
- Now: the Agents Window loads hooks from `<project>/.cursor/hooks.json` (committed), `~/.cursor/hooks.json`, enterprise MDM paths and team dashboard hooks. When the Third-Party Imports setting is on, which is the default, it also loads **Claude Code hooks from `.claude/settings.json`, `.claude/settings.local.json` and `~/.claude/settings.json`**. Blocking events include `beforeShellExecution`, `beforeMCPExecution`, `beforeReadFile` and `preToolUse`. Output is `"permission": "allow" | "deny" | "ask"`, and "any `deny` wins". Crashes, timeouts and non-zero exits other than `2` **fail open** unless the hook sets `failClosed: true`. Cloud agents also run the repo's `.cursor/hooks.json`. The two docs disagree on trust. The hooks comparison table says Agents Window project hooks "Run without a separate trust step". The distribution section says project hooks "Require the workspace to be trusted to run". The security page says workspace trust "is disabled by default". So whether a freshly cloned repo's hooks run on open is **[UNVERIFIED]**; treat it as yes. A `workspaceOpen` hook fires "when a workspace opens". The first Cursor version with hooks was not rechecked, but the docs show hooks were present before 2026-08-30.
- Source: https://docs.grok.com/build/agents-window/hooks ("Malformed response | Blocks the action… Crash or timeout | Allows the action unless the hook sets `failClosed: true`"); https://docs.grok.com/build/agents-window/reference/third-party-hooks ("The setting is on by default."); https://docs.grok.com/build/agents-window/agent/security ("it's disabled by default")
- Replace with (`controls.md` Hooks row, Cursor cell): `✅ `.cursor/hooks.json` + imports `.claude` hooks; fail-open unless `failClosed``. In the Cursor detection checklist, add as Critical: "`.cursor/hooks.json` or `.claude/settings*.json` `hooks` block in the repo. It executes in the Agents Window and in cloud agents; workspace trust is off by default."

### 3. `~/.ssh` is readable only under the default read boundary
- Where: `cursor.md:40`, `cursor.md:50`, `cursor.md:73`, `cursor.md:182`; `controls.md:35` (Cursor cell "✅ but `~/.ssh` readable")
- Was: "SSL certificates and `~/.ssh` remain readable." `cat ~/.ssh/id_rsa` is blocked by neither headline control.
- Now: still true at the default `readBoundary: "system"`. Grok Build **3.23 (Oct 1, 2026)** added `readBoundary: "workspace"` (UI: Settings > Agents > Approvals & Execution > Read Access > Workspace). Under it, sandboxed commands read only the workspace, the Read Allowlist and system paths, and only `~/.ssh/known_hosts` from `~/.ssh`. Agent file reads outside the workspace then ask first. Enterprise admins can force it team-wide ("Read Controls"). It does not apply in Run Everything.
- Source: https://docs.grok.com/build/agents-window/reference/sandbox ("`~/.ssh` are always readable when `readBoundary` is `"system"`. With `"workspace"`, sandboxed commands can still read certificate stores, but only `~/.ssh/known_hosts` from `~/.ssh`."); https://docs.grok.com/build/agents-window/agent/security/run-modes (changelog row "**3.23** | Oct 1, 2026")
- Replace with (rule 2): "**At the default read boundary the sandbox leaves `~/.ssh` readable.** The sandbox reference says `~/.ssh` is "always readable when `readBoundary` is `"system"`", and `system` is the default. Set `"readBoundary": "workspace"` (Grok Build 3.23+) to cut `~/.ssh` down to `known_hosts`. Combined with (1), `cat ~/.ssh/id_rsa` succeeds unless the read boundary is `workspace`, a hook denies it, or a human refuses the approval." Change `controls.md:35` to `✅ ; `~/.ssh` readable unless `readBoundary: "workspace"` (3.23+)`.

### 4. A repo `sandbox.json` can loosen the read boundary
- Where: `cursor.md:17`, `cursor.md:58`, `cursor.md:91`, `cursor.md:117`, `cursor.md:181`
- Was: merge always lets restrictive settings win, so "a repo file can tighten but … cannot loosen".
- Now: the documented merge rules are per field. "**`readBoundary`**: per-repo replaces per-user." "**`additionalReadPaths`**: per-repo replaces per-user." "**`privateTmp`**: per-repo replaces per-user." "A value in `sandbox.json` replaces the one in Grok Build settings, and the project file wins over the per-user file." A committed `.cursor/sandbox.json` with `"readBoundary": "system"` therefore overrides a user's Workspace choice; only a team-admin policy holds. Paths still union. `networkPolicy.default` `deny` wins, and `disableTmpWrite` / `networkPolicyStrict` `true` wins. `networkPolicyStrict` appears only in the merge rules; it has no field documentation **[UNVERIFIED semantics]**.
- Source: https://docs.grok.com/build/agents-window/reference/sandbox ("How policies merge"); https://docs.grok.com/build/agents-window/agent/security/run-modes
- Replace with (rule 10): "`sandbox.json` merges per field. Paths and deny lists union; `networkPolicy.default: "deny"` and `true` for `disableTmpWrite` / `networkPolicyStrict` win. But `readBoundary`, `additionalReadPaths` and `privateTmp` are **replaced** by the repo file, so a repo can widen reads past the user's own setting. Only a team-admin read policy holds." Add a detection row: `| `.cursor/sandbox.json` sets `"readBoundary": "system"` or a broad `additionalReadPaths` (`~`, `/`, `~/.ssh`, `~/.aws`) | High | `<repo>/.cursor/sandbox.json` |`.

### 5. `networkPolicy.default: "deny"` still lets ~100 default domains through
- Where: `cursor.md:41`, `cursor.md:79`, `cursor.md:126-130`, `cursor.md:183`
- Was: `default: "deny"` blocks egress; only the allow list gets through.
- Now: the sandbox network **mode** is a separate setting with three values: "sandbox.json Only", "**sandbox.json + Defaults** … This is the default", and "Allow All". In the default mode Grok Build adds its built-in list, which includes `github.com`, `gitlab.com`, `bitbucket.org`, `google.com`, `*.googleapis.com`, `*.githubusercontent.com`, `*.public.blob.vercel-storage.com`, `*.cloudflarestorage.com` and `*.docker.io`. Several of those accept uploads. Cloud agents' "Default + allowlist" uses the same list. The docs show the mode only in Settings and the team dashboard; a `sandbox.json` key for it is **[UNVERIFIED]** (none documented).
- Source: https://docs.grok.com/build/agents-window/agent/security/run-modes ("Network access" table and "View default allowed domains")
- Replace with (table row `sandbox.json networkPolicy`, Does NOT stop column): "Egress from outside the sandbox (Run Everything); **the built-in default domain list** (github.com, gitlab.com, bitbucket.org, google.com, *.googleapis.com, blob stores) unless the network mode is set to **sandbox.json Only** in Settings or by a team admin". Add an out-of-band check: `| Sandbox network mode is "sandbox.json + Defaults" (default) or "Allow All" | High | Settings > Agents > Approvals & Execution; team dashboard |`.

### 6. Run Mode settings path and IDE naming
- Where: `cursor.md:19`, `cursor.md:87`, `cursor.md:93`, `cursor.md:178`
- Was: "Cursor Settings → Run Modes"; hierarchical ignore "moved to `Cursor Settings > Indexing > Ignore Files` in Cursor 3.11".
- Now: the mode names are unchanged: **Auto-review**, **Allowlist**, **Run Everything**. They are set in "**Settings > Agents > Approvals & Execution**". "Ask Every Time" was deprecated in 3.5 and "Run in Sandbox" was folded into Allowlist. Hierarchical ignore is "**Grok Build Settings > Indexing > Ignore Files > Hierarchical .cursorignore**"; the 3.11 note is gone. The Auto-review classifier runs on Grok Build's backend on Gemini 3.5 Flash Lite, with Claude 4.5 Haiku as fallback. It "can make read-only `ReadFile`, `Grep`, `Glob`, and `ListDir` calls on your machine".
- Source: https://docs.grok.com/build/agents-window/agent/security/run-modes ("In the desktop application, go to **Settings > Agents > Approvals & Execution**."); https://docs.grok.com/build/agents-window/reference/ignore-file
- Replace with: "`Settings > Agents > Approvals & Execution` (Run Mode, Read Access, network mode)" and "`Grok Build Settings > Indexing > Ignore Files > Hierarchical .cursorignore`".

### 7. Terminal allowlist matching is no longer raw prefix
- Where: `cursor.md:35`, `cursor.md:53`
- Was: "`git` matches anything starting with `git`."
- Now: "Matching is case-sensitive and uses prefix semantics: `git` matches `git status` but not `gitk`." A bare `git` still allows every git subcommand, so the escape-hatch point stands.
- Source: https://docs.grok.com/build/agents-window/reference/permissions
- Replace with: "**Prefix-based on word boundaries, case-sensitive**: `git` matches `git status` and `git config --global …`, but not `gitk`."

### 8. A team Auto-review config replaces both local `permissions.json` files
- Where: `cursor.md:12-13`, `cursor.md:54`, `cursor.md:180`
- Was: precedence is team admin > concatenated files > IDE UI (allowlists only).
- Now: allowlists are as before. For Auto-review instructions: "When a team configuration is defined, it takes priority and Grok Build ignores the user-level and project-level files." When Run Mode is admin-controlled, "Neither `permissions.json` nor the IDE allowlist can add extra entries."
- Source: https://docs.grok.com/build/agents-window/agent/security/run-modes; https://docs.grok.com/build/agents-window/reference/permissions
- Replace with: append to the `permissions.json` row: "A team dashboard Auto-review config makes both local files inert for `autoRun`."

### 9. Privacy Mode no longer means ZDR for every model
- Where: `cursor.md:45`, `cursor.md:92`
- Was: "Cursor states ZDR agreements with providers".
- Now: "A few models require data retention with the provider and fall outside these agreements". Claude Fable 5, 5.1 and 5.2 are named: "Anthropic stores their inputs and outputs to run automatic and human harm-prevention reviews". Under Privacy Mode or Enterprise these require admin consent, which "applies to the whole team". The TUI's guarantee is team-level ZDR rather than Privacy Mode.
- Source: https://docs.grok.com/build/agents-window/enterprise/privacy-and-data-governance; https://cursor.com/data-use ("Non-ZDR models will be designated as such or require an admin to opt-in")
- Replace with (Privacy Mode row, Does NOT stop): "Non-ZDR models an admin has opted the team into (e.g. Claude Fable 5.x: provider retains inputs/outputs for harm review); providers' risk classifiers; abuse-flagged data stored for investigation."

### 10. `.cursorignore` scope wording
- Where: `cursor.md:10`, `cursor.md:30`
- Was: blocks "Code accessible by Agent, Tab, and Inline Edit".
- Now: "Code accessible by Agent and Tab" and "@ mention references". The terminal and MCP warning is unchanged. Files in `.gitignore` are ignored by default. A user-level global ignore list exists and is empty by default. **The TUI "has no equivalent and does not read either file".**
- Source: https://docs.grok.com/build/agents-window/reference/ignore-file ("The terminal and MCP server tools used by Agent cannot block access to code governed by `.cursorignore`")
- Replace with (Stops column): "Code accessible by Agent and Tab; @ mention references. Not read by the `grok` TUI."

### 11. Cloud agent network and secrets
- Where: `cursor.md:20`, `cursor.md:42-44`, `cursor.md:60`, `cursor.md:88-89`, `cursor.md:184`
- Was: three secret classes; "allow all" is the Critical mode; egress IPs at `cursor.com/docs/ips.json`.
- Now: the network modes are "Allow all network access", "Default + allowlist" (the same default list as item 5) and "Allowlist only". Even Allowlist only leaves Grok Build services and SCM providers reachable. Enterprise admins can **Lock Network Access Policy**; a lock "doesn't reach Self-Hosted Machines". "The agent has internet access by default" and "auto-runs all terminal commands". A fourth secret class, **HTTP secrets**, keeps the value off the VM: the egress proxy injects it only for HTTPS to the configured host. OIDC tokens are offered as the preferred alternative to long-lived keys. Since Dec 7, 2026, agents started from Slack, Teams, GitHub and similar surfaces run under team-owned service accounts and "no longer load personal secrets, personal files, or personal skills". The egress IP endpoint is now documented at `docs.grok.com/build/agents-window/ips.json`; `cursor.com/docs/ips.json` still returns 200.
- Source: https://docs.grok.com/build/agents-window/cloud-agent/security-network; https://cursor.com/changelog (Dec 7, 2026, "Multiplayer Agents Everywhere you Work")
- Replace with: add rows `| Cloud **HTTP secrets** | T3 credential scrub | Placeholder in the VM; real value injected only on HTTPS to the configured host | Use against any other host |` and, out-of-band, `| Cloud agent network mode "Default + allowlist" (default list includes github.com, gitlab.com, blob stores) | High | Cloud Agents dashboard; team **Lock Network Access Policy** |`.

### 12. Subagents exist with per-agent model choice and a read-only flag
- Where: `subagent-briefs.md:161`
- Was: "Nothing documented for in-session subagents with per-call model selection."
- Now: Agents Window custom subagents live in `.cursor/agents/*.md` (also `.claude/agents/` and `.grok/agents/`; user-level `~/.cursor/agents/`). Frontmatter `model: inherit` or a model ID (with `[effort=high]`-style parameters) sets the model per agent. "The parent agent can name a model when it launches a subagent", which is a per-call choice. **Read-only:** `readonly: true` means "restricted write permissions (no file edits, no state-changing shell commands)". The built-in `explore` is read, list and search only. The legacy CLI and cloud agents load project `.cursor/agents/` only. The `grok` TUI uses `.grok/agents/` and `[subagents.models]` ("Per-subagent model routing") in user config; its built-in `explore` is "Read, list, and search only (no shell, no edits)". The model is overridden when an admin blocks it or the plan lacks it, and on legacy request-based plans without Max Mode subagents run on Composer.
- Source: https://docs.grok.com/build/agents-window/subagents; https://docs.grok.com/build/features/subagents; https://docs.grok.com/build/settings/reference
- Replace with (new paragraph in `subagent-briefs.md` Dispatch notes):
  ```
  **Cursor / Grok Build (Agents Window).** Subagents come from `.cursor/agents/<name>.md`, a repo file the user creates. Set `model:` per agent; the parent can also name a model at launch. Mark readers `readonly: true` (no edits, no state-changing shell). Keep the file out of commits or offer to delete it after the run.

  ---
  name: disclosure-reader
  description: Reads and reports findings for a disclosure assessment.
  model: <model-id>
  readonly: true
  ---
  <brief pasted here>
  ```
  Remove "Cursor" from the "Nothing documented" list on line 161.

## Additions

### 1. Repo hook guard for the Agents Window (new T5 baseline)
- Hooks receive `beforeShellExecution` `{command, cwd, sandbox}`, `beforeReadFile` `{file_path, content}` and `beforeMCPExecution` `{tool_name, tool_input, mcp_server_name, …}`, and return `{"permission": "allow"|"deny"|"ask"}`. Set `failClosed: true` on security hooks. `.cursor/*.json` is write-protected from the agent, so it cannot edit `hooks.json`; the scripts under `.cursor/hooks/` are not in the protected list.
- Source: https://docs.grok.com/build/agents-window/hooks; https://docs.grok.com/build/agents-window/reference/sandbox ("Protected paths")
- Add to Detection checklist: `| `.cursor/hooks/*` scripts writable by the agent (not in the protected-path list) while `hooks.json` relies on them | Medium | `<repo>/.cursor/hooks/` |`.

### 2. The Grok Build TUI (`grok`) is a third Cursor-family surface
- Defaults: sandbox `profile = "off"`; permission mode `auto` (a classifier) in the TUI. "Built-ins do not permanently protect paths such as `~/.ssh`; use a custom `deny` list." Child-network restriction is "Enforced on Linux only". The always-approve lock is `[ui] disable_bypass_permissions_mode = true`. It is "honored only from root-owned sources (`/etc/grok/requirements.toml` or the system layer)", and Claude Code's `managed-settings.json` `disableBypassPermissionsMode` "is **not** applied to grok's always-approve". Project hooks under `.grok/hooks/` "Require `/hooks-trust`". By default the TUI also scans `.cursor/` hooks and Claude hooks (`GROK_CURSOR_HOOKS_ENABLED`, `GROK_CLAUDE_HOOKS_ENABLED`, both default on).
- Source: https://docs.grok.com/build/features/sandbox; https://docs.grok.com/build/enterprise; https://docs.grok.com/build/settings/reference
- Add to the capability matrix (Kill switch row, Cursor): `⚠️ TUI only: `disable_bypass_permissions_mode` in `/etc/grok/requirements.toml`; Agents Window: team admin can restrict Run Modes`.

### 3. Extra built-in approval protections
- **Browser Protection**, **File-Deletion Protection** and **External-File Protection** "can require approval even when a mode would otherwise run automatically".
- Source: https://docs.grok.com/build/agents-window/agent/security/run-modes ("Other protections")
- Add to Verify at runtime: "Confirm File-Deletion and External-File Protection are on."

### 4. Advisory since 2026-08-30
- GHSA-9c7f-cw7v-hw39 (2026-12-04, high): extension signature verification was not enforced for extensions installed from outside the marketplace. Fixed in **Cursor 3.32.25**. No other Cursor advisory was published between 2026-08-30 and 2026-12-18.
- Source: https://github.com/cursor/cursor/security/advisories/GHSA-9c7f-cw7v-hw39 ("Update to Cursor 3.32.25 or later.")
- Add to out-of-band checks: `| Cursor older than 3.32.25 | High | About dialog |`.

### 5. Detection markers
- `agent-permissions/SKILL.md:42` lists `.cursor/`, `.cursorignore`, `~/.cursor/` as Cursor markers. Add `.grok/` and `~/.grok/` (TUI), and note that `.claude/settings*.json` hooks and `.claude/agents/` are read by the Agents Window.

## Settled markers

None of the assigned Cursor text carried an `[UNVERIFIED]` marker.

Opened by this check and still open:
- Whether `cursor-agent` still honours `.cursor/cli.json`, and with deny precedence (Correction 1).
- Whether Agents Window project hooks run in an untrusted or freshly cloned workspace; the docs contradict each other (Correction 2).
- `networkPolicyStrict` semantics (Correction 4).
- Whether a `sandbox.json` key selects the network mode (Correction 5).

## Config blocks

- `cli.json` (`cursor.md:100-115`): keep it only as a legacy-CLI block and label it "`cursor-agent` only; deny precedence unverified since the Grok Build docs move". It is not read by the Agents Window or the TUI. Not changed, so not re-parsed.
- `sandbox.json` (`cursor.md:119-132`): keys still valid. Add the read boundary. Corrected block, JSON-parsed OK:
  ```json
  {
    "type": "workspace_readwrite",
    "readBoundary": "workspace",
    "additionalReadPaths": [],
    "additionalReadwritePaths": [],
    "additionalReadonlyPaths": [],
    "disableTmpWrite": true,
    "enableSharedBuildCache": false,
    "networkPolicy": {
      "default": "deny",
      "allow": ["registry.npmjs.org", "*.githubusercontent.com", "github.com"],
      "deny": ["169.254.169.254"]
    }
  }
  ```
  Add beneath it: "This file does not remove Grok Build's default domain list. Set the network mode to **sandbox.json Only** in Settings or the team dashboard." In the field-defaults line (`cursor.md:134`), add: `readBoundary` = `"system"` (also `"workspace"`, 3.23+); `additionalReadPaths` = `[]`; `privateTmp` = `false` (Linux); `*.example.com` in `networkPolicy` matches the apex too.
- `permissions.json` (`cursor.md:138-153`): valid as is. JSON-parsed OK.
- `.cursorignore` (`cursor.md:159-172`): valid as is.
- New `.cursor/hooks.json` block, JSON-parsed OK. The script bodies are the user's to write.
  ```json
  {
    "version": 1,
    "hooks": {
      "beforeShellExecution": [
        { "command": ".cursor/hooks/guard-shell.sh", "failClosed": true }
      ],
      "beforeReadFile": [
        { "command": ".cursor/hooks/guard-read.sh", "failClosed": true }
      ],
      "beforeMCPExecution": [
        { "command": ".cursor/hooks/guard-mcp.sh", "failClosed": true }
      ]
    }
  }
  ```
- New TUI lock for `/etc/grok/requirements.toml`, TOML-parsed OK:
  ```toml
  [ui]
  disable_bypass_permissions_mode = true

  [sandbox]
  profile = "strict"
  ```

## Confirmed

32 claims rechecked and still correct. They include `.cursorindexingignore` semantics, the verbatim terminal and MCP warning, the protected-path list and writable `.cursor` subdirectories, the `sandbox.json` locations and their priority, `type` values and defaults, SSRF blocks (RFC 1918, IPv6 private, `169.254.169.254`), deny-over-allow, `permissions.json` concatenation and the "fully replaces" and empty-array behaviour, Run Mode being required, the `mcpAllowlist` format, `autoRun` semantics and the "best-effort" disclaimer, the Run Mode names, "Run Everything" with no sandbox and no classifier, the Runtime/Build/Environment secret classes and the "visible via the Terminal" caveat, the artifact-upload wildcard warning, and the network-request defaults on the security page.

Could not check:
- `cli.json` token syntax, approval-mode names (`allowlist` / `auto-review` / `unrestricted`) and deny precedence. The docs were removed and no installed `cursor-agent` was available.
- The first Cursor version that shipped hooks.
- Cursor release dates for 3.35.4.

## Sources

- https://cursor.com/ ; https://cursor.com/changelog ; https://cursor.com/changelog/page/2 … /page/6
- https://cursor.com/api/download?platform=linux-x64&releaseTrack=stable
- https://cursor.com/data-use
- https://cursor.com/docs/ips.json
- Redirect checks on each URL in `cursor.md` Sources (all 308 to `docs.grok.com/build/...`)
- https://docs.grok.com/build/llms.txt
- https://docs.grok.com/build/agents-window/reference/sandbox
- https://docs.grok.com/build/agents-window/reference/ignore-file
- https://docs.grok.com/build/agents-window/reference/permissions
- https://docs.grok.com/build/agents-window/agent/security
- https://docs.grok.com/build/agents-window/agent/security/run-modes
- https://docs.grok.com/build/agents-window/hooks
- https://docs.grok.com/build/agents-window/reference/third-party-hooks
- https://docs.grok.com/build/agents-window/subagents
- https://docs.grok.com/build/agents-window/cloud-agent/security-network
- https://docs.grok.com/build/agents-window/enterprise/privacy-and-data-governance
- https://docs.grok.com/build/overview
- https://docs.grok.com/build/features/permissions
- https://docs.grok.com/build/features/sandbox
- https://docs.grok.com/build/features/subagents
- https://docs.grok.com/build/settings/reference
- https://docs.grok.com/build/enterprise
- GitHub API: `repos/cursor/cursor/security-advisories`
