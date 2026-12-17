# Aider · Cline · Roo Code · Amp · Kiro: what changed since 2026-08-30

Checked: 2026-12-18. Current versions: Aider 0.86.2 (PyPI, 2026-02-12; last repo commit 2026-05-22); Cline extension v4.1.30 and CLI 3.0.77 (both 2026-12-16); Roo Code 3.54.0 (2026-05-15, repo archived); Amp CLI `@ampcode/cli` 0.0.1797494452-g419e3d (npm, 2026-12-17); Kiro CLI 3.11.1 (2026-12-16) and Kiro IDE 1.7.43 (2026-12-15). Files covered: `agent-permissions/references/other-harnesses.md`; the Aider/Cline/Roo/Amp/Kiro columns of the capability matrix in `agent-permissions/references/controls.md:30-39`; the last paragraph of `repo-disclosure/references/subagent-briefs.md:161`.

No harness was installed locally, so nothing was probed with `--version`. Amp facts marked "binary" come from strings in the vendor's own npm-published Linux binary, read with `grep`, never executed.

## Corrections

### 1. "None has a repo-committable permission policy" no longer holds for Kiro, Amp or Cline
- Where: `other-harnesses.md:4`, `:85`, `:132`, `:152`, `:158`, `:180`, `:219`; `controls.md:32`
- Was: Cline, Roo, Amp and Kiro keep permission state in user-level storage; a repo scan can confirm only ignore and instruction files.
- Now:
  - **Kiro**: a repo agent in `.kiro/agents/<name>.json|.md` carries a `permissions.rules` block (allow/ask/deny) and a `model`. A repo `.kiro/settings/cli.json` can set `chat.defaultAgent`, which overrides the global value. Once the workspace is trusted, the repo therefore chooses the session agent and its agent-scope rules. A deny at any scope still wins. A repo `.kiro/settings/sandbox.json` can switch the local sandbox on or tighten it, but never loosen a global one.
  - **Amp**: workspace settings `.amp/settings.json` exist and override user settings, except for `amp.url`, `amp.proxy`, `amp.runner.env.enabled`, `amp.dangerouslyAllowAll`, `amp.mcpPermissions`, `amp.mcpTrustedServers` and `amp.workspaces`, which Amp ignores there. Project plugins in `.amp/plugins/` run code and can approve or reject tool calls, so a policy plugin is repo-committable.
  - **Cline**: auto-approve stays user-level, but repo hooks in `.cline/hooks/` (CLI, SDK) and `.clinerules/hooks/` (extension) are executable `PreToolUse` gates that can cancel tool calls. Repo plugins in `.cline/plugins/` and agents in `.cline/agents/` also load from the repo.
  - Aider and Roo: unchanged. Roo is archived (see 3).
- Source: <https://kiro.dev/docs/custom-agents/> — "Workspace agents (project-specific): `.kiro/agents/[name].json` … shared via version control, loaded only if the workspace is trusted"; <https://kiro.dev/docs/reference/settings/> — "A workspace value in `.kiro/settings/cli.json` overrides the global value"; <https://ampcode.com/docs/cli/settings> — "When the same setting appears in multiple places, workspace settings override user settings"; <https://ampcode.com/docs/customize/plugins> — "Project plugins. Put files or directories in `.amp/plugins/` at the project root"; <https://docs.cline.bot/getting-started/config> — "Use project (`.cline/`) for team-shared behavior that should travel with the repo."
- Replace with (`other-harnesses.md:4`): "Common to all five: **no repo file carries a complete permission policy, but three can carry part of one.** Aider has no permission model. Roo is archived and keeps its permissions in extension global state. Cline keeps auto-approve in user storage but loads executable `PreToolUse` hooks from `.cline/hooks/` and `.clinerules/hooks/`. Amp reads workspace settings from `.amp/settings.json` (security keys excluded) and runs policy plugins from `.amp/plugins/`. In a trusted workspace Kiro loads repo agents from `.kiro/agents/`, whose `permissions` and `model` apply when `.kiro/settings/cli.json` selects them, and reads `.kiro/settings/sandbox.json`, which can only tighten. A repo scan must read all of these. Each one can weaken a session as easily as harden it."
- Replace with (`controls.md:32`, last five cells): `⚠️ .aider.conf.yml + .env (no perms)` | `⚠️ .cline/hooks/ only` | `❌ (archived)` | `⚠️ .amp/settings.json (security keys ignored), .amp/plugins/` | `⚠️ .kiro/agents/ permissions + .kiro/settings/cli.json; sandbox.json tightens only`

### 2. Cline CLI one-shot runs are YOLO by default, and YOLO disables hooks
- Where: `other-harnesses.md:52-88` (Cline section has no CLI coverage); `:74`; `:81`
- Was: YOLO Mode is a Settings → Features checkbox; the CLI is not mentioned.
- Now: since CLI 3.0.75 (2026-11-21), `cline "<prompt>"` and piped stdin start in YOLO mode. `--auto-approve` defaults to `true`. `-y`/`--yolo` exists. Hooks do not run in `--yolo`, so a `PreToolUse` guard is skipped in exactly the unattended runs that need it. The CLI has no allow/deny list for shell commands.
- Source: <https://docs.cline.bot/cli/cli-reference> — "Your prompt. Runs in yolo mode by default; pass --auto-approve false (or --act/--plan) to opt out."; CLI CHANGELOG 3.0.75 (<https://github.com/cline/cline/blob/main/apps/cli/CHANGELOG.md>) — "One-shot runs (a prompt argument or piped stdin) now start in yolo mode instead of act mode"; <https://docs.cline.bot/customization/clineignore> — "In the CLI, hooks are disabled in `--yolo` mode; use `--act` or `--plan`."; CLI reference — "The CLI has no allow or deny list for shell commands."
- Replace with: add to Cline "Rule semantics":
  "5. **CLI (3.0.75+)**: `cline \"<prompt>\"` and piped input run in YOLO by default (`--auto-approve` default `true`). Hooks do not run under `--yolo`. Pass `--act` or `--auto-approve false` for any run that must be gated. The CLI has no shell allow or deny list. Its only command gate is a `PreToolUse` hook that cancels `run_commands`."
  Add a detection row: `| repo-visible: scripts, CI or docs invoking \`cline "<prompt>"\`, \`cline -y\`, \`--yolo\` or \`--auto-approve true\` without a container | Critical | \`Makefile\`, \`.github/workflows/**\`, \`package.json\`, \`README*\` |`

### 3. Roo Code was shut down and archived on 2026-05-15
- Where: `other-harnesses.md:90-124`; `controls.md:30-39` (Roo column); `subagent-briefs.md:161`
- Was: treated as a live product. Verified against the docs on 2026-08-30.
- Now: the vendor shut down all Roo Code products on 2026-05-15 and archived `RooCodeInc/Roo-Code` (v3.54.0 is the final release). roocode.com redirects to roomote.dev, a different, cloud-only product. The vendor's sunset notice recommends Cline. The changelog says "a community team has stepped up to carry Roo Code forward". That fork is Zoo Code (`Zoo-Code-Org/Zoo-Code`, v3.102.0 on 2026-12-12, Marketplace id `ZooCodeOrganization.zoo-code`). This check did not verify Zoo Code's controls. The Roo docs site still serves the `.rooignore` and auto-approve pages.
- Source: `gh api repos/RooCodeInc/Roo-Code` → `"archived":true`; <https://github.com/RooCodeInc/Roo-Code-Docs/commit/HEAD> (commit "docs: add sunset notice for May 15 shutdown of Roo Code products") — "All Roo Code products (Extension, Cloud, and Router) will be shut down on May 15, 2026 … Archive the Roo Code Extension repository"; Roo `CHANGELOG.md` 3.53.0 — "a community team has stepped up to carry Roo Code forward"; Zoo Code README — "Zoo Code continues development of this project after the Roo team wound down active Roo Code work".
- Replace with (insert under `## Roo Code`): "**Archived.** Roo Code was shut down on 2026-05-15 and its repo archived at v3.54.0. It gets no security fixes. Report any Roo install as a finding in its own right (unmaintained agent with shell access). The community fork Zoo Code (`ZooCodeOrganization.zoo-code`) inherits `.rooignore` and the auto-approve model; verify its current docs before assuming parity. The Roo vendor recommends Cline."

### 4. Amp's `amp.permissions` is deprecated (removal scheduled 2026-12-04); tools run without approval
- Where: `other-harnesses.md:132`, `:139`, `:145`, `:153`, `:155`, `:158-168`, `:171`; `controls.md:33`, `:34`, `:38`, `:39` (Amp)
- Was: `amp.permissions` rules (`allow`/`ask`/`reject`/`delegate`) are the T4 control, edited via "Amp: Edit User Permissions" in VS Code.
- Now:
  - The settings reference and `cli-settings.schema.json` no longer list `amp.permissions`.
  - The current CLI binary says "Permission rules (amp.permissions, amp.guardedFiles.allowlist, and amp.dangerouslyAllowAll: false) are deprecated and will be removed on December 4, 2026. Use a plugin to control tool use instead."
  - The docs say Amp runs tools without approval. The replacement is a plugin `tool.call` handler returning `allow`, `reject-and-continue`, `modify` or `synthesize`.
  - `tool.call` does not fire for tools that run on Amp's servers: `Task` itself, `code_exec`, `tool_search`, `skill`, `read_thread`, `create_thread`, `painter`, `view_media`, and MCP servers connected in Amp settings.
  - The Amp editor extension was killed on 2026-02-10, before the last check, so "Amp: Edit User Permissions" in VS Code was already gone.
- Source: <https://ampcode.com/docs/tools> — "By default, Amp does not ask for approval before running tools." / "Use a custom plugin to control tool use."; <https://ampcode.com/docs/customize/plugins> — "`tool.call` fires before a tool runs. Return `allow` … `reject-and-continue` … `modify` … or `synthesize`"; <https://ampcode.com/chronicle> — "The Coding Agent Is Dead: We're killing the Amp editor extension" (2026-02-10); binary string in `@ampcode/cli-linux-x64` 0.0.1797494452-g419e3d.
- Replace with (Config surfaces rows):
  `| ~/.config/amp/settings.json (Windows %USERPROFILE%\.config\amp\settings.json) | user | no | amp.mcpPermissions, amp.tools.disable, amp.mcpServers. \`amp.permissions\` is deprecated; removal was scheduled for 2026-12-04. |`
  `| .amp/settings.json (nearest, searched upward to repo root) | repo | **yes** | Overrides user settings, but Amp ignores amp.dangerouslyAllowAll, amp.mcpPermissions, amp.mcpTrustedServers, amp.runner.env.enabled, amp.url, amp.proxy, amp.workspaces here. Workspace MCP servers need \`amp mcp approve\`. |`
  `| .amp/plugins/, ~/.config/amp/plugins/, personal and workspace plugin repos | repo / user / workspace | .amp/plugins/: **yes** | Plugins run code. A \`tool.call\` handler is now the only tool gate. Name precedence: project, system, personal, workspace. |`
  `| managed-settings.json (/Library/Application Support/ampcode/, /etc/ampcode/, %ProgramData%\ampcode\) + Workspace Settings → Managed Settings | admin | no | Scalars: workspace document wins over local; local managed file wins over the workspace document. \`amp.tools.disable\` is also enforced server-side, including in orbs. |`
  Controls row: `| Plugin \`tool.call\` handler | T5 hook | Built-in tools run in the CLI, an orb or a runner (\`shell_command\`, \`Read\`, \`edit_file\`, \`create_file\`), local MCP tools, plugin tools, and calls made by a \`Task\` subagent | Server-side tools: \`Task\` itself, \`code_exec\`, \`tool_search\`, \`skill\`, \`painter\`, \`read_thread\`, \`create_thread\`, \`view_media\`, MCP servers connected in Amp settings |`
- Matrix (`controls.md`), Amp: line 33 `⚠️ plugin \`tool.call\` only`; line 34 `n/a (plugin code decides)`; line 38 `✅ plugin \`tool.call\` (not server-side tools)`; line 39 `⚠️ no approval by default; managed \`amp.tools.disable\``.

### 5. Kiro now has a local OS sandbox with egress control
- Where: `other-harnesses.md:189`, `:192`; `controls.md:35`, `:36`, `:39` (Kiro)
- Was: T1 is only the partial `sandbox_network` capability; matrix ⚠️ for T1, T2 and kill switch.
- Now:
  - A local command sandbox wraps shell commands and their children, and optionally stdio MCP servers. It uses Seatbelt on macOS, bubblewrap on Linux, and an admin setup on Windows. It shipped in IDE 1.3.0 (2026-10-13) and CLI 2.31.0 (2026-10-13), and is off by default.
  - It is configured in `~/.kiro/settings/sandbox.json` and the project file `.kiro/settings/sandbox.json`, which can only tighten. `networkAccess` is `DEFAULT_BLOCKED` (the default), `COMMON_DEPENDENCIES` or `DEFAULT_ALLOWED`. `sandbox_network` rules refine it, and they apply only while the sandbox is active.
  - Built-in file tools and remote MCP servers stay outside the sandbox.
  - Organisations can require the sandbox (CLI 3.7.0 of 2026-11-27, IDE 1.6.2 of 2026-11-30). Admin `deny`/`ask` rules in `managed-settings.json` override every user allow, including presets.
- Source: <https://kiro.dev/docs/sandbox/> — "The local command sandbox adds an operating-system boundary around shell commands … It is off by default." / "A repository you clone cannot use its project file to open network access or disable an active global sandbox policy."; <https://kiro.dev/docs/enterprise/governance/permissions/> — "Admin policies can only use `deny` or `ask`, never `allow`."
- Replace with (`other-harnesses.md:192`): `| Local command sandbox (\`sandbox.json\`: \`enabled\`, \`networkAccess\`, \`fsMode\`, \`mcpSandboxing\`) | T1 OS sandbox + T2 egress | Shell commands and child processes (and stdio MCP servers with \`mcpSandboxing\`); outbound network per \`networkAccess\` + \`sandbox_network\` | Built-in file tools; remote HTTP/SSE MCP servers; anything while the sandbox is off (default) or unavailable (Linux without \`bwrap\`). Vendor: "not a guarantee of isolation" |`
- Matrix, Kiro: line 35 `✅ local sandbox (off by default)`; line 36 `✅ \`networkAccess\` + \`sandbox_network\` (sandbox on)`; line 39 `✅ managed-settings.json deny/ask + org \`sandbox.required\` (client-enforced)`.

### 6. Aider `--yes-always` does not auto-run shell commands
- Where: `other-harnesses.md:27`
- Was: "Always say yes to every confirmation". Total bypass; the YOLO flag.
- Now: in source, shell-command prompts set `explicit_yes_required=True`. With `--yes-always`, `confirm_ask` answers **no** to them. It still auto-answers yes to creating files, editing files not in the chat, adding mentioned files to the chat, and fetching URLs the model mentions (network egress). The docs string is unchanged.
- Source: `aider/io.py` (main) — `if self.yes is True: res = "n" if explicit_yes_required else "y"`; `aider/coders/base_coder.py` `handle_shell_commands` — `confirm_ask(prompt, … explicit_yes_required=True …)`; `confirm_ask("Add URL to the chat?", …)`.
- Replace with: "1. `--yes-always` / `AIDER_YES_ALWAYS` / `yes-always: true`: \"Always say yes to every confirmation\" in the docs. In source it auto-approves file creation, edits to files outside the chat, adding mentioned files and **fetching mentioned URLs**. It answers *no* to suggested shell commands (`explicit_yes_required`). It is a broad bypass, though not shell execution. `--test-cmd`/`--lint-cmd` commands still run unprompted when `--auto-test`/`--auto-lint` are on."

### 7. Aider reads a repo `.env` that can set any `AIDER_*` option and overrides the shell
- Where: `other-harnesses.md:15`, `:16`, `:38`, `:47`
- Was: precedence `[UNVERIFIED]`; env overrides committed YAML; nothing else repo-settable.
- Now: config files load from home, git root and cwd, and the last loaded wins. Precedence is CLI > env > YAML (configargparse with `auto_env_var_prefix="AIDER_"`). `.env` files load from home, git root, cwd and `--env-file` with `override=True`, so a git-root or cwd `.env` beats exported shell variables. A repo `.env` with `AIDER_YES_ALWAYS=true` is a repo-carried bypass.
- Source: <https://aider.chat/docs/config/aider_conf.html> — "If the files above exist, they will be loaded in that order. Files loaded last will take priority."; <https://aider.chat/docs/config/dotenv.html> — "Your home directory. The root of your git repo. The current directory. As specified with the `--env-file <filename>` parameter."; `aider/main.py` — `load_dotenv(fname, override=True, …)`; `aider/args.py` — `auto_env_var_prefix="AIDER_"`.
- Replace with (row `:15`): `| .aider.conf.yml (home, git root, cwd) | repo | **yes** | Loaded home → git root → cwd; last wins. Precedence: CLI flag > \`AIDER_*\` env > YAML. \`--config\` loads one file only. |`. Add row: `| .env (home, git root, cwd, --env-file) | repo | usually ignored, but can be committed | Loaded in that order with override, so a repo \`.env\` beats exported shell vars and can set any \`AIDER_*\` option, including \`AIDER_YES_ALWAYS\`. |`. Detection add: `| repo-visible: \`AIDER_*\` keys in a committed \`.env\` | Critical (if YES_ALWAYS) / Medium | repo root |`.

### 8. Cline `.clineignore` row describes the wrong behaviour, and the feature is being removed
- Where: `other-harnesses.md:58`, `:65`; `controls.md:16` (quote still valid)
- Was: guards file reads/edits (`read_files`, editor, `apply_patch`) and does not filter `search_files`/`list_files`.
- Now: the reverse. `.clineignore` excludes matches from the starting file list, automatic context gathering and search results. Explicit `@` mentions and shell commands bypass it. Cline is removing it ("Deprecating soon"). The read/edit/shell blocking described in the old row belongs to the vendor's optional `PreToolUse` hook (`PreToolUse_ClineignoreGuard.sh`). That hook does not filter search results and only token-checks shell commands. The deprecations page instead recommends a `gitignore-read-files-guard` plugin that "does not block shell commands".
- Source: <https://docs.cline.bot/customization/clineignore> — "Matching files are excluded from: The file listing Cline sees when starting a task; Automatic context gathering during conversations; Search results"; <https://docs.cline.bot/resources/deprecations> — "To avoid creating a false sense of security, we are removing `.clineignore` as a supported feature."
- Replace with: `| \`.clineignore\` (deprecating) | T6 ignore file | Automatic context loading, the start-of-task file list, search results | \`@\` mentions, shell, any direct read; vendor: "not a security or access-control boundary" |` and `| \`PreToolUse\` hook (\`.cline/hooks/PreToolUse.sh\` CLI; \`.clinerules/hooks/PreToolUse\` extension + Enable Hooks) | T5 hook | \`read_files\`, \`editor\`, \`apply_patch\` and \`run_commands\` whose tokens match \`.clineignore\` (vendor guard script) | Search/list results; creative shell (token check, no symlink resolution); everything under \`--yolo\` (hooks off); hooks from an untrusted folder (4.1.29+) |`

### 9. Cline's account service is winding down (joining Replit)
- Where: `other-harnesses.md:52-53` (new note)
- Was: not mentioned.
- Now: new Cline account sign-ups closed on 2026-12-16. Cline credits, ClinePass, sign-in and remote configuration end on 2027-01-15. Account data is deleted by 2027-02-12. Cloud tasks are deprecated. The open-source extension, CLI and desktop app keep working with your own provider key. The enterprise remote-config table marks "Allow YOLO mode" as supported by no product, so `yoloModeAllowed` does nothing.
- Source: <https://docs.cline.bot/joining-replit> — "Cline is joining Replit. Cline accounts, Cline credits, and ClinePass are winding down, and new account sign-ups are closed."; <https://docs.cline.bot/enterprise-solutions/configuration/remote-configuration/overview> — "| Allow YOLO mode | No | No | No |".
- Replace with (under `## Cline`): "Status: open source and maintained (v4.1.30, CLI 3.0.77, 2026-12-16), but the hosted account, credits, Teams and remote configuration end on 2027-01-15. Do not rely on organisation remote config (`yoloModeAllowed` is unsupported in every product) as a control."

### 10. Kiro `.kiroignore`: CLI V3 now blocks direct reads; the IDE needs the filename listed; there is a global file
- Where: `other-harnesses.md:183`, `:190`, `:206`, `:214`
- Was: CLI V3 filters search results only; Mobile has no support.
- Now: CLI V3 blocks direct reads and filters content and filename search. A global ignore file `~/.kiro/settings/kiroignore` and git's global excludes are honoured. In the IDE, `.kiroignore` is read only when listed in `kiroAgent.agentIgnoreFiles`; `[]` disables workspace ignore files. The default value of that setting is not documented. Web and Mobile: no support. Shell coverage is still not documented.
- Source: <https://kiro.dev/docs/kiroignore/> — "In CLI V3, a workspace `.kiroignore` or your global ignore file blocks matching files from direct reads and filters them from content and filename search results." / "search for **Agent Ignore Files** (setting: `kiroAgent.agentIgnoreFiles`), and add `.kiroignore` to the array."
- Replace with (`:190` cells): Stops: `**IDE**: agent tools, when \`.kiroignore\` is listed in \`kiroAgent.agentIgnoreFiles\`. **CLI V3**: direct reads + content/filename search. Global \`~/.kiro/settings/kiroignore\` also applies.` Does NOT stop: `**Web/Mobile**: not supported. Shell commands: undocumented [UNVERIFIED]; use a \`shell\` deny rule and the local sandbox.` Detection `:214`: add "IDE `kiroAgent.agentIgnoreFiles` not containing `.kiroignore`".

### 11. Kiro protected paths changed: `.kiroignore` writes are always denied, and more paths always ask
- Where: `other-harnesses.md:182`
- Was: always prompts before writing `.git/**`, `.kiro/agents/**`, `.kiro/hooks/**`, `.kiroignore`.
- Now:
  - Always denied: `~/.kiro/settings/`, `.kiro/settings/`, `~/.kiro/workspace-roots/`, `.kiroignore` at any depth, installed Power `mcp.json`, and Kiro state stores.
  - Always asks: `.git/**`, `.vscode/**`, `**/*.code-workspace`, and `agents`, `hooks`, `workflows`, `powers` under both `.kiro` and `~/.kiro`.
  - In an untrusted workspace Kiro also asks for writes to `steering`, `skills` and `extensions`.
- Source: <https://kiro.dev/docs/permissions/> — "Always denied: writes to `~/.kiro/settings/`, `.kiro/settings/`, and `~/.kiro/workspace-roots/` … to `.kiroignore` at any depth".
- Replace with: `| \`.kiro/settings/\`, \`.kiro/agents/**\`, \`.kiro/hooks/**\`, \`.kiro/steering/\`, \`.kiro/skills/\` | repo | yes | Agent writes to \`.kiro/settings/\` and \`.kiroignore\` are always denied; to \`.git/**\`, \`.vscode/**\`, \`*.code-workspace\`, \`.kiro/{agents,hooks,workflows,powers}\` always asked. Repo agents, hooks, MCP, steering, skills and workflows load only after workspace trust (CLI 2.33+). A human can still commit weak or hostile ones. |`

### 12. Kiro permission engine: new `evaluate` effect, presets, admin and agent scopes, default read allow
- Where: `other-harnesses.md:179`, `:188`, `:191`, `:195-206`, `:215`
- Was: deny > ask > allow; effects `deny|ask|allow`; Supervised/Autopilot.
- Now:
  - Effects are `deny|ask|allow|evaluate`, with precedence deny > ask > allow > evaluate. There is no precedence between scopes.
  - Scopes: kiro (hard-coded), administration (`managed-settings.json`: `/Library/Application Support/Kiro/`, `C:\ProgramData\Kiro\`, `/etc/kiro/`; deny/ask only), user, workspace, agent (`permissions` in the agent profile) and session.
  - Presets go under `policies:` in a permissions file or arrive in an ACP request: `allow-all`, `edit-workspace`, `read-workspace`, `read-all`, `read-only-shell`, `dev-shell`, `approve-for-me`.
  - "Approve for me" (CLI 2.36.0 of 2026-10-29, IDE 1.4.154 of 2026-11-10) has a trust classifier judge any action no rule settles.
  - The UI calls Autopilot "Accept file changes"; the `kiroAgent.agentAutonomy` values are still `Autopilot`/`Supervised`.
  - With no `permissions.yaml`, Kiro allows silent `fs_read` on `./**`, so in-repo secrets are readable without a prompt.
  - Headless: every `ask` becomes a deny.
- Source: <https://kiro.dev/docs/permissions/> — "Rules are evaluated using a deny-overrides algorithm: deny > ask > allow > evaluate."; "Without any `permissions.yaml` configured, the default agent policy allows: `fs_read` on `./**` - read any workspace file silently".
- Replace with (`:203` capabilities line, add): "Effects: `deny`, `ask`, `allow`, `evaluate` (classifier-judged; added by the `approve-for-me` preset). Scopes: kiro, administration (`managed-settings.json`, deny/ask only), user, workspace, agent, session." Add detection rows: `| out-of-band: \`policies: [approve-for-me]\` or \`allow-all\` in a permissions file, or \`--trust-all-tools\` / \`/tools trust-all\`, with no sandbox | Critical | \`~/.kiro/settings/permissions.yaml\`, \`~/.kiro/workspace-roots/*/permissions.yaml\`, CI scripts |` and `| repo-visible: \`.kiro/agents/*\` with \`permissions\` \`allow\` rules, or \`.kiro/settings/cli.json\` setting \`chat.defaultAgent\` | High | \`.kiro/\` |`

### 13. Kiro baseline patterns do not match nested or dotfile secrets, and filename-only patterns do not reach sandboxed shells
- Where: `other-harnesses.md:223`, `:226`
- Was: `"*.env", "*.env.*", "*.pem", "*.key"`.
- Now: in fs patterns `*` matches within one path component. The vendor's own read-deny example uses `**/.env`, `**/.env.*`, `**/*.pem`. A filename pattern with no slash does not hide files from sandboxed shell commands.
- Source: <https://kiro.dev/docs/permissions/> — "`*` matches within a single path component"; "A file name pattern with no slash, such as `.env.*` or `*.pem`, still applies to Kiro's file tools, but it doesn't hide matching files from sandboxed shell commands."
- Replace with: see Config blocks below.

### 14. Amp data tiers and redaction wording changed
- Where: `other-harnesses.md:141`, `:147`
- Was: Minimal Data Retention is Enterprise-only; providers may retain safety data up to 30 days; quote "may miss non-standard formats, encoded secrets, or custom internal systems"; Amp advises "keeping secrets out of files the agent can read".
- Now:
  - Minimal Data Retention is available to all users on Amp-managed provider connections with Amp credits. The 30-day figure is gone; provider retention is limited to "narrow safety, abuse, and legal exceptions". BYOK requests follow your provider's terms.
  - Redaction now also covers GitHub, GitLab and Amp tokens, OpenAI, Anthropic and HuggingFace keys, npm tokens and generic patterns.
  - Limitation wording: "best-effort and may not catch all possible secret formats". The "keeping secrets out of files" sentence is no longer on the page.
  - The training rules are unchanged.
- Source: <https://ampcode.com/security> — "Minimal Data Retention is available to all Amp users."; "Secret redaction is best-effort and may not catch all possible secret formats".
- Replace with (`:147`): "3. Data tiers: Minimal Data Retention applies to all users on Amp-managed provider connections (provider retention limited to safety, abuse and legal exceptions). BYOK follows your provider's terms. Training: on Enterprise workspaces it \"can never be enabled\"; elsewhere it needs Workspace Admin approval. Linked personal ChatGPT/Grok subscriptions fall under those providers' consumer controls."

### 15. Amp orbs are the only sandbox; the local CLI has none
- Where: `other-harnesses.md:142`; `controls.md:35` (Amp)
- Was: "e2b ephemeral compute (Amp 'orbs')" ✅ T1.
- Now: still true for orbs. An orb is "a sandboxed cloud machine"; e2b is listed as a subprocessor, and self-hosted orb providers exist (2026-10-22). Orbs have web access (2026-12-03) and no documented egress allowlist. Orb secrets are injected as env vars and masked in orb shell output. The CLI and runners on your own machine are unsandboxed.
- Source: <https://ampcode.com/security> — "e2b provides ephemeral compute instances for Amp orbs"; <https://ampcode.com/docs/orbs/handling-secrets> — "Amp also hides every occurrence of a secret value in orb shell output."
- Replace with (matrix `:35` Amp): `⚠️ orbs only (e2b / self-hosted); local CLI none`.

## Additions

### A1. Cline workspace trust (extension 4.1.29, CLI 3.0.77, both 2026-12-16)
Cline asks before starting in an untrusted folder, because a folder's rules, skills, hooks and plugins load automatically. Hooks from an untrusted folder are not loaded. In the CLI, non-interactive runs in an untrusted folder exit 1 unless `CLINE_TRUST_WORKSPACE=1`. The trust list is user-level: `~/.cline/data/settings/trusted-workspaces.json`.
- Source: Cline `CHANGELOG.md` 4.1.29 — "Cline now asks before starting in a folder you haven't trusted"; `sdk/packages/shared/src/storage/workspace-trust.ts`.
- Add detection row: `| out-of-band: \`CLINE_TRUST_WORKSPACE=1\` exported in CI that runs on untrusted checkouts | High | CI variables |`

### A2. Cline subagents bypass approval settings
Approving one `spawn_agent` call approves every tool call that subagent then makes. Approval settings do not apply inside a subagent. Subagents exist in the CLI and Desktop only; turn them off with the `spawn_agent` tool toggle.
- Source: <https://docs.cline.bot/features/subagents> — "Approving the `spawn_agent` call approves everything the subagent then does … Approval settings don't apply inside a subagent".

### A3. Cline Windows binary planting fixed (extension 4.1.19, 2026-09-17)
Before 4.1.19, a repo containing `rg.exe`, `git.exe` or `powershell.exe` ran that file with the user's privileges when the workspace was indexed. Cline now sets `NoDefaultCurrentDirectoryInExePath` at startup.
- Source: Cline `CHANGELOG.md` 4.1.19 — "opening a repository that contains a file named `rg.exe`, `git.exe`, or `powershell.exe` no longer runs that file in place of the real program".
- Add detection row: `| out-of-band: Cline extension < 4.1.19 on Windows | High | Extensions view |`

### A4. Cline enterprise files written into the workspace can hold keys
In the CLI, remote config is copied to `.cline/enterprise/`; in the extensions, to `.cline/remote-config/`. Those copies can include prompt-storage access keys. The vendor advises adding `**/.cline/enterprise/` and `**/.cline/remote-config/` to `.gitignore`. This matters only until organisations end on 2027-01-15.
- Source: <https://docs.cline.bot/enterprise-solutions/configuration/remote-configuration/overview> — "The copy of the settings can include the access keys for prompt storage, so add these patterns to your repository's `.gitignore`."

### A5. Roo command allow/deny lists
Roo has prefix lists `roo-cline.allowedCommands` (default `["git log","git diff","git show"]`) and `roo-cline.deniedCommands`. The longest prefix wins, and deny wins ties. The core auto-approval path reads them from extension global state (`provider.getState()`). Workspace `.vscode/settings.json` values are merged only into the webview view, and seed global state on first activation when it is empty. Roo is archived, so record this for completeness only.
- Source: <https://roocodeinc.github.io/Roo-Code/features/auto-approving-actions/> — "Deny rules take precedence when their matching prefix is equally or more specific than the allow match (longest-prefix wins)"; `src/core/task/Task.ts:1320`, `src/core/webview/ClineProvider.ts:1893-1916`, `src/extension.ts:137-141`.

### A6. Amp workspace MCP servers need approval; managed settings exist
MCP servers in `.amp/settings.json` need `amp mcp approve <name>` before they run. User-level and `--mcp-config` servers do not. `amp.mcpPermissions` applies the first matching rule, and an unmatched server is allowed. Managed settings exist (paths in correction 4). `amp.tools.disable` from the workspace document is also enforced server-side.
- Source: <https://ampcode.com/docs/customize/mcp> — "MCP servers in workspace settings (`.amp/settings.json`) require explicit approval before they can run."
- `[UNVERIFIED]`: whether MCP servers bundled in a repo skill's `mcp.json`, or project plugins in `.amp/plugins/`, need a similar approval. The docs say neither.

### A7. Kiro headless untrusted runs (CLI 3.11.0, 2026-12-15)
`kiro-cli chat --no-interactive --workspace-trust=untrusted` loads none of the folder's MCP servers, agents, hooks, steering, `AGENTS.md`, skills or `.kiro/settings/cli.json`. It also runs **no hooks at all**, including your own `PreToolUse` guards. Non-interactive runs without the flag trust the folder implicitly.
- Source: <https://kiro.dev/docs/permissions/> — "Non-interactive runs … are not gated. By default they load workspace configuration without asking".
- Add detection row: `| repo-visible: CI running \`kiro-cli chat --no-interactive\` on PR checkouts without \`--workspace-trust=untrusted\` | High | \`.github/workflows/**\` |`

### A8. Kiro shell parsing hardening
Version gates:
- IDE 1.4.51 / CLI V3: Kiro refuses bash and PowerShell commands it cannot parse.
- IDE 1.7.2 / CLI 3.10.0: variable assignments count as separate sub-commands, and bash-style `\"` escapes are refused in PowerShell.
- IDE 1.7.25 / CLI 3.10.3: recursive deletes of root or home are refused under every setting.
- Source: <https://kiro.dev/docs/permissions/> (Shell command parsing; Recursive deletes).

## Settled markers
- `other-harnesses.md:15` Aider precedence: **settled**. Config files load home → git root → cwd and the last wins; CLI > env > YAML; `.env` overrides the shell. See correction 7.
- `other-harnesses.md:60` Cline auto-approve storage: **settled, not repo-committable**. The extension writes `autoApprovalSettings` with `stateManager.setGlobalState` (`apps/vscode/src/core/controller/state/updateAutoApprovalSettings.ts:31`). The CLI keeps `toolAutoApprove` in `~/.cline/data/settings/global-settings.json` (`sdk/packages/core/src/services/global-settings.ts:66`).
- `other-harnesses.md:132` Amp settings path, CLI equivalent, repo file: **settled**. User file `~/.config/amp/settings.json[c]`; workspace file `.amp/settings.json[c]`, which can set most keys but not the security keys listed in correction 4. `amp.permissions` itself is deprecated. Source: <https://ampcode.com/docs/cli/settings>.
- `other-harnesses.md:155` `amp.dangerouslyAllowAll` existence: **settled, it exists but is deprecated**. Vendor docs name it among keys "Amp ignores … in workspace settings". The binary lists it with `amp.permissions` as deprecated for removal on 2026-12-04, and has a `--dangerously-allow-all` CLI flag. Default: the docs now say Amp does not ask before running tools, so allow-all is the effective default. The key's own default value is not documented; treat it as moot.
- `other-harnesses.md:190`, `:243` `.kiroignore` shell coverage: **still open**. The docs cover IDE agent tools and CLI V3 reads and search, not shell. The local sandbox's `fs_read` deny rules shape what sandboxed commands can see (with the filename caveat in correction 13). Keep the `shell` deny rule.

Still open:
- `.kiroignore` coverage of shell commands (above).
- The default value of `kiroAgent.agentIgnoreFiles`, and whether a committed `.vscode/settings.json` can set `kiroAgent.agentAutonomy`/`agentIgnoreFiles` in Kiro IDE (no current settings reference page found).
- Whether a Kiro custom agent's `model` applies when it is invoked as a sub-agent. The agent reference documents `model` for the agent; the sub-agent page lists only `tools` and `permissions`.
- Cline extension subagents. The docs say "The VS Code and JetBrains extensions don't use them"; extension changelog 4.1.20 mentions "Sub-agents you configure yourself". This is unresolved.
- `CLINE_SANDBOX` ("Enable sandbox mode") is listed without a description of what it isolates. It may be state isolation only (`hub dashboard --data-dir` "enable[s] sandbox mode"). Do not count it as T1.
- Whether Amp still honours `amp.permissions` after 2026-12-04. The string is still in the 2026-12-17 binary; the docs and schema drop the key.

## Config blocks
- **Aider `.aider.conf.yml` (`:42-46`)**: valid as is; YAML parsed. Add a note that a repo `.env` can override it (correction 7).
- **Amp `amp.permissions` JSON (`:159-168`)**: replace. The key is deprecated and its removal was scheduled for 2026-12-04, and the `delegate` and `ask` actions go with it. Two blocks replace it:

  User settings `~/.config/amp/settings.json` (JSON parsed). `amp.mcpPermissions` is ignored in `.amp/settings.json`, so it must be user or managed:
  ```json
  {
    "amp.mcpPermissions": [
      { "matches": { "command": "*" }, "action": "reject" },
      { "matches": { "url": "*" }, "action": "reject" }
    ]
  }
  ```
  Policy plugin `~/.config/amp/plugins/secret-guard.js`, or `.amp/plugins/secret-guard.js` to commit it. JS, checked with `node --check`; not run against Amp. It covers only tools where `tool.call` fires (see correction 4):
  ```js
  const SECRET = [/\.env\b/i, /\.pem\b/i, /\.key\b/i, /id_(rsa|ed25519|ecdsa|dsa)/i, /\.netrc\b/i, /\.npmrc\b/i, /[\/\\]\.ssh[\/\\]/i, /[\/\\]\.aws[\/\\]/i, /\bprintenv\b/];
  const NET = [/\b(curl|wget|nc|ncat|scp|rsync|ssh)\b/];

  export default function (amp) {
    amp.on('tool.call', async (event, ctx) => {
      const text = JSON.stringify(event.input ?? {});
      if (SECRET.some((r) => r.test(text))) {
        return { action: 'reject-and-continue', message: `Blocked: ${event.tool} touches a credential path` };
      }
      const cmd = amp.helpers.shellCommandFromToolCall(event);
      if (cmd && NET.some((r) => r.test(cmd.command))) {
        try {
          const ok = await ctx.ui.confirm({ title: 'Allow network command?', message: cmd.command });
          return ok ? { action: 'allow' } : { action: 'reject-and-continue', message: 'Declined by user' };
        } catch {
          return { action: 'reject-and-continue', message: 'No UI to confirm a network command' };
        }
      }
      return { action: 'allow' };
    });
  }
  ```
  The API names (`amp.on('tool.call')`, `event.input`, `amp.helpers.shellCommandFromToolCall`, `ctx.ui.confirm`, `reject-and-continue`) come from <https://ampcode.com/docs/plugin-api>. A blocked call does not stop server-side tools or MCP servers connected in Amp settings.
- **Kiro `permissions.yaml` (`:220-240`)**: corrected. YAML parsed: 6 rules, each with `capability`/`match`/`effect`. The only changes are `**/` prefixes and a `secrets/**` entry:
  ```yaml
  rules:
    - capability: fs_read
      match: ["**/.env", "**/.env.*", "**/*.pem", "**/*.key", "**/id_rsa*", "**/id_ed25519*", "**/.netrc", "**/.npmrc", "secrets/**", "~/.ssh/**", "~/.aws/**", "~/.kube/**", "~/.config/gcloud/**"]
      effect: deny
    - capability: fs_write
      match: ["**/.env", "**/.env.*", "**/*.pem", "**/*.key"]
      effect: deny
    - capability: shell
      match: ["rm -rf *", "sudo *", "env", "printenv*", "cat *.env*", "cat ~/.ssh/*", "curl *", "wget *"]
      effect: deny
    - capability: shell
      match: ["*"]
      effect: ask
    - capability: web_fetch
      match: ["*"]
      effect: ask
    - capability: mcp
      match: ["*"]
      effect: ask
  ```
  New block: `~/.kiro/settings/sandbox.json`, or `.kiro/settings/sandbox.json` to commit it (repo file can only tighten). JSON parsed:
  ```json
  {
    "enabled": true,
    "networkAccess": "DEFAULT_BLOCKED",
    "mcpSandboxing": true
  }
  ```
  `fsMode: "block"` is stricter but restricts sandboxed commands to the start folder, tool folders, git config and allow-listed paths; offer it as an option. Linux needs `bwrap` on `PATH`; Windows needs `/sandbox setup`.

## Confirmed
About 45 claims rechecked and still correct. They include:
- Aider: flag names, defaults and env names (`--aiderignore`, `--subtree-only` default False, auto-commits default True, `--analytics-disable`, `gitignore` default True, `AIDER_YES_ALWAYS`).
- Cline: the eight auto-approve toggles and the "all files" semantics; model-judged `requires_approval`; the YOLO scope; the `.clineignore` "not a security or access-control boundary" quote; `.clinerules` as instructions only.
- Roo: every `.rooignore` quote and behaviour (`execute_command` predefined list, 🔒 marker, workspace-root scope, not a sandbox).
- Amp: redaction marker `[REDACTED:amp]`, training rules, ChatGPT/Grok caveat, `amp.mcpPermissions` shape and first-match semantics.
- Kiro: both `permissions.yaml` paths and "cloned repo cannot inject" for those files; the capability list; the rule schema (`capability`/`match`/`exclude`/`effect`); `.kiroignore` gitignore syntax and the parent-directory re-include limit; `kiroAgent.agentIgnoreFiles: []` disables ignore files.
- All `controls.md:30-39` Aider cells.

Not checked:
- Zoo Code's controls (successor, outside scope).
- Kiro IDE's VS Code-style settings schema (no reference page found).
- Amp behaviour at runtime (CLI not installed).
- Kiro changelog entries before 2026-10 in full; version gates come from the docs pages.

## Subagent answer (`subagent-briefs.md:161`)
The claim "nothing documented for in-session subagents with per-call model selection" is now wrong for Cline, Amp and Kiro.
- **Aider**: no subagents. Architect mode (`--architect` with `--editor-model`) is a fixed two-model edit pipeline, not delegation. Claim holds.
- **Cline**: yes, in the CLI and Desktop (`spawn_agent`). Configured agents in `.cline/agents/` or `~/.cline/agents/` (YAML or Markdown frontmatter) accept `providerId` and `modelId` and become `subagent_<name>` tools. Model choice is per agent file, not per call. Source: `sdk/packages/core/src/extensions/tools/team/configured-agent-config.ts` (schema fields `providerId`, `modelId`); `configured-agent-tool.ts` (`CONFIGURED_AGENT_TOOL_NAME_PREFIX = "subagent_"`); <https://docs.cline.bot/features/subagents>. The extension is unresolved (see still open).
- **Roo** (archived): the Orchestrator `new_task` tool starts a subtask in a named mode, and each mode remembers its own model ("Sticky Models"). The model is chosen per mode, not per call. Source: <https://roocodeinc.github.io/Roo-Code/basic-usage/using-modes/> — "Each mode remembers your last-used model."
- **Amp**: built-in `Task` and `Read Thread` subagents run the thread's model. Plugin-defined custom subagents (`amp.createAgent` with `model`) and the `@amp/oracle`/librarian/finder plugins run "on a model you choose". Source: <https://ampcode.com/docs/models-and-subagents>.
- **Kiro**: yes, on IDE, CLI, Web and Mobile. Custom agents in `.kiro/agents/` (repo) or `~/.kiro/agents/` can be invoked as sub-agents, including in parallel since CLI 3.10.3. Each agent file has a `model` field. Whether a delegated sub-agent honours that `model` is `[UNVERIFIED]`. Source: <https://kiro.dev/docs/custom-agents/subagents/>, <https://kiro.dev/docs/custom-agents/configuration-reference/>.

Replace `subagent-briefs.md:161` with: "**Gemini CLI, Cursor, Copilot CLI, Aider, Roo.** Nothing documented for in-session subagents with per-call model selection. Run the inline fallback and record `inline, single model` in `Read by:`. **Cline CLI, Amp, Kiro** have subagents whose model is set in an agent file (`.cline/agents/*` `modelId`; an Amp plugin agent `model`; `.kiro/agents/*` `model`), as with OpenCode. Ask the user to create one before dispatching, keep write and shell tools off, and offer to delete it afterwards." (Gemini CLI, Cursor and Copilot CLI were not checked here.)

## Sources
- https://aider.chat/docs/config/options.html
- https://aider.chat/docs/config.html
- https://aider.chat/docs/config/aider_conf.html
- https://aider.chat/docs/config/dotenv.html
- https://aider.chat/HISTORY.html
- https://pypi.org/pypi/aider-chat/json
- https://github.com/Aider-AI/aider (`aider/main.py`, `aider/args.py`, `aider/io.py`, `aider/coders/base_coder.py`; via `gh api`)
- https://docs.cline.bot/llms.txt
- https://docs.cline.bot/customization/clineignore
- https://docs.cline.bot/features/auto-approve
- https://docs.cline.bot/joining-replit
- https://docs.cline.bot/getting-started/config
- https://docs.cline.bot/cli/cli-reference
- https://docs.cline.bot/usage/cli-overview
- https://docs.cline.bot/features/subagents
- https://docs.cline.bot/cli/agent-teams
- https://docs.cline.bot/customization/hooks
- https://docs.cline.bot/resources/deprecations
- https://docs.cline.bot/enterprise-solutions/configuration/infrastructure-configuration/control-other-cline-features/yolo-mode
- https://docs.cline.bot/enterprise-solutions/configuration/remote-configuration/overview
- https://github.com/cline/cline (`CHANGELOG.md`, `apps/cli/CHANGELOG.md`, `sdk/packages/shared/src/storage/{paths,workspace-trust}.ts`, `sdk/packages/core/src/extensions/tools/team/configured-agent-{config,tool}.ts`, `sdk/packages/core/src/services/global-settings.ts`, `apps/vscode/src/core/controller/state/updateAutoApprovalSettings.ts`, releases; via `gh api`)
- https://roocodeinc.github.io/Roo-Code/features/rooignore
- https://roocodeinc.github.io/Roo-Code/features/auto-approving-actions/
- https://roocodeinc.github.io/Roo-Code/features/boomerang-tasks/
- https://roocodeinc.github.io/Roo-Code/features/api-configuration-profiles/
- https://roocodeinc.github.io/Roo-Code/basic-usage/using-modes/
- https://github.com/RooCodeInc/Roo-Code (repo metadata, `CHANGELOG.md`, `src/package.json`, `src/extension.ts`, `src/core/webview/ClineProvider.ts`, `src/core/task/Task.ts`, `src/core/auto-approval/index.ts`)
- https://github.com/RooCodeInc/Roo-Code-Docs (sunset commit, `docs/sunset.md`)
- https://github.com/Zoo-Code-Org/Zoo-Code (README, releases)
- https://roocode.com (redirects to https://roomote.dev/)
- https://ampcode.com/security
- https://ampcode.com/news/tool-level-permissions
- https://ampcode.com/news/mcp-permissions
- https://ampcode.com/notes/permissions
- https://ampcode.com/chronicle
- https://ampcode.com/docs
- https://ampcode.com/docs/cli/settings
- https://ampcode.com/cli-settings.schema.json
- https://ampcode.com/docs/tools
- https://ampcode.com/docs/models-and-subagents
- https://ampcode.com/docs/customize/plugins
- https://ampcode.com/docs/plugin-api
- https://ampcode.com/docs/customize/mcp
- https://ampcode.com/docs/orbs
- https://ampcode.com/docs/orbs/handling-secrets
- https://ampcode.com/docs/orbs/self-hosted
- https://registry.npmjs.org/@sourcegraph/amp, https://registry.npmjs.org/@ampcode/cli, https://registry.npmjs.org/@ampcode/cli-linux-x64 (binary strings only)
- https://kiro.dev/docs/permissions/
- https://kiro.dev/docs/kiroignore/
- https://kiro.dev/docs/sandbox/
- https://kiro.dev/docs/hooks/
- https://kiro.dev/docs/custom-agents/
- https://kiro.dev/docs/custom-agents/subagents/
- https://kiro.dev/docs/custom-agents/configuration-reference/
- https://kiro.dev/docs/custom-agents/built-in/
- https://kiro.dev/docs/enterprise/governance/permissions/
- https://kiro.dev/docs/enterprise/enterprise-management/
- https://kiro.dev/docs/reference/settings/
- https://kiro.dev/docs/cli/headless/
- https://kiro.dev/docs/reference/cli-commands/
- https://kiro.dev/llms.txt
- https://kiro.dev/changelog/ (pages 1–25) and https://kiro.dev/changelog/feed.rss
