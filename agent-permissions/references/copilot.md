# GitHub Copilot: hardening reference
Verified against: docs.github.com as of 2026-12-18; Copilot CLI **1.0.128** (2026-12-16). Not run locally: CLI behaviour below is from the docs and changelog.

Three products, three control planes: **Copilot Chat** in the IDE (content exclusion, settings UI), **Copilot cloud agent** (firewall, settings UI), and **Copilot CLI** (files; the hardening keys are user or admin scope, not repo scope).

## Config surfaces

| File / location | Scope | Committed to repo? | Precedence / trust notes |
|---|---|---|---|
| MDM `managed-settings.json` (`/Library/Application Support/GitHubCopilot/`, `/etc/github-copilot/`, `%ProgramFiles%\GitHubCopilot\`, or `HKLM\SOFTWARE\Policies\GitHubCopilot`); server-managed settings | machine / account | no | The only place for `permissions.deny`/`ask`/`allow`/`limitTo` rules. Managed `sandbox` values are a floor users cannot relax. On POSIX the file must be root-owned, not a symlink, not world-writable. |
| `~/.copilot/settings.json` (or `$COPILOT_HOME`) | user | no | **Main hardening file for an individual.** JSONC. |
| `.github/copilot/settings.json` | repo | **yes** | Reads **only**: `deniedUrls`, `disabledMcpServers`, `disabledSkills` (union, add-only), `respectGitignore` (tighten-only), `disableAllHooks`, `hooks`, `enabledPlugins`, `extraKnownMarketplaces`, `companyAnnouncements`, `model`, `effortLevel`, `contextTier`, `includeCoAuthoredBy`, `mergeStrategy`. Verbatim: "Any other keys—including keys that are valid in the user configuration file—are silently ignored." |
| `.github/copilot/settings.local.json` | repo dir | no, **should be gitignored** | Personal override layer. |
| `.github/hooks/*.json` | repo | **yes** | Hooks for Copilot CLI (after folder trust) **and the cloud agent** (no trust step documented). |
| `.claude/settings.json`, `.claude/settings.local.json` | repo | yes | Copilot CLI also reads `hooks`, `disableAllHooks`, `enabledPlugins`, `extraKnownMarketplaces`, `companyAnnouncements` from here. |
| `.github/agents/*.agent.md`, `.claude/agents/` | repo | yes | Custom agents; frontmatter can carry agent-scoped hooks. |
| `/etc/github-copilot/policy.d/*.json` · `C:\ProgramData\GitHub\Copilot\policy.d\*.json` | machine | no | Policy hooks: always run, and ignore `disableAllHooks`. |
| `~/.copilot/config.json` | user | no | Auto-managed state, holds `trustedFolders`. Do not edit. |
| `~/.copilot/permissions-config.json` | user | no | Saved approvals per location. A **grant store**: it has no deny or ask rules and only ever widens. |
| `~/.copilot/mcp-config.json` | user | no | MCP servers. |
| Settings → Copilot → **Content exclusion** | repo / org / enterprise | **no** | UI, or REST API for org and enterprise. Repo-level exclusion exists only for organisation-owned repos. No repo file can assert it. |
| Settings → Copilot → **Internet access** | org / repo | no | Separate sections for the cloud agent and code review. Org: **Enable firewall** and **Recommended allowlist** (each `Enabled` / `Disabled` / `Let repositories decide`, the default), **Allow repository custom rules** (default Enabled), organisation custom allowlist. |
| `.github/workflows/copilot-setup-steps.yml` | repo | yes | Cloud-agent environment for sessions that run on **Actions** only; cloud-sandbox sessions, the default, ignore it. Executable configuration. |

CLI cascade, lowest to highest: built-in defaults, MDM, user, repo, repo-local, environment variables, flags. Three managed settings break that order and hold from the top: `disableBypassPermissionsMode: "disable"`, `sandbox`, and the managed permission rules.

## What each control actually stops

| Control | Tier | Stops | Does NOT stop |
|---|---|---|---|
| `sandbox.enabled` (user or managed; default `false`) | T1 OS sandbox | Deny-by-default: a sandboxed command uses only paths it was granted, so `~/.ssh` is unreadable. Covers shell commands and, by default, MCP and LSP servers. `userPolicy.filesystem.deniedPaths` removes more | Anything in the Git repository; **egress, while `allowedHosts` is empty (the default)**; registry tokens such as `~/.npmrc` while "Allow dev tool access" is on (the default); one-off bypass prompts while `allowBypass` is `true` (the default). Built-in file and web tools get a software check, not OS enforcement |
| `sandbox.userPolicy.network.allowedHosts` | T2 egress allowlist | Every host not listed, for sandboxed commands. Hostnames, IPs, CIDRs; `*.example.com` excludes the apex | Upload to a listed host (`github.com` gists and PRs) |
| `sandbox.credentials`; `sandbox.auth.git` / `.gh` | T3 credential scrub | Masks named env vars and injects the real value only for `injectHosts`; Git and `gh` credentials go through a proxy | Secrets in files inside the repo |
| Managed `permissions.deny` / `ask` | T4 harness deny rule | `Shell(...)`, `PowerShell(...)`, `Read(...)`, `Edit(...)`, `Domain(...)`. Deny always wins; `Edit` also catches `>` redirections and `sed -i`; anything matching no rule defaults to `ask` | Writes whose target comes from a variable; scripts |
| Managed `permissions.limitTo` (1.0.93+) | T2 egress allowlist | Any agent network request outside the list. User rules and allow-all modes cannot widen it | Network use the CLI cannot see in a shell command |
| `permissions.disableBypassPermissionsMode: "disable"` (user or managed; **ignored in a repo file**) | T4 harness deny rule | `--yolo`, every `--allow-all*` flag, `/yolo`, `/allow-all` | **Assisted permissions**, where an LLM check approves requests; `COPILOT_ALLOW_ALL` **[UNVERIFIED]** |
| `--deny-tool 'shell(git push)'` | T4 harness deny rule | The match, even under `--allow-all` or a saved approval | Session only. `write(path)` has no glob support |
| `deniedUrls` | T4 harness deny rule | Listed URLs, over any allow. The one hardening key a repo can add | Shell egress when the sandbox is off |
| Hooks (`preToolUse`) | T5 hook | Whatever the script denies | Skipped wholesale when a repo sets `disableAllHooks: true`; only policy hooks survive |
| Cloud agent firewall | T2 egress allowlist | Hosts off the list, for the Bash tool | **MCP servers and setup steps.** Incompatible with self-hosted and Windows runners, where it must be off |
| Content exclusion | T6 ignore file | Copilot's own tools opening excluded paths, plus identifiable paths in commands. Covers VS Code, Visual Studio, JetBrains, the CLI and the cloud agent, agent modes included | Verbatim: "not a filesystem security boundary". Indirect access, symlinks, remote filesystems, third-party MCP servers, Xcode and Eclipse chat. **Fails open** when the rules service is unreachable (CLI 1.0.64+) |
| Assisted permissions (`defaultPermissionMode: "assisted"`, `--assisted-approval`) | model gate | Requests an LLM check judges unsafe | Whatever it misjudges. Not enforced |
| `copilot-instructions.md`, `AGENTS.md` | T7 instruction file | Nothing; steering only | Any tool call |

## Rule semantics you must get right

1. **A repo cannot harden Copilot CLI beyond deny-lists.** `permissions`, `sandbox`, `allowedUrls`, `askUser` and `autoUpdate` in `.github/copilot/settings.json` are silently ignored. A repo file carrying them is **inert** config: report it as a finding.
2. **A repo can weaken it.** `disableAllHooks: true` in a repo file skips every hook from every source, the user's own guards included. Only `policy.d` hooks survive.
3. **The sandbox alone does not limit egress.** `allowOutbound` defaults to `true` and an empty `allowedHosts` adds no restriction.
4. **The kill switch holds against `--yolo`** from user, server-managed or MDM scope. `"allow-auto-only"` permits assisted permissions; an unrecognised value enforces `"disable"`.
5. **`COPILOT_ALLOW_ALL=true` also trusts the working directory**, loading its skills, plugins, MCP servers and hooks without a prompt.
6. **The cloud agent runs repo hooks with all tool permissions pre-granted.** A pull request that edits `.github/hooks/` changes what executes there.
7. **`permissions-config.json` matching is literal except for a trailing `:*`.** `git status` does not match `git status --short`; `git:*` matches `git push` but not `gitea`. Approval kinds include `commands`, `read`, `write`, `mcp` (`"toolName": null` means every tool on that server). `allowed_directories` entries are absolute with symlinks resolved.
8. **Flag patterns:** `shell(...)`, `read`, `write(...)`, `url(...)`, `memory`, or an MCP server name. They last one session, except URL approvals, which persist to `allowedUrls`. `/reset-allowed-tools` clears saved approvals for the location.
9. **Content exclusion syntax differs by level.** A repository takes a plain list; an organisation or enterprise takes a map keyed by `"*"` or a repository reference. A leading `/` anchors to the root, so `"/.env"` misses nested files.
10. **Platform floors for the sandbox:** Windows 11 25H2 with KB5124010 or 26H1 with KB5124006; Linux `bwrap` ≥ 0.5.0 and `slirp4netns`. Where Windows cannot enforce `deniedPaths`, the command fails rather than running unprotected.

## Detection checklist

**Repo-visible:**

| Check | Severity | Where to look |
|---|---|---|
| `--yolo`, `--allow-all*`, or `COPILOT_ALLOW_ALL` with no container | Critical | `README*`, `Makefile`, `package.json`, `.github/workflows/**`, devcontainer, `.env*` |
| Repo-registered hooks, unreviewed | Critical | `.github/hooks/*.json`; `hooks` in `.github/copilot/settings.json` and `.claude/settings*.json`; `.github/agents/` frontmatter |
| `COPILOT_AGENT_FIREWALL_ALLOW_LIST` set broadly (it replaces the default list) **[UNVERIFIED that it is still read at run time]** | High | Actions variables, workflow files |
| `disableAllHooks: true` in a repo file | High | `.github/copilot/settings.json`, `.claude/settings.json` |
| Inert hardening keys: `permissions`, `sandbox`, `allowedUrls`, `askUser`, `autoUpdate` | High | `.github/copilot/settings.json` |
| `copilot-setup-steps.yml` with broad `GITHUB_TOKEN` `permissions:` or unvetted installs | High | that workflow |
| `enabledPlugins` or `extraKnownMarketplaces` from an unvetted source | High | `.github/copilot/settings.json`, `.claude/settings.json` |
| `deniedUrls` empty | Medium | `.github/copilot/settings.json` |
| `.github/copilot/settings.local.json` not in `.gitignore` | Medium | `.gitignore` |

**Must verify out-of-band:**

| Check | Severity | Where to look |
|---|---|---|
| Cloud agent firewall or Recommended allowlist not enabled | Critical | Settings → Copilot → Internet access |
| Self-hosted or Windows runners: firewall necessarily off | Critical | runner label in `copilot-setup-steps.yml` |
| `sandbox.enabled` not `true` | High | `~/.copilot/settings.json`, managed settings |
| Sandbox on with `allowedHosts` empty | High | same |
| `disableBypassPermissionsMode` unset | High | same |
| **Allow repository custom rules** left Enabled: repo admins can widen egress | High | org → Copilot → Internet access |
| Blanket `write` or `mcp` `toolName: null` approvals for this repo | High | `~/.copilot/permissions-config.json` |
| `allowedUrls` containing a bare `*` | High | `~/.copilot/settings.json` |
| `defaultPermissionMode: "assisted"` | Medium | `~/.copilot/settings.json` |
| Content exclusion not configured for secret paths | Medium, best-effort even when set | Settings → Copilot → Content exclusion |
| Unexpected `trustedFolders`; unneeded MCP servers | Medium | `~/.copilot/config.json`, `~/.copilot/mcp-config.json` |

## Hardened baseline

### `~/.copilot/settings.json`: user level, the load-bearing file

```json
{
  "permissions": {
    "disableBypassPermissionsMode": "disable"
  },
  "sandbox": {
    "enabled": true,
    "allowBypass": false,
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

Fit `allowedHosts` to the registries the build uses. `allowBypass: false` stops `grep` and `glob` asking to step outside when the sandbox blocks them. While dev tool access stays on, add `sandbox.userPolicy.filesystem.deniedPaths` entries, as absolute paths, for `~/.npmrc` and similar token files; installs that need those tokens then fail.

### `.github/copilot/settings.json`: what a repo can add

```json
{
  "deniedUrls": [
    "http://169.254.169.254",
    "http://metadata.google.internal"
  ],
  "respectGitignore": true
}
```

Add `.github/copilot/settings.local.json` to `.gitignore`.

### Managed settings: organisations

```json
{
  "permissions": {
    "disableBypassPermissionsMode": "disable",
    "deny": [
      "Read(**/.env)",
      "Read(**/.env.*)",
      "Read(**/*.pem)",
      "Read(**/*.key)",
      "Read(~/.ssh/**)",
      "Read(~/.aws/**)"
    ],
    "ask": ["Shell(git push *)", "Shell(gh *)"],
    "limitTo": ["github.com", "*.github.com", "registry.npmjs.org"]
  },
  "sandbox": {
    "enabled": true,
    "failIfUnavailable": true
  }
}
```

With any rule list present, an operation matching nothing defaults to `ask`. An invalid `limitTo` entry is enforced as an empty list, which denies every domain. Host rules are not supported in server-managed files; use the device-managed file.

### Content exclusion: settings UI or REST only

Organisation or enterprise, "Repositories and paths to exclude":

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

At repository level, paste the same patterns as a plain list without the `"*":` key. State in the report that this is best-effort and cannot be verified from the repo.

### Cloud agent: settings UI only

Settings → Copilot → Internet access: **Enable firewall** on, **Recommended allowlist** on, **Allow repository custom rules** off at org level. Extra hosts go in the organisation custom allowlist.

## Verify at runtime

- `/sandbox policy` shows the effective sandbox policy. Inside a sandboxed shell, `cat ~/.ssh/id_rsa` and `curl https://example.com` should both fail.
- Launch with `--yolo`: expect the warning that bypass permissions mode is disabled in your settings.
- `copilot --deny-tool 'shell(env)'`, then ask for `env`: expect a refusal.
- Look up this repo's absolute path under `locations` in `~/.copilot/permissions-config.json`.
- Cloud agent: check session logs for blocked-host entries.

## Sources

- <https://docs.github.com/en/copilot/reference/copilot-cli-reference/cli-config-dir-reference>
- <https://docs.github.com/en/copilot/reference/copilot-cli-reference/cli-command-reference>
- <https://docs.github.com/en/copilot/reference/hooks-reference>
- <https://docs.github.com/en/copilot/how-tos/cloud-and-local-sandboxes/configuring-local-sandbox-settings>
- <https://docs.github.com/en/copilot/concepts/security-governance-and-network-settings/understanding-local-sandboxing>
- <https://docs.github.com/en/copilot/concepts/security-governance-and-network-settings/content-exclusion>
- <https://docs.github.com/en/copilot/how-tos/configure-content-exclusion/exclude-content-from-copilot>
- <https://docs.github.com/en/copilot/how-tos/copilot-on-github/customize-copilot/customize-the-firewall>
- <https://docs.github.com/en/copilot/how-tos/copilot-on-github/customize-copilot/customize-cloud-agent/customize-the-agent-environment>
- <https://docs.github.com/en/copilot/how-tos/copilot-cli/use-copilot-cli/allowing-tools>
- <https://github.com/github/copilot-cli/blob/main/changelog.md>
