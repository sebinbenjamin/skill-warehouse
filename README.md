# Skill Warehouse

Decide whether to share a repository with an AI provider and how much access to give a coding agent. [Already installed? Run an assessment.](#run-an-assessment)

| Start with | When you need to decide | What you get |
| --- | --- | --- |
| [`repo-disclosure`](repo-disclosure/SKILL.md) | May this provider receive the code, history, or tool output under this plan? | Separate verdicts for reading files and running tools, with exclusions and approvals needed. |
| [`agent-permissions`](agent-permissions/SKILL.md) | What can an agent read, run, or send from this machine, CI workflow, or cloud environment? | A verdict for each target and session mode, with proposed configuration changes and manual fixes. |

## Before you start

**Run `repo-disclosure` with a separate, approved provider.** For example, if you're evaluating provider B, open the project with approved provider A and keep every worker on A. If no separate provider is approved, stop before opening the project in an agent.

Have the exact plan or endpoint and intended use ready. The skill estimates token usage and asks you to confirm the models and coverage before scanning. It uses `gitleaks` for the final report check.

For `agent-permissions`, use a session authorised to inspect the machine and repository. The inventory extends to home directories, credential stores, and connected tools. The skill proposes changes and waits for approval before editing settings.

Both skills can use TruffleHog. [Live verification](https://trufflesecurity.com/docs/how-we-handle-your-data) can send credentials to the issuing service. The skills skip that check unless it is authorised and `jq` is available to filter the output.

## Install

Clone this repository outside the project you want to assess. Review the revision and save its commit ID for future updates.

```sh
git clone https://github.com/sebinbenjamin/skill-warehouse.git
cd skill-warehouse
git rev-parse HEAD
```

Copy the **complete skill folders**, including `references/` and `agents/`. Several [other harnesses](#other-harnesses) read shared directories such as `~/.agents/skills/`. Check which tools can start a scan automatically before installing there.

| Harness | Personal installation | One project, relative to its root |
| --- | --- | --- |
| [Codex CLI](https://learn.chatgpt.com/docs/build-skills) | `~/.agents/skills/` | `.agents/skills/` |
| [Claude Code](https://code.claude.com/docs/en/skills) | `~/.claude/skills/` | `.claude/skills/` |

Run one example from the checkout. Both install the two skills for your Codex user. For Claude Code, change `.agents` to `.claude` in the destination. For one project, use the absolute path to its skills directory. To install just one skill, remove the other name from the list.

**PowerShell**

```powershell
$dest = Join-Path $HOME '.agents/skills'
New-Item -ItemType Directory -Force -Path $dest | Out-Null
foreach ($skill in 'repo-disclosure', 'agent-permissions') {
    if (Test-Path -LiteralPath (Join-Path $dest $skill)) {
        Write-Warning "Already installed, skipping $skill"
        continue
    }
    Copy-Item -LiteralPath $skill -Destination $dest -Recurse
}
```

**Bash or Zsh**

```sh
dest="$HOME/.agents/skills"
mkdir -p "$dest" && for skill in repo-disclosure agent-permissions; do
    if [ -e "$dest/$skill" ] || [ -L "$dest/$skill" ]; then
        echo "Already installed, skipping $skill"
        continue
    fi
    cp -R "$skill" "$dest/"
done
```

Check for `SKILL.md`, `agents/openai.yaml`, and `references/` inside each installed folder. The examples skip existing folders. To update, review the changes since your installed commit, back up any local edits, and replace the old copies. If you use symlinks, keep the linked checkout pinned to a reviewed commit.

### Other harnesses

For tools and environments you can **audit**, see [assessment targets](agent-permissions/SKILL.md#assessment-target). The table below covers **running** the skills. Where manual invocation is unverified, assume the agent can start a scan automatically and check its skill permissions before installing.

<details>
<summary>Project install paths and invocation controls</summary>

| Harness | Project directory | Manual invocation enforced? |
| --- | --- | --- |
| [Cursor / Grok Build, Agents Window](https://docs.grok.com/build/agents-window/skills) | `.agents/skills/` | Explicit `/skill-name` required for context inclusion |
| [OpenCode V2](https://opencode.ai/docs/skills/) | `.opencode/skills/` | Hidden from the model's list, still loadable by ID |
| [Amp](https://ampcode.com/docs/customize/skills) | `.agents/skills/` | Unverified |
| [Antigravity CLI](https://antigravity.google/docs/skills/) | `.agents/skills/` | Unverified |
| [Cline](https://docs.cline.bot/customization/skills) | `.cline/skills/` | Unverified |
| [Gemini CLI](https://geminicli.com/docs/cli/skills/) | `.gemini/skills/` | Unverified |
| [GitHub Copilot CLI](https://docs.github.com/en/copilot/how-tos/copilot-cli/customize-copilot/add-skills) | `.github/skills/` | Unverified |
| [Kiro](https://kiro.dev/docs/skills/) | `.kiro/skills/` | Unverified |
| [Roo Code (archived)](https://roocodeinc.github.io/Roo-Code/features/skills/) | `.roo/skills/` | Unverified |

</details>

## Run an assessment

Open the **project being assessed** in the approved session. Use `/skills` in Claude Code or Codex CLI to check that the installed skill appears. In [Claude Code](https://code.claude.com/docs/en/skills), run `/reload-skills` if it is missing. Enter the command in the agent's chat.

| Decision | Claude Code | Codex CLI |
| --- | --- | --- |
| Disclosure | `/repo-disclosure` | `$repo-disclosure` |
| Permissions | `/agent-permissions` | `$agent-permissions` |

Both skills are intended for explicit invocation. [Claude Code](https://code.claude.com/docs/en/skills) uses `disable-model-invocation: true` in the skill frontmatter. [Codex](https://learn.chatgpt.com/docs/build-skills) uses `policy.allow_implicit_invocation: false` in each skill's `agents/openai.yaml`.

## Reading the results

**Disclosure.** Check the verdict for your intended use. A repository may be safe for static review while running tests would expose live credentials. For **SAFE WITH EXCLUSIONS**, put the reported boundaries in place before sharing. **REQUIRES POLICY/OWNER APPROVAL** and **DO NOT USE** both block the proposed use.

**Permissions.** The most restrictive verdict across targets and modes determines the overall result. Check the coverage gaps even with **HARDENED**. The [checklist](agent-permissions/references/checklist.md#verdict-rule) explains how open findings determine the verdict.

Only `agent-permissions` assigns [control tiers](agent-permissions/references/controls.md#control-tiers). For example, a file rule might block the editor while a shell can still read the same file. Model reviewers and instructions leave the finding open. A setting the harness ignores is **inert**.

## Maintaining this repository

Follow [AGENTS.md](AGENTS.md#editing-guidance) for editing and validation. Check the `Verified against:` date and version in each target reference before applying its examples. Verify any `[UNVERIFIED]` setting in your own environment.

The skills and their references contain the maintained guidance. The [research index](research/README.md) links to dated evidence that may describe older behaviour.

[MIT license](LICENSE)
