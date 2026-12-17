# Cursor (Grok Build): hardening reference
Verified against: docs.grok.com/build as of 2026-12-18; desktop **3.35.4**. Not run locally.

Cursor now ships as **Grok Build**: every `cursor.com/docs` URL redirects to `docs.grok.com/build`. Three surfaces, three sets of files. Establish which one runs against the repo before grading:

- **Agents Window**: the desktop app's agent, and the cloud agents. Reads `.cursor/*`.
- **`grok`**: the new terminal CLI. Reads `.grok/*`. It ignores `cli.json`, `permissions.json`, `sandbox.json` and `.cursorignore`.
- **`cursor-agent`**: the legacy CLI. Reads `.cursor/cli.json`, whose reference page has been removed.

## Config surfaces

| File | Scope | Committed to repo? | Precedence / trust notes |
|---|---|---|---|
| `<workspace>/.cursor/sandbox.json`, `~/.cursor/sandbox.json` | repo / user | **yes** / no | Merges **per field**, see rule 3. Project file wins over user file for `readBoundary`, `additionalReadPaths`, `privateTmp`. |
| `<workspace>/.cursor/hooks.json`, `~/.cursor/hooks.json` | repo / user | **yes** / no | Agents Window and cloud agents. The deterministic gate on this surface, and a repo-committed execution surface. Enterprise MDM and dashboard hooks also load. |
| `.claude/settings.json`, `.claude/settings.local.json`, `~/.claude/settings.json` | repo / user | yes / no | Their hooks load in the Agents Window too. The Third-Party Imports setting is on by default. |
| `<workspace>/.cursor/permissions.json`, `~/.cursor/permissions.json` | repo / user | **yes** / no | Allowlists only. The two files concatenate and replace the IDE allowlist for any field they define; an empty result means an empty allowlist. A team Auto-review config makes both inert for `autoRun`. |
| `.cursorignore` | repo | **yes** | Agent and Tab file access, `@` mentions. Not the terminal, not MCP, not the `grok` CLI. |
| `.cursorindexingignore` | repo | yes | Indexing only; strictly weaker. |
| `.cursor/agents/*.md` | repo | yes | Subagents (also `.claude/agents/`, `.grok/agents/`); `readonly: true` restricts writes. |
| `.grok/config.toml` | repo | yes | `grok` only. Project scope honours just `[mcp_servers]`, `[plugins]` and `[permission]`; `[permission]` evaluates **deny > ask > allow**. |
| `~/.grok/config.toml`; `/etc/grok/requirements.toml` | user / machine | no | `grok` only. `requirements.toml` pins values lower layers cannot override. |
| `~/.cursor/cli-config.json`, `<project>/.cursor/cli.json` | user / repo | no / yes | `cursor-agent` only. **[UNVERIFIED that its `deny` list is still honoured: the page that said so is gone.]** |
| Settings > Agents > Approvals & Execution | user | no | Run Mode, Read Access, sandbox network mode. |
| Team dashboard | org | no | Can force Run Mode, read policy, network policy and Privacy Mode. |

Write-protected from the agent whatever the config: `.cursor/*.json`, `.cursor/**/*.json`, `.claude/*.json`, `.claude/**/*.json`, `.vscode/**`, `.code-workspace`, `.git/hooks/**`, `.git/config`, `.cursorignore`. Scripts under `.cursor/hooks/` are **not** on that list.

## What each control actually stops

| Control | Tier | Stops | Does NOT stop |
|---|---|---|---|
| `sandbox.json` `type` | T1 OS sandbox | Writes outside the workspace (`workspace_readwrite`, the default) or all writes (`workspace_readonly`) | Reads, at the default read boundary. `insecure_none` disables it. Run Everything bypasses it |
| `readBoundary: "workspace"` (3.23+) | T1 OS sandbox | Sandboxed reads outside the workspace, system paths and the read allowlist. Leaves only `~/.ssh/known_hosts` readable from `~/.ssh`. Agent file reads outside the workspace ask first | `.env` inside the workspace; anything under Run Everything; MCP servers |
| `networkPolicy` in `sandbox.json` | T2 egress allowlist | Private ranges and `169.254.169.254` by default; `deny` beats `allow` | **About 100 built-in default domains** (github.com, gitlab.com, `*.googleapis.com`, blob stores that accept uploads), unless the network mode is **sandbox.json Only**. That switch lives in Settings or the team dashboard, not in this file |
| `.cursor/hooks.json` with `failClosed: true` | T5 hook | `beforeShellExecution`, `beforeReadFile`, `beforeMCPExecution`: any `deny` wins, exit 2 blocks | Without `failClosed`, a crash, timeout or other non-zero exit lets the action through. Invalid JSON from a permission hook blocks either way |
| `.grok/config.toml` `[permission] deny` | T4 harness deny rule | Matching calls in the `grok` CLI | The Agents Window and `cursor-agent` |
| `grok` sandbox `deny` globs | T1 OS sandbox | Reads and writes at those paths | Anything while `profile = "off"`, the default. Child-process network limits are Linux only |
| `permissions.json` `terminalAllowlist`, `mcpAllowlist` | - (allowlist only) | Nothing; they permit. `git` matches every git subcommand but not `gitk` | There is no deny field |
| Run Mode **Auto-review** | model gate, plus T1 where the sandbox applies | What a classifier judges unsafe | What it misjudges. The vendor calls Run Modes "best-effort guardrails rather than a hard security boundary" |
| Run Mode **Run Everything** | - | Nothing: no sandbox, no classifier | Everything. This is the YOLO mode |
| `autoRun.block_instructions` | T7 instruction file | Nothing reliably; text handed to the classifier | Anything it misreads |
| `.cursorignore` | T6 ignore file | Agent and Tab opening matched files; `@` mentions | Verbatim: "The terminal and MCP server tools used by Agent cannot block access to code governed by `.cursorignore`." |
| Cloud **HTTP secrets** | T3 credential scrub | The VM holds a placeholder; the real value is injected only on HTTPS to the configured host | Use of that host itself |
| Cloud **Runtime Secrets** / **Build Secrets** | T3 credential scrub | Redacted from tool results, transcript and commits / present at image build only | Runtime secrets stay visible in the terminal environment |
| Cloud **Environment Variables** | - | Nothing; the agent sees them | - |
| Privacy Mode | - (data routing) | Training on your code | Models outside the zero-retention agreements, which an admin opts the team into; provider abuse review |

## Rule semantics you must get right

1. **`.cursorignore` does not cover the terminal or MCP.** `cat .env` in the agent terminal is unaffected.
2. **At the default read boundary the sandbox leaves `~/.ssh` readable.** The default is `"system"`. `cat ~/.ssh/id_rsa` then succeeds unless a hook denies it or a human refuses the prompt. Set `"readBoundary": "workspace"`.
3. **A repo `sandbox.json` can loosen a user's read boundary.** Paths and deny lists union, `networkPolicy.default: "deny"` wins, and `true` wins for `disableTmpWrite`. But `readBoundary`, `additionalReadPaths` and `privateTmp` are **replaced** by the repo file. Only a team-admin read policy holds.
4. **`networkPolicy.default: "deny"` is not default-deny** until the network mode is "sandbox.json Only".
5. **No path deny rule can be committed for the Agents Window.** `permissions.json` has allowlists only. Use `readBoundary`, a `beforeReadFile` hook, and keep secrets out of the workspace.
6. **Repo hooks run here, including Claude Code hooks.** Workspace trust is off by default, and the docs disagree on whether project hooks wait for it. Treat a cloned repo's hooks as live on open **[UNVERIFIED]**. Cloud agents run the repo's `.cursor/hooks.json`.
7. **Bare allowlist entries are escape hatches:** `git`, `bash`, `sh`, `python`, `node`, `npm`, `docker`.
8. **Cloud agents auto-run every terminal command with internet access by default.** Network modes are "Allow all", "Default + allowlist" (the same 100 domains) and "Allowlist only". Wildcarding artifact-upload hosts "creates an exfiltration path for a prompt-injected agent".
9. **Claude Code's managed `disableBypassPermissionsMode` does not apply to `grok`.** Its own lock is honoured only from root-owned files.

## Detection checklist

**Repo-visible:**

| Check | Severity | Where to look |
|---|---|---|
| Repo docs or scripts tell users to enable **Run Everything** | Critical | `README*`, `CONTRIBUTING*`, `.cursor/rules/**`, CI |
| `"type": "insecure_none"`, or `networkPolicy.default: "allow"` | Critical | `.cursor/sandbox.json` |
| `additionalReadwritePaths`, `additionalReadonlyPaths` or `additionalReadPaths` including `~`, `/`, `~/.ssh`, `~/.aws` | Critical | same |
| Repo-registered hooks, unreviewed | Critical | `.cursor/hooks.json`, `.claude/settings*.json`, `.grok/hooks/` |
| `"readBoundary": "system"` set by the repo (overrides the user's setting) | High | `.cursor/sandbox.json` |
| `.cursor/sandbox.json` absent, or without `"readBoundary": "workspace"` | High | same |
| Guard hooks present without `failClosed: true` | High | `.cursor/hooks.json` |
| `terminalAllowlist` with a bare interpreter or `git`; `mcpAllowlist` with `*:*` | High | `.cursor/permissions.json` |
| `.cursorignore` the only protection present | High | repo root |
| `cli.json` relied on as the boundary: read by the legacy CLI only | High, inert elsewhere | `.cursor/cli.json` |
| Hook scripts the agent can edit | Medium | `.cursor/hooks/` |
| `.cursorignore` absent or missing secret patterns; `.cursorindexingignore` used in its place | Medium | repo root |

**Must verify out-of-band:**

| Check | Severity | Where to look |
|---|---|---|
| Run Mode is **Run Everything** with no container | Critical | Settings > Agents > Approvals & Execution |
| Cloud network mode "Allow all" | Critical | Cloud Agents dashboard |
| Sandbox network mode "sandbox.json + Defaults" (the default) or "Allow All" | High | Settings > Agents > Approvals & Execution; team dashboard |
| Cloud network mode "Default + allowlist" | High | Cloud Agents dashboard; team **Lock Network Access Policy** |
| Cloud secrets stored as plain Environment Variables | High | cloud agent secrets |
| `grok` sandbox `profile = "off"`, the default | High | `~/.grok/config.toml`, `.grok/sandbox.toml` |
| Desktop older than 3.32.25 (GHSA-9c7f-cw7v-hw39: unsigned extensions) | High | About dialog |
| Broad entries in `~/.cursor/permissions.json` | High | user config |
| File-Deletion or External-File Protection off | Medium | Settings > Agents > Approvals & Execution |
| Privacy Mode off, or a non-zero-retention model enabled | Medium | Settings > Privacy; team dashboard |

## Hardened baseline

### `.cursor/sandbox.json`: repo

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

Put the same file at `~/.cursor/sandbox.json` so repos without one still start closed. Then set the network mode to **sandbox.json Only**: without that manual step the built-in domain list stays open. Tools that keep state in the home directory may need an `additionalReadPaths` entry.

### `.cursor/hooks.json`: repo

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

Each script reads JSON on stdin (`command` and `cwd`; `file_path`; `tool_name` and `tool_input`) and prints `{"permission": "allow" | "deny" | "ask"}`. Propose the scripts with the file: with `failClosed`, a missing script blocks every call. A hook matches strings, so it is a speed bump for shell commands; `readBoundary` is the real control.

### `.cursor/permissions.json`: repo

```json
{
  "mcpAllowlist": [],
  "terminalAllowlist": ["git status", "git diff", "npm test", "npm:run test*"],
  "autoRun": {
    "block_instructions": [
      "Every command that reads environment variables or credential files should go through approval first.",
      "Every outbound network request should go through approval first."
    ]
  }
}
```

### `/etc/grok/requirements.toml`: machine, for the `grok` CLI

```toml
[ui]
disable_bypass_permissions_mode = true

[sandbox]
profile = "strict"
```

Built-in profiles do not protect `~/.ssh`; add a custom `deny` list for the credential paths in `controls.md`.

### `.cursorignore`: repo

One glob per line: `.env`, `.env.*`, `*.pem`, `*.key`, `id_rsa*`, `id_ed25519*`, `.netrc`, `.npmrc`, `secrets/`, `credentials*`, `*.tfstate`, `*.kdbx`. Advisory.

**Not settable from a repo:** Run Mode, sandbox network mode, Privacy Mode, cloud network mode and secret classes, team policies. Report these as manual steps.

## Verify at runtime

- In an agent terminal: `cat ~/.ssh/id_rsa` must fail with `readBoundary: "workspace"`; `cat .env` succeeds unless a hook denies it.
- `curl https://gitlab.com` from a sandboxed command: success means the default domain list is still open.
- Break a guard script on purpose and confirm the action is blocked, which proves `failClosed`.
- Settings > Agents > Approvals & Execution: confirm Run Mode, Read Access and network mode.

## Sources

- <https://docs.grok.com/build/agents-window/reference/sandbox>
- <https://docs.grok.com/build/agents-window/agent/security/run-modes>
- <https://docs.grok.com/build/agents-window/agent/security>
- <https://docs.grok.com/build/agents-window/hooks>
- <https://docs.grok.com/build/agents-window/reference/third-party-hooks>
- <https://docs.grok.com/build/agents-window/reference/permissions>
- <https://docs.grok.com/build/agents-window/reference/ignore-file>
- <https://docs.grok.com/build/agents-window/cloud-agent/security-network>
- <https://docs.grok.com/build/agents-window/enterprise/privacy-and-data-governance>
- <https://docs.grok.com/build/features/permissions>
- <https://docs.grok.com/build/features/sandbox>
- <https://docs.grok.com/build/settings/reference>
- <https://docs.grok.com/build/enterprise>
- <https://github.com/cursor/cursor/security/advisories/GHSA-9c7f-cw7v-hw39>
