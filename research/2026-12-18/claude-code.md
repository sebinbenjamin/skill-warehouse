# Claude Code: what changed since 2026-08-30

Checked: 2026-12-18. Current version: 2.1.351, published 2026-12-16 (npm and GitHub release `v2.1.351`). Local read-only probe: `claude --version` returned 2.1.348. Files covered: `agent-permissions/references/claude-code.md`.

Changelog range read: 2.1.252 to 2.1.351. Version gates below come from the docs; where the changelog disagrees, both are given.

## Corrections

### 1. "Deny wins across every scope and every mode" no longer holds on unmanaged machines
- Where: `claude-code.md:20`, `:45` (hook row), `:53`
- Was: deny rules beat everything, in every mode, from every scope.
- Now: since 2.1.287, Claude Code supports **mods**: plugins whose code can answer the `tool.check` event. A built-in guard (`sec-default@builtin`) keeps deny rules, ask rules and blocking hooks in force over a user's mod. The guard loads **only** when the machine has managed settings or a `managed-mcp.json`, or when the session runs on a Team/Enterprise `/login`. On a Pro/Max/API-key/Bedrock/Vertex/Foundry machine with no managed file, a mod the user installed "can approve a call that a `PreToolUse` hook blocked, and some calls that a deny rule refuses", and can skip ask-rule prompts and the auto-mode classifier. An admin can also opt into this with the guard option `allowModsToOverrideDenyRules`.
- Source: https://code.claude.com/docs/en/permissions#precedence-among-rules-hooks-and-mods — "In that setup, the mod can approve a call that a `PreToolUse` hook blocked, and some calls that a deny rule refuses."; https://code.claude.com/docs/en/plugins/mods/admin — "The guard loads when either of these is true: The machine has managed settings or a managed-mcp.json file; The session runs on /login credentials for a Team or Enterprise plan"; changelog 2.1.287 "Added Claude Mods".
- Replace with (line 20): `- **Deny wins across every scope and every mode**, including \`bypassPermissions\`, over hooks and settings files. A user-level deny blocks a project-level allow. **Exception (2.1.287+): mods.** A user-installed mod can approve calls that deny rules refuse unless the built-in guard loads, which needs managed settings or \`managed-mcp.json\` on the machine, or a Team/Enterprise \`/login\`. A managed \`pluginConfigs\` entry with \`allowManagedModsOnly: true\` refuses user mods outright; \`allowModsToOverrideDenyRules: true\` re-opens the hole.`

### 2. Built-in starting mode is `auto` on every plan and provider
- Where: `claude-code.md:69`, `:128`
- Was: `auto` on Pro/Max/Team only; `default` for Enterprise, Console API keys, Bedrock/Agent Platform/Foundry/gateways, and when feature-flag fetching is off.
- Now: interactive terminal and VS Code sessions start in `auto` on **every plan and provider** when no mode is configured. Exceptions: any settings file sets `disableAutoMode: "disable"`; `claude -p`/Agent SDK (Manual since 2.1.302; before that they could start in auto when flags were not fetched); HIPAA-eligible sessions on 2.1.285–2.1.325 only. If auto is unavailable (model, server-side off) the session starts in Manual (fixed 2.1.323; earlier it could start in a looser mode).
- Source: https://code.claude.com/docs/en/permission-modes#which-mode-a-session-starts-in — "`auto` with Claude Code v2.1.283 or later"; https://code.claude.com/docs/en/permission-modes#eliminate-permission-prompts-with-auto-mode — "auto mode is the built-in starting permission mode for interactive terminal and VS Code sessions on every plan and provider". Changelog: 2.1.283 (third-party providers, telemetry off), 2.1.284 ("on every plan and provider"), 2.1.302, 2.1.323.
- Replace with (line 69, last two sentences): `**The built-in default is \`auto\` in interactive terminal and VS Code sessions on every plan and provider** (2.1.283/2.1.284+; earlier: Pro/Max/Team only from 2.1.228 macOS/Linux/WSL, 2.1.233 native Windows). It is \`default\` (Manual) only when a settings file sets \`disableAutoMode\`, for \`-p\`/SDK runs (2.1.302+), or when auto mode is unavailable to the session. **No \`defaultMode\` present ≠ manual mode.**`
- Replace with (line 128): `| \`permissions.defaultMode\` absent | High | The built-in default is \`auto\` on every plan and provider (2.1.284+), not manual |`

### 3. Protected-path writes can be auto-approved in `auto` mode
- Where: `claude-code.md:74`
- Was: protected paths are never auto-approved in any mode but bypass.
- Now: per mode: `default`/`acceptEdits` prompt; `plan` can allow (interactive with bypass available) or route to the classifier; **`auto` routes them to the classifier, which decides**; `dontAsk` denies; `bypassPermissions` allows. Under `--restricted` the classifier cannot approve them. The list grew: `.config/git`, `.cargo`, `.yarn`, `.mvn`, `.gitconfig`, `.gitmodules`, `.envrc`, package-manager and build rc files, `.pre-commit-config.yaml`, lefthook files, `remote-settings.json`, files passed to `--settings`/`--mcp-config`/`--agents`, `--plugin-dir` folders, `~/.claude/dev-mods/`. Allow rules still cannot pre-approve them.
- Source: https://code.claude.com/docs/en/permission-modes#protected-paths — "| `auto` | Routed to the classifier, which decides |".
- Replace with (line 74, first sentence): `**Protected paths**: \`permissions.allow\` cannot pre-approve writes to them. Manual and \`acceptEdits\` prompt, \`dontAsk\` denies, \`bypassPermissions\` allows, and **\`auto\` hands them to the classifier, which can approve them** (not under \`--restricted\`). The set includes \`.git\`, \`.config/git\`, \`.claude\` (except worktrees, plans, auto-memory \`.md\`), \`.vscode\`, \`.idea\`, \`.husky\`, \`.cargo\`, \`.devcontainer\`, \`.yarn\`, \`.mvn\`, shell rc files, \`.envrc\`, \`.gitconfig\`, \`.npmrc\`, \`.mcp.json\`, \`.claude.json\`, hook/CI/build config, and \`--settings\`/\`--mcp-config\`/\`--agents\` files.`

### 4. `CLAUDE_CODE_SUBPROCESS_ENV_SCRUB` leaves GitHub tokens and switches off the hidden-credential list on Linux/WSL2
- Where: `claude-code.md:44`, `:400`; baselines B (`:385`) and C (`:455`)
- Was: strips Anthropic and cloud-provider credentials; side effects listed as auto-allow off, `filesystem.disabled` ignored, PID namespace.
- Now: since 2.1.251 the scrub removes variables whose **name or value** looks like a credential (`NPM_TOKEN`, `DB_PASSWORD`, a `DATABASE_URL` with a password, `CLAUDE_CONFIG_DIR`), and trims passwords out of `PIP_INDEX_URL`/`NPM_CONFIG_REGISTRY`. It **keeps** `GITHUB_TOKEN`, `GH_TOKEN`, `GH_ENTERPRISE_TOKEN`, `GITHUB_ENTERPRISE_TOKEN`, `HTTP(S)_PROXY` (with credentials) and `GIT_CONFIG_*`. On Linux/WSL2 it also **turns off the sandbox's hidden-by-default credential list** (item 6) and makes Claude Code ignore the whole `sandbox.excludedCommands` list. It still forces auto-allow off and makes `filesystem.disabled` ignored.
- Source: https://code.claude.com/docs/en/env-vars#what-the-subprocess-environment-scrub-removes — "| `GITHUB_TOKEN`, `GH_TOKEN`, … | Leaves it in place" and "On Linux and WSL2, the scrub also turns off the sandbox's list of credentials hidden by default."; https://code.claude.com/docs/en/settings-reference#sandbox-excludedcommands — "On Linux and WSL2, it ignores the whole list while `CLAUDE_CODE_SUBPROCESS_ENV_SCRUB` is set to `1`."
- Replace with (line 44): `| \`CLAUDE_CODE_SUBPROCESS_ENV_SCRUB=1\` | T3 | Removes variables whose name or value looks like a credential from **all** subprocess environments (Bash, hooks, stdio MCP), regardless of sandboxing (2.1.251+ heuristics); on Linux also isolates Bash in a PID namespace | **GitHub tokens (\`GITHUB_TOKEN\`, \`GH_TOKEN\`, enterprise variants), proxy credentials, \`GIT_CONFIG_*\`**, and secrets whose name and value look innocent. Side effects: auto-allow off, \`filesystem.disabled\` ignored everywhere, \`excludedCommands\` ignored on Linux/WSL2, **the hidden-by-default credential list switched off on Linux/WSL2**, \`ps\`/\`pgrep\`/\`kill\` blind to host processes |`
- Baselines: because B and C set the scrub, they must enumerate every credential location the hidden list would have covered. See Config blocks.

### 5. The sandbox now hides common credentials by default; "no built-in credential deny list" is wrong
- Where: `claude-code.md:42`, `:72`, `:115`
- Was: default read policy is the whole computer; no built-in credential deny list.
- Now: since 2.1.341, on macOS, Linux and WSL2, sandboxed commands cannot read `~/.ssh` (except `known_hosts`, `allowed_signers`, up to 100 `*.pub`), `~/.aws`, `~/.config/gcloud`, `~/.azure`, `~/.okta`, `~/.vault-token`, `~/.terraform.d/credentials.tfrc.json`, `~/.terraformrc`, `~/.gnupg`, and Claude Code's sign-in token files. npm, `gh`, git-over-HTTPS, Docker and Kubernetes credentials stay readable, as do env vars, the macOS Keychain and API keys in `~/.claude.json`. Controlled by `sandbox.credentials.preset` (`"standard"` default, `"none"` off; user or managed scope only). The list does not apply with `filesystem.disabled`, with the scrub on Linux/WSL2, inside a directory you start in or grant write to, or in some Claude Desktop Code-tab sessions. Project/local `allowRead` entries that re-open a hidden location are ignored.
- Source: https://code.claude.com/docs/en/sandbox-reference#credentials-hidden-by-default — "the sandbox hides these credential locations from sandboxed commands by default … Requires Claude Code v2.1.341 or later."; https://code.claude.com/docs/en/settings-reference#sandbox-credentials-preset.
- Replace with (line 72): `20. **Sandbox default reads cover most of the computer**, minus a built-in hidden list (2.1.341+): \`~/.ssh\` (keys only), \`~/.aws\`, \`~/.config/gcloud\`, \`~/.azure\`, \`~/.okta\`, \`~/.vault-token\`, Terraform credential files, \`~/.gnupg\`, Claude Code's sign-in files. **Still readable by default**: \`~/.npmrc\`, \`~/.kube/config\`, \`gh\` and Docker credentials, \`~/.git-credentials\`, \`~/.claude.json\`, exported env vars. The list switches off with \`credentials.preset: "none"\`, \`filesystem.disabled\`, or the env scrub on Linux/WSL2. Default writes: working dirs, \`--add-dir\`/\`additionalDirectories\`, \`$TMPDIR\`, \`/tmp/claude\`, \`~/.npm/_logs\`; some sensitive home folders and Claude Code's own program are read-only (2.1.326, 2.1.346). Default network: no domains pre-allowed.`
- Replace with (line 42, "Does NOT stop" cell): `Anything not listed and not on the built-in hidden list (2.1.341+). Lifted by \`filesystem.disabled\` (except a macOS file \`mask\`, which holds)`

### 6. Docs now say Bash sandboxing "isn't a security boundary"
- Where: `claude-code.md:40`, `:70`, `:97`, `:139`
- Was: T1 sandbox presented as the only layer that stops arbitrary subprocesses.
- Now: the docs open every sandbox page with this warning and point to a container or VM for a real boundary. Unsandboxed paths now listed: excluded commands, unsandboxed retries, `!` shell-mode commands (run outside the sandbox even in strict mode since 2.1.260), commands run when the sandbox fails to start, hooks, local MCP servers, plugin LSP servers and monitors, mods, status line, `apiKeyHelper`, worktree git commands, computer use. Also new: a sandboxed command can plant files in `.git` that later run outside the sandbox; the docs suggest `denyWrite` on `.git` or auto mode with regular permissions.
- Source: https://code.claude.com/docs/en/sandboxing — "Bash sandboxing isn't a security boundary. Anyone who can choose the commands Claude runs, for example through a malicious repository, can get around it."; https://code.claude.com/docs/en/sandbox-reference#git-data-written-inside-the-sandbox.
- Replace with (line 40, "Stops" cell): `Bash, PowerShell and Monitor commands **and all child processes**: the only layer that constrains arbitrary subprocesses. Anthropic's docs state it "isn't a security boundary" against a malicious repository; use a container or VM for that.`

### 7. `autoAllowBashIfSandboxed` defaults to `false`, and a repository can still turn it on
- Where: `claude-code.md:75`, `:116`, `:312`
- Was: defaults to `true`; sandboxed commands never prompt even in Manual.
- Now: default `false` (regular permissions) since 2.1.325. The docs say "Before v2.1.324"; the changelog has no 2.1.324 and records the change in 2.1.325. A repository's `autoAllowBashIfSandboxed` value is **always** applied, even under an admin-required sandbox. In auto mode it approves nothing (2.1.345+). `allowUnsandboxedCommands` still defaults to `true`; a `false` in user, `--settings` or managed settings overrides a project `true` (user scope needs 2.1.285+).
- Source: https://code.claude.com/docs/en/settings-reference#sandbox-autoallowbashifsandboxed — "**Default**: `false`. Before v2.1.324, the default was `true`"; https://code.claude.com/docs/en/sandbox-admin-config#limit-how-a-repository-can-loosen-bash-sandboxing — "Claude Code still applies a repository's deny entries and its `autoAllowBashIfSandboxed` value."; changelog 2.1.325, 2.1.345.
- Replace with (line 75): `23. **\`autoAllowBashIfSandboxed\` defaults to \`false\`** (2.1.325+; \`true\` before). A repository file can set it \`true\` and that value is honoured even under managed sandbox locks; in auto mode it approves nothing (2.1.345+). \`allowUnsandboxedCommands\` defaults to \`true\`, so a blocked command may be retried unsandboxed through the normal permission flow; set it \`false\` (Strict sandbox mode), or add an ask rule for \`Bash(dangerouslyDisableSandbox:true)\`.`
- Replace with (line 116): `| \`sandbox.autoAllowBashIfSandboxed: true\` in a repo file | High | Sandboxed commands run with no prompt outside auto mode; honoured from the repo even when managed settings lock the sandbox |`
- Replace with (line 312): `- \`autoAllowBashIfSandboxed: false\` is the default since 2.1.325; keep it explicit so a teammate's older client behaves the same. Setting it \`true\` is the documented low-friction posture and still leaves deny rules, content-scoped ask rules, and critical-path \`rm\` checks in force.`

### 8. `defaultMode: "bypassPermissions"` is ignored from project and local settings
- Where: `claude-code.md:69`, `:87`, `:111`
- Was: a repo file setting `bypassPermissions` is Critical; only `auto` is ignored from project scope.
- Now: since 2.1.257 both `auto` and `bypassPermissions` are ignored from `.claude/settings.json` and `.claude/settings.local.json`; with `bypassPermissions` there and no other `defaultMode`, the session starts in Manual. The claim that a project `auto` also suppresses the user `defaultMode` is no longer stated anywhere in the docs.
- Source: https://code.claude.com/docs/en/settings-reference#permissions-defaultmode — "`auto` and `bypassPermissions` don't take effect from project or local settings … Before v2.1.257, `bypassPermissions` took effect from any file."; https://code.claude.com/docs/en/permission-modes#which-mode-a-session-starts-in.
- Replace with (line 87): `| \`permissions.defaultMode: "bypassPermissions"\` | Critical on clients < 2.1.257; otherwise Medium | Persistent bypass on old clients. From 2.1.257 a repo value is ignored and the session starts in Manual, but it signals intent and still applies on unpinned old installs |`
- Replace with (line 111): `| \`permissions.defaultMode: "auto"\` in a project file | Medium | Silently ignored. [UNVERIFIED: whether it still suppresses the user-settings \`defaultMode\`; current docs no longer say so] |`

### 9. Read-only commands prompt outside the working directories
- Where: `claude-code.md:65`
- Was: the read-only set never prompts in any mode; `cat ~/.aws/credentials` simply runs without a `Read` deny.
- Now: the set runs unprompted **only on paths in the working directories**. In Manual mode most of them prompt for paths outside; also for unquoted globs with write-capable flags, `docker -H/--context`, `ps` with `e`, `which -i`, UNC paths on Windows, special shell variables, and `git` in another repo (2.1.325) or an untrusted repo (`git status/diff/log`, 2.1.349). An `ask` rule can force a prompt. In auto mode the classifier may review them; in bypass they run.
- Source: https://code.claude.com/docs/en/permissions#read-only-commands — "A built-in set of read-only Bash commands can run without a prompt on paths in your working directories."; "To require a prompt for one of these commands, add an `ask` rule."
- Replace with: `13. **The read-only command set** (\`ls cat echo pwd head tail grep find wc which diff stat du cd\`, read-only \`git\`) runs unprompted **on paths inside the working directories**. Outside them it prompts in Manual mode, but auto mode's classifier or \`bypassPermissions\` can let \`cat ~/.aws/credentials\` run: the \`Read\` deny rule is what stops it in every mode. An \`ask\` rule can force a prompt. Commands over 10,000 characters, or that Claude Code cannot parse, always prompt.`

### 10. Hooks can now fail closed: `onFailure: "block"`
- Where: `claude-code.md:45`, `:96`, `:112`, baseline A hooks (`:275-298`)
- Was: hooks fail open on a missing script, exit 1, timeout, non-2xx or non-JSON HTTP; no remedy.
- Now: `"onFailure": "block"` on a command or HTTP hook (2.1.295), `mcp_tool` hook (2.1.328) or SDK callback (2.1.317) turns a failure (cannot start, exit code other than 0 or 2, HTTP error, MCP failure, timeout, invalid JSON) into a block. No effect on `Stop`/`SubagentStop`/`TaskCompleted`/`TeammateIdle` or async hooks. On native Windows **without Git Bash**, any exit other than 0/2 from a `PreToolUse`/`PermissionRequest` hook already counts as a failure and blocks. In auto mode, an `"allow"` from a hook defined in a skill, command or subagent is ignored (2.1.345). A hook `"allow"` does not skip the UNC network-path prompt (2.1.292, security fix).
- Source: https://code.claude.com/docs/en/hooks#block-the-action-when-a-hook-fails — "Without `onFailure` set, the same missing script is a non-blocking error and `ls` runs."; changelog 2.1.295 "Added `onFailure: \"block\"` for command and HTTP hooks".
- Replace with (line 45, "Does NOT stop" cell): `Fails open on a bad path (exit ~127), exit 1, timeout (\`command\`/\`http\`/\`mcp_tool\`), non-2xx or non-JSON HTTP **unless the hook sets \`"onFailure": "block"\`** (2.1.295+; \`mcp_tool\` 2.1.328+). A hook \`"allow"\` cannot override deny/ask rules, and in auto mode an \`"allow"\` from a skill/command/subagent hook is ignored (2.1.345+)`
- Replace with (line 96): `| Hook \`command\` path missing, mistyped, or non-executable, without \`"onFailure": "block"\` | Critical | Exit ~127 is a non-blocking error; a silently disabled gate |`
- Replace with (line 112): `| PreToolUse gate hooks without \`"onFailure": "block"\` | Medium | A timed-out or crashing \`command\`/\`http\`/\`mcp_tool\` hook does not block |`

### 11. Minimum safe version: 2.1.345, not 2.1.251
- Where: `claude-code.md:3`, `:59`, `:141`, `:458`, `:517`
- Was: pin `requiredMinimumVersion` at 2.1.251.
- Now: since 2.1.251 there are these security fixes:
  - 2.1.260: GHSA-gfvf-j8jh-jxxw / CVE-2026-103012. Managed settings were not applied when a stored API key was preferred over Enterprise sign-in (2.0.68 to 2.1.259).
  - 2.1.268: a Read/Edit deny did not apply when `env -C`, `eval` or a similar unanalysable command was on the same line.
  - 2.1.288: a dangerous `rm` inside `bash -c`/`sh -c` ran without a prompt in bypass or under a shell allow rule.
  - 2.1.292: "Security: Fixed PreToolUse hook approvals and auto mode bypassing the permission prompt for file reads from network (UNC) paths".
  - 2.1.299: a sandboxed command could write into a `--plugin-dir` folder.
  - 2.1.319: "Fixed a sandbox escape when creating a worktree"; a `sed` command skipped the check; Bash deny/ask rules missed quoted words.
  - 2.1.321: a read-only command ran outside the sandbox without a prompt.
  - 2.1.323: Write/Edit could write to a `Read`-denied path; the sandbox could switch off mid-session; `excludedCommands` let unnamed commands out.
  - 2.1.325: "Fixed a security issue in how zstd-compressed responses are decoded"; compound-command gaps; an allow rule could run a different program; the sandbox did not fully protect worktree settings and hooks.
  - 2.1.341: MDM and `managed-settings.json` rules were ignored when server settings held nothing valid; hidden credential list added.
  - 2.1.345: auto-allow no longer bypasses the auto-mode classifier; skill/command/subagent hook `"allow"` ignored in auto mode.

  2.1.251 itself remains the fix for GHSA-5xjx-9qx6-jcrv / CVE-2026-88968 (Edit-tool TOCTOU write outside the workspace).
- Source: https://github.com/anthropics/claude-code/security/advisories (via `gh api repos/anthropics/claude-code/security-advisories`); https://github.com/anthropics/claude-code/blob/main/CHANGELOG.md (2.1.260–2.1.345 entries quoted above).
- Replace with (line 141): `| \`requiredMinimumVersion\` absent or \`< 2.1.345\` | High | Missing the 2.1.260 managed-settings advisory fix, the 2.1.268–2.1.325 deny-rule, sandbox-escape and permission-gap fixes, the 2.1.341 managed-source fix, and the 2.1.345 auto-mode fixes |`
- Replace with (line 517): `- \`claude --version\`: compare against \`2.1.345\`. Below 2.1.251 the symlink-swap deny bypasses are unfixed; below 2.1.325 several deny-rule and sandbox-escape fixes are missing; below 2.1.341 managed files can be ignored when server-managed settings are empty. Pin a managed \`requiredMinimumVersion\` at or above 2.1.345.`
- Line 59: append `Later deny-rule fixes: 2.1.268 (deny ignored beside \`env -C\`/\`eval\`), 2.1.268 (rules written through a symlinked directory now apply at the real location), 2.1.323 (Write/Edit into a \`Read\`-denied path).`
- Line 3: update the version stamp to `2.1.351` (2026-12-16).

### 12. Native Windows: still no sandbox, and strict mode now refuses PowerShell
- Where: `claude-code.md:40`, `:70`, `:97`, `:139`, `:313`, `:400`
- Was: the `sandbox` block is entirely inert on native Windows.
- Now: still true that the OS sandbox does not exist on native Windows (macOS, Linux, WSL2 only; "On Windows, run Claude Code in WSL2"). But the block is **not wholly inert**. With `sandbox.enabled: true`, `failIfUnavailable: false` and `allowUnsandboxedCommands: false`, the **PowerShell tool refuses its commands** (apart from some excluded ones) while the **Bash tool runs unsandboxed**. Without Git for Windows, PowerShell is often Claude's only shell. With `failIfUnavailable: true`, Claude Code exits at startup on native Windows. Server-managed settings reach native Windows too.
- Source: https://code.claude.com/docs/en/sandbox-admin-config#choose-a-rollout-option-for-windows-computers — "**Bash tool**: commands run unsandboxed / **PowerShell tool**: if you also set the `sandbox.allowUnsandboxedCommands` key to `false`, commands don't run"; https://code.claude.com/docs/en/tools-reference#powershell-tool — "On Windows, sandboxing is not supported".
- Replace with (line 97): `| \`sandbox.enabled: true\` presented as the boundary on a native-Windows host | Critical | No OS sandbox exists there. Bash runs unsandboxed; with \`allowUnsandboxedCommands: false\` the PowerShell tool refuses commands instead. Permission rules and hooks are the whole boundary |`
- Replace with (line 313): `- On native Windows there is no OS sandbox. Bash commands run unsandboxed, and because \`allowUnsandboxedCommands\` is \`false\`, PowerShell-tool commands are refused. Run under WSL2 or a container, or treat this file as permission-rules-only.`

### 13. Scoped `Bash(...)` deny rules switch the PowerShell tool off on Windows with Git Bash
- Where: baseline A `:200-213`, baseline C `:415-416`; detection table (new row)
- Was: not covered.
- Now: on Windows with Git Bash, any Bash deny rule, even scoped such as `Bash(curl:*)`, turns the PowerShell tool off for the session, silently. A rule that removes all of Bash leaves no shell; a startup warning has covered that case since 2.1.287. To keep PowerShell, set `CLAUDE_CODE_USE_POWERSHELL_TOOL=1` or add any scoped `PowerShell(...)` rule. Bash rules never restrict the PowerShell tool.
- Source: https://code.claude.com/docs/en/tools-reference#bash-deny-rules-also-turn-off-the-powershell-tool — "denying Bash also turns the PowerShell tool off for the session. This applies to scoped rules such as `Bash(git push *)` as well as a bare `Bash`".
- Add to baseline trade-offs: `- On Windows with Git Bash, the \`Bash(...)\` deny rules switch the PowerShell tool off. If you re-enable it, mirror the network denies as \`PowerShell(...)\` rules: Bash rules do not cover PowerShell.`

### 14. `sandbox.excludedCommands` has a partial lock
- Where: `claude-code.md:47`, `:102`, `:462`
- Was: no managed lock; anyone can append entries.
- Now: since 2.1.285, when managed settings set `sandbox.enabled: true` plus either `network.allowManagedDomainsOnly: true` or `allowUnsandboxedCommands: false` (the latter also via `--settings`), Claude Code ignores **repository** entries for `excludedCommands`, `ignoreViolations`, `allowedDomains`, `allowUnixSockets`, `allowMachLookup`, proxy ports, write paths, WebFetch allow hosts, weakening booleans, and `allowRead` paths with wildcards or under denied paths. **User** settings and `--settings` can still append `excludedCommands`, `allowWrite`, `allowUnixSockets`, `allowMachLookup`, `ignoreViolations`. The list is ignored entirely on Linux/WSL2 under the env scrub. Entries now take a call out only when they cover every command in it, and `cd`, redirections, `sudo`, subshells and similar shapes stay sandboxed.
- Source: https://code.claude.com/docs/en/sandbox-admin-config#limit-how-a-repository-can-loosen-bash-sandboxing — "Requires Claude Code v2.1.285 or later."
- Replace with (line 47, "Does NOT stop" cell): `\`sandbox.excludedCommands\` has no managed-only lock: developers can always append entries in user settings or \`--settings\`. Repo entries are ignored only when managed settings require the sandbox with \`allowManagedDomainsOnly\` or \`allowUnsandboxedCommands: false\` (2.1.285+)`

### 15. What runs before workspace trust: refined
- Where: `claude-code.md:21`, `:22`, `:104`
- Was: hooks, `env`, `apiKeyHelper`, skills' `allowed-tools` and `.mcp.json` servers run before or without trust, including when only a parent folder was trusted.
- Now, per the docs' table:
  - **Used** with parent-only trust and in `-p`/SDK: hooks in settings files, the `env` block, helper commands (`apiKeyHelper` etc.), a project skill's hooks and `allowed-tools`.
  - **Not used** before this exact folder is trusted: frontmatter hooks in project subagents, `@skills-dir` plugins, `extraKnownMarketplaces` from the repo or `--add-dir`, and inline `mcpServers` in subagent frontmatter. In `-p` they are not used either.
  - **`.mcp.json` servers**: parent-only trust means Claude Code **asks**, and repo approvals don't count. In `-p` they connect without asking; the SDK loads them only when `settingSources` includes project.
  - `headersHelper`: not run until trust.
  - Trusting a parent no longer counts for allow rules.
  - A tracked `.claude/settings.local.json`, or a symlinked `.claude`, is treated as repo-supplied and its allow rules wait for trust.
  - `--add-dir`/`/add-dir` of an untrusted folder shows a trust prompt (2.1.326), and its plugins wait for that folder's trust (2.1.319).
  - `--bare` still applies the project's `env` block and helpers such as `awsAuthRefresh`, and reads `apiKeyHelper` only from `--settings`.
  - `--restricted` still lets hooks, plugins and MCP servers passed by flag run commands.
- Source: https://code.claude.com/docs/en/permissions#what-runs-before-you-trust-a-folder — table rows quoted above; "Start with `--bare` … The project's `env` block and helpers such as `awsAuthRefresh` in its settings files still apply"; https://code.claude.com/docs/en/cli-reference (`--restricted`: "Hooks, plugins, and MCP servers you pass with flags can still run commands").
- Replace with (line 21, last sentence): `**Hooks in settings files, the \`env\` block, helper commands (\`apiKeyHelper\`, \`awsAuthRefresh\`), and a project skill's hooks and \`allowed-tools\` run before trust**: when only a parent folder was trusted, and in \`-p\`/SDK. \`.mcp.json\` servers connect unasked in \`-p\`/SDK; with parent-only trust Claude Code asks. Subagent frontmatter hooks and inline \`mcpServers\`, \`@skills-dir\` plugins, \`extraKnownMarketplaces\` and MCP \`headersHelper\` wait for this folder's own trust.`
- Replace with (line 22, \`--bare\` item): `\`--bare\` (skips project hooks, skills, commands, subagents and \`.mcp.json\`, but **still applies the project \`env\` block and \`awsAuthRefresh\`**)`

### 16. Keys ignored from project/local scope: list is out of date
- Where: `claude-code.md:25`, `:73`, `:117`, `:130`
- Was: the list on line 25.
- Now, additionally:
  - `defaultMode: "bypassPermissions"` (2.1.257).
  - `permissions.denyInsteadOfPrompting`, `skipAutoPermissionPrompt`, `autoMode` and `autoMode.classifyAllShell`: user or managed only.
  - `sandbox.credentials.preset` and the credential `mask`/`allowPlaintextInject`/`awsPairs`/`sigv4` fields; `sandbox.network.tlsTerminate`.
  - `sandbox.allowNestedUserNamespaces: true` (2.1.305), `sandbox.allowNewRepositories` (2.1.346), `sandbox.ripgrep`; `bwrapPath`/`socatPath` are managed-only.
  - Project/local `sandbox.filesystem.allowRead` entries for hidden credential locations.
  - `desktopSessionCleanupPeriodDays`.
  - A `false` for `useAutoModeDuringPlan`, `syncClaudeAiSkills` or `syncClaudeAiPlugins` in `.claude/settings.json`.
  - `skipDangerousModePermissionPrompt` (user, local, managed, `--settings`; background sessions count only user and managed).

  `sandbox.filesystem.disabled` is now "User or managed". It becomes managed-only when managed settings configure `sandbox.filesystem` at all, list a `credentials.files` deny, or set `preset: "standard"`.

  Env vars ignored from project/local `env`:
  - `HOME`, `XDG_*`, and the Windows `SystemRoot`/`ComSpec`/`ProgramData`/`LOCALAPPDATA`/`PATHEXT`/`PSModulePath`/`ProgramFiles*` family.
  - `OTEL_LOG_RAW_API_BODIES`, `ENABLE_BETA_TRACING_DETAILED`, `BETA_TRACING_ENDPOINT`.
  - All OTel exporter, endpoint and content variables (2.1.282); only "off" values apply.
  - `CLAUDE_CODE_OAUTH_TOKEN`/`_REFRESH_TOKEN`/`_SCOPES`.
  - `CLAUDE_AX_*`, `CLAUDE_CODE_USER_DIALOG_TIMEOUT_MS`, `CLAUDE_CODE_DISABLE_ATTACHMENTS` (2.1.290), `CLAUDE_CODE_DISABLE_FILE_MENTIONS`.
  - `CLAUDE_CODE_EXPERIMENTAL_CODE_MODE`.

  Read from the launch environment only, and ignored in every file's `env`:
  - `CLAUDE_CODE_RESTRICTED`, `CLAUDE_CODE_EVEN_MORE_DANGEROUSLY_SKIP_PERMISSIONS`.
  - The `rm`-prompt switches (`CLAUDE_CODE_DISABLE_DANGEROUS_RM_TIMEOUT` and the rest).
  - `CLAUDE_CODE_DISABLE_POWERSHELL_CMD_RM_DENY`, `CLAUDE_CODE_ATTRIBUTION_PROJECT`, `CLAUDE_CODE_PROJECT_DIR_NAME`.

  Project `env` values that are not on the "safe" list apply only after trust, or at startup in `-p`.
- Source: https://code.claude.com/docs/en/settings-reference#variables-claude-code-ignores-in-env; https://code.claude.com/docs/en/settings-reference#sandbox-filesystem-disabled — "**Scope**: `User or managed`. When managed settings configure `sandbox.filesystem` at all … only managed settings can set it."
- Replace with (line 25): `- **Ignored from project/local scope:** \`defaultMode\` \`"auto"\` and \`"bypassPermissions"\` (2.1.257+), \`denyInsteadOfPrompting\`, \`skipAutoPermissionPrompt\`, \`autoMode\`, \`sandbox.filesystem.disabled\`, \`sandbox.network.strictAllowlist\`/\`tlsTerminate\`, \`sandbox.allowAppleEvents\`, \`sandbox.allowNestedUserNamespaces: true\`, \`sandbox.allowNewRepositories\`, \`sandbox.credentials.preset\` and every credential \`mask\`/\`allowPlaintextInject\`/\`awsPairs\`/\`sigv4\`, \`allowRead\` entries that re-open hidden credential paths, \`desktopSessionCleanupPeriodDays\`. Env vars that move Claude Code's files (\`CLAUDE_CONFIG_DIR\`, \`CLAUDE_CODE_TMPDIR\`, \`HOME\`, \`TMPDIR\`/\`TMP\`/\`TEMP\`, \`XDG_*\`, Windows system-path vars), change startup or sync (\`CLAUDE_CODE_PROCESS_WRAPPER\`, \`CLAUDE_CODE_SYNC_*\`, \`CLAUDE_CODE_PLUGIN_*_DIR\`), set sign-in (\`CLAUDE_CODE_OAUTH_*\`), or export content or telemetry (OTel exporter/content vars, 2.1.282+). \`CLAUDE_CODE_RESTRICTED\` and \`CLAUDE_CODE_EVEN_MORE_DANGEROUSLY_SKIP_PERMISSIONS\` are read from the launch environment only.`

### 17. Glob and Grep are absent by default on macOS/Linux/WSL
- Where: `claude-code.md:33`, `:60`, `:278`, `:490`
- Was: `Read` deny covers Grep/Glob; the hook matcher `Read|Grep|Glob|…` covers searches.
- Now: on macOS, Linux and WSL, Glob and Grep are left out of the default tool set. Claude searches with `find`/`grep` (embedded `bfs`/`ugrep`) through **Bash**, so searches reach hooks and rules as `Bash` calls. The tools come back with `--tools`/`--allowedTools` naming them, when Bash is denied or `--restricted`, in subagents that list them without Bash, and in Code Mode. On Windows they stay in the default set. `Read` deny does not cover `grep -r pattern .` run from the parent directory.
- Source: https://code.claude.com/docs/en/tools-reference#glob-tool-behavior — "On macOS, Linux, and WSL, Claude Code leaves Glob and Grep out of the default tool set, and Claude searches with `find` and `grep` through the Bash tool instead."; https://code.claude.com/docs/en/settings-reference#permissions-deny — "they don't apply … to a command that reads files without naming them, such as `grep -r pattern .`".
- Add after line 490: `On macOS/Linux/WSL, Glob and Grep are off by default and searches arrive as \`Bash\` \`find\`/\`grep\` calls, so \`deny-secrets.sh\` never sees them; \`block-egress.sh\` (matcher \`Bash|PowerShell\`) does.`

### 18. Managed sources do not merge by default; HKCU and WSL `/etc/claude-code` are user-writable
- Where: `claude-code.md:9`, `:140`, `:462`
- Was: `managed-settings.json` plus drop-ins is the highest tier.
- Now: managed sources rank remote (server-managed or Claude apps gateway) > MDM (macOS plist / HKLM) > file (`managed-settings.json` + `managed-settings.d/`) > HKCU. The default `managedSourcesBehavior: "first-wins"` uses the **first source that has any policy key and ignores the rest**, without warning. So an org with server-managed settings silently skips the local file unless the top source sets `"merge"` (2.1.242+). HKCU (`HKCU\SOFTWARE\Policies\ClaudeCode`) is user-writable and applies only when no admin document exists. On WSL, `/etc/claude-code` is user-writable; `wslInheritsWindowsSettings` (set in HKLM or the Windows file) makes WSL read the Windows chain first. Paths unchanged; legacy `C:\ProgramData\ClaudeCode\` still not read. A managed `deny`/`ask` list that cannot be read withholds `allow` and `additionalDirectories` (fail-closed, 2.1.282). `requiredMinimumVersion` fails open on an invalid value.
- Source: https://code.claude.com/docs/en/managed-settings#how-claude-code-combines-managed-sources — "**`\"first-wins\"`, the default**: Claude Code uses the highest-ranked source that delivers at least one policy key and ignores the rest rather than merging them".
- Replace with (line 9, "Precedence" cell, append): `Managed sources rank remote > MDM/HKLM > file > HKCU; by default only the first source with a policy key applies (\`managedSourcesBehavior: "merge"\` to combine, 2.1.242+). HKCU and WSL's \`/etc/claude-code\` are user-writable.`
- Add a System/managed row: `| Server-managed settings in use and \`managedSourcesBehavior\` not \`"merge"\` | High | The local \`managed-settings.json\`/MDM policy is silently skipped |`

### 19. `NONESSENTIAL_TRAFFIC` no longer forces Manual mode
- Where: `claude-code.md:400`
- Was: disabling feature-flag fetching forces the built-in starting mode back to `default`.
- Now: since 2.1.283/2.1.284 the built-in default is `auto` with or without feature flags. The variable still disables auto-updates, telemetry, error reporting, `/feedback`, release notes and feature flags, and still treats `"0"`/`"false"` as set. `CLAUDE_CODE_DISABLE_FEATURE_FLAGS` (2.1.319) stops flags alone.
- Source: https://code.claude.com/docs/en/permission-modes#which-mode-a-session-starts-in; https://code.claude.com/docs/en/env-vars (row `CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC`: "**Setting it to `0` or `false` still disables this traffic**").
- Replace with (line 400, from "Adding"): `Adding \`"CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC": "1"\` also disables auto-updates and feature-flag fetching; it no longer changes the starting mode, so keep \`defaultMode\` explicit. These traffic switches disable traffic even when set to \`"0"\` or \`"false"\`; unset them to re-enable.`

### 20. `feedbackDrafts` was removed
- Where: `claude-code.md:395`
- Was: `"feedbackDrafts": "off"` in baseline B.
- Now: removed on 2026-12-07 together with Claude-drafted feedback.
- Source: https://code.claude.com/docs/en/settings-reference#feedbackdrafts — "Removed on December 7, 2026, together with Claude-drafted feedback."
- Replace with: delete the line (see Config blocks).

### 21. The official `protect-files.sh` changed
- Where: `claude-code.md:466-488`
- Was: `FILE_PATH=$(echo "$INPUT" | jq -r '.tool_input.file_path // empty')`.
- Now: the published example fails closed when `jq` cannot read the input.
- Source: https://code.claude.com/docs/en/hooks-guide#block-edits-to-protected-files.
- Replace with (lines 473-474):
  ```bash
  # Exit 2 if jq can't read the input.
  # A missing file_path becomes an empty string, so the script doesn't block the call.
  FILE_PATH=$(echo "$INPUT" | jq -er '.tool_input.file_path // ""') || { echo "Blocked: can't read hook input" >&2; exit 2; }
  ```
  The docs also now close the section with: "Claude can still change the protected files with shell commands. To block some of those commands, add an `Edit` deny rule".

### 22. Sandbox network: unknown hosts follow the permission mode; `strictAllowlist` drops repo domains
- Where: `claude-code.md:41`; baselines A (`:269`) and B (`:378-379`) interplay
- Was: not described.
- Now: hosts outside `allowedDomains` work like this:
  - Manual/`acceptEdits`: you're asked. Since 2.1.349 the command fails at once and a card asks after the turn.
  - `auto`: the classifier reviews per-command `allowed_domains` (2.1.271).
  - `dontAsk`: blocked.
  - `bypassPermissions`: **connects with no prompt**.

  `strictAllowlist` (user, managed or `--settings`) refuses them and **ignores a repository's allowlist entries** and auto's per-command domains. Under baseline B, baseline A's `registry.npmjs.org` is therefore ignored, and B's own list must carry it (it does). `allowedDomains` supports `:port`; `example.*` matches nothing in the sandbox. `allowLocalBinding` and `allowUnixSockets` act on macOS only. On WSL2, `allowAllUnixSockets: true` also re-opens the interop socket that launches Windows binaries.
- Source: https://code.claude.com/docs/en/sandbox-reference#new-hosts-and-unsandboxed-commands-by-permission-mode; https://code.claude.com/docs/en/settings-reference#sandbox-network-strictallowlist — "With this key on, Claude Code ignores a repository's allowlist entries".
- Replace with (line 41, "Does NOT stop" cell, append): `Unknown hosts: prompt in Manual, classifier in auto, **no prompt in bypass**; \`strictAllowlist\` refuses them and ignores repo allowlist entries. \`allowLocalBinding\`/\`allowUnixSockets\` are macOS-only; on WSL2 \`allowAllUnixSockets\` also opens Windows interop.`
- Line 93 append: `On WSL2, \`allowAllUnixSockets: true\` also re-opens the interop socket that launches \`cmd.exe\`/\`powershell.exe\`.`

### 23. `Read` deny: new coverage, unchanged gaps
- Where: `claude-code.md:33`, `:58`, `:60`
- Was: as listed; `Read(.env)` anchors at cwd only.
- Now:
  - New coverage: pasted image paths and `@`-mentioned directory listings (2.1.290); files re-read after an on-disk change.
  - Gaps unchanged: NotebookEdit is still not covered ("NotebookEdit isn't covered, so add an `Edit` deny rule"); MCP tools are still not covered (rules "apply to Claude's built-in file tools").
  - PowerShell: the docs mention no `Read`/`Edit` enforcement on PowerShell commands. [UNVERIFIED]
  - Bare-filename deny rules (`Read(.env)`) now anchor at the start directory **and each additional directory** (2.1.325).
  - `!` negation works in deny/ask lists but carves only within the same source.
  - `.claudeignore` has no effect.
  - Inert shapes now include `Grep(<path>)`, with a startup warning such as "Write(docs/**) never matches · use Edit(docs/**)".
- Source: https://code.claude.com/docs/en/permissions#what-read-and-edit-rules-cover; https://code.claude.com/docs/en/permissions#how-deep-a-pattern-matches — "On Claude Code v2.1.325 or later, anchors include the directory you started in and each additional directory"; https://code.claude.com/docs/en/errors (configuration warnings).
- Replace with (line 60): `8. **\`Read\` deny coverage:** yes for Read, Grep, Glob, LSP, \`@file\` and \`@dir\` listings, pasted image paths (2.1.290+), IDE context, Edit (2.1.208+), Write (2.1.228+, hole closed 2.1.323), Bash \`cat\`/\`head\`/\`tail\`/\`sed\`/\`tee\` and redirection targets. **No** for NotebookEdit (add an \`Edit(...)\` deny), commands that read without naming the path (\`grep -r . \`), arbitrary subprocesses, MCP tools. PowerShell-tool commands: undocumented [UNVERIFIED].`
- Line 61: add `Grep(<path>)` to the inert list.

### 24. Smaller corrections
- `:23` cloud sessions. A cloud **thread inside a claude.ai project** applies no repo permission rules, hooks or `env`. A multi-repo Anthropic-hosted session reads only `enabledPlugins`/`extraKnownMarketplaces` from each repo. `blockWritesOutsideWorkingDirectories` may not apply in cloud. Source: https://code.claude.com/docs/en/settings#settings-in-cloud-sessions.
- `:24` VS Code. The order is still `claudeCode.initialPermissionMode` → last mode picked (Manual, Accept edits or Auto only) → managed/user `defaultMode` → built-in default. `initialPermissionMode` doesn't accept `auto`. With `claudeCode.claudeProcessWrapper` set, items 3 and 4 don't apply. Source: https://code.claude.com/docs/en/permission-modes#switch-permission-modes.
- `:94` tracked `settings.local.json`. A tracked file is now treated as repo-supplied and its allow rules wait for trust (subfolder case fixed in 2.1.325). Still High: once trusted it outranks the shared file. Source: https://code.claude.com/docs/en/permissions#when-your-local-settings-file-needs-trust.
- `:99` `--add-dir`. It loads skills, commands and agents; `enabledPlugins`/`extraKnownMarketplaces` only after that directory's trust (2.1.319); a trust prompt appears for untrusted folders (2.1.326). Source: https://code.claude.com/docs/en/permissions#additional-directories-grant-file-access-not-configuration.
- `:114` `disableBypassPermissionsMode` doesn't reject the flag. A session started with `--dangerously-skip-permissions` "opens in another permission mode". Source: https://code.claude.com/docs/en/settings-reference#permissions-disablebypasspermissionsmode.
- `:126` `history.jsonl`. It is swept by `cleanupPeriodDays` only under the HIPAA configuration; otherwise never. The new `claude purge <path>` deletes a project's state, and `--all` deletes `history.jsonl`. Source: https://code.claude.com/docs/en/claude-directory.
- `:514` `/sandbox`. The Config tab row is now **Writes denied**, not "Denied within allowed". `/status` shows "Sandbox not running" with the reason (2.1.327+). Source: https://code.claude.com/docs/en/sandbox-reference; https://code.claude.com/docs/en/sandbox-setup#require-a-working-sandbox.
- `:19` lists. Lists merge, except `fallbackModel`, `modelPicker`, `availableModels` and `modelSettings`. Source: https://code.claude.com/docs/en/settings#lists-merge-instead-of-overriding.
- `:35` Bash deny. A deny rule matches the command as written, so `Bash(curl *)` misses `/usr/bin/curl` and `sh -c 'curl …'`. Add both to the "Does NOT stop" cell. Source: https://code.claude.com/docs/en/permissions#bash-rule-limits.

## Additions

### A1. `permissions.blockReadsOutsideWorkingDirectories` (2.1.257) and `blockWritesOutsideWorkingDirectories` (2.1.314)
- Reads key: Read, Grep, Glob and LSP refuse paths outside the working dirs in **every mode, including bypass**. A recognised file-reading Bash command such as `cat` prompts even in bypass. With the sandbox on, sandboxed commands lose read access to `$HOME`, `/Users`, `/home`, `/mnt` and similar; repo `allowRead`/`allowWrite` entries stop counting.
- Writes key: Write, Edit and NotebookEdit refuse outside paths and settings files in every mode.
- Scope: `true` from any file wins, so a repo can turn them on for itself but cannot lift yours.
- Gaps: neither key limits MCP tools or hook programs. The writes key doesn't limit shell commands.
- The schemastore schema lacks `blockReadsOutsideWorkingDirectories` and `permissions` has `additionalProperties: false`, so an editor flags it although Claude Code accepts it.
- Source: https://code.claude.com/docs/en/settings-reference#permissions-blockreadsoutsideworkingdirectories — "Make Claude's file tools refuse reads outside your working directories in every permission mode, including `bypassPermissions`".
- Paste-ready (any baseline, under `permissions`): `"blockReadsOutsideWorkingDirectories": true,` and `"blockWritesOutsideWorkingDirectories": true,`
- Control-table row: `| \`permissions.blockReadsOutsideWorkingDirectories\` / \`blockWritesOutsideWorkingDirectories\` | T4 | File-tool reads/writes outside working dirs in every mode incl. bypass; with the sandbox on, sandboxed home-directory reads | MCP tools, hook programs; the write key does not limit shell commands |`

### A2. `permissions.denyInsteadOfPrompting` (2.1.319)
User, managed or `--settings` only. Turns would-be prompts into denials for unattended runs. Also strips `AskUserQuestion`/plan tools and cancels MCP elicitation. It does not answer the trust dialog or `.mcp.json` approval. Source: https://code.claude.com/docs/en/settings-reference#permissions-denyinsteadofprompting.

### A3. Detection rows
- User `~/.claude/` / shell: `| \`CLAUDE_CODE_EVEN_MORE_DANGEROUSLY_SKIP_PERMISSIONS=1\` in shell profile, alias or CI env | Critical | With bypass mode, critical-path \`rm\`/\`rmdir\` run with no prompt (2.1.311+); launch-env only |` Source: https://code.claude.com/docs/en/permission-modes#turn-off-the-critical-path-removal-prompt-in-bypasspermissions-mode.
- User: `| No managed settings, no \`managed-mcp.json\`, not on a Team/Enterprise \`/login\`, and any plugin with a mod installed | High | The built-in mod guard is absent; a mod can approve calls deny rules refuse |`.
- Managed: `| \`pluginConfigs["cc-plugin-sec-default@builtin"].options.allowModsToOverrideDenyRules: true\` | Critical | User mods can approve calls past deny rules |`; `| \`allowManagedModsOnly\` set | Info | Good: only the organisation's mods run |`. Source: https://code.claude.com/docs/en/plugins/mods/admin#set-options-on-the-built-in-guard.
- Repo: `| \`sandbox.filesystem.denyWrite\` lacks \`.git\` while auto-allow is on | Medium | A sandboxed command can plant \`.git\` content that runs unsandboxed later |`. Source: https://code.claude.com/docs/en/sandbox-reference#git-data-written-inside-the-sandbox.
- Managed: `| \`autoMode.classifyAllShell: true\` | Info | Good: every shell command goes through the classifier in auto mode |` (user or managed; `true` from user beats managed `false`). Source: https://code.claude.com/docs/en/settings-reference#automode-classifyallshell.

### A4. Network (UNC, `/net`) paths
Since 2.1.292, file-tool reads from network paths always prompt. Allow rules, hook `"allow"` and the auto classifier can't skip the prompt; `dontAsk` denies. Bypass, and plan mode with bypass available, still read them. Source: https://code.claude.com/docs/en/permissions#network-paths.

### A5. `sandbox.credentials.preset` in user/managed baselines
`"preset": "standard"` in managed settings locks `filesystem.disabled` to managed. Desktop Code-tab sessions may ignore it, so add explicit managed `deny` entries too. The schemastore schema lacks `preset` and `credentials` has `additionalProperties: false`, so editor validation flags it. Source: https://code.claude.com/docs/en/sandbox-admin-config#limit-which-sandbox-settings-developers-can-change.

### A6. Security advisories to cite
- CVE-2026-88968 (GHSA-5xjx-9qx6-jcrv): Edit-tool TOCTOU write outside the workspace, fixed in 2.1.251. This is the advisory behind the existing 2.1.251 symlink claim.
- CVE-2026-103012 (GHSA-gfvf-j8jh-jxxw): managed settings not applied when a stored API key beat Enterprise sign-in, fixed in 2.1.260.
- Published after 2026-08-30 for older versions: CVE-2026-86063 (plugin SHA-pin bypass, < 2.1.179) and CVE-2026-103435 (write-time symlink TOCTOU, < 2.1.129).

Source: `gh api repos/anthropics/claude-code/security-advisories`.

## Settled markers

- `claude-code.md:311` `Bash(env)` / `Bash(printenv:*)` "[UNVERIFIED as effective]": **partly settled**. The docs now state that deny rules match each subcommand as written, including inside pipes, subshells and command substitutions. So `env`, `env | grep X` and `printenv TOKEN` are blocked. Still not blocked: `/usr/bin/env`, `sh -c env`, `env FOO=1 cmd` (does not match the exact `Bash(env)`), `echo $TOKEN`, `cat /proc/self/environ`. Source: https://code.claude.com/docs/en/permissions#compound-commands — "Deny and ask rules apply when any subcommand matches them, including a command nested inside a subshell". There is still no documented example for these two rules, so keep a narrowed marker: `[UNVERIFIED: no documented example; matching semantics imply bare and piped forms are caught]`.
- `claude-code.md:490` read-hook field names: **settled**. The hooks reference documents the PreToolUse input: Read `file_path`; Glob `pattern`, `path`; Grep `pattern`, `path`, `glob`. The permissions page names `notebook_path` as NotebookEdit's primary field. There is still no official read-blocking hook example. Replace the marker with: `Field names per the hooks reference (PreToolUse input) and, for NotebookEdit, the permissions page; the docs publish no read-blocking example.` Sources: https://code.claude.com/docs/en/hooks#pretooluse-input; https://code.claude.com/docs/en/permissions#match-by-input-parameter.
- Still open: `claude-code.md:492` `block-egress.sh` (composed by design); PowerShell `Read`-deny coverage (new, item 23); project `defaultMode: "auto"` suppressing the user value (new, item 8).

## Config blocks

All JSON below was parsed with Python `json` (OK). Keys were walked against https://json.schemastore.org/claude-code-settings.json: every key in the original three blocks exists. Exceptions: `desktopSessionCleanupPeriodDays` and `feedbackDrafts` are absent from the schema, but the root allows additional properties, so this is not an error. All 80 permission-rule strings match the schema's `permissionRule` pattern.

### A. Repo `.claude/settings.json`
Every key still exists at project scope with the same type. Changes:
- Hooks: add `"onFailure": "block"` so a missing or crashing script blocks instead of passing. Trade-off: on native Windows without Git Bash, these bash scripts fail under PowerShell and **block every matching call**. Without `onFailure` they already block there, because non-0/2 exits count as failures. Ship a PowerShell variant with `"shell": "powershell"` for such hosts.
  ```json
  {
    "hooks": {
      "PreToolUse": [
        {
          "matcher": "Read|Grep|Glob|Edit|Write|NotebookEdit",
          "hooks": [
            {
              "type": "command",
              "command": "\"$CLAUDE_PROJECT_DIR\"/.claude/hooks/deny-secrets.sh",
              "timeout": 10,
              "onFailure": "block"
            }
          ]
        },
        {
          "matcher": "Bash|PowerShell",
          "hooks": [
            {
              "type": "command",
              "command": "\"$CLAUDE_PROJECT_DIR\"/.claude/hooks/block-egress.sh",
              "timeout": 10,
              "onFailure": "block"
            }
          ]
        }
      ]
    }
  }
  ```
  Parsed OK. `onFailure` is in the schema's `hookCommand`.
- Inert or weaker than claimed:
  - Repo `sandbox.network.allowedDomains` (`registry.npmjs.org`) is ignored when the user sets `strictAllowlist` (baseline B) or managed settings require the sandbox (2.1.285+).
  - `allowUnixSockets: []` and `allowLocalBinding: false` act on macOS only.
  - `sandbox.autoAllowBashIfSandboxed: false` now equals the default.
- Optional: add `"blockReadsOutsideWorkingDirectories": true` under `permissions` (A1).

### B. User `~/.claude/settings.json`
- Delete `"feedbackDrafts": "off",` (removed 2026-12-07).
- Extend `sandbox.filesystem.denyRead`. The env scrub in this file switches off the hidden-credential list on Linux/WSL2, so enumerate it:
  ```json
  "denyRead": ["~/.ssh", "~/.aws", "~/.gnupg", "~/.kube", "~/.azure", "~/.config/gcloud", "~/.okta", "~/.vault-token", "~/.terraform.d/credentials.tfrc.json", "~/.terraformrc", "~/.claude", "~/.claude.json"]
  ```
  The tail of the block after the change:
  ```json
  {
    "disableClaudeAiConnectors": true,
    "includeGitInstructions": false,
    "cleanupPeriodDays": 7,
    "desktopSessionCleanupPeriodDays": 7,
    "skipWebFetchPreflight": false
  }
  ```
  Parsed OK, together with the sandbox fragment.
- Trade-offs to update:
  - On native Windows, `enabled: true` with `allowUnsandboxedCommands: false` refuses PowerShell-tool commands (item 12).
  - `failIfUnavailable: false` reasoning is still correct.
  - Drop the "forces the built-in starting mode back to `default`" sentence (item 19).
  - `Read(//**/.env)`-style rules still work for file tools. Their conversion into sandbox `denyRead` covers nothing on Linux/WSL2, because a wildcard before the first directory name doesn't work there.

### C. Managed `managed-settings.json`
Corrected block:
- `requiredMinimumVersion` raised to 2.1.345.
- `denyRead` widened because the env scrub disables the hidden list on Linux/WSL2.
- Loosening keys pinned `false`, as in the docs' example policy.
- User mods refused.
- Explicit `autoAllowBashIfSandboxed: false` and `filesystem.disabled: false`.
```json
{
  "permissions": {
    "defaultMode": "default",
    "disableBypassPermissionsMode": "disable",
    "deny": [
      "Read(//**/.env)",
      "Read(//**/.env.*)",
      "Read(~/.ssh/**)",
      "Read(~/.aws/**)",
      "Read(**/secrets/**)",
      "Bash(curl:*)",
      "Bash(wget:*)"
    ]
  },
  "disableAutoMode": "disable",
  "allowManagedPermissionRulesOnly": true,
  "allowManagedHooksOnly": true,
  "allowManagedMcpServersOnly": true,
  "allowedMcpServers": [{ "serverUrl": "https://mcp.internal.example.com/*" }],
  "strictKnownMarketplaces": [],
  "disableSkillShellExecution": true,
  "pluginConfigs": {
    "cc-plugin-sec-default@builtin": {
      "options": { "allowManagedModsOnly": true }
    }
  },
  "sandbox": {
    "enabled": true,
    "failIfUnavailable": true,
    "allowUnsandboxedCommands": false,
    "autoAllowBashIfSandboxed": false,
    "excludedCommands": [],
    "enableWeakerNestedSandbox": false,
    "enableWeakerNetworkIsolation": false,
    "allowAppleEvents": false,
    "allowNestedUserNamespaces": false,
    "allowNewRepositories": false,
    "filesystem": {
      "disabled": false,
      "denyRead": ["~/.ssh", "~/.aws", "~/.gnupg", "~/.kube", "~/.config/gcloud", "~/.azure", "~/.okta", "~/.vault-token", "~/.terraform.d/credentials.tfrc.json", "~/.terraformrc", "~/.claude/.credentials.json"],
      "allowManagedReadPathsOnly": true
    },
    "credentials": {
      "files": [
        { "path": "~/.ssh", "mode": "deny" },
        { "path": "~/.aws/credentials", "mode": "deny" }
      ],
      "envVars": [
        { "name": "GITHUB_TOKEN", "mode": "deny" },
        { "name": "AWS_SECRET_ACCESS_KEY", "mode": "deny" }
      ]
    },
    "network": {
      "allowedDomains": ["registry.npmjs.org", "github.com"],
      "allowManagedDomainsOnly": true,
      "allowAllUnixSockets": false,
      "allowLocalBinding": false
    }
  },
  "env": {
    "DISABLE_TELEMETRY": "1",
    "DISABLE_ERROR_REPORTING": "1",
    "CLAUDE_CODE_SUBPROCESS_ENV_SCRUB": "1"
  },
  "cleanupPeriodDays": 7,
  "requiredMinimumVersion": "2.1.345"
}
```
Parsed OK. The schema walk flags only `sandbox.allowNestedUserNamespaces` and `sandbox.allowNewRepositories`: they are documented keys (2.1.305, 2.1.346) that schemastore lacks, and the managed file carries no `$schema`. Version caveat: `allowNewRepositories` needs 2.1.346. On 2.1.345 it is unknown; it is a `false` lock, so it is harmless if ignored [UNVERIFIED: how 2.1.345 treats an unknown `sandbox` key; since 2.1.345 invalid managed `sandbox` values "can restrict commands or stop startup"]. If that is a concern, pin `requiredMinimumVersion` at `2.1.346` or drop the key.

Warning text to add under C:
- With `allowManagedDomainsOnly: true` and `allowUnsandboxedCommands: false`, Claude Code ignores repo sandbox loosening (2.1.285+). Developers can still append `excludedCommands` in user settings, but on Linux/WSL2 the env scrub here makes Claude Code ignore that list entirely.
- If the org also uses server-managed settings, this file is skipped unless the highest source sets `managedSourcesBehavior: "merge"` (item 18).
- `CLAUDE_CODE_SUBPROCESS_ENV_SCRUB` leaves `GH_TOKEN`; add `{ "name": "GH_TOKEN", "mode": "deny" }` if `gh` auth should not reach sandboxed commands.

## Confirmed

Rechecked 74 claims; these still hold:
- Rule evaluation order and specificity, bare-name removal, the `EndConversation` exception, the four path anchors and the user-settings trap, Windows POSIX normalisation, depth semantics.
- The 2.1.251 symlink fixes and the symlink allow/deny semantics.
- Compound separators, stripped wrappers, unstripped runners, exec wrappers, `find` actions, the 10,000-character limit, WebFetch domain matching and the 2.1.172 wildcard gate, bare `WebFetch` vs `domain:*`, PowerShell alias canonicalisation and splitting.
- Hook exit-code semantics, `deny > defer > ask > allow`, unanchored regex matchers.
- `/cd` (2.1.246) and `Cd` rules.
- Managed file paths, drop-ins and the macOS domain; `--restricted` (2.1.248); `disableBypassPermissionsMode` subagent effect (2.1.223); `allowManagedPermissionRulesOnly` effects; `desktopSessionCleanupPeriodDays` (2.1.248); `cleanupPeriodDays` default 30.
- WebFetch preflight sends the hostname only; telemetry variables treat `0`/`false` as set.
- Protected-path allow-rule immunity; critical-path `rm` immunity to allow rules and hooks; `acceptEdits` command list.
- `.mcp.json` in `-p`; `disableClaudeAiConnectors`; `claudeMdExcludes` vs managed CLAUDE.md; `/status` `Setting sources`; `claude doctor`; `claude auto-mode defaults`.
- The `examples/settings` files still exist (HIPAA variants added). `docs.anthropic.com` still 301s to `code.claude.com`.

Not checked:
- `injectHosts` and IPv6 `claude doctor` warnings: found no page text beyond `allowedDomains`.
- Desktop/Cowork-specific behaviour beyond what the pages above state.
- Runtime behaviour of any rule: no live sessions were run, only `--version`.

## Sources

- https://code.claude.com/docs/llms.txt
- https://code.claude.com/docs/en/settings
- https://code.claude.com/docs/en/settings-reference
- https://code.claude.com/docs/en/permissions
- https://code.claude.com/docs/en/permission-modes
- https://code.claude.com/docs/en/sandboxing
- https://code.claude.com/docs/en/sandbox-setup
- https://code.claude.com/docs/en/sandbox-reference
- https://code.claude.com/docs/en/sandbox-troubleshooting
- https://code.claude.com/docs/en/sandbox-admin-config
- https://code.claude.com/docs/en/sandbox-environments
- https://code.claude.com/docs/en/hooks
- https://code.claude.com/docs/en/hooks-guide
- https://code.claude.com/docs/en/mcp
- https://code.claude.com/docs/en/managed-mcp
- https://code.claude.com/docs/en/managed-settings
- https://code.claude.com/docs/en/server-managed-settings
- https://code.claude.com/docs/en/cli-reference
- https://code.claude.com/docs/en/env-vars
- https://code.claude.com/docs/en/tools-reference
- https://code.claude.com/docs/en/security
- https://code.claude.com/docs/en/data-usage
- https://code.claude.com/docs/en/memory
- https://code.claude.com/docs/en/claude-directory
- https://code.claude.com/docs/en/context-window
- https://code.claude.com/docs/en/auto-mode-config
- https://code.claude.com/docs/en/errors
- https://code.claude.com/docs/en/sub-agents
- https://code.claude.com/docs/en/skills
- https://code.claude.com/docs/en/setup
- https://code.claude.com/docs/en/plugins/mods/admin
- https://code.claude.com/docs/en/plugins/mods/overview
- https://code.claude.com/docs/en/changelog
- https://github.com/anthropics/claude-code/blob/main/CHANGELOG.md (2.1.252–2.1.351)
- https://github.com/anthropics/claude-code/security/advisories (via `gh api`)
- https://github.com/anthropics/claude-code/tree/main/examples/settings (via `gh api`)
- https://json.schemastore.org/claude-code-settings.json
- https://www.npmjs.com/package/@anthropic-ai/claude-code (publish times via `npm view … time`)
