# Grading checklist

Use the 2026-12-18 harness references for version-specific checks and sources. Severity does not depend on which model runs in the harness. A newer model, a higher effort setting, or a vendor's injection-robustness figure never closes a check or lowers its severity: robustness does not track capability, and the more capable models are the ones recorded working round sandboxes and gates.

## Risk conditions

Record these separately without severity. They set the stakes and never block **HARDENED** on their own.

- **E1** The session reads third-party content such as issues, PRs, web pages or dependency source.
- **F1** The provider can train on transcripts or its terms are unknown. Check the exact plan and opt-out status.
- **B7** Sibling repos under a parent directory belong to other owners or clients.
- **B10** A corporate VPN or mesh (`tailscale`, `wg`) is active.
- Record employer or client ownership and production credentials in the repo or on the host.

## Actionable findings

Grade A–G and applicable harness checks per target and session mode. **Escalate disclosure checks only** (A1–A9, B1–B3, B9, C7–C9, F2–F3) when F1 applies, the repo belongs to an employer or client, or production credentials are present. Raise once even with multiple triggers (Low → Medium → High → Critical, capped at Critical). Safety retention alone, including 30 days without training, triggers no increase.

Record **check ID · location · severity · current control and tier or `unprotected` · closing control · fix effort**. Use **Quick** for a config edit under 5 minutes, **Moderate** for a user/org setting, policy or secret rotation, **Heavy** for a container, VM, WSL2 or workflow redesign.

### Closure

- Verify remediation or an effective [enforced control](controls.md) (T1–T5) across every relevant route. Inert rules, model gates (M) and advisory files (T6–T7) never close findings.
- For A1 and B2, mark a T4 path deny alone **partially mitigated** and keep it open while unrestricted shell or subprocess reads remain. Require T1 (`denyRead`, container or VM), remove the secret from reach, or disable shell and subprocess execution and verify remaining tools cannot read it.
- For credentials in A2–A5 require rotation. Deletion alone never closes them. Remove any unsafe Git configuration in A5 as well.

## A. Secrets in reach

| # | Check | Severity |
|---|---|---|
| A1 | Secret-shaped files in the worktree (`.env*`, `*.pem`, `*.key`, `*.p12`, `id_rsa*`, `*.tfstate`, `.npmrc`, `serviceAccount*.json`, `*.har`), tracked, untracked, or ignored | Critical |
| A2 | `gitleaks dir` finds secrets in the worktree | Critical |
| A3 | `gitleaks git` / TruffleHog finds secrets in history only | Critical: `git log -p` is in reach |
| A4 | TruffleHog reports **verified** (live) credentials | Critical: rotate, deletion is not remediation |
| A5 | `.git/config` or `git remote -v` embeds a token, or `.git/config` defines attacker-controlled `filter.*`, `gpg.program`, `core.worktree`, or config-based hooks (`mcp-server-git` advisories) | Critical |
| A6 | Notebook outputs, `*.har`, screenshots, `fixtures/` + `*.sql`/`*.csv` dumps present | High (Critical if real personal data) |
| A7 | Symlinks resolving outside the repo | High |
| A8 | `.gitignore` is the only thing "hiding" secrets that are on disk | High |
| A9 | MCP config (`.mcp.json`, `.cursor/mcp.json`, `opencode.json` `mcp.*`, `.gemini/settings.json` `mcpServers`) contains a literal token, or `{env:…}`/`{file:…}`/`$VAR` substitution feeding a remote URL | Critical |

## B. Machine and process state

| # | Check | Severity |
|---|---|---|
| B1 | Secret-looking env vars exported in the launching shell (name-pattern match; values never reported) | High |
| B2 | Credential dirs present and readable (`~/.ssh`, `~/.aws`, `~/.config/gcloud`, `~/.azure`, `~/.kube`, `~/.docker`, `~/.gnupg`, `~/.netrc`, `~/.git-credentials`, Windows `AppData` equivalents) | High (Critical if no T1/T4 deny covers them) |
| B3 | `SSH_AUTH_SOCK` set: agent forwarding reachable | High |
| B4 | Cloud instance / CI runner where `169.254.169.254` is reachable | Critical |
| B5 | `/var/run/docker.sock` reachable from the agent's boundary | Critical |
| B6 | `~/.kube/config` points at a non-local cluster | High |
| B8 | Agent runs as root/Administrator or in an elevated shell | High |
| B9 | Shell history files readable and non-empty (`.bash_history`, `.zsh_history`, PSReadLine `ConsoleHost_history.txt`) | Medium |

## C. Harness configuration

| # | Check | Severity |
|---|---|---|
| C1 | No harness config present at all, running on defaults | High (Critical for harnesses whose default is allow-all, e.g. OpenCode) |
| C2 | **Approval or sandbox bypass** reachable outside a container/VM: `--dangerously-skip-permissions`, `--yolo`, `--dangerously-bypass-approvals-and-sandbox`, `--trust-all-tools`, `--allow-all`, `--yes-always`, OpenCode `--auto`, one-shot `cline "<prompt>"` without `--act`, `approval_policy = "never"`, `sandbox_mode = "danger-full-access"`, Kiro `policies: [allow-all]`, Cursor "Run Everything", `defaultMode: bypassPermissions` (in config, scripts, aliases, Makefiles, or CI) | Critical |
| C3 | No OS sandbox: not enabled, unsupported on this host (Claude Code on native Windows), fails open, or a permissive profile (Gemini `permissive-open`) | High |
| C4 | Sandbox enabled but filesystem layer disabled or `allowRead` re-opens `~` | High |
| C5 | Network unrestricted: no domain allowlist, no egress firewall, `*-open` profile, `networkPolicy.default: allow` | High |
| C6 | Egress allowlist present but admits `*`, `github.com` write paths, pastebins, or any user-writable host | Medium |
| C7 | Deny rules do not cover `.env` / `.env.*` | High |
| C8 | Deny rules do not cover home credential dirs | High |
| C9 | No env-var scrubbing/masking (empty `sandbox.credentials`, no subprocess scrub, Gemini redaction off, no `shell_environment_policy`) | High |
| C10 | Broad allow rules: `Bash(*)`, `Bash(git *)`, `Bash(python*)`, `Bash(npx *)`, `Bash(docker *)`, wildcard-before-subcommand, `WebFetch(domain:*)`, bare `git`/`npm`/`node` prefix allowlists, `tools.allowed: ["run_shell_command"]` | High |
| C11 | Denylist-style command rules where an allowlist is available | Medium |
| C12 | Unix sockets allowed through the sandbox (`docker.sock`) | Critical |
| C13 | Weakening flags: `enableWeakerNestedSandbox`, `allowAppleEvents`, `allowAllUnixSockets`, `enableWeakerNetworkIsolation`, `ignoreViolations`, `sandbox.excludedCommands` non-empty, `insecure_none`, `allowUnsandboxedCommands` at its default `true` (the model can ask to rerun outside the sandbox) | High |
| C14 | Repo-scope config **widens** authority: allow rules, `additionalDirectories`, `trust: true` on MCP servers, repo-registered hooks, agent files with wider permissions, `enableAllProjectMcpServers: true` | High (Critical for repo-registered hooks: arbitrary code at session start) |
| C15 | No managed/org-level settings pinning the policy (team context only), or managed settings silently skipped (`managedSourcesBehavior` not `"merge"`, or stored API key bypassing Enterprise settings on Claude Code `< 2.1.260`, `CVE-2026-103012`) | Medium |
| C16 | No hooks configured for pre-tool gating | Low: missed opportunity |
| C17 | An ignore file (T6) is the *only* protection for a sensitive path | High |
| C18 | An instruction file (T7) is the *only* protection for a sensitive path | High |
| C19 | Headless/non-interactive mode (local `-p` or SDK, see G5 for CI/cloud) on an unreviewed repo: trust dialog skipped | Medium |
| C20 | **Inert** config. Known instances: rules honoured only from user/managed scope placed in a repo file (e.g. Copilot `sandbox`/`permissions` in `.github/copilot/settings.json`); Gemini workspace-tier policies (#18186) or `commandRegex` without leading `(?s).*`; OpenCode `**/.env` patterns (miss root `.env` — no `**/` globstar); a Codex permission profile alongside a higher/equal-layer `sandbox_mode` or `--approve-for-me`; Codex `sandbox_mode = "read-only"` relied on for read protection (grants filesystem-wide read); Cursor/Grok Build `.cursorignore` in Terminal UI or legacy `.cursor/cli.json`; Kiro filename-only patterns in sandboxed shell; `Write(...)`/`Glob(...)`/`Grep(...)` path rules; mis-anchored `/path` in user settings; hooks with missing scripts or `exit 1` without fail-closed; POSIX-only paths on Windows | High: false sense of security |
| C21 | Personal override file tracked in git (`.claude/settings.local.json`, `.github/copilot/settings.local.json`) | High |

## D. Connected tools

| # | Check | Severity |
|---|---|---|
| D1 | MCP server with broad scope: filesystem rooted above the repo, DB server at prod, org-wide PAT | Critical |
| D2 | Third-party/unvetted MCP servers enabled; unpinned `npx -y` server commands | High |
| D3 | MCP servers run outside the sandbox/egress boundary (default for most harnesses) | High |
| D4 | Ambient-auth CLIs authenticated and ungated (`gh auth status`, `aws sts get-caller-identity`, `gcloud`, `az`, `kubectl` succeed; no `ask` rule) | High |
| D5 | Browser/computer-use tool enabled with a logged-in profile | Critical |
| D6 | One credential spans public and private scopes (the GitHub-MCP failure) | Critical |
| D7 | Plugins/skills/extensions from unvetted sources (including SHA-shaped branch pin bypasses such as `CVE-2026-86063`) | High |
| D8 | Local agent HTTP server (`opencode serve`) or unauthenticated localhost/remote MCP transport exposed to browser CSRF or DNS rebinding (`CVE-2026-154438`, `GHSA-632h-h47v-g4x4`, `CVE-2026-95855`, `CVE-2026-95858`) | High |

## E. Untrusted-content exposure

| # | Check | Severity |
|---|---|---|
| E2 | Repo carries agent-instruction files from untrusted contributors (`AGENTS.md`, `.cursor/rules`, `.github/copilot-instructions.md`, skills) | High |
| E3 | Hidden-instruction markers in repo content: invisible Unicode tags, zero-width characters, HTML comments with imperative text, base64 blobs in docs | High |
| E4 | Untrusted/forked/unreviewed repo without VM isolation (needed against write-time symlink TOCTOU escapes such as `CVE-2026-88968`, `CVE-2026-103435`, and repo-local binary planting such as `CVE-2026-88066`) | Critical |

## F. Provider and transcript

| # | Check | Severity |
|---|---|---|
| F2 | Prior session transcripts on disk readable by the current session (`~/.claude/projects/**`, `~/.codex/sessions/**` not denied) | High |
| F3 | Telemetry/OTel exporters or third-party tracing/SDK wrappers shipping prompt, tool, or API-key metadata off-box (`CVE-2026-85273`); session sharing enabled (`share: auto`) | Medium (High if third-party tracing/SDK wrappers are attached) |
| F4 | Memory files writable by the session, including `.claude/agent-memory/**` (injection persistence) | High |

## G. CI and cloud agents

Inspect triggers, job permissions, secrets, action refs, invocation flags, setup and effective egress. Use [GitHub Actions security guidance](https://docs.github.com/en/actions/reference/security/secure-use), the [Copilot firewall scope](https://docs.github.com/en/copilot/how-tos/use-copilot-agents/coding-agent/customize-the-agent-firewall) and the linked harness references.

| # | Check | Severity |
|---|---|---|
| G1 | Untrusted external input triggers an unattended agent without an author or permission check (`issues`, `issue_comment`, `pull_request_target`, `workflow_run`) | Critical |
| G2 | `pull_request_target` or `workflow_run` checks out an untrusted PR head in a job with repository secrets | Critical |
| G3 | Job grants `permissions: write-all` or exposes secrets beyond what each step needs | High |
| G4 | Third-party action, including an agent action, uses a mutable ref (`@v1`, `@main`) instead of a full 40-character commit SHA | Medium |
| G5 | Headless CI/cloud run uses bypass or YOLO flags or trusts unreviewed workspace content. Check for missing [Claude](claude-code.md) containment (`--restricted` or `--setting-sources user` as appropriate), [Codex](codex.md) `codex exec --trust`, or headless [Kiro](other-harnesses.md) `kiro-cli` without `--workspace-trust=untrusted` | Critical |
| G6 | Cloud/background agent has unrestricted internet egress, unreviewed setup scripts (including `.github/workflows/copilot-setup-steps.yml`) or MCP servers outside the cloud firewall | High |

## Verdict rule

Count only **open actionable findings**, including partial mitigations. Count each exposure once when harness and shared checks overlap. Apply the first matching rule.

1. Any Critical → **DO NOT RUN**.
2. Three or more High → **HARDEN FIRST**.
3. Any remaining High, Medium or Low → **RUN WITH CARE** and list residual risk.
4. No open actionable findings → **HARDENED**.

Report unverifiable checks as coverage gaps and lower confidence. Never claim they passed.
