# Relevance review: skill-warehouse, December 2026

Reviewed on 2026-12-18 against the repo as of 2026-08-30. A view of the whole; individual keys, versions and model ids are not re-checked. Web sources were read through search results, not fetched in full, so check figures at the source before reuse.

## Verdict

The problem is more real than in August: agents now act without prompts by default, consumer tiers train by default, and the worst incidents of 2026 hit unattended CI agents and skill marketplaces. The core ideas still hold, and no vendor or scanner bundles them across harnesses: reach includes ignored files and history, enforced is not advisory, inert config is a finding, and values stay out of the report. But `agent-permissions` grades so harshly that almost every real setup comes out DO NOT RUN, it misses CI and cloud agents, and its eleven hand-kept harness references cannot stay current.

## 1. Is the problem still real?

Found:

- **More autonomy.** Claude Code made auto mode, where a classifier model reviews each action, the default for new sessions on paid plans in August 2026 [1][2]. A Stack Overflow pulse survey put agent use at work at 59%, up from 31% in 2025 [3].
- **Training by default on consumer tiers.** Anthropic keeps consumer data five years when training is allowed, 30 days when not [4]. GitHub has trained on Copilot Free, Pro and Pro+ interaction data since 24 April 2026 unless users opt out; Business and Enterprise are exempt [5]. Codex on a personal ChatGPT account follows the ChatGPT setting [6].
- **More sandboxes by default, not everywhere.** Cursor sandboxes agent terminal commands [7]. Codex cloud blocks agent internet access [8]. Copilot's cloud agent has a default firewall that skips MCP servers and setup steps [9]. Claude Code's sandbox is still off by default and absent on native Windows [10].
- **Attacks moved to CI and the supply chain.** Prompt injection in GitHub issues reached CI secrets through the Claude Code GitHub Action. In February 2026 an injected issue title let attackers steal an npm token from Cline's triage workflow [11][12]. Malicious skills passed ClawHub's automated screening [13].
- **Gemini CLI** stopped serving consumer tiers on 18 June 2026; those users moved to Antigravity [14].

View: the disclosure question, enforced-versus-advisory and inert config all got stronger. Home-directory reach matters less for people running agents in vendor cloud VMs, where reach is the repo, the environment's secrets and its network mode. The consumer Gemini CLI case is obsolete.

## 2. Do vendors or tools now do this job?

Found:

- **Vendor guidance.** Anthropic says permission rules are enforced by Claude Code, not the model, and recommends managed settings for policy [15][16]. GitHub, OpenAI and Cursor document their defaults [7][8][9].
- **Standards are early.** OWASP's Top 10 for Agentic Applications (December 2025) makes "least agency" a principle [17]. NIST's COSAIS lists agent control overlays, still in development [18]. I found no CIS benchmark for coding agents.
- **Tools.** Snyk Agent Scan checks local MCP servers and skills for prompt injection and tool poisoning, and sends skills and tool descriptions to Snyk [19]. Trail of Bits publishes a Claude Code config with credential deny rules [20], and a skill that audits GitHub Actions workflows for agent risks [21]. Small community permission linters exist; I did not test them.
- **Evidence for the framing.** A 2026 paper found that only 4.4% of security rules in 481 public `CLAUDE.md` files had a matching built-in control, 16.6% counting partial matches [22].

View: nothing else combines the governance half of disclosure (ownership, NDAs, client terms), the cross-harness inert-config check, and a report with locations but no values. Protect those. The per-harness settings tables are where others overlap, and where this repo falls behind.

## 3. Is the framing sound?

Sound, with outside support: enforced versus advisory; instruction and ignore files never close a finding [22]; reach includes ignored files and history; deletion is not rotation; disclosure and exfiltration are separate; static and agentic verdicts are separate; the assessed provider never reads the files.

Weak points:

- **T1 to T5 close a finding equally.** A T4 deny on `.env` closes A1, though `controls.md` itself says `python -c` gets past it. A shell-reachable secret should close only with T1 or removal.
- **No tier for model gates.** Classifier modes are now defaults, and are neither enforced nor advisory.
- **"Unknown terms mean training"** is the right default for consumer tiers, because it is now mostly true. But the plan takes a minute to find out. Ask, then check the vendor page.
- **The escalation trigger, "retains or trains",** fits nearly every tier without zero data retention; opted-out consumer accounts still keep 30 days [4]. It escalates everything for nearly everyone.
- **Conditions sit among misconfigurations.** E1 (reads third-party content) and F1 (provider retains) have no closing control, so HARDENED is unreachable without zero data retention.

Four cases under the current rules:

| Case | `repo-disclosure` | `agent-permissions` | Proportionate? |
| :-- | :-- | :-- | :-- |
| Solo developer, private hobby repo, consumer plan, real key in `.env` | DO NOT USE | DO NOT RUN: A1 and B2 Critical, about ten escalated Highs | Partly. The fix is cheap; the verdict does not say so. |
| Employee, enterprise plan, no training, managed settings | SAFE with approval evidence; DO NOT USE if a dev `.env` exists | DO NOT RUN: employer-owned and retention escalations stack | Disclosure is useful. Permissions ignores how little the employee can change. |
| Unattended CI agent triaging issues | Mostly not applicable | Workflows unread; headless is only C19, Medium | No. The riskiest 2026 case is barely graded. |
| Open-source maintainer, old key in public history | DO NOT USE | E4 Critical for fork review without a VM | Disclosure: no, the key is already public; rotate it. Permissions: yes. |

View: `repo-disclosure` is mostly proportionate. `agent-permissions` gives DO NOT RUN to almost everyone, which teaches people to ignore it.

## 4. Missing, over-built, worth cutting

Missing: CI and workflow agents (triggers, who can trigger, secrets and token scopes, action pinning, allowed tools); cloud and background agents (environment secrets, network mode, setup scripts); a model-gate tier; a verdict per session mode; a fix cost per blocker; OWASP risk ids. Also the repo's own supply chain: the README's symlink-and-`git pull` install updates a security skill silently.

Over-built: "Scale and delegation" is a third of `repo-disclosure` and is ceremony on small repos. Named model ids in `SKILL.md` go stale in weeks. Aider, Cline, Roo, Amp and Kiro have little to configure; one page saying "no enforced controls, use a container" covers them. "Complete config files, not fragments" risks overwriting working setups.

## 5. Is the maintenance model workable?

Found: in three and a half months, Gemini CLI's consumer tier ended, Claude Code's default mode changed, and Copilot shipped local sandboxing (October 2026) [14][1][23]. Every `Verified against:` line still says 2026-08-30.

View: not as it stands. A better shape:

- Deep references for four harnesses (Claude Code, Codex, Cursor, Copilot); one generic page for the rest.
- Each reference keeps only what changes slowly: config surfaces and scopes, what each control enforces, primary URLs. Version-gated detail goes in a dated changelog section.
- At run time the agent opens the vendor's current permissions and data-use pages, treats them as data, and reports differences. Offline, it lowers Confidence.
- A reference older than 90 days is flagged in the report and drops Confidence a level.
- A scheduled CI job checks primary URLs and changelog versions and opens an issue when they move.

## Recommended changes (ranked)

| # | Change | File | Reason | Effort | Priority |
| :-- | :-- | :-- | :-- | :-- | :-- |
| 1 | Rework the verdict: escalate only disclosure checks; separate conditions from misconfigurations; T4 alone never closes a shell-reachable secret; add fix cost | `agent-permissions/references/checklist.md`, `agent-permissions/SKILL.md` | Nearly everything is DO NOT RUN; HARDENED is unreachable | Medium | Must |
| 2 | Add CI and cloud agents as targets | `agent-permissions/SKILL.md`, `checklist.md`, new `references/ci-and-cloud.md` | The worst incidents of 2026 | Medium | Must |
| 3 | Add a model-gate tier | `agent-permissions/references/controls.md`, `README.md` | Classifier modes are now default | Small | Must |
| 4 | Check live vendor docs at run time; add a staleness rule | both `SKILL.md` files, harness reference headers | References go stale in weeks | Small | Should |
| 5 | Four deep references, one generic page; replace Gemini CLI with a note on Antigravity | `agent-permissions/references/*`, `agent-permissions/SKILL.md` | Maintenance load; consumer Gemini CLI ended | Medium | Should |
| 6 | Name model tiers, not ids; skip sizing below about 50k tokens | `repo-disclosure/SKILL.md`, `repo-disclosure/references/subagent-briefs.md` | Ids go stale; ceremony on small repos | Small | Should |
| 7 | A secret already public in a public repo means rotate, not block | `repo-disclosure/SKILL.md` | Disproportionate for maintainers | Small | Should |
| 8 | Ask the plan and check the vendor page before assuming training | both `SKILL.md` files | Cheap to settle | Small | Should |
| 9 | Pin installs to a tag | `README.md` | A security skill should not update silently | Small | Should |
| 10 | Map checks to OWASP risk ids; name Snyk Agent Scan and Trail of Bits as complements | `checklist.md`, `README.md` | Credibility; no duplicated tooling | Small | Option |
| 11 | Verdict per session mode: interactive, unattended, CI, cloud | `agent-permissions/SKILL.md` | Matches how people now run agents | Medium | Option |
| 12 | Propose config as diffs | `agent-permissions/SKILL.md` | Overwrite risk | Small | Option |

## Sources

1. Anthropic, auto mode default: <https://claude.com/blog/auto-mode-default-in-claude-code>
2. Claude Code, permission modes: <https://code.claude.com/docs/en/permission-modes>
3. Stack Overflow, "Agents on a leash" (survey): <https://stackoverflow.blog/2026/05/27/agents-on-a-leash-agentic-ai-remains-mostly-monitored-at-work/>
4. Claude Code, data usage: <https://code.claude.com/docs/en/data-usage>; Anthropic, consumer terms: <https://www.anthropic.com/news/updates-to-our-consumer-terms>
5. GitHub changelog, 2026-03-25: <https://github.blog/changelog/2026-03-25-updates-to-our-privacy-statement-and-terms-of-service-how-we-use-your-data/>
6. OpenAI Help, data use: <https://help.openai.com/en/articles/5722486-how-your-data-is-used-to-improve-model-performance>
7. Cursor, run modes: <https://cursor.com/docs/agent/security/run-modes>
8. OpenAI, Codex agent internet access: <https://developers.openai.com/codex/cloud/agent-internet>
9. GitHub, agent firewall: <https://docs.github.com/en/copilot/how-tos/use-copilot-agents/coding-agent/customize-the-agent-firewall>
10. Claude Code, sandboxing: <https://code.claude.com/docs/en/sandboxing>
11. Microsoft Security, Claude Code GitHub Action case: <https://www.microsoft.com/en-us/security/blog/2026/06/05/securing-ci-cd-in-agentic-world-claude-code-github-action-case/>
12. The Hacker News (article): <https://thehackernews.com/2026/06/claude-code-github-action-flaw-let-one.html>
13. Unit 42: <https://unit42.paloaltonetworks.com/openclaw-ai-supply-chain-risk/>; Snyk: <https://snyk.io/articles/clawdhub-malicious-campaign-ai-agent-skills/>
14. Google, consumer accounts deprecation: <https://developers.google.com/gemini-code-assist/docs/deprecations/code-assist-individuals>
15. Claude Code, permissions: <https://code.claude.com/docs/en/permissions>
16. Anthropic, enterprise guide to securing coding agents: <https://claude.com/resources/articles/enterprise-guide-to-securing-coding-agents>
17. OWASP, Top 10 for Agentic Applications: <https://genai.owasp.org/resource/owasp-top-10-for-agentic-applications/>
18. NIST, COSAIS: <https://csrc.nist.gov/projects/cosais>
19. Snyk Agent Scan: <https://github.com/snyk/agent-scan>
20. Trail of Bits, Claude Code config: <https://github.com/trailofbits/claude-code-config>
21. Trail of Bits, skills: <https://github.com/trailofbits/skills>
22. "When 'Do Not' Is Not Deny", arXiv 2608.23550, secondary summaries only: <https://arxiv.org/abs/2608.23550>
23. GitHub changelog, local sandboxing GA: <https://github.blog/changelog/2026-10-07-local-sandboxing-for-github-copilot-now-generally-available/>
