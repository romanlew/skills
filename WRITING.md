# Agentic Dev writing standard

This standard covers text that stays: documentation, a README, a guide, a commit message, a request description, a skill and an instruction file. Replies in a conversation follow the [working rules](RULES.md). A project's own style guide comes first. Use this one where the project has none.

## How we adapt ASD-STE100

Use an adaptation of [ASD-STE100](https://www.asd-ste100.org/about_STE.html) for user communication and project writing. The [reply rules](RULES.md#replies) also apply to progress updates, questions and explanations. Keep the requested language, tone and format. The adaptation allows everyday words and project terms. It does not certify compliance with the full standard or its dictionary.

- Start an update with what changed. State the next action if it matters to the reader.
- Ask one question per decision. Say what each choice changes. Give your recommendation.
- For an explanation, show what happens to one example. Define a new term where the reader first needs it.
- In a procedure, give one action per step. Put the condition first. Tell the reader how to check the result.
- Keep facts, uncertainty and limits intact. Copy names, commands, quotations and exact output unchanged. Explain them separately.

For example, replace "Validation of the candidate is pending" with "The tests are still running" only if the tests have started. If the test status is unknown, say "I could not check the test status."

## Give each document one job

Decide what the reader came to do, then keep the document to that job. Link to the others.

| Job | The reader wants to | Write it as |
|---|---|---|
| Tutorial | Learn by doing | Steps that each produce a visible result. Say what the reader should see. |
| How-to | Reach a goal | Steps only. Assume competence. Name the guide after the task. |
| Reference | Look up a fact | Dry, complete description that mirrors the structure of the thing. |
| Explanation | Understand why | One bounded topic with its constraints, alternatives and the reason for the choice. |

A README answers three questions in order: what this is, how to start and where the rest lives.

## Write for the first reading

- Put one idea in a sentence. Split a sentence the reader has to read twice.
- Prefer active voice. Name who acts. Use the passive only when the actor is unknown or beside the point.
- Put the condition before the instruction: "If the scan stops, remove the value" and not the reverse.
- Write an instruction as a command, one per sentence, in the order the reader performs them.
- Use the real name of the command, file, flag or field. Put it in code font.
- Spell out an abbreviation the reader may not know at its first use in each document, as in `decision record (ADR)`. Say what an ID stands for when you introduce it, as in `work package 1 (WP01)`. Common names such as CLI, CI and URL need no help.
- Call each thing by one name everywhere. A second name makes the reader look for a second thing.
- Keep "only" and "not" next to the word they change.
- Make every "it" and "this" point at one obvious thing.
- Prefer the short everyday word. Give the number in place of an adverb.
- Use a numbered list for a sequence and bullets for everything else. Introduce a list with a full sentence.
- Use sentence case for headings. A heading states the point of its section.
- Put a colon only before a list, an example or a quoted line. Elsewhere use a period.
- Use straight quotes and apostrophes. Curly ones break searches and copied commands.

## Cut what carries no fact

Generated text has habits that readers learn to spot, and each one costs trust in the facts around it. Delete a sentence that could appear unchanged in another project's documentation. Then look for these patterns.

- Filler such as `in order to` and `it is important to note that`.
- Inflated words such as `leverage`, `utilize`, `seamless`, `robust`, `crucial` and `delve`. Say what the thing does.
- The frame `not just X but Y`. State Y.
- `serves as`, `stands as` and `boasts` where `is` or `has` says the same.
- A trailing clause such as `, highlighting its value` that adds no fact. End the sentence before it.
- A vague source such as `experts believe` or `studies show`. Name the source or drop the claim.
- `from X to Y` when X and Y are no ends of one scale. List the items.
- Abstract metaphor nouns such as `paradigm`, `flywheel` and `north star`. Name the concrete thing.
- An em dash, or an en dash used as one, anywhere in a sentence. Use a period or a comma. After a label, use a bold label that ends in a period: `**Scope.** One project`. An en dash in a range such as `500–800` stays.
- An opening connector such as `Moreover,`, `Additionally,` or `In summary,`. Start with the point.
- Three items where the content has two or four.
- A closing sentence that summarizes or praises. End on the last fact.
- Phrases from a chat reply, such as an offer to help further.
- `simply`, `just` and `easily` in a step. They judge the reader and help nobody.
- Stacked hedges. One "may" is enough, and none when you checked.
- Bold on every name. Keep bold for a label that starts a line and for a warning.

## Keep it true

- Run every command you write down, in the form you write it.
- Check that every path, flag and link exists at the revision you deliver.
- Leave out a count of things that will change, or generate it.
- Show output you observed. Mark an example as illustrative when you did not run it.
- When behavior changes, change its description in the same commit.

## Commit messages and request descriptions

A commit subject says what changed, in the imperative, in about 70 characters. The body says why and what a reader could not see from the diff. A request description is a briefing a reviewer reads in a minute: the outcome, how you checked it, what remains open. Link to logs and tables. Follow the project's convention where it has one.

## Text an agent reads

A skill or an instruction file is loaded again in every session, so each line costs attention every time.

- **Delete what changes nothing.** A sentence the agent already obeys without being told is a cost with no effect. Decide by running the text, as the [behavior trials](tests/trials/README.md) do, not by debate.
- **Say what to do.** A prohibition puts the unwanted action in front of the reader. Name the target behavior. Keep a prohibition for a hard limit and pair it with the action to take.
- **End each step on a condition the agent can check.** "Every changed file is accounted for" produces more work than "summarize the changes".
- **Keep one meaning in one place.** Point to a rule and do not repeat it. Leave facts the project already holds, such as script names, to the project.
- **Put a script before a sentence.** What a check can decide belongs in a check.
- **Keep always-loaded text short.** A description names what the skill does and the requests that should reach it, with one trigger per case.
- **Move detail that some cases need into a reference file** and keep in the main file what every case needs.

## Project vocabulary

Use the project's words for the project's things. Where a glossary exists, usually `GLOSSARY.md`, use its terms and avoid the words it lists to avoid. When a term is settled in a conversation and you may edit the project, add it to the glossary in the same change.

## Check

`agentic prose` reads the documents a change touches and reports what a script can decide. It finds missing link targets, words the glossary says to avoid, chat phrases, the patterns above and sentences over 40 words. In code font it finds paths that lead nowhere and `agentic` commands or options that do not exist. A `fix` finding is wrong and stops the check. A `note` needs a decision: rewrite, or keep the text when it reads better as it is. The check cannot judge whether a document has one job, whether a command of another tool works or whether a sentence is true.
