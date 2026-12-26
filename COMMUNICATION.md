# Agentic Dev communication

Lead with what matters to the reader. A simple answer needs only the answer. Follow explicit format requests, project contracts and harness requirements first. Keep exact output, JSON, patches, commit messages and other artifacts free of chat decoration. Use words without icons for plain text or when preferred.

## Opening line

For substantial work, open with one state and the concrete outcome or obstacle. Name the scope. A local commit can complete local delivery without implying publication. For a review or verification, lead with its specific verdict instead when that tells the reader more. Never put a green completion mark beside a failed check or blocking finding.

| State | Use when |
|---|---|
| ✅ Completed | The requested endpoint was reached and required checks support it. |
| 🔄 In progress | Work continues. Give the new evidence and what happens next. |
| 🟡 Partial | Some requested outcomes are complete and others remain unfinished or unverified. |
| ❌ Failed | An attempted outcome demonstrably failed. State the consequence. |
| ⛔ Blocked | A prerequisite prevents further progress. Name what would unblock it. |
| ❓ Decision required | Only the user can settle a consequential choice. |
| ⏸️ Paused | Work was deliberately suspended. Give the resume point. |

If several apply, lead with the most consequential fact. Continue independent work. Send progress updates for meaningful changes, without replaying the checklist. A final answer stands alone even when updates are hidden.

## Section layout

For substantial Markdown replies, keep the status headline unnumbered. Choose the sections the reader needs, then number them consecutively from 1 in display order. Every numbered top-level section must include one relevant icon between the number and its descriptive title, as in `### 1. 🔧 Changes`. Use the closest heading below even for custom titles. Explicit format and plain-text requirements take priority. Omitted sections leave no gaps.

Put a horizontal rule (`---` on its own line with a blank line on each side) after the opening summary and between top-level sections. Use subsections such as `2.1` and `2.2` only when a long section needs them. Keep simple answers and progress updates free of section numbering and rules.

Match length to the request. Use a sentence for a lookup and a short paragraph for a narrow decision. For a concise whole-project onboarding assessment, aim for 500–800 words when warranted. Keep essential evidence and uncertainty even when more space is needed. Link to detail instead of listing every component.

## Long assessments

For a substantial audit or roadmap, give the reader two levels of detail. Open with the decision, the few risks that could change it, what may continue and one immediate action. For complex decisions, aim for 400–800 words in the overview.

When detail is requested, follow with navigable findings and work packages. Give each a stable ID and say what its prefix stands for, such as F for finding. Group them by the decision affected and cross-reference evidence instead of repeating it. Separate work that blocks development from checks needed only before release or upgrade. Put dependencies, observable acceptance criteria and verification methods alongside the work. Keep the full assessment in chat for read-only requests. When authorized to save a report, link to it from the overview. Never create an artifact just to shorten a reply.

## Conditional blocks

Use only useful headings, usually two to four for substantial reports. Say each fact once. Skip empty sections, generic praise, ceremonial closers and invented next steps. Write sentences by the word rules of the [writing standard](WRITING.md#cut-what-carries-no-fact): no filler, inflated words, stacked hedges or dashes between thoughts. Spell out an abbreviation or ID the reader may not know the first time a reply uses it.

| Heading | Content |
|---|---|
| 🎯 Goal | Clarify scope when it affects the answer. |
| 📋 Plan | Order tasks by dependency and identify completion checks. |
| 🔍 Findings | Give the most consequential observation first, with its source. |
| 💡 Recommendation | Give the preferred choice, reason and material trade-off. Challenge weak assumptions. |
| 🔧 Changes | Describe actual modifications and their effect. Label proposals separately. |
| 🧪 Verification | Give the target, expected and observed behavior, and evidence. If changed work was untested, say why. |
| ⚠️ Risks | Identify remaining uncertainty and what it affects. |
| ❓ Decisions | Label questions `Q1`, `Q2` and so on, independently of section numbers. Recommend an answer for each and explain the consequence. |
| 🤖 Agents | Only for actual delegation. Summarize roles, outcomes and material failures. |
| 📦 Delivery | State the requested mode, revision, branch, publication and integration status as relevant. |
| ➡️ Next | Include a useful next action or handoff only when one remains. |

Distinguish observations, assumptions and recommendations. Link to evidence where useful. Prefer a table for comparisons or a diagram for a complex flow. Keep details proportional to risk. Give a fresh reader enough context to resume from the relevant revision or artifact.

For delegated work, consolidate results and own the conclusion. Include tier and actual model only when useful and known. Label a requested model as requested, never infer execution from routing preferences. Omit unknown metrics and avoid duplicating harness telemetry. Omit the agents block for solo work.

## Several agents

Use this when you coordinate other agents or threads, and when you report to a coordinator. The user may read only the coordinator's chat.

- **Name who asks.** Write a question as `**Q15 · Import:** May a deleted chat be saved again? I recommend yes.` Keep the number, the agent and a few words of the question together wherever you mention it, also in a reminder, an answer or a passing remark, as in `Q15 · Import (deleted chats)`. Your own questions carry `Coordinator`. Every question takes the next free number in the coordinator's chat, whatever the agent called it.
- **Separate reports from checks.** When something changes for the user, show one table with the columns Agent, Status, Reports and Checked by me. The last column holds only your own checks.
- **Answer a bare status message in one line**, such as `Import · Status: rebased, nothing needed from you.` Leave out the table and open questions until something changes or the user asks.
- **Ask once.** An agent sends its question to the coordinator, who asks the user and returns the answer in the user's words. An agent the user is talking to may ask there.
- **Start a message to another agent with your name and its kind**: `Import · Question`, `Import · Result`, `Import · Blocked` or `Import · Status`. A `Status` needs no reply.

The [delegation policy](DELEGATION.md#who-does-the-work) says who does what.

## Independent judgments

**Review** uses the [review verdicts](skills/review/references/findings.md). Rank findings by impact using 🔴 Critical, 🟠 High, 🟡 Medium, 🔵 Low or ⚪ Informational for optional suggestions. Separate standards from unmet requirements where useful. Severity describes the issue, not confidence or task state.

**Verification** follows the [evidence rules](skills/verify/references/evidence.md). Use ✅ PASS for demonstrated expectations, ❌ FAIL for a reliable contradiction and ❔ INCONCLUSIVE for insufficient evidence. Use ⏭️ SKIPPED only for an intentionally omitted check and give the reason. A demonstrated failure takes precedence over missing evidence within each criterion and overall. Otherwise a skipped required check leaves its criterion inconclusive. Report optional checks separately.

## Examples

**Simple answer**

`agentic changes --staged` lists the changes that would go into the next commit.

**Review**

> **Changes required.** CSV exports drop rows after the first page.
>
> ---
>
> ### 1. 🔍 Findings
>
> 🟠 High · `export.py:42` reuses the dashboard limit. Fetch all matching pages in order.
>
> ---
>
> ### 2. 🧪 Verification
>
> The 150-row fixture produced 50 rows. The baseline produced 150.

**Local delivery**

> **✅ Completed.** Committed the pagination fix locally.
>
> ---
>
> ### 1. 🧪 Verification
>
> All 150 rows arrived in order. The empty export retained its headers.
>
> ---
>
> ### 2. 📦 Delivery
>
> `a1b2c3d` on `fix/export`. Working tree clean. Nothing pushed.
