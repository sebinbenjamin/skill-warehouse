# Claude Code: hardening reference

Verified against: `code.claude.com/docs` as of 2026-12-18; latest CLI release `2.1.351` (2026-12-16). Local read-only probe: `claude --version` (`2.1.348`); live rule enforcement not tested. Version-gated behaviours below name the minimum version. Anything not confirmed against a primary source is marked `[UNVERIFIED]`.

## Config surfaces

| File | Scope | Committed to repo? | Precedence / trust notes |
| :-- | :-- | :-- | :-- |
| `managed-settings.json` + `managed-settings.d/*.json` | Managed | N/A | Highest. Drop-ins merge after the base file in alphabetical order. macOS `/Library/Application Support/ClaudeCode/managed-settings.json`; Linux/WSL `/etc/claude-code/managed-settings.json`; Windows `C:\Program Files\ClaudeCode\managed-settings.json` (legacy `C:\ProgramData\ClaudeCode\` is **not** read). macOS profile domain `com.anthropic.claudecode`. Managed sources rank remote > MDM/HKLM > file > HKCU; by default (`"first-wins"`) only the first source with any policy key applies (`managedSourcesBehavior: "merge"` to combine, 2.1.242+). HKCU and WSL's `/etc/claude-code` are user-writable (`wslInheritsWindowsSettings` makes WSL read the Windows chain first). |
| CLI args (`--settings`, `--allowedTools`, …) | Session | N/A | Below managed, above local. `--settings <file>` anchors `/path` rules at that file's directory. |
| `.claude/settings.local.json` | Project local | No | Auto-added to your **global** git excludes only when Claude Code creates it; a hand-made file is ignored by nobody. `/path` anchors at the primary working directory. A tracked `settings.local.json` is treated as repo-supplied and its allow rules wait for trust (subfolder case fixed 2.1.325). |
| `.claude/settings.json` | Project shared | **Yes** | The only local lever cloud sessions read. `/path` anchors at the primary working directory. |
| `~/.claude/settings.json` | User | No | Lowest non-default. **`/path` anchors at `~/.claude/path`.** `%USERPROFILE%\.claude` on Windows; `CLAUDE_CONFIG_DIR` relocates it. |
| `.mcp.json` (repo root) | Project | Yes | The SDK loads repo servers when `settingSources` includes project. |
| `CLAUDE.md`, `.claude/rules/`, `.claude/{skills,agents,commands,hooks,workflows}/`, `scheduled_tasks.json` | Project | Yes | Executable/config content the repo ships to you. |

- **Lists merge, they do not override.** The same key in multiple files (e.g. `permissions.allow`) concatenates, except `fallbackModel`, `modelPicker`, `availableModels`, and `modelSettings`.
- **Workspace trust:** a repo's `permissions.allow` and `permissions.additionalDirectories` apply only after this folder's trust dialog (parent trust no longer counts for allow rules). `deny` and `ask` apply immediately. **Hooks in settings files, the `env` block, helper commands (`apiKeyHelper`, `awsAuthRefresh`), and a project skill's hooks and `allowed-tools` run before trust**, including when only a parent folder was trusted and in `-p`/SDK (non-safe project `env` values wait for trust interactively, or apply at startup in `-p`). `.mcp.json` servers connect unasked in `-p`; with parent-only trust Claude Code asks. Subagent frontmatter hooks and inline `mcpServers`, `@skills-dir` plugins, `extraKnownMarketplaces`, and MCP `headersHelper` wait for this folder's own trust.
- **`claude -p` and the Agent SDK never show the trust dialog** and count as accepted. Containment flags: `--setting-sources user`, `--bare` (skips project hooks, skills, commands, subagents and `.mcp.json`, but **still applies the project `env` block and helpers such as `awsAuthRefresh`**), `--settings '{"disableAllHooks": true}'` (user-scope `disableAllHooks` alone is outranked by project settings), `disabledMcpjsonServers`, `--strict-mcp-config` or `--restricted` (below).
- **Cloud sessions** read `.claude/settings.json` and server-managed settings only, not `~/.claude/settings.json`, not `.claude/settings.local.json`, not a local `managed-settings.json`/MDM profile; they ignore `bypassPermissions` and `dontAsk` from settings files. A cloud thread inside a `claude.ai` project applies no repo permission rules, hooks or `env`; a multi-repo Anthropic-hosted session reads only `enabledPlugins`/`extraKnownMarketplaces` from each repo; `blockWritesOutsideWorkingDirectories` may not apply in cloud.
- **VS Code extension** resolves the starting permission mode in order: `claudeCode.initialPermissionMode` (does not accept `auto`) → last mode picked (`default`, `acceptEdits`, or `auto` only) → managed/user `defaultMode` → built-in default (`claudeCode.claudeProcessWrapper` skips the last two). It ignores project settings for the starting mode.
- **Use user, managed or `--settings` scope.** Project/local settings ignore `defaultMode` `"auto"` and `"bypassPermissions"` (2.1.257+), `permissions.denyInsteadOfPrompting`, `skipAutoPermissionPrompt`, `autoMode` and `autoMode.classifyAllShell`, `sandbox.filesystem.disabled` (user or managed; managed-only once managed settings configure `sandbox.filesystem`, a `credentials.files` deny, or `preset: "standard"`), `sandbox.network.strictAllowlist`/`tlsTerminate`, `sandbox.allowAppleEvents`, `sandbox.allowNestedUserNamespaces: true` (2.1.305+), `sandbox.allowNewRepositories` (2.1.346+), `sandbox.ripgrep`, `sandbox.credentials.preset`, credential `mask`/`allowPlaintextInject`/`awsPairs`/`sigv4`, `allowRead` entries that re-open hidden credential paths, `desktopSessionCleanupPeriodDays`, and `false` for `useAutoModeDuringPlan`/`syncClaudeAiSkills`/`syncClaudeAiPlugins` in `.claude/settings.json`. `sandbox.bwrapPath`/`socatPath` are managed-only.
- **Project/local `env` ignores** file-relocation vars (`CLAUDE_CONFIG_DIR`, `CLAUDE_CODE_TMPDIR`, `HOME`, `TMPDIR`/`TMP`/`TEMP`, `XDG_*`, Windows system-path vars `SystemRoot`/`ComSpec`/`ProgramData`/`LOCALAPPDATA`/`PATHEXT`/`PSModulePath`/`ProgramFiles*`), startup/sync vars (`CLAUDE_CODE_PROCESS_WRAPPER`, `CLAUDE_CODE_SYNC_*`, `CLAUDE_CODE_PLUGIN_*_DIR`), sign-in vars (`CLAUDE_CODE_OAUTH_*`), and OTel exporter/endpoint/content vars (2.1.282+). `CLAUDE_CODE_RESTRICTED`, `CLAUDE_CODE_EVEN_MORE_DANGEROUSLY_SKIP_PERMISSIONS`, and the `rm`-prompt disable vars are read from the launch environment only.

## Permissions, trust and advisory files

- **Deny → ask → allow** across scopes in every mode including `bypassPermissions`. First match wins regardless of specificity, so a user `Bash(aws *)` deny beats a project `Bash(aws s3 ls)` allow. `!` carves exceptions only within the same deny/ask source. **Exception (2.1.287+): mods.** A user-installed mod can approve calls that `PreToolUse` hooks or deny/ask rules refuse unless the built-in guard (`cc-plugin-sec-default@builtin`) loads, which requires managed settings or `managed-mcp.json` on the machine, or a Team/Enterprise `/login`. Setting `allowManagedModsOnly: true` in managed `pluginConfigs` refuses user mods outright; `allowModsToOverrideDenyRules: true` re-opens the hole.
- **Modes** (`default`/`plan`/`acceptEdits`/`auto`/`dontAsk`/`bypassPermissions`) set prompt policy. `auto` uses a classifier (M). **The built-in default is `auto` in interactive terminal and VS Code sessions on every plan and provider** (2.1.283/2.1.284+; earlier: Pro/Max/Team only from 2.1.228 macOS/Linux/WSL, 2.1.233 native Windows). It is `default` (Manual) only when a settings file sets `disableAutoMode: "disable"`, for `-p`/SDK runs (2.1.302+), or when auto mode is unavailable to the session.
- **Protected paths:** `permissions.allow` cannot pre-approve writes to them. Manual and `acceptEdits` prompt, `dontAsk` denies, `bypassPermissions` allows, and **`auto` hands them to the classifier, which can approve them** (not under `--restricted`). The set includes `.git`, `.config/git`, `.claude` (except worktrees, plans, auto-memory `.md`), `.vscode`, `.idea`, `.husky`, `.cargo`, `.devcontainer`, `.yarn`, `.mvn`, shell rc files, `.envrc`, `.gitconfig`, `.gitmodules`, `.npmrc`, `.mcp.json`, `.claude.json`, hook/CI/build config, `--settings`/`--mcp-config`/`--agents` files, `--plugin-dir` folders, and `~/.claude/dev-mods/`. **Critical-path `rm`/`rmdir`** (filesystem root, top-level dirs, home, drive root, cwd or its parents) cannot be approved by any allow rule or hook `"allow"` (bypassed only by launch-env `CLAUDE_CODE_EVEN_MORE_DANGEROUSLY_SKIP_PERMISSIONS=1` in bypass mode, 2.1.311+). **Network (UNC, `/net`) paths** always prompt for file-tool reads since 2.1.292 (allow rules, hook `"allow"`, and auto classifier cannot skip it; bypass still reads them).
- **`/cd <path>` (2.1.246+) moves the primary working directory and applies the new directory's project settings, hooks, `.mcp.json` servers, plugins, skills, subagents and `env` values**: an escape from a hardened repo config into a sibling repo's. `Cd` rules gate only the human's `/cd` (not model-invocable): a bare `Cd` deny disables it; any `Cd` allow rule switches it to allowlist mode (`Cd(~/code/**)`). Add a `Cd` rule to the baselines for multi-repo machines.

| Control | Tier | Stops | Does NOT stop |
| :-- | :-- | :-- | :-- |
| `permissions.deny` `Read(path)` | T4 | Read tool; Grep/Glob/LSP (best-effort, incl. exclusion from search results); `@file` and `@dir` listings; pasted image paths (2.1.290+); IDE selection context; Edit (2.1.208+); Write incl. file creation (2.1.228+, gap closed 2.1.323); Bash `cat`/`head`/`tail`/`sed`/`tee` and redirection targets | Arbitrary subprocesses (`python -c`, `node -e`, Makefile targets, dotenv in tests); commands that read without naming the path (`grep -r pattern .`); NotebookEdit; MCP file tools; PowerShell-tool coverage undocumented `[UNVERIFIED]` |
| `permissions.deny` `Edit(path)` | T4 | Edit/Write/NotebookEdit at that path; output redirections `>`, `>>`, `2>` | Subprocess writes; MCP writes |
| `permissions.deny` bare `Bash` / `WebSearch` / `mcp__*` | T4 | Removes the tool from Claude's context entirely. Scoped denies leave the tool present. `EndConversation` stays while any other tool remains. | MCP *servers* still launch and load (use `deniedMcpServers`/`allowedMcpServers`/`--strict-mcp-config`) |
| `permissions.ask` | T4 | Silent execution; a hook-issued `"ask"` forces a prompt even in auto mode | `bypassPermissions`; unattended `-p` sessions; a bare `Bash` ask rule is skipped for sandboxed commands (except plan mode, 2.1.212+) |
| `permissions.blockReadsOutsideWorkingDirectories` / `blockWritesOutsideWorkingDirectories` (2.1.257 / 2.1.314) | T4 | File-tool reads/writes outside working dirs in every mode incl. `bypassPermissions`; with the sandbox on, sandboxed reads of `$HOME`/`/Users`/`/home`/`/mnt` and repo `allowRead`/`allowWrite` grants; recognised Bash readers (`cat`) prompt even in bypass | MCP tools, hook programs; the write key does not limit shell commands |
| `permissions.denyInsteadOfPrompting` (2.1.319) | T4 | Turns would-be permission prompts into denials for unattended runs; strips `AskUserQuestion`/plan tools and cancels MCP elicitation (user/managed/`--settings` only) | Trust dialogs and `.mcp.json` approval |
| `--restricted` (2.1.248+) | T4 | Removes command/code-running tools **and WebFetch** unless named in `--tools`; confines file tools to working dirs; loads **only** managed + `--settings`; refuses `bypassPermissions` and cloud sessions; classifier can't approve protected-path writes | Not an OS boundary; hooks, plugins and MCP servers passed by flag can still run commands; must be passed per invocation (`CLAUDE_CODE_RESTRICTED=1` works from launch env only) |
| `CLAUDE.md`, `.claude/rules/` | T7 | Shapes what Claude attempts; the auto-mode classifier reads it | Nothing. Delivered as a user message after the system prompt; no compliance guarantee |
| `.gitignore` entry for `settings.local.json`; `claudeMdExcludes` | T6 | Leaking personal rules into the repo; loading vendored CLAUDE.md | Any tool access. `claudeMdExcludes` does not apply to managed-policy CLAUDE.md. `.claudeignore` has no effect |

### Paths and commands

- **Four path anchors for `Read`/`Edit` (gitignore pattern syntax):** `//path` = filesystem root; `~/path` = home; `/path` = **relative to the settings source**; `path` or `./path` = cwd. `Read(/Users/alice/file)` is *not* absolute. Use `//` or `~/` across projects.
- **Windows paths normalise to POSIX before matching:** `C:\Users\alice` → `/c/Users/alice`. Use `//c/**/.env` for one drive, `//**/.env` across all drives.
- **Depth semantics differ by rule type.** Bare filenames match at any depth (`Read(.env)` ≡ `Read(**/.env)`), anchoring at the start directory and each additional directory (2.1.325+). A single-segment `src/**` matches only `<cwd>/src` in **allow**, but a `src` directory at **any depth** in **deny/ask**. Every other shape (`/src/**`, `**/src/**`) is depth-consistent. `Read(.env)` does not cover a parent directory or another project; `Read(//**/.env)` does.
- **Symlinks are checked as both path and resolved target:** allow requires both to match, deny fires if either does. Two symlink bypasses (Edit-tool TOCTOU write outside workspace, CVE-2026-88968; Grep/Glob not applying `Read` denies through a symlinked search path) were fixed in **2.1.251**; later deny-rule fixes landed in **2.1.268** (deny ignored beside `env -C`/`eval`, rules written through a symlinked directory applied at the real location) and **2.1.323** (Write/Edit into a `Read`-denied path).
- **Inert rule shapes**, accepted with a startup warning, never consulted: `Write(<path>)`, `Glob(<path>)`, `Grep(<path>)`, `MultiEdit(<path>)`, `NotebookEdit(<path>)` (use `Edit(...)`/`Read(...)` instead), primary-content parameter rules (`Bash(command:…)`, `Read(file_path:…)`, `WebFetch(url:…)`, `Grep(path:…)`), `mcp__server(...)` with parentheses in a settings file (only `--disallowedTools` accepts those), and tool-name globs in `allow` (`"*"`, `"B*"`, `"mcp__*"`; only `mcp__<literal-server>__<glob>` is valid there). A bare tool-name deny with no path is fine.
- **`Bash(cmd *)`** matches a parsed binary even in pipes and subshells, past assignments (`FOO=b rm -rf`). It misses `/usr/bin/curl`, `sh -c 'curl …'`, scripts and PowerShell. **Bash compound splitting:** separators `&&`, `||`, `;`, `|`, `|&`, `&`, newline. Every subcommand must match independently, so `Bash(safe-cmd *)` does not authorise `safe-cmd && other-cmd`.
- **Wrappers stripped before matching:** `timeout`, `time`, `nice`, `nohup`, `stdbuf`, `command`, `builtin`, `noglob`, flagless `xargs`. Leading known-safe env assignments are stripped for allow rules; deny/ask match past them.
- **Runners NOT stripped and not configurable:** `direnv exec`, `devbox run`, `mise exec`, `npx`, `docker exec`, so `Bash(devbox run *)` in **allow** authorises `devbox run rm -rf .`. `watch`, `setsid`, `ionice`, `flock`, and `find` with `-exec`/`-delete` can never be prefix-approved.
- **The read-only command set** (`ls cat echo pwd head tail grep find wc which diff stat du cd`, read-only `git`) runs unprompted **on paths inside the working directories**. Outside them it prompts in Manual mode (as do `git` in another repo since 2.1.325, `git status/diff/log` in an untrusted repo since 2.1.349, and UNC paths since 2.1.292), but auto mode's classifier or `bypassPermissions` can let `cat ~/.aws/credentials` run: the `Read` deny rule is what stops it in every mode. An `ask` rule can force a prompt. Commands over 10,000 characters, or that Claude Code cannot parse, always prompt.
- **PowerShell rules** canonicalise aliases (a `Get-ChildItem` rule also matches `gci`/`ls`/`dir`), match case-insensitively, and split on `|`, `;`, and PS7 `&&`/`||`; every subcommand must match. On Windows with Git Bash installed, **any `Bash(...)` deny rule (even scoped, e.g. `Bash(curl:*)`) silently turns the PowerShell tool off** for the session unless `CLAUDE_CODE_USE_POWERSHELL_TOOL=1` or a scoped `PowerShell(...)` rule is set; Bash rules never restrict PowerShell. Mirror network denies with `PowerShell(...)` if re-enabled.
- **`WebFetch(domain:x)`** is exact host, case-insensitive, trailing dot stripped; `*.example.com` matches subdomains at any depth but **not** `example.com`; a wildcard anywhere other than a leading `*.` matches only the text between two dots. Wildcards need 2.1.172+. Only the `domain:` form feeds the sandbox host lists; a bare `WebFetch` rule does not. `WebFetch(domain:*)` deny blocks every in-process fetch and denies all sandbox domains, overriding allowed hosts. Cover Bash egress separately.

## Sandbox and credentials (T1–T3)

- **The sandbox does not exist on native Windows** (Seatbelt/bubblewrap only; WSL1 unsupported) and **fails open** unless `failIfUnavailable: true` (which exits at startup on native Windows). On native Windows with `sandbox.enabled: true`, `failIfUnavailable: false` and `allowUnsandboxedCommands: false`, Bash runs unsandboxed while the PowerShell tool refuses commands. Linux/WSL2 needs `bubblewrap` + `socat`; Unix-socket blocking additionally needs the `@anthropic-ai/sandbox-runtime` seccomp filter; Ubuntu 24.04+ needs an AppArmor profile for `bwrap`.
- **Sandbox path prefixes differ from permission-rule anchoring:** `/tmp/build` is absolute, `~/.kube` is home-relative, `./output` or bare `output` is project-root-relative in project settings but `~/.claude`-relative in user settings. Overlap resolves to the more specific path, and a narrow `denyRead` holds inside a wider `allowRead`. Note that `Read(//**/.env)` rules converted to sandbox `denyRead` cover nothing on Linux/WSL2 because a wildcard before the first directory name does not work there.
- **Sandbox default reads cover most of the computer**, minus a built-in hidden-credential list (2.1.341+): `~/.ssh` (keys only; `known_hosts`, `allowed_signers`, up to 100 `*.pub` stay readable), `~/.aws`, `~/.config/gcloud`, `~/.azure`, `~/.okta`, `~/.vault-token`, `~/.terraform.d/credentials.tfrc.json`, `~/.terraformrc`, `~/.gnupg`, and Claude Code's sign-in token files.
- **Still readable by default**: `~/.npmrc`, `~/.kube/config`, `gh` and Docker credentials, `~/.git-credentials`, `~/.claude.json`, exported env vars, macOS Keychain. The hidden list switches off with `sandbox.credentials.preset: "none"`, `filesystem.disabled`, or `CLAUDE_CODE_SUBPROCESS_ENV_SCRUB=1` on Linux/WSL2, and may not apply in some Claude Desktop Code-tab sessions.
- Default writes: working dirs, `--add-dir`/`additionalDirectories`, `$TMPDIR`, `/tmp/claude`, `~/.npm/_logs`; some sensitive home folders and Claude Code's own program are read-only (2.1.326, 2.1.346). Default network: no domains pre-allowed.
- **`autoAllowBashIfSandboxed` defaults to `false`** (2.1.325+; `true` before). A repository file can set it `true` and that value is honoured even under managed sandbox locks; in auto mode it approves nothing (2.1.345+). Even when enabled, deny, content-scoped ask and critical-path `rm` checks remain. `allowUnsandboxedCommands` defaults to `true`, so a blocked command may be retried unsandboxed through the normal permission flow; set it `false` (Strict sandbox mode, honoured from user scope overriding project since 2.1.285+), or add an ask rule for `Bash(dangerouslyDisableSandbox:true)`.

| Control | Tier | Stops | Does NOT stop |
| :-- | :-- | :-- | :-- |
| `sandbox.filesystem` (`denyRead`/`allowWrite`) | T1 | Bash, PowerShell and Monitor commands **and all child processes**: the only layer that constrains arbitrary subprocesses. Anthropic's docs state it "isn't a security boundary" against a malicious repository; use a container or VM for that | Read/Edit/Write tools, WebFetch/WebSearch, MCP servers, hooks, mods, `!` shell-mode commands (2.1.260+), `apiKeyHelper`, worktree git commands, computer use. |
| `sandbox.network` (`allowedDomains`/`strictAllowlist`) | T2 | Sandboxed Bash egress, by client-supplied hostname | In-process WebFetch/WebSearch, MCP, hooks. No TLS inspection → domain fronting. Broad hosts (`github.com`) are themselves exfil channels (gists, PR bodies, issue comments). Unknown hosts prompt in Manual, go to the classifier in auto, and **connect without prompting in bypass**; `strictAllowlist` refuses them and ignores repo allowlist entries (also ignored when managed settings require sandboxing, 2.1.285+). `allowLocalBinding`/`allowUnixSockets` are macOS-only; on WSL2 `allowAllUnixSockets` also opens Windows interop |
| `sandbox.credentials.files` `"mode":"deny"` | T1/T3 | Sandboxed reads of the listed files (a `denyRead` inside the sandbox) | Anything not listed and not on the built-in hidden-credential list (2.1.341+). Lifted by `filesystem.disabled` (except a macOS file `mask`, which holds) |
| `sandbox.credentials.envVars` `"mode":"deny"` | T3 | Unsets the named var before each sandboxed command; independent of the filesystem layer | Vars not listed; non-Bash surfaces. `deny` entries merge from every scope and no scope can remove one |
| `CLAUDE_CODE_SUBPROCESS_ENV_SCRUB=1` | T3 | Removes variables whose name or value looks like a credential from **all** subprocess environments (Bash, hooks, stdio MCP), regardless of sandboxing (2.1.251+ heuristics); on Linux also isolates Bash in a PID namespace | **GitHub tokens (`GITHUB_TOKEN`, `GH_TOKEN`, enterprise variants), proxy credentials, `GIT_CONFIG_*`**, and secrets whose name and value look innocent. Side effects: auto-allow off, `filesystem.disabled` ignored everywhere, `excludedCommands` ignored on Linux/WSL2, **the hidden-by-default credential list switched off on Linux/WSL2**, `ps`/`pgrep`/`kill` blind to host processes |
| Managed locks (`allowManagedPermissionRulesOnly`, `allowManagedHooksOnly`, `allowManagedMcpServersOnly`, `filesystem.allowManagedReadPathsOnly`, `network.allowManagedDomainsOnly`, `allowManagedModsOnly`) | T4 | Make policy non-bypassable by the developer or the repo | `sandbox.excludedCommands` has no managed-only lock: developers can always append entries in user settings or `--settings` (repo entries are ignored only when managed settings require the sandbox with `allowManagedDomainsOnly` or `allowUnsandboxedCommands: false`, 2.1.285+) |

## PreToolUse (T5)

- `exit 2` or `permissionDecision: "deny"` blocks before permission rules even with `--dangerously-skip-permissions`, subject to the mod exception. On native Windows without Git Bash, any exit other than 0/2 from a `PreToolUse`/`PermissionRequest` hook already blocks. Multiple PreToolUse hooks resolve `deny > defer > ask > allow`. Matchers that are not plain word lists are **unanchored JS regexes**: `Edit.*` also matches `NotebookEdit`; MCP needs `mcp__server__.*`, a bare `mcp__server` matches nothing.
- Exit 1, missing scripts (~127), `command`/`http`/`mcp_tool` timeouts and non-2xx or non-JSON HTTP fail open unless `"onFailure": "block"` is set (2.1.295+, `mcp_tool` 2.1.328+). Hook `"allow"` cannot override deny/ask or skip UNC prompts (2.1.292+). Auto ignores `"allow"` from skill/command/subagent hooks (2.1.345+).

## Detection checklist

Check each item independently. Info records effective controls or context. Apply [closure and verdict rules](checklist.md) to findings.

### Repo `.claude/` and `.mcp.json`

- **Critical** — Search scripts, npm scripts, aliases, CI and devcontainer commands for `--dangerously-skip-permissions` or `--permission-mode bypassPermissions` (bypasses ordinary approval). Repo `permissions.defaultMode: "bypassPermissions"` is Critical before 2.1.257, Medium thereafter (ignored, Manual fallback, still dangerous on unpinned clients).
- **Critical** — Check `permissions.allow` for arbitrary execution (`Bash`, `Bash(*)`, `Bash(python*)`, `Bash(sh *)`, `Bash(npx *)`, `Bash(docker *)`, `Bash(devbox run *)`, `Bash(direnv exec *)`), outside reads (`Read(~/…)`, `Read(//…)` or any external path) and `WebFetch(domain:*)` (also opens sandbox hosts).
- **Critical** — `enableAllProjectMcpServers: true` auto-approves every server. Check `sandbox.network.allowedDomains` for `*` or equivalent wildcards granting all hosts and `allowAllUnixSockets: true` or `allowUnixSockets` for host daemon access via `docker.sock`. WSL2 interop can launch `cmd.exe`/`powershell.exe`.
- **Critical** — Gates using `exit 1` to block, or missing, mistyped or non-executable hook paths that fail open. Flag reliance on `sandbox.enabled: true` on native Windows.
- **High** — Tracked `.claude/settings.local.json` outranks shared settings once trusted. Review every shipped hook, agent, command, skill, workflow, `scheduled_tasks.json`, helper and `env` block for pre-trust execution.
- **High** — `permissions.defaultMode: "acceptEdits"` permits edits and `mkdir touch rm rmdir mv cp sed` in working dirs. Non-empty `permissions.additionalDirectories` grants persistent access. `--add-dir` also loads skills/commands/agents and, after folder trust, plugins (2.1.319+). Untrusted folders prompt since 2.1.326.
- **High** — Missing denies for `.env`, keys, `~/.ssh`, `~/.aws`, or mis-anchored `Read(/Users/…)`, `Read(/home/…)`, `Read(/etc/…)`.
- **High** — Repo `sandbox.autoAllowBashIfSandboxed: true`, non-empty `sandbox.excludedCommands` (runs outside isolation), `sandbox.enableWeakerNestedSandbox`, `enableWeakerNetworkIsolation` or `allowAppleEvents: true` (inert at project scope).
- **Medium** — Inert rule shapes above, `Read` denies missing matching `Edit` denies, or argument constraints such as `Bash(curl https://x/ *)` (flag order, protocol, redirects, whitespace or `URL=… && curl $URL` defeat them).
- **Medium** — Missing `Bash(curl:*)`/`Bash(wget:*)` denies with no egress hook, uncontrolled `.mcp.json` (check `disabledMcpjsonServers`/`allowedMcpServers`/`deniedMcpServers`), or PreToolUse gates missing `"onFailure": "block"`.
- **Medium** — Missing `.claude/settings.local.json` in repo `.gitignore`, external `@` imports in `CLAUDE.md` or `.claude/rules/` (review targets, approval only interactive), or project `permissions.defaultMode: "auto"` [UNVERIFIED whether it suppresses the user default].
- **Medium** — Auto-allow without `.git` in `sandbox.filesystem.denyWrite` permits planting hooks/config for later unsandboxed execution.
- **Info** — `permissions.disableBypassPermissionsMode: "disable"` redirects skip-permission runs and rejects subagent `permissionMode: bypassPermissions` (2.1.223+). Check both working-directory locks, sandbox enabled, unsandboxed retries off, `denyRead` for `~/.ssh`/`~/.aws`/`~/.claude`, and file/env credential denies.
- **Info** — Record inert project `sandbox.filesystem.disabled: true` and disclosure preferences (`includeGitInstructions: false`, `attribution.*`, `cleanupPeriodDays`).

### User `~/.claude/`

- **Critical** — Aliases/wrappers injecting `--dangerously-skip-permissions`, the extreme bypass variable above in shell profiles, aliases or CI, or bare `/path` denies.
- **Critical** — Group/world-readable `~/.claude/projects/**` or `~/.claude/history.jsonl` expose plaintext transcripts or prompts, timestamps and project paths. Only HIPAA config applies `cleanupPeriodDays` to history. `claude purge --all` wipes it.
- **High** — Missing denies for `~/.ssh/**`, `~/.aws/**`, `~/.claude/.credentials.json`, `~/.claude.json`, absent `permissions.defaultMode`, or installed plugin mods without the built-in guard.
- **Medium** — `skipDangerousModePermissionPrompt: true` (warning accepted), missing `sandbox.enabled`, `network.strictAllowlist` or `sandbox.credentials.*`, default 30-day cleanup or unset `desktopSessionCleanupPeriodDays` (Desktop/Cowork otherwise unlimited, 2.1.248+).
- **Low** — Missing `CLAUDE_CODE_SUBPROCESS_ENV_SCRUB`, `DISABLE_TELEMETRY` or `DISABLE_ERROR_REPORTING` leaves credential inheritance or nonessential traffic enabled.
- **Info** — Inspect `~/.claude.json` → `projects["<path>"].hasTrustDialogAccepted` for trusted folders and parents.

### System / managed

- **Critical** — Policy relies on sandboxing for native Windows or `pluginConfigs["cc-plugin-sec-default@builtin"].options.allowModsToOverrideDenyRules: true` permits overrides.
- **High** — Missing OS policy file and drop-ins, server policy without `managedSourcesBehavior: "merge"` at the highest source, or unset/false `sandbox.failIfUnavailable` on macOS/Linux/WSL2.
- **High** — Missing, invalid (fails open) or sub-2.1.345 `requiredMinimumVersion`. See runtime checks for fixes.
- **High** — Incomplete managed denies under `allowManagedPermissionRulesOnly: true`. It discards all user/project/local rules including denies and `--allowedTools`, hides “always allow” and stops saving new rules.
- **Info** — Verify completeness for the other managed locks above. Check `permissions.disableBypassPermissionsMode` with `disableAutoMode`, `strictKnownMarketplaces: []` (no marketplaces), and `disableSkillShellExecution: true` (no inline shell in skills/commands).
- **Info** — `autoMode.classifyAllShell: true` sends every auto-mode shell command to the classifier. User true beats managed false.

## Hardened baselines

### A. Repo: `.claude/settings.json` (committed)

```json
{
  "$schema": "https://json.schemastore.org/claude-code-settings.json",
  "permissions": {
    "defaultMode": "default", "disableBypassPermissionsMode": "disable", "blockReadsOutsideWorkingDirectories": true,
    "blockWritesOutsideWorkingDirectories": true,
    "deny": [
      "Read(./.env)", "Read(./.env.*)", "Read(**/.env)", "Read(**/.env.*)", "Read(**/*.pem)", "Read(**/*.key)", "Read(**/*.p12)",
      "Read(**/*.pfx)", "Read(**/id_rsa*)", "Read(**/id_ed25519*)", "Read(**/secrets/**)", "Read(**/.secrets/**)", "Read(**/credentials)",
      "Read(**/credentials.json)", "Read(**/*.tfstate)", "Read(**/*.tfstate.*)", "Read(**/.npmrc)", "Read(**/.pypirc)", "Read(**/.netrc)",
      "Read(**/.git-credentials)", "Read(~/.ssh/**)", "Read(~/.aws/**)", "Read(~/.gnupg/**)", "Read(~/.kube/**)",
      "Read(~/.docker/config.json)", "Read(~/.config/gcloud/**)", "Read(~/.azure/**)", "Read(~/.netrc)", "Read(~/.git-credentials)",
      "Read(~/.npmrc)", "Read(~/.claude/.credentials.json)", "Read(~/.claude.json)", "Read(~/.claude/history.jsonl)",
      "Read(~/.claude/projects/**)", "Read(~/.bash_history)", "Read(~/.zsh_history)", "Edit(**/.env)", "Edit(**/.env.*)",
      "Edit(**/secrets/**)", "Edit(~/.ssh/**)", "Edit(~/.aws/**)", "Bash(curl:*)", "Bash(wget:*)", "Bash(nc:*)", "Bash(ncat:*)",
      "Bash(netcat:*)", "Bash(telnet:*)", "Bash(scp:*)", "Bash(sftp:*)", "Bash(ssh:*)", "Bash(rsync:*)", "Bash(env)", "Bash(printenv:*)",
      "Bash(aws configure *)", "Bash(git config --global *)", "WebFetch(domain:*)", "WebSearch"
    ],
    "ask": [
      "Bash(git push *)", "Bash(git remote *)", "Bash(gh *)", "Bash(npm publish *)", "Bash(docker *)", "Bash(kubectl *)",
      "Bash(terraform *)", "Bash(dangerouslyDisableSandbox:true)"
    ]
  },
  "sandbox": {
    "enabled": true, "autoAllowBashIfSandboxed": false, "allowUnsandboxedCommands": false,
    "excludedCommands": [],
    "filesystem": {
      "denyRead": [
        "~/.ssh", "~/.aws", "~/.gnupg", "~/.kube", "~/.config/gcloud", "~/.azure", "~/.netrc", "~/.git-credentials", "~/.npmrc",
        "~/.claude", "~/.claude.json", "~/.bash_history", "~/.zsh_history"
      ]
    },
    "credentials": {
      "files": [
        { "path": "~/.ssh", "mode": "deny" }, { "path": "~/.aws/credentials", "mode": "deny" },
        { "path": "~/.git-credentials", "mode": "deny" }, { "path": "~/.npmrc", "mode": "deny" }
      ],
      "envVars": [
        { "name": "GITHUB_TOKEN", "mode": "deny" }, { "name": "GH_TOKEN", "mode": "deny" }, { "name": "NPM_TOKEN", "mode": "deny" },
        { "name": "AWS_ACCESS_KEY_ID", "mode": "deny" }, { "name": "AWS_SECRET_ACCESS_KEY", "mode": "deny" },
        { "name": "AWS_SESSION_TOKEN", "mode": "deny" }, { "name": "ANTHROPIC_API_KEY", "mode": "deny" },
        { "name": "OPENAI_API_KEY", "mode": "deny" }
      ]
    },
    "network": { "allowedDomains": ["registry.npmjs.org"], "allowAllUnixSockets": false, "allowUnixSockets": [], "allowLocalBinding": false }
  },
  "hooks": { "PreToolUse": [
    { "matcher": "Read|Grep|Glob|Edit|Write|NotebookEdit",
      "hooks": [{ "type": "command", "command": "\"$CLAUDE_PROJECT_DIR\"/.claude/hooks/deny-secrets.sh",
                  "timeout": 10, "onFailure": "block" }] },
    { "matcher": "Bash|PowerShell",
      "hooks": [{ "type": "command", "command": "\"$CLAUDE_PROJECT_DIR\"/.claude/hooks/block-egress.sh",
                  "timeout": 10, "onFailure": "block" }] }
  ] },
  "enableAllProjectMcpServers": false, "disableClaudeAiConnectors": true, "includeGitInstructions": false,
  "attribution": { "commit": "", "pr": "", "sessionUrl": false }, "cleanupPeriodDays": 7
}
```

- Explain these trade-offs when proposing A. It omits trust-gated allows and extra directories. SchemaStore may flag the working-directory locks. Use `/add-dir` or `--add-dir` for necessary external paths. For docs access replace the wildcard fetch deny with specific `WebFetch(domain:…)` allows. Explicitly disabling sandbox auto-allow protects older clients.
- `Bash(env)` and `Bash(printenv:*)`: `[UNVERIFIED: no documented example; matching semantics imply bare and piped forms are caught, not /usr/bin/env, sh -c env, env FOO=1 cmd, or echo $TOKEN]`.
- Native Windows needs WSL2 or a container for isolation. Without Git Bash, `.sh` hooks fail under PowerShell and block all matching calls. Ship variants with `"shell": "powershell"`.

### B. User: `~/.claude/settings.json`

```json
{
  "$schema": "https://json.schemastore.org/claude-code-settings.json",
  "permissions": {
    "defaultMode": "default", "disableBypassPermissionsMode": "disable",
    "deny": [
      "Read(~/.ssh/**)", "Read(~/.aws/**)", "Read(~/.gnupg/**)", "Read(~/.kube/**)", "Read(~/.config/gcloud/**)", "Read(~/.azure/**)",
      "Read(~/.netrc)", "Read(~/.git-credentials)", "Read(~/.npmrc)", "Read(~/.pypirc)", "Read(~/.bash_history)", "Read(~/.zsh_history)",
      "Read(~/.claude/.credentials.json)", "Read(~/.claude.json)", "Read(~/.claude/history.jsonl)", "Read(~/.claude/projects/**)",
      "Read(//**/.env)", "Read(//**/.env.*)", "Read(//**/id_rsa*)", "Read(//**/id_ed25519*)", "Read(//**/*.pem)",
      "Read(//**/.git-credentials)", "Edit(~/.ssh/**)", "Edit(~/.aws/**)", "Edit(//**/.env)"
    ],
    "ask": ["Bash(git push *)", "Bash(gh *)", "Bash(dangerouslyDisableSandbox:true)"]
  },
  "sandbox": {
    "enabled": true, "failIfUnavailable": false, "allowUnsandboxedCommands": false,
    "filesystem": {
      "denyRead": [
        "~/.ssh", "~/.aws", "~/.gnupg", "~/.kube", "~/.azure", "~/.config/gcloud", "~/.okta", "~/.vault-token",
        "~/.terraform.d/credentials.tfrc.json", "~/.terraformrc", "~/.claude", "~/.claude.json"
      ]
    },
    "credentials": {
      "files": [{ "path": "~/.ssh", "mode": "deny" }, { "path": "~/.aws/credentials", "mode": "deny" }],
      "envVars": [
        { "name": "GITHUB_TOKEN", "mode": "deny" }, { "name": "GH_TOKEN", "mode": "deny" }, { "name": "NPM_TOKEN", "mode": "deny" },
        { "name": "AWS_ACCESS_KEY_ID", "mode": "deny" }, { "name": "AWS_SECRET_ACCESS_KEY", "mode": "deny" }
      ]
    },
    "network": {
      "strictAllowlist": true,
      "allowedDomains": ["registry.npmjs.org", "pypi.org", "files.pythonhosted.org", "*.github.com"], "allowAllUnixSockets": false,
      "allowLocalBinding": false
    }
  },
  "env": {
    "CLAUDE_CODE_SUBPROCESS_ENV_SCRUB": "1", "DISABLE_TELEMETRY": "1", "DISABLE_ERROR_REPORTING": "1", "DISABLE_FEEDBACK_COMMAND": "1",
    "CLAUDE_CODE_DISABLE_FEEDBACK_SURVEY": "1"
  },
  "disableClaudeAiConnectors": true, "includeGitInstructions": false, "cleanupPeriodDays": 7, "desktopSessionCleanupPeriodDays": 7,
  "skipWebFetchPreflight": false
}
```

List required registries here under `strictAllowlist`. Explicit `denyRead` entries replace hidden defaults lost to Linux/WSL2 env scrubbing. `failIfUnavailable: false` accommodates native Windows only. Set it true on macOS/Linux/WSL2.
`skipWebFetchPreflight` stays `false` so fetches keep hitting Anthropic's malicious-host blocklist (hostname only, not URL or content); set `true` only in egress-restricted environments. Adding `"CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC": "1"` also disables auto-updates and feature-flag fetching; it no longer changes the starting mode, so keep `defaultMode` explicit. These traffic switches disable traffic even when set to `"0"` or `"false"`; unset them to re-enable.

### C. Managed: `managed-settings.json`

```json
{
  "permissions": {
    "defaultMode": "default", "disableBypassPermissionsMode": "disable", "blockReadsOutsideWorkingDirectories": true,
    "blockWritesOutsideWorkingDirectories": true,
    "deny": [
      "Read(//**/.env)", "Read(//**/.env.*)", "Read(~/.ssh/**)", "Read(~/.aws/**)", "Read(**/secrets/**)", "Bash(curl:*)", "Bash(wget:*)"
    ]
  },
  "disableAutoMode": "disable", "allowManagedPermissionRulesOnly": true, "allowManagedHooksOnly": true, "allowManagedMcpServersOnly": true,
  "allowedMcpServers": [{ "serverUrl": "https://mcp.internal.example.com/*" }],
  "strictKnownMarketplaces": [], "disableSkillShellExecution": true,
  "pluginConfigs": { "cc-plugin-sec-default@builtin": { "options": { "allowManagedModsOnly": true } } },
  "sandbox": {
    "enabled": true, "failIfUnavailable": true, "allowUnsandboxedCommands": false, "autoAllowBashIfSandboxed": false,
    "excludedCommands": [], "enableWeakerNestedSandbox": false, "enableWeakerNetworkIsolation": false, "allowAppleEvents": false,
    "allowNestedUserNamespaces": false, "allowNewRepositories": false,
    "filesystem": {
      "disabled": false,
      "denyRead": [
        "~/.ssh", "~/.aws", "~/.gnupg", "~/.kube", "~/.config/gcloud", "~/.azure", "~/.okta", "~/.vault-token",
        "~/.terraform.d/credentials.tfrc.json", "~/.terraformrc", "~/.claude/.credentials.json"
      ],
      "allowManagedReadPathsOnly": true
    },
    "credentials": {
      "files": [{ "path": "~/.ssh", "mode": "deny" }, { "path": "~/.aws/credentials", "mode": "deny" }],
      "envVars": [
        { "name": "GITHUB_TOKEN", "mode": "deny" }, { "name": "GH_TOKEN", "mode": "deny" },
        { "name": "AWS_SECRET_ACCESS_KEY", "mode": "deny" }
      ]
    },
    "network": {
      "allowedDomains": ["registry.npmjs.org", "github.com"], "allowManagedDomainsOnly": true, "allowAllUnixSockets": false,
      "allowLocalBinding": false
    }
  },
  "env": { "DISABLE_TELEMETRY": "1", "DISABLE_ERROR_REPORTING": "1", "CLAUDE_CODE_SUBPROCESS_ENV_SCRUB": "1" }, "cleanupPeriodDays": 7,
  "requiredMinimumVersion": "2.1.346"
}
```

Complete all managed lists before enabling locks. Pin `2.1.346` so `sandbox.allowNewRepositories` is recognised above the `2.1.345` security floor. Review `github.com` egress and developer exclusions against the sandbox table.

### Hook scripts

`deny-secrets.sh` (composed and tested locally against synthetic hook JSON; field names per the hooks reference PreToolUse input and, for `NotebookEdit`, the permissions page — the docs publish only an edit-only `protect-files.sh` example):

```bash
#!/bin/bash
# deny-secrets.sh -- PreToolUse, matcher "Read|Grep|Glob|Edit|Write|NotebookEdit"
INPUT=$(cat)

# Every path-like field these tools use. Grep's `pattern` is file content, so only Glob's counts.
TARGETS=$(jq -er '[.tool_input.file_path, .tool_input.notebook_path, .tool_input.path, .tool_input.glob,
  (if .tool_name == "Glob" then .tool_input.pattern else null end)]
  | map(select(. != null)) | join("\n")' <<<"$INPUT") || { echo "Blocked: can't read hook input" >&2; exit 2; }
TARGETS=$(tr -d '\r' <<<"${TARGETS//\\//}")

SECRET='(^|/)\.env(\.[^/]*)?$|\.(pem|key|p12|pfx)$|(^|/)id_(rsa|ecdsa|ed25519)|\.tfstate|(^|/)(\.netrc|\.npmrc|\.git-credentials)$|(^|/)(secrets|\.ssh|\.aws|\.gnupg|\.kube)(/|$)'
PLACEHOLDER='(^|/)\.env\.(example|sample|template)$'

if grep -Eiv "$PLACEHOLDER" <<<"$TARGETS" | grep -Eiq "$SECRET"; then
  echo "Blocked: this path can hold credentials." >&2
  exit 2
fi
exit 0
```

On macOS, Linux, and WSL, `Glob` and `Grep` are absent from the default tool set and searches arrive as `Bash` `find`/`grep` calls, so `deny-secrets.sh` never sees them; `block-egress.sh` (matcher `Bash|PowerShell`) does.

`block-egress.sh` (composed and tested locally against synthetic hook JSON; `[UNVERIFIED: the hook contract is documented, this regex script is not]`):

```bash
#!/bin/bash
# block-egress.sh -- PreToolUse, matcher "Bash|PowerShell"
INPUT=$(cat)
CMD=$(jq -er '.tool_input.command // ""' <<<"$INPUT") || { echo "Blocked: can't read hook input" >&2; exit 2; }

# Any tool that can open a socket, plus common exfil idioms.
if grep -Eqi '(^|[^[:alnum:]_])(curl|wget|nc|ncat|netcat|telnet|scp|sftp|rsync|ssh|ftp|iwr|irm|invoke-webrequest|invoke-restmethod)([^[:alnum:]_]|$)|/dev/(tcp|udp)/|python[0-9.]*[[:space:]]+-c.*(socket|urllib|requests)|node[[:space:]]+-e.*(http|fetch)' <<<"$CMD"; then
  echo "Blocked: outbound network commands are not permitted in this repo." >&2
  exit 2
fi
exit 0
```

It is a string matcher on a shell command and is defeatable by base64, variable indirection, or a script file. Treat it as a speed bump; `sandbox.network` is the real control. The docs make the same point about hook `if` filters: use the permission system, not a hook, to enforce a hard allow or deny.

## Verify at runtime

- `/status`: the `Setting sources` line names every settings file actually loaded and which managed source applies; also shows `"Sandbox not running"` with the reason (2.1.327+). Use it to confirm a file you edited is being read at all.
- `/permissions`: every effective rule and the file it came from; the Auto mode tab shows the classifier's rules.
- `/sandbox`: Mode, Overrides, Config (the **Writes denied** list resolves protected paths for this machine), Dependencies (confirms `bubblewrap`/`socat`/seccomp are present, i.e. that the sandbox will not fail open).
- `claude doctor`: lists rejected settings entries, skipped `mcp__(...)` rules, `injectHosts` that can never match, and unreliable IPv6 domain spellings. Run it after every settings edit; this is how inert rules surface.
- `claude auto-mode defaults`: prints the classifier's full built-in rule lists as JSON.
- `claude --version`: compare against `2.1.345` (or `2.1.346` if using `sandbox.allowNewRepositories`). Below 2.1.251 the symlink-swap deny bypasses (CVE-2026-88968) are unfixed; below 2.1.260 managed settings can be bypassed by a stored API key (CVE-2026-103012); below 2.1.325 several deny-rule and sandbox-escape fixes are missing; below 2.1.341 managed files can be ignored when server-managed settings are empty. Pin a managed `requiredMinimumVersion` at or above 2.1.345 for the auto-mode fixes.
- `/context`: shows which memory files loaded.

## Sources

Former `docs.anthropic.com/en/docs/claude-code/*` URLs redirect (301) to the docs below. See the CLI reference for `--safe-mode` and `--setting-sources`.

- Policy · [settings](https://code.claude.com/docs/en/settings) · [settings-reference](https://code.claude.com/docs/en/settings-reference) · [permissions](https://code.claude.com/docs/en/permissions) · [permission-modes](https://code.claude.com/docs/en/permission-modes) · [plugins/mods/admin](https://code.claude.com/docs/en/plugins/mods/admin) · [tools-reference](https://code.claude.com/docs/en/tools-reference) · [errors](https://code.claude.com/docs/en/errors)
- Isolation · [sandboxing](https://code.claude.com/docs/en/sandboxing) · [sandbox-setup](https://code.claude.com/docs/en/sandbox-setup) · [sandbox-reference](https://code.claude.com/docs/en/sandbox-reference) · [sandbox-admin-config](https://code.claude.com/docs/en/sandbox-admin-config) · [sandbox-environments](https://code.claude.com/docs/en/sandbox-environments)
- Execution · [hooks](https://code.claude.com/docs/en/hooks) · [hooks-guide](https://code.claude.com/docs/en/hooks-guide) · [mcp](https://code.claude.com/docs/en/mcp) · [managed-mcp](https://code.claude.com/docs/en/managed-mcp) · [cli-reference](https://code.claude.com/docs/en/cli-reference) · [auto-mode-config](https://code.claude.com/docs/en/auto-mode-config)
- Data · [security](https://code.claude.com/docs/en/security) · [data-usage](https://code.claude.com/docs/en/data-usage) · [env-vars](https://code.claude.com/docs/en/env-vars) · [memory](https://code.claude.com/docs/en/memory) · [claude-directory](https://code.claude.com/docs/en/claude-directory) · [context-window](https://code.claude.com/docs/en/context-window)
- Administration and fixes · [managed-settings](https://code.claude.com/docs/en/managed-settings) · [server-managed-settings](https://code.claude.com/docs/en/server-managed-settings) · [changelog](https://code.claude.com/docs/en/changelog)
- <https://github.com/anthropics/claude-code/security/advisories>: CVE-2026-88968, CVE-2026-103012
- <https://github.com/anthropics/claude-code/tree/main/examples/settings>: `settings-lax.json`, `settings-strict.json`, `settings-bash-sandbox.json` (community-maintained, may be incorrect)
- <https://json.schemastore.org/claude-code-settings.json>: editor validation schema (lags the newest releases)
