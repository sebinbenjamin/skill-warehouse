# GitHub Copilot: what changed since 2026-08-30

Checked: 2026-12-18. Current version: Copilot CLI **1.0.128** (2026-12-16; prerelease 1.0.129-2 on 2026-12-17). Copilot docs were read from docs.github.com on 2026-12-18. Files covered: `agent-permissions/references/copilot.md`, the Copilot cells of `agent-permissions/references/controls.md` (capability matrix), and the Copilot sentence in `repo-disclosure/references/subagent-briefs.md`.

No local probe was run. The only `copilot` on the checking machine is a VS Code install shim, which might download the CLI on first run, so `copilot help sandbox` was not executed.

## Corrections

### 1. `.github/copilot/settings.json` silently ignores `permissions`, `sandbox`, `allowedUrls`, `askUser` and `autoUpdate`
- Where: `copilot.md:17`, `copilot.md:36`, `copilot.md:58`, `copilot.md:93-96`, `copilot.md:102`, `copilot.md:119-143`, `copilot.md:191`; `controls.md:32` and `controls.md:39` (Copilot cells)
- Was: `.github/copilot/settings.json` is "the repo-enforceable Copilot CLI surface". Setting `permissions.disableBypassPermissionsMode` and `sandbox.enabled` there "makes it repo-enforced".
- Now: "Only the keys listed in the following table are supported at the repository level. Any other keys—including keys that are valid in the user configuration file—are silently ignored." The supported keys are `companyAnnouncements`, `contextTier`, `deniedUrls` (union, add-only), `disableAllHooks`, `disabledMcpServers` (union), `disabledSkills` (union), `effortLevel`, `enabledPlugins`, `extraKnownMarketplaces`, `hooks`, `includeCoAuthoredBy`, `mergeStrategy`, `model` and `respectGitignore` (tighten-only). The same sentence was already in the docs on 2026-08-30 (github/docs commit `063fae90`), so the reference was wrong when written. Since CLI **1.0.70** (2026-07-09) a trusted repo can "extend the URL/MCP/skill deny lists". `model`, `effortLevel` and `contextTier` apply only in trusted folders. In the baseline, only `deniedUrls` has any effect.
- Source: https://docs.github.com/en/copilot/reference/copilot-cli-reference/cli-config-dir-reference#repository-settings-githubcopilotsettingsjson ("Any other keys—including keys that are valid in the user configuration file—are silently ignored.")
- Replace with (config-surfaces row): `| `.github/copilot/settings.json` | repo | **yes** | Layer 4. **Only** these keys are read: `deniedUrls`, `disabledMcpServers`, `disabledSkills` (union, add-only), `respectGitignore` (tighten-only), `disableAllHooks`, `hooks`, `enabledPlugins`, `extraKnownMarketplaces`, `companyAnnouncements`, `model`, `effortLevel`, `contextTier`, `includeCoAuthoredBy`, `mergeStrategy`. `permissions`, `sandbox`, `allowedUrls`, `askUser`, `autoUpdate` are silently ignored. |`. Rule 3 becomes: "`permissions.disableBypassPermissionsMode` is the key hardening knob, but it is **user- or admin-scope only** (`~/.copilot/settings.json`, server-managed, MDM). A repo cannot set it." In `controls.md`, change Repo-committable policy (Copilot CLI) to `⚠️ `.github/copilot/settings.json` (deny-list extensions, hooks, plugins only)` and Kill switch to `✅ `disableBypassPermissionsMode` (user/MDM only)`. In the detection checklist, delete the rows "absent, or present without `disableBypassPermissionsMode`" and "`sandbox.enabled` not `true`" (`copilot.md:94-95`) and the `autoUpdate` row (`copilot.md:102`). Move the `allowedUrls` bare `*` row (`copilot.md:93`) to user config.

### 2. `disableBypassPermissionsMode` does hold against `--yolo`, from user or managed settings
- Where: `copilot.md:36`, `copilot.md:58`, `copilot.md:191`, `copilot.md:199`
- Was: **[UNVERIFIED]** whether it survives `--yolo`. "Environment variables and CLI flags sit above" it.
- Now: settled. With `"disable"`, `--allow-all-tools`, `--allow-all-paths`, `--allow-all-urls`, `--allow-all` and `--yolo` "are suppressed at startup and cannot be used to grant elevated permissions". `/allow-all`, `/yolo` and `/permissions allow-all` are refused in-session. Three sources can set it: user settings ("applies to all accounts"), server-managed (per account) and MDM (device). An MDM `"disable"` "always wins". Unrecognised values enforce `"disable"`. A new value, `"allow-auto-only"`, blocks full allow-all but permits assisted permissions. Neither value blocks **assisted permissions** (`/permissions assisted`, `--assisted-approval`, `defaultPermissionMode: "assisted"`): those auto-approve "requests that an LLM safety check deems acceptable" (GA 2026-10-27). CLI 1.0.110 (2026-11-12) warns when the flags are ignored, 1.0.107 (2026-11-06) makes subagents honour managed bypass-disable, and 1.0.115 (2026-11-23) makes ACP clients honour it. Whether the setting also neutralises `COPILOT_ALLOW_ALL=true` is **[UNVERIFIED]**: the env var is not in the suppressed list.
- Source: https://docs.github.com/en/copilot/reference/copilot-cli-reference/cli-command-reference#restricting-the-allow-all-options ("When `permissions.disableBypassPermissionsMode` is set to `"disable"`, all of the command line options that allow all permissions … are suppressed at startup")
- Replace with (table row): `| `permissions.disableBypassPermissionsMode: "disable"` (user, server-managed or MDM; **ignored in repo settings**) | T4 harness deny rule | `--allow-all*`, `--yolo`, `/allow-all`, `/yolo` at startup and in-session | Assisted permissions (LLM auto-approval); `COPILOT_ALLOW_ALL` env **[UNVERIFIED]** |`. In Verify at runtime (`copilot.md:199`), replace the bullet with: "Launch with `--yolo`; expect the warning 'Bypass permissions mode has been disabled in your settings.'"

### 3. Content exclusion now covers Copilot CLI, cloud agent, the Copilot app and IDE agent mode
- Where: `copilot.md:4`, `copilot.md:10`, `copilot.md:30`, `copilot.md:46`, `copilot.md:110`, `copilot.md:185`
- Was: "Content exclusion is currently not supported in Edit and Agent modes"; not listed for CLI or the coding agent; "no agent-mode protection".
- Now: the support table lists Chat-and-agent support for Visual Studio, VS Code, JetBrains, the GitHub Copilot app, **GitHub Copilot CLI**, **Copilot in the cloud** ("chat and agent sessions started on the GitHub website, GitHub Mobile, or cloud sandboxes") and Copilot code review. Xcode and Eclipse chat remain unsupported. In agent use it "prevents the agent from accessing excluded files through Copilot tools and checks identifiable file paths in commands and scripts before running them, but might not detect indirect file access". It "is not guaranteed to be respected by third-party MCP servers". Symlinks and remote filesystems are still out of scope. Docs added CLI and app support on 2026-09-02 (github/docs #63004) and rewrote the agent limitations on 2026-11-03 (#64533). The CLI changelog shows enforcement as far back as 1.0.33 (2026-04-20). **Fail-open:** since CLI 1.0.64 (2026-06-23), "Content exclusion no longer blocks every file when the rules service is unreachable … Access is allowed until rules can be fetched".
- Source: https://docs.github.com/en/copilot/concepts/security-governance-and-network-settings/content-exclusion ("Content exclusion is not a filesystem security boundary and cannot guarantee prevention of every form of file access.")
- Replace with (table row, Does NOT stop): "Indirect file access the path check cannot see (variables, encoded paths, scripts that compute paths); third-party MCP servers; symlinks; remote filesystems; IDE-supplied semantic info; Xcode/Eclipse chat; **any access while the rules service is unreachable (CLI fails open, 1.0.64+)**." Rule 1 becomes: "Content exclusion is settings-UI or REST only, so a repo scan cannot confirm it. In agent mode, CLI and cloud agent it is a best-effort T6 path check, not a boundary." Remove "no Edit/Agent mode, no documented CLI or coding-agent coverage" from `copilot.md:110` and change `copilot.md:185` to "best-effort in agent modes; cannot be verified from the repo".

### 4. The sandbox keys are now documented. Reads are deny-by-default but network is open
- Where: `copilot.md:35`, `copilot.md:95`, `copilot.md:112`, `copilot.md:114`, `copilot.md:126-128`, `copilot.md:158-160`, `copilot.md:195`; `controls.md:37` (Copilot T3 cell `❓`)
- Was: **[UNVERIFIED]** key names beyond `sandbox.enabled`; "Reads inside the CWD subtree" is the gap.
- Now: the user-settings keys are `sandbox.enabled`, `sandbox.allowBypass` (default `true`), `sandbox.auth.git` and `sandbox.auth.gh` (default `true`; renamed from `gitAuth`/`ghAuth`, and the old keys are ignored), and `sandbox.credentials` (masked env vars with `injectHosts`). Under `sandbox.userPolicy.network` are `allowOutbound` (default `true`), `allowLocalNetwork` (default `false`), `proxy`, `extraCaCertificates` (1.0.117), `allowedHosts` and `blockedHosts`. Under `sandbox.userPolicy.filesystem` are `readonlyPaths`, `readwritePaths`, `deniedPaths` and `platforms` (1.0.124). There is also `sandbox.userPolicy.seatbelt.keychainAccess` (default `false`, settings.json only). On 2026-08-30 `deniedPaths` sat directly under `userPolicy` and was a no-op on Windows. It is now `filesystem.deniedPaths`, and on Windows "If the host cannot enforce them, the command fails". The filesystem policy is **deny-by-default**: "unless a path is explicitly granted, a command cannot use it", so `~/.ssh` is not readable by default. But "Allow dev tool access" (on by default; managed key `allowDevToolAccess`) grants "package-manager registries and the tokens they store". Since 1.0.83 (2026-09-04) that includes "token-bearing registry config such as ~/.npmrc", also for sandboxed file tools. The sandbox covers shell commands, MCP/LSP servers (on by default) and built-in file/web tools; the built-in tools are a software check only. Read access spans the whole Git repository. **Egress:** `allowOutbound` defaults to `true` and "Empty lists add no restriction", so `sandbox.enabled: true` alone does not limit egress. Local sandboxing went GA on 2026-10-07. On Windows it needs Windows 11 25H2 with KB5124010, or 26H1 with KB5124006; on Linux it needs `bwrap` ≥ 0.5.0 and `slirp4netns`.
- Source: https://docs.github.com/en/copilot/reference/copilot-cli-reference/cli-config-dir-reference#user-settings-copilotsettingsjson; https://docs.github.com/en/copilot/concepts/security-governance-and-network-settings/understanding-local-sandboxing ("The sandbox is **deny-by-default**"); https://docs.github.com/en/copilot/how-tos/cloud-and-local-sandboxes/configuring-local-sandbox-settings
- Replace with (table row): `| `sandbox.enabled` (user/MDM only; default `false`) | T1 OS sandbox | Reads outside CWD/repo, PATH tool dirs and dev-tool grants (deny-by-default); writes outside CWD and `.git`; with `userPolicy.network.allowedHosts` set, other hosts; `filesystem.deniedPaths` | Egress when `allowedHosts` is empty (default); token-bearing registry configs such as `~/.npmrc` while Allow dev tool access is on (default); anything in the repo; Git/gh credentials (injected via proxy by default); bypass prompts while `allowBypass` is `true` |`. Set `controls.md:37` (Copilot T3) to `✅ `sandbox.credentials` masking; git/gh via proxy placeholders`. Remove the marker at `copilot.md:35` and the `copilot help sandbox` bullet at `copilot.md:195`, or keep the bullet as `/sandbox policy` to view the effective policy.

### 5. Hook sources: `.github/hooks/*.json` is the main repo surface, and repo `disableAllHooks` turns off the user's hooks
- Where: `copilot.md:24`, `copilot.md:40`, `copilot.md:79`, `copilot.md:92`, `copilot.md:100`, `copilot.md:201`; `controls.md:38` (Copilot cell "✅ reads `.claude` hooks")
- Was: hooks reach Copilot CLI through `.claude/settings.json`; `disableAllHooks` there is the off switch.
- Now: Copilot CLI loads hooks from policy files (`/etc/github-copilot/policy.d/*.json`, `C:\ProgramData\GitHub\Copilot\policy.d\*.json` or registry; these always run on the host and ignore `disableAllHooks`), **`.github/hooks/*.json`**, `~/.copilot/hooks/*.json`, inline `hooks` in `.github/copilot/settings.json` and `settings.local.json`, `.claude/settings.json` and `settings.local.json`, inline `hooks` in `~/.copilot/settings.json`, plugin `hooks.json`, and custom-agent frontmatter (agent-scoped). "All hook entries from all sources are run." Repository and agent hooks "require workspace admission" (folder trust). `COPILOT_ALLOW_ALL=true` "also trusts the working directory … loading … hooks". **Cloud agent** loads `.github/hooks/*.json` from the cloned repo and runs it with "all tool permissions pre-granted". Repository `settings.json` `disableAllHooks: true` means "Every hook from every source (repository files, user files, plugins, and inline hook blocks) is skipped", so a repo can switch off a user's guard hooks. Admin controls are `allowManagedHooksOnly` and `strictPluginOnlyCustomization`.
- Source: https://docs.github.com/en/copilot/reference/hooks-reference#hooks-locations; https://docs.github.com/en/copilot/reference/hooks-reference#disable-all-hooks
- Replace with (new config-surfaces row): `| `.github/hooks/*.json` | repo | yes | Repo hooks for Copilot CLI (after folder trust) **and cloud agent** (no trust step documented; the agent runs with all permissions pre-granted). |`. Change detection row `copilot.md:92` to "`.github/hooks/*.json`, inline `hooks` in `.github/copilot/settings.json`, or a `.claude/settings*.json` `hooks` block | Critical". Change `copilot.md:100` to: "`.github/copilot/settings.json` or `.claude/settings.json` sets `disableAllHooks: true` | High | turns off the user's own guard hooks (policy hooks excepted)". In `controls.md:38`, Copilot becomes `✅ `.github/hooks`, settings, `.claude`; policy hooks unskippable`.

### 6. Coding agent ("Copilot in the cloud") firewall and environment
- Where: `copilot.md:11-13`, `copilot.md:31`, `copilot.md:80`, `copilot.md:108-109`, `copilot.md:189`, `copilot.md:207`, `copilot.md:209`
- Was: Internet access has two switches; org values are `Enabled` / `Disabled` / `Let repositories decide`; `copilot-setup-steps.yml` is the environment.
- Now: the product is "Copilot cloud agent" / "Copilot in the cloud". Sessions run either in a **cloud sandbox**, which is the default ("**Cloud** is the default"), or on **Actions**. `copilot-setup-steps.yml`, larger and self-hosted runners and Windows apply "only to sessions that run on **Actions**". Org firewall settings: **Enable firewall** and **Recommended allowlist**, each `Enabled` / `Disabled` / `Let repositories decide (default)`. A new **Allow repository custom rules** setting defaults to Enabled. There is an **Organization custom allowlist** that repos cannot delete. Copilot code review has its own firewall section. Allowlist entries are domains (which include subdomains) or URLs (scheme + host + path prefix). Limits: the firewall covers the Bash tool and, in cloud sandboxes, the built-in Playwright MCP server; it does "not apply directly to other MCP servers … or to processes started in configured Copilot setup steps". The self-hosted and Windows incompatibility still holds on Actions. The Actions-variable note is unchanged ("Previous configurations saved as Actions variables will be maintained on that page"). Whether the variables are still read at run time remains **[UNVERIFIED]**. A personal dotfiles repo with a root `.copilot` directory is copied into cloud sandboxes.
- Source: https://docs.github.com/en/copilot/how-tos/copilot-on-github/customize-copilot/customize-the-firewall; https://docs.github.com/en/copilot/concepts/security-governance-and-network-settings/about-cloud-sandboxes; https://docs.github.com/en/copilot/how-tos/copilot-on-github/customize-copilot/customize-cloud-agent/customize-the-agent-environment
- Replace with (config-surfaces row): `| Settings → Copilot → **Internet access** | org / repo | no | Separate sections for Copilot in the cloud and code review. Org: **Enable firewall**, **Recommended allowlist** (each Enabled / Disabled / Let repositories decide, default the last), **Allow repository custom rules** (default Enabled), organization custom allowlist. Applies to cloud sandboxes and Actions sessions. Not other MCP servers or setup steps. |`. In the out-of-band checks, add `| **Allow repository custom rules** left Enabled (repo admins can widen egress) | High | Org → Copilot → Internet access |`. Change `copilot.md:13` to note "Actions sessions only; cloud sandbox sessions (the default) ignore it."

### 7. Content exclusion syntax differs by level
- Where: `copilot.md:47-57`, `copilot.md:169-183`
- Was: one YAML form with `"*":` for "Settings → Copilot → Content exclusion".
- Now: **repository** settings take a plain list (`- "/PATH"`), and repo-level exclusion exists "only for repositories owned by an organization". **Organization/enterprise** settings take the `"*":` / `REPOSITORY-REFERENCE:` map; `"*"` covers "all file system roots (Git and non-Git)". Patterns are fnmatch and case-insensitive. A leading `/` anchors to the root, so `"/.env"` misses nested files; GitHub's own example uses `"**/.env"`. Org and enterprise owners can also manage exclusions through the REST API.
- Source: https://docs.github.com/en/copilot/how-tos/configure-content-exclusion/exclude-content-from-copilot
- Replace with: see the Config blocks section.

### 8. Session-flag syntax and `permissions-config.json` details
- Where: `copilot.md:22`, `copilot.md:37`, `copilot.md:75-77`
- Was: `--deny-tool 'Kind(argument)'`; nine approval kinds.
- Now: the kinds are unchanged and the matching table is verbatim. New: a `cross_location_approvals` section for user-extension launch approvals. `--config-dir` is "a legacy option". The file "doesn't support deny rules, 'ask' rules, … or repository-local shared policy". Tool kinds for flags are `memory`, `read`, `shell`, `url`, `write` and `SERVER-NAME`; `url(...)` covers "web-fetch or shell". `write(PATH)` deny is "exact or trailing-path-segment match; no glob support yet". MCP deny rules match the advertised tool name as well as the sanitised one since 1.0.108.
- Source: https://docs.github.com/en/copilot/reference/copilot-cli-reference/cli-config-dir-reference#permissions-configjson; https://docs.github.com/en/copilot/reference/copilot-cli-reference/cli-command-reference#tool-permission-patterns
- Replace with: append to rule 7: "Kinds: `shell`, `read`, `write`, `url`, `memory`, or an MCP server name. `write(path)` has no glob support."

### 9. Subagents exist with per-call and per-agent model choice
- Where: `subagent-briefs.md:161`
- Was: "Nothing documented for in-session subagents with per-call model selection."
- Now: **Copilot CLI**: the `task` tool runs subagents. Custom agents are `.agent.md` files in `~/.copilot/agents/`, `.github/agents/` or `.claude/agents/`. Frontmatter sets `model`, `models` (priority list), `modelPolicy` (the CLI reference spells it `modelPolicy`; the how-to and `--model` docs spell it `model-policy`, so which spelling the parser accepts is **[UNVERIFIED]**), `reasoningEffort`, `tools` and `strict-tools-list`. Model precedence: "an explicit per-call value, the `subagents` override in `~/.copilot/settings.json`, the agent definition's `model`…, then the parent session's value". Built-ins include `explore` ("Searches files, reads code, and answers questions") and `code-review` / `security-review` ("Will not modify code"). Read-only definition: `tools: ["read", "grep", "glob"]` plus `strict-tools-list: true` (without that flag "The CLI can still add default tools to a restricted list"). "Subagents inherit permissions from the parent session and cannot escalate them." Subagents do not get `AGENTS.md`/`copilot-instructions.md` unless `include-custom-instructions: true`. **VS Code Copilot Chat**: `runSubagent` accepts an explicit model, which "takes precedence over the custom agent's `model` preference". Custom agents set `tools: ['read', 'search']`, and the docs warn that "Instructions alone don't enforce a read-only boundary."
- Source: https://docs.github.com/en/copilot/reference/copilot-cli-reference/cli-command-reference#custom-agents-reference; https://docs.github.com/en/copilot/how-tos/copilot-cli/customize-copilot/create-custom-agents-for-cli; https://github.com/microsoft/vscode-docs/blob/main/docs/agents/run/subagents.md
- Replace with (new paragraph in `subagent-briefs.md` Dispatch notes):
  ```
  **Copilot CLI.** Subagents come from `.github/agents/<name>.agent.md` (or `~/.copilot/agents/`), dispatched by the `task` tool; a per-call model overrides the file. Give readers `tools: ["read", "grep", "glob"]` and `strict-tools-list: true`; subagents cannot escalate the parent's permissions. Set `include-custom-instructions: false` (the default) so repo instruction files do not reach the worker.

  ---
  name: disclosure-reader
  description: Reads and reports findings for a disclosure assessment.
  model: <model-id>
  tools: ["read", "grep", "glob"]
  strict-tools-list: true
  ---
  <brief pasted here>
  ```
  Remove "Copilot CLI" from the list on line 161.

## Additions

### 1. Managed permission rules and a domain boundary (admin-only T4/T2)
- Managed settings (MDM `managed-settings.json`, plist/registry, or server-managed) accept `permissions.deny` / `ask` / `allow` with `Shell(...)`, `PowerShell(...)`, `Read(...)`, `Edit(...)`/`Write(...)` and `Domain(...)`. "Deny always wins". `Edit`/`Write` rules also catch shell redirections and `sed -i`. `permissions.limitTo` (CLI 1.0.93, 2026-10-07) is a closed-world domain allowlist that "allow-all modes can't widen". `allowedMcpServers` / `deniedMcpServers` / `allowManagedMcpServersOnly` govern MCP. A managed `sandbox` block is a floor users cannot relax, and `sandbox.failIfUnavailable` blocks the session if the sandbox cannot start. On POSIX, managed files must be root-owned and not world-writable.
- Source: https://docs.github.com/en/copilot/reference/copilot-cli-reference/cli-config-dir-reference#managed-permission-rules
- Add to Hardened baseline as "Admin-only (MDM / server-managed)".

### 2. `COPILOT_ALLOW_ALL` environment variable
- "Setting it to exactly `true` also trusts the working directory without prompting, loading that directory's skills, plugins, MCP servers, and hooks (including hooks that run shell commands)."
- Source: https://docs.github.com/en/copilot/reference/copilot-cli-reference/cli-command-reference#environment-variables
- Add to Detection checklist: `| `COPILOT_ALLOW_ALL` set in CI, `.env*`, devcontainer or scripts | Critical | repo tree, `.github/workflows/**` |`.

### 3. Assisted permissions (LLM auto-approval)
- GA 2026-10-27 (github/docs #62446). `defaultPermissionMode: "assisted"`, `--assisted-approval`, `COPILOT_ASSISTED_APPROVAL`. Not blocked by `disableBypassPermissionsMode`.
- Source: https://docs.github.com/en/copilot/how-tos/copilot-cli/use-copilot-cli/allowing-tools
- Add to the out-of-band checks: `| `defaultPermissionMode: "assisted"` in user settings | Medium | `~/.copilot/settings.json` |`.

### 4. Built-in protections worth crediting
- The Bash tool analyses commands for credential reads (`.env`, SSH keys) and blocks inline `LD_*`, `GIT_CONFIG_*`, `PATH`, `GIT_SSH_COMMAND` and similar assignments. `web_fetch` blocks loopback, RFC 1918 and metadata IPs, re-validates each redirect, and rejects `file://`. Plan mode blocks project edits "enforced directly" but is "a safety net, not a guarantee".
- Source: https://docs.github.com/en/copilot/reference/copilot-cli-reference/cli-command-reference#security

### 5. Detection markers
- `agent-permissions/SKILL.md:43` lists `.github/copilot/`, `.github/copilot-instructions.md`, `~/.copilot/`. Add `.github/hooks/`, `.github/agents/`, `.github/skills/` and `.github/allowed_models.txt`.

### 6. No Copilot CLI security advisories since 2026-08-30
- The latest advisories in `github/copilot-cli` are GHSA-9ccr-r5hg-74gf (2026-05-06) and GHSA-g8r9-g2v8-jv6f (2026-03-06). MSRC advisories for the VS Code extension were not checked.

## Settled markers

- `copilot.md:10`, no repo content-exclusion file: still none documented. Exclusion is set in repo, org or enterprise settings, or through the REST API (org/enterprise). The marker can become a plain statement.
- `copilot.md:30`, agent coverage absent from the table: settled. The table now lists CLI, cloud and the app as supported; see Correction 3.
- `copilot.md:35`, `sandbox.*` key names: settled; see Correction 4.
- `copilot.md:36`, `copilot.md:199`, `disableBypassPermissionsMode` vs `--yolo`: settled. It holds when set in user, server-managed or MDM settings, and is ignored in repo settings; see Corrections 1 and 2.
- `copilot.md:12`, firewall Actions variables: partly settled. The UI still says they "will be maintained"; run-time reading is not documented. Still open.

Still open:
- Whether the `COPILOT_AGENT_FIREWALL_ALLOW_LIST*` variables are still read at run time.
- `COPILOT_ALLOW_ALL` versus `disableBypassPermissionsMode`.
- `modelPolicy` versus `model-policy` spelling.

## Config blocks

- `.github/copilot/settings.json` (`copilot.md:121-143`): **mostly inert**. Only `deniedUrls` is read. Corrected block, JSON-parsed OK:
  ```json
  {
    "deniedUrls": [
      "http://169.254.169.254",
      "http://metadata.google.internal",
      "http://localhost",
      "http://127.0.0.1"
    ],
    "respectGitignore": true
  }
  ```
  Add beneath it: "Deny-list extensions and model pins from this file apply in trusted folders (CLI 1.0.70). `permissions`, `sandbox`, `allowedUrls`, `askUser` and `autoUpdate` are silently ignored here; put them in `~/.copilot/settings.json` or managed settings."
- `~/.copilot/settings.json` (`copilot.md:153-167`): keys valid, but `sandbox.enabled` alone leaves egress open. Corrected block, JSON-parsed OK:
  ```json
  {
    "permissions": {
      "disableBypassPermissionsMode": "disable"
    },
    "sandbox": {
      "enabled": true,
      "userPolicy": {
        "network": {
          "allowedHosts": [
            "github.com",
            "*.github.com",
            "*.githubusercontent.com",
            "registry.npmjs.org"
          ],
          "blockedHosts": [
            "169.254.169.254",
            "metadata.google.internal"
          ]
        }
      }
    },
    "allowedUrls": [],
    "deniedUrls": [
      "http://169.254.169.254",
      "http://metadata.google.internal"
    ]
  }
  ```
  Notes. `allowedHosts` takes hostnames or CIDRs, not URLs or ports. `*.github.com` does not match the apex, so `github.com` is listed separately. For stricter setups, also consider `"allowBypass": false` under `sandbox`, and turning Allow dev tool access off in `/sandbox` (the managed key is `allowDevToolAccess`; that it is honoured in user `settings.json` is **[UNVERIFIED]**: it appears in the changelog and managed-key list, not in the user-settings table). Add `sandbox.userPolicy.filesystem.deniedPaths` with absolute paths to `~/.npmrc` and similar token files while dev tool access stays on.
- `permissions-config.json` example (`copilot.md:61-74`): valid as is.
- Content exclusion (`copilot.md:173-183`): split by level. Organisation or enterprise "Repositories and paths to exclude":
  ```yaml
  "*":
    - "**/.env"
    - "**/.env.*"
    - "**/*.pem"
    - "**/*.key"
    - "**/id_rsa*"
    - "**/.netrc"
    - "**/.npmrc"
    - "**/secrets/**"
  ```
  Repository "Paths to exclude in this repository" (org-owned repos only):
  ```yaml
  - "**/.env"
  - "**/.env.*"
  - "*.pem"
  - "*.key"
  - "id_rsa*"
  - ".netrc"
  - ".npmrc"
  - "/secrets/**"
  ```
  These YAML blocks were not machine-parsed: no YAML parser was available. Both are a single top-level map or list of quoted strings, matching GitHub's examples.
- Content exclusion syntax example (`copilot.md:48-57`): valid for org/enterprise only. Label it so.

## Confirmed

27 claims rechecked and still correct. They include the seven-layer cascade order, the `~/.copilot` file roles, `config.json` holding `trustedFolders`, `COPILOT_HOME` / `--config-dir`, the `permissions-config.json` schema, kinds and literal `:*` matching, `allowed_directories` rules, the deny-precedence quote for `--deny-tool`, session-only flags with URL approvals persisting to `allowedUrls`, `/reset-allowed-tools` clearing saved approvals for the location, the isolated-environment warning quote, `deniedUrls` precedence, `askUser` and `autoUpdate` defaults, the `.claude/settings*.json` cross-tool subset, the macOS keychain default, the firewall "Disabling the firewall…" quote, the self-hosted and Windows firewall incompatibility, the setup-steps 59-minute limit, the Maintain-role view-only rule, the symlink and remote-filesystem limits, and the IDE semantic-info leak.

Could not check:
- `copilot help sandbox` and `--yolo` behaviour empirically (no installed CLI).
- MSRC/CVE feed for the VS Code Copilot extension.
- GitHub changelog entries between 2026-08-30 and 2026-11-10: the RSS feed pages reached back only to 2026-11-10. Those dates were covered with the github/docs commit history and the CLI changelog instead.

## Sources

- https://docs.github.com/en/copilot/reference/copilot-cli-reference/cli-config-dir-reference
- https://docs.github.com/en/copilot/reference/copilot-cli-reference/cli-command-reference
- https://docs.github.com/en/copilot/reference/hooks-reference
- https://docs.github.com/en/copilot/how-tos/copilot-cli/customize-copilot/use-hooks
- https://docs.github.com/en/copilot/how-tos/copilot-cli/customize-copilot/create-custom-agents-for-cli
- https://docs.github.com/en/copilot/how-tos/copilot-cli/use-copilot-cli/allowing-tools
- https://docs.github.com/en/copilot/how-tos/copilot-cli/set-up-copilot-cli/configure-copilot-cli
- https://docs.github.com/en/copilot/how-tos/cloud-and-local-sandboxes/configuring-local-sandbox-settings
- https://docs.github.com/en/copilot/concepts/security-governance-and-network-settings/understanding-local-sandboxing
- https://docs.github.com/en/copilot/concepts/security-governance-and-network-settings/about-cloud-sandboxes
- https://docs.github.com/en/copilot/concepts/security-governance-and-network-settings/content-exclusion (old `/concepts/context/content-exclusion` redirects here)
- https://docs.github.com/en/copilot/how-tos/configure-content-exclusion/exclude-content-from-copilot
- https://docs.github.com/en/copilot/how-tos/copilot-on-github/customize-copilot/customize-the-firewall (old `.../customize-cloud-agent/customize-the-agent-firewall` redirects here)
- https://docs.github.com/en/copilot/reference/copilot-allowlist-reference
- https://docs.github.com/en/copilot/how-tos/copilot-on-github/customize-copilot/customize-cloud-agent/customize-the-agent-environment (old `.../use-copilot-agents/coding-agent/...` redirects here)
- https://github.com/github/copilot-cli/blob/main/changelog.md ; GitHub API `repos/github/copilot-cli/releases`, `repos/github/copilot-cli/security-advisories`
- GitHub API `repos/github/docs/commits` for `cli-config-dir-reference.md` and `content-exclusion.md`; file at commit `063fae90efd54755036a963c076569d5a77ccfc7`
- https://github.blog/changelog/feed/ (pages 1–12)
- https://github.com/microsoft/vscode-docs/blob/main/docs/agents/run/subagents.md ; https://github.com/microsoft/vscode-docs/blob/main/docs/agent-customization/custom-agents.md
