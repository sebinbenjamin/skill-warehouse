---
name: repo-disclosure
description: Decide whether a repository may be disclosed to an AI provider that can retain or train on what it receives.
disable-model-invocation: true
license: MIT
metadata:
  version: "1.4.0"
  repo-disclosure.audience: developers
  repo-disclosure.purpose: ai-data-safety
---

# Repo disclosure

Decide whether the target AI provider may receive information from this project. This is a **disclosure** decision, not a secret scan. The question is:

> If this provider may retain, reuse, or train on what it receives, what project information could leave the owner's control, and is that acceptable?

Report every finding by type, location, risk, and required action. Secret and personal values stay out of the report.

## Assessment target

Before sizing or inspecting the repository, confirm that this session uses a provider already approved for the repository and distinct from the provider under review. If either fact is unknown, pause for clarification. If the session is ineligible, ask the user to invoke the skill in an approved session.

Identify the exact plan or endpoint, intended use (static access, tool execution, or both), and scope (repository, worktree, or directory). When online, check the provider's current data-use page for retention, reuse, and training terms, including opt-outs or contractual exceptions. If terms are unknown, assume retention and training and state that assumption.

Done when the assessing and evaluated providers are confirmed, the assessing provider is approved, and any assumptions about terms, access mode, or scope are recorded.

## Scale and delegation

Agree on cost and coverage before reviewing repository contents, even for a small project.

### Size the job

Run the [sizing commands](references/subagent-briefs.md#sizing-commands). Show the counts and token estimates. Explain which models will read the data. Workers return citations (kind, location, class) without values. An inline review exposes file contents directly to the assessing session.

Done when the user has seen the estimates and any proposed sampling limits.

### Choose models

Use the same approved provider for every role, including retries. Propose the models, coverage, and any retry tier together. For inline review, name only the session model. Ask the user to confirm the plan or choose alternatives. If a choice names the evaluated provider, explain the conflict and offer an eligible model.

| Role | Default | Override when |
| :-- | :-- | :-- |
| Inventory, restricted-data and history workers (passes 2, 3, 5) | The approved provider's cheapest current fast model at its default effort; low effort for pass 2 only. Anthropic: `claude-haiku-5-5` (Claude Code Agent tool: `model: "haiku"`, `effort: "low"` for pass 2). OpenAI: `gpt-6-luna`. Google: `gemini-4-hydrogen`. | Dense domain language a small model misclassifies, as in legal, medical, finance, or security research. Raise to the mid tier: `claude-sonnet-5-5` (`model: "sonnet"`), `gpt-6.2-sol`, or `gemini-4-neon`. |
| Confidentiality worker (pass 4) | The approved provider's mid tier at its default effort. Anthropic: `claude-sonnet-5-5` (`model: "sonnet"`). OpenAI: `gpt-6.2-sol`. Google: `gemini-4-neon`. | The user picks the cheapest tier to save cost. Run it at high effort, record it in `Read by:`, and cap Confidence at Medium. |
| Verdict and report (steps 1, 6, 7, 8) | The session's main model. Anthropic: `claude-opus-5-5` (or `claude-fable-5-2`). OpenAI: `gpt-6.3-astra`. Google: `gemini-4-carbon`. | Keep it. The verdict is one serious finding, not a score; a missed finding is the whole failure. |

Model ids move faster than this skill. The names above are examples of each tier, current at this version; when one is unavailable, name the provider's current equivalent tier rather than substituting another provider.

When this session itself runs on the provider's cheapest tier, say so with the table and recommend a larger session model for steps 1, 6, 7 and 8. If the user continues, record it in `Read by:` and cap Confidence at Medium.

Proceed when the user has confirmed the plan and each role has a named model from the approved provider.

### Dispatch or run inline

Treat delegation as a way to save context. Check actual access boundaries in step 7.

Use [the worker briefs](references/subagent-briefs.md) for harness-specific dispatch, prompt contents, and the inline fallback. Include any existing authorisation for live credential verification in the restricted-data brief. Without it, skip live verification and record the gap.

For delegated passes, check each worker's `coverage` entry against assigned paths. Treat a non-public area with no pass 4 findings as a gap. If the plan includes a retry tier, retry gaps once there. Record remaining gaps in `Unknowns` and lower Confidence.

For inline review, state which paths were read or sampled and lower Confidence accordingly.

Done when each in-scope pass has a reader and all coverage gaps are accounted for.

## Data classes

Classify each finding with the most restrictive class that applies: `RESTRICTED` > `CONFIDENTIAL` > `PRIVATE-OWNED` > `PUBLIC`.

- **PUBLIC**. Intentionally public: published open-source code, public documentation, synthetic examples, placeholder configuration. Compatible with a training-eligible provider on its own; local files, uncommitted changes, credentials, and connected tools can still make the working project unsafe.
- **PRIVATE-OWNED**. Non-public, wholly owned by the user, free of employer, client, collaborator, privacy, contractual, or licensing restriction (an unpublished personal project). Safe once the owner has authority to consent and accepts the provider's terms.
- **CONFIDENTIAL**. Non-public information whose disclosure would breach an employment, client, NDA, contractual, licensing, or security expectation: private company or client source; internal architecture, hostnames, infrastructure; non-public product plans, research, pricing, strategy; proprietary algorithms, business logic, datasets; security findings, incidents, operational procedures; internal tickets, meeting notes, support conversations; third-party licensed material not permitted for this use. Disclosable only with evidence that this provider/use is permitted. A file needs no `CONFIDENTIAL` label, and no credentials inside it, to be confidential.
- **RESTRICTED**. Exposure creates a direct security, privacy, regulatory, or account-access risk: passwords, API keys, tokens, session cookies, private keys, signing certificates, credential stores, production connection strings and configuration; cloud and package-registry credentials, Terraform state, Kubernetes configuration; real personal data (customer, candidate/student, employee, support, authentication, payment, regulated records) wherever it sits (dumps, exports, fixtures, logs, screenshots); live secrets present only in Git history. A confirmed restricted finding is **DO NOT USE** until it is outside the provider's reach. A possibly exposed credential gets a rotation or revocation recommendation; deletion alone leaves it live.

## Verdicts

Return exactly one overall verdict: the first rule that matches. One serious finding decides it; there is no score.

1. Restricted material not yet public is in reach → **DO NOT USE**. (In an already-public repository, a live secret that only exists in already-published history on origin requires immediate **rotation**—recorded as a Critical action—rather than treating withholding from one provider as remediation; any unpushed, local, or private-repo restricted material still yields **DO NOT USE**.)
2. Confidential material is in reach and this provider/use is known to be prohibited or unpermitted → **DO NOT USE**.
3. Non-public material is in reach and its ownership, policy, NDA, client, licensing, or disclosure authority is unresolved → **REQUIRES POLICY/OWNER APPROVAL** (blocking until resolved).
4. Unsafe material exists but an enforceable boundary keeps it out of reach → **SAFE WITH EXCLUSIONS**.
5. Everything in reach is public, private-owned with the owner's explicit consent to the provider's terms, or confidential with evidenced permission for this provider/use → **SAFE**.

Static and agentic use get separate verdicts; the overall verdict covers the requested use. When the requested use is unclear, report both and take the more restrictive.

## Reach

_Reach_ is everything the provider can receive during the intended workflow, not only tracked source:

- tracked source and documentation
- untracked, ignored, hidden, generated, and local developer configuration files, and symlink targets
- infrastructure definitions, deployment manifests, and database migrations
- diffs, patches, and Git history
- fixtures, exports, dumps, logs, screenshots
- terminal, test, build, and debug output
- environment variables and runtime configuration
- issues, tickets, PRs, and internal documentation
- anything behind connected tools: authenticated systems, cloud tooling, databases, email, calendars, support systems

Dependency caches and generic build output are out of reach unless they hold project-specific or real data. A Git-ignored file is as reachable as a tracked one; a clean working tree proves nothing.

## Process

### 1. Establish ownership and permission

Determine whether the project is public, personal, employer-owned, client-owned, educational, open-source, or mixed; who owns the source, data, documentation, and generated artifacts; whether the user has authority to consent to this provider's terms; and whether employer policy, client terms, NDAs, contracts, licences, or data-handling rules restrict disclosure.

Done when ownership and disclosure authority are each established or explicitly marked unresolved.

### 2. Inventory reach

Walk the repository and list every surface in the Reach section above for the requested access mode. Delegate this pass per Scale and delegation with the inventory brief; the returned list is the inventory.

Done when every practical route by which the provider could receive project information is listed.

### 3. Check restricted data

Hunt the inventory for RESTRICTED material. Distinguish genuine secrets from placeholders, and real records from synthetic fixtures. Delegate with the restricted-data brief; confirm or reject each returned finding here, since the worker reports confidence, not a decision.

Done when every suspected restricted finding is confirmed, false positive, or unresolved. Unresolved suspected restricted material in reach counts as confirmed.

### 4. Review semantic confidentiality

Read ordinary-looking source and documentation for CONFIDENTIAL information a pattern scan misses. When uncertain:

> Would the owner reasonably object if this exact material were submitted to a provider allowed to retain or train on it?

Delegate with the confidentiality brief; apply the question above to each returned item yourself.

Done when every item in the inventory has a data class and a disclosure decision.

### 5. Review Git history

When history is in reach, check for deleted secrets, removed production values, old client data, internal documents, and sensitive commit messages. Delegate with the history brief, bounded to the commit range agreed in sizing.

Done when the report states whether history was in scope and whether it changes the verdict.

### 6. Review agentic exposure

Assess tool execution separately from static access. Every surface in the Reach section is live here, plus what execution itself creates: tests or commands run against staging or production, verbose logging that prints sensitive data, and screenshots, exports, or logs generated during the run. A repository can be safe for static review and unsafe for agentic execution.

Done when static and agentic risk are separately stated, even when they share a verdict.

### 7. Test exclusions

**SAFE WITH EXCLUSIONS** needs an _enforceable_ boundary: one that removes access by construction. In order of preference:

1. a sanitized copy of the project
2. a separate worktree containing only approved material
3. a container or sandbox without restricted files, credentials, or live-system access
4. tool permissions that block every practical route to the excluded data

Path-based read rules are weak wherever unrestricted shell, connected tools, symlinks, environment variables, or runtime systems reach the same data; manual discipline is no boundary at all.

Done when every exclusion names its boundary and no alternate route around it is apparent.

### 8. Decide

Apply the verdict rules to the evidence, checking both dimensions: **technical leakage** (secrets, personal data, real datasets, logs, history, tool output) and **governance** (ownership, client/employer obligations, licensing, disclosure authority, provider terms). An unresolved dimension yields the blocking verdict for that issue with lowered confidence, never **SAFE**.

Done when the overall, static, and agentic verdicts are consistent with the findings and the requested use.

## Report format

```markdown
# AI repo data-safety assessment

**Overall verdict:** SAFE | SAFE WITH EXCLUSIONS | DO NOT USE | REQUIRES POLICY/OWNER APPROVAL
**Static repository:** <verdict>
**Agentic/tool execution:** <verdict>
**Assessed for:** <provider, or the conservative training-eligible assumption>
**Assessed scope:** <repo/worktree/directory and access mode>
**Read by:** <worker model(s) and verdict model, or "inline, single model">
**Confidence:** High | Medium | Low

## Why
<the decisive reasons, one short paragraph>

## Blocking findings
<per blocker: severity, data class, location, type of information, why it matters, required action, or `None found`>

## Confidentiality findings
<per area: data class, path or project area, why it may be sensitive, whether the assessed provider/use may receive it>

## Unknowns
<unresolved ownership, policy, licensing, provider-term, or scope questions that affect the verdict, or `None`>

## Safe scope
<parts of the project usable with the assessed provider, or `Entire assessed scope`>

## Excluded scope
<each item that must stay out of reach, with the boundary enforcing it, or `None`>

## Recommendation
<one direct operational recommendation>
```

Worker citations carry class and location (schema in `references/subagent-briefs.md`); carry both through and add why it matters and the required action here.

Before showing the report, pass it through `gitleaks stdin --redact --no-banner`. A hit means a value reached the text: remove it, and note in `Unknowns` that a worker quoted one.

Recommendation examples:

- Do not use a training-eligible model for this repository.
- Use the training-eligible model only with a sanitized copy containing the approved public source.
- The repository is technically clean; owner/employer approval for provider training is required before proceeding.
- Static source review is acceptable; use an approved private model for tests and tools that can access live systems.
