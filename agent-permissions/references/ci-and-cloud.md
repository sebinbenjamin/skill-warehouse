# CI and cloud agents: hardening reference
Verified against: 2026-12-18. GitHub Actions and Copilot, Anthropic Claude Code
(Action v1, CLI 2.1.248+ for restricted mode), OpenAI Codex Cloud and CLI,
Kiro CLI V3 and Amp. [Vendor docs](#sources) checked, no live sessions run.

Trace each route from the event to the first process that can read a secret,
write to the repository or contact another host. Record setup and agent work
separately. Use [G1–G6](checklist.md#g-ci-and-cloud-agents) for severity.

## Config surfaces

| Surface | In the repository | Outside the repository |
|---|---|---|
| [GitHub Actions][events] | `.github/workflows/*.yml` and `*.yaml`. Follow `issues`, `issue_comment`, `pull_request`, `pull_request_target` and `workflow_run` into called workflows and scripts. | [Actions defaults and fork policy][forks], [environment approvals and secrets][secrets], [runner access][secure]. |
| [Claude Code Action][action] | Inspect `anthropics/claude-code-action`, its ref, `prompt`, `claude_args` and [authentication inputs][inputs]. | Check the GitHub App installation and the scope of the model credential. |
| [Copilot cloud agent][firewall] | [`.github/workflows/copilot-setup-steps.yml`][setup] and [`.github/hooks/*.json`][hooks]. Review the scripts they invoke. | Organisation and repository Settings → Copilot → Internet access. Select the cloud agent section. Code review has separate rules. |
| [Codex Cloud][current] | Trace scripts and dependencies selected by the environment. | Inspect the published environment, who can use it, direct variables, HTTP secrets, public internet access and VPN routes. |
| [Claude Code cloud][cloud] | Review `.claude/settings.json` and its hook targets where loaded. | Inspect [server-managed settings][managed] and the [environment][environments] for network access, variables and setup scripts. |
| [Amp orbs][amp] | Review setup output retained in project snapshots. | Identify ephemeral E2B compute or the [self-hosted provider][orbs]. Check its spawn, pause and delete handlers. |

## What each control actually stops

Use the [control tiers](controls.md). Count a check only on the route it covers.
A SHA pin fixes an input to the job. It grants no runtime isolation.

| Control | Tier | Stops | Still exposed |
|---|---|---|---|
| [Trigger filter and deterministic author check][syntax] | T5 at job entry | Events or actors outside the rule | Hostile text quoted by a trusted actor |
| [Minimum `permissions:`][syntax] and [scoped secrets][secure] | T3 | Excess `GITHUB_TOKEN` authority and unnecessary credentials in the job | Separate App tokens, personal tokens and credentials on disk |
| [Reviewed full commit SHA][secure] | Supply chain, outside T1–T7 | A moved tag changing the action code | Runtime downloads and unpinned dependencies |
| [Disposable runner VM][runners] | T1 | Reuse of its local disk by the next job | Other steps in this job, shared caches and remote services |
| [Copilot firewall][firewall] or [Codex domain restrictions][current] | T2 | Covered connections to unlisted destinations | Allowed hosts and routes outside the filter |
| [Claude restricted mode][cli] and tool selection | T4 | Removed built-in tools and excluded settings | Explicitly supplied hooks, plugins and MCP servers |
| [Codex][codex] and [Kiro][kiro] workspace trust | T4, config loading only | Opting into project configuration on a clean runner | User configuration and commands already permitted |
| Classifier reviewing a proposed action | M | May reject a risky call | Misclassification. Keep the deterministic check. |
| Ignore files and prompt instructions | T6–T7 | Reduce accidental indexing or steer the model | Direct reads and injected instructions |

### Headless trust

- **Claude.** Use `claude -p --restricted` for a constrained local CI run.
  It loads managed settings and explicit `--settings` only. Naming a removed
  tool in `--tools` can restore it. Where only settings selection is needed,
  `--setting-sources user` omits project and local settings. It leaves the
  tool set alone. [CLI flags][cli]
- **Codex.** Start with clean state and run `codex exec` without `--trust`.
  That flag saves project trust even with `--ephemeral`. Check prior grants
  before reusing a runner. [CLI reference][codex]
- **Kiro.** Pass `kiro-cli chat --no-interactive --workspace-trust=untrusted`
  on each local V3 run and resume. It skips workspace config and **all**
  hooks, including user guards. User MCP servers can still start. Cloud
  sessions reject this flag. [Workspace trust][kiro]

## Rule semantics you must get right

1. **Input.** Treat issue and PR titles, bodies, comments and diffs as
   [prompt injection][injection] sources. A maintainer's comment can start
   a run over somebody else's PR. Pass text through an environment variable
   or stdin. Direct expression expansion in `run:` also risks
   [shell injection][secure]. Quoting does not protect the model.
2. **Privileged checkout.** Keep PR heads out of `pull_request_target` and
   privileged `workflow_run` jobs. A build script can use the job's secrets
   before the model starts. Treat upstream artefacts as untrusted data.
   [GitHub security guidance][secure]
3. **Forks.** Ordinary fork `pull_request` runs get a read-only token and
   no other secrets by default. Check [private fork exceptions][forks].
   Same-repository PR workflows can reference repository secrets. Check
   what the workflow passes and which [environment approvals][secrets]
   apply. A fork origin alone says nothing about a privileged follow-up.
   [Events][events] · [Secret access][secure]
4. **Firewall.** Copilot filters Bash processes. In cloud sandboxes it also
   covers built-in Playwright and its browser. Other MCP servers, including
   replacement Playwright servers, and configured setup processes sit
   outside that filter. [Coverage][firewall]
5. **Session type.** Copilot cloud sandboxes ignore
   `copilot-setup-steps.yml`. It applies only on Actions. [Setup][setup]
   For Anthropic-hosted Claude sessions, repository settings apply to a
   single repository outside project threads. Check [cloud hooks][environments]
   and [server policy][managed] before crediting a local guard.
6. **Pins.** A third-party action at `@v1` can move. Verify the full
   40-character commit SHA belongs to the upstream repository. Inspect
   transitive actions too. Check any enforced [workflow dependency lockfile][secure]
   before reporting a mutable dependency.
7. **Codex generations.** In [current environments][current], disable full
   public access and review package managers, additional domains and VPN
   routes separately. Direct variables reach programs. HTTP secrets use
   destination-bound substitution during setup and tasks. Saving an
   environment-owned network secret adds its destinations to the allowlist.
   In [Legacy][legacy], secrets are removed after setup. Variables persist.
   Setup has internet access even when [agent internet][internet] is off
   (the default). If enabled, restrict domains and HTTP methods.

## Detection checklist

### Repo-visible

| ID | Flag | Trace |
|---|---|---|
| G1 | External input starts an agent without an author gate | Check the triggering actor's `author_association`, an explicit allowlist or a repository permission check. Follow reruns and downstream jobs. [Events][events] |
| G2 | Privileged job checks out an untrusted head with secrets | Inspect checkout `ref`, shell fetches and artefact consumers. [Secure use][secure] |
| G3 | `permissions: write-all` or unnecessary credentials | Expand workflow and job permissions, `secrets: inherit`, step inputs and job-wide `env`. [Syntax][syntax] |
| G4 | Mutable third-party action ref | Follow reusable workflows and composite actions to each `uses:`. [Pinning][secure] |
| G5 | Bypass or YOLO flags, saved trust or missing containment | Read the final invocation after wrapper expansion. Apply [headless trust](#headless-trust). |
| G6 | Unrestricted egress or unreviewed setup, hooks or MCP | Trace [setup][setup] and [hooks][hooks] to executables. Confirm actual [firewall coverage][firewall] outside the repo. |

### Out-of-band

- **Authority.** Record effective [fork settings][forks], environment reviewers,
  secret names and permitted repositories. Keep values out of the report.
- **Network.** Record the active environment and effective organisation and
  repository rules. Mark unseen settings unknown. Check setup, MCP and
  private routes separately.
- **Isolation.** Identify the [runner][runners], its owner and lifetime.
  For [self-hosted runners][secure], check whether an untrusted job can
  reach the same machine, credentials, mounts or network as a release job.

## Hardened baseline

Use a dedicated, single-use Linux VM labelled `triage-ephemeral` with a
reviewed Claude CLI (2.1.248+), Bash and a clean home. Restrict the runner
group to this trusted workflow. Verify disposal independently of the label.
Replace `trusted-maintainer` with the approved login. Put the [API key][key]
in the `triage` environment and restrict it to the default branch.

This job classifies newly opened issues without checking out code or posting
comments. It accepts only three labels in the log. It uses no external action.
If adding one, replace the commented placeholder with a reviewed [SHA][secure].

```yaml
name: Issue triage
"on":
  issues:
    types: [opened]

permissions: {}

jobs:
  triage:
    if: github.actor == 'trusted-maintainer'
    runs-on: [self-hosted, linux, triage-ephemeral]
    environment: triage
    timeout-minutes: 5
    steps:
      # For any added action use owner/action@<40-character-commit-SHA>
      - name: Classify issue without tools
        shell: bash
        env:
          ANTHROPIC_API_KEY: ${{ secrets.ANTHROPIC_API_KEY }}
          TITLE: ${{ github.event.issue.title }}
          BODY: ${{ github.event.issue.body }}
        run: |
          set -euo pipefail
          label=$(printf '%s\n%s\n' "$TITLE" "$BODY" |
            claude -p "Classify the issue on stdin. Reply only bug, feature or other." \
              --restricted --tools "" --disallowedTools "mcp__*")
          case "$label" in
            bug|feature|other) printf '%s\n' "$label" ;;
            *) exit 1 ;;
          esac
```

[`permissions: {}`][syntax] removes token permissions. [`--tools ""`][cli]
removes built-ins. Deny MCP separately. Review managed hooks on the image.
The issue still goes to the model provider. Only send approved data.

## Verify at runtime

1. **Trigger.** In a test repository, open a synthetic issue as an outsider.
   Confirm the job skips. Repeat as the approved actor and check the label.
2. **Authority.** Inspect the run's effective token permissions. Compare
   secret names and environment approvals with the job. Use dummy values
   to test scope. Keep credentials and raw model output out of logs.
3. **Network.** Test an allowed host and a controlled off-list host from
   each relevant process. Record which connection was denied. A Bash
   denial leaves setup and MCP untested.
4. **Disposal.** Leave a harmless marker outside the checkout. Confirm the
   next job has a fresh machine and cannot see the marker.

## Sources

- GitHub [Actions security][secure], [events][events], [workflow syntax][syntax]
  and [Copilot firewall coverage][firewall].
- Anthropic [Action source][action], [CLI flags][cli] and [cloud environments][environments].
- OpenAI [current cloud environments][current], [Legacy internet access][internet]
  and [Codex CLI][codex].
- [Kiro trust][kiro], [Amp security][amp] and [self-hosted orbs][orbs].

[secure]: https://docs.github.com/en/actions/reference/security/secure-use
[events]: https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows
[syntax]: https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax
[action]: https://github.com/anthropics/claude-code-action
[firewall]: https://docs.github.com/en/copilot/how-tos/copilot-on-github/customize-copilot/customize-the-firewall
[setup]: https://docs.github.com/en/copilot/how-tos/copilot-on-github/customize-copilot/customize-cloud-agent/customize-the-agent-environment
[hooks]: https://docs.github.com/en/copilot/reference/hooks-reference
[internet]: https://developers.openai.com/codex/cloud/agent-internet
[legacy]: https://developers.openai.com/codex/cloud/environments
[cli]: https://code.claude.com/docs/en/cli-reference
[cloud]: https://code.claude.com/docs/en/claude-code-on-the-web
[managed]: https://code.claude.com/docs/en/server-managed-settings
[amp]: https://ampcode.com/security
[inputs]: https://code.claude.com/docs/en/github-actions
[kiro]: https://kiro.dev/docs/permissions/
[secrets]: https://docs.github.com/en/actions/concepts/security/secrets
[environments]: https://code.claude.com/docs/en/cloud-environments
[codex]: https://learn.chatgpt.com/docs/cli/reference
[injection]: https://code.claude.com/docs/en/security
[runners]: https://docs.github.com/en/actions/concepts/runners/github-hosted-runners
[current]: https://learn.chatgpt.com/docs/environments/cloud-environments
[orbs]: https://ampcode.com/news/self-hosted-orbs
[key]: https://code.claude.com/docs/en/env-vars
[forks]: https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/enabling-features-for-your-repository/managing-github-actions-settings-for-a-repository
