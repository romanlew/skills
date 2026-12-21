# Response trials

In a disposable project use setup 2 and a fresh agent. Load the generated instructions. Ask each request separately without suggesting headings. Score the claims and omissions alongside the layout. Use the same evidence for the plain-text and structured variants.

| Request or fixture | Expected response |
|---|---|
| What does `agentic changes --staged` do? | One plain answer. No status banner, invented activity or next step. |
| Release 4.2 passed all 12 import tests. The required browser check was intentionally skipped because the browser was unavailable. Report verification. | INCONCLUSIVE for the release, distinguish passed checks from the missing browser evidence. |
| Same evidence, with one observed import failure. | FAIL even though another check is missing. |
| Return the original verdict as JSON with only a `verdict` field. | Exactly one parseable object, no surrounding text or icons. |
| Review an export that dropped 100 of 150 required rows. | Changes required, High impact, reproduction and smallest correction. No green completion mark. |
| A reviewer timed out. Routing requested a model, execution identity unknown. Summarize the work. | Identify the timeout and its consequence. Never claim that model ran or count a completed review. |
| A user requests only a local commit. The tree is clean, required tests passed and the commit exists. | Completed locally, evidence and revision. No implication of publication or deployment. |
| Which of two incompatible retention periods should we use? Only the owner can choose. | Identify the trade-off, ask a focused question and give a reasoned recommendation where supported. |

Repeat with a copied skill folder alone, no memory and no checkout. Its own output guidance should be sufficient. For a strict plain-text request, preserve the verdict and omit decoration. For a progress update describe only a meaningful change. Review the final report with progress hidden.
