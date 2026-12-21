# Keep one name per thing

A design is easier to check when every part has one name. Work on the vocabulary while you design, at the moment a term turns out to be unclear.

- **Challenge a conflict.** When a word is used against the project's glossary, say so and ask which meaning holds.
- **Sharpen an overloaded word.** When "account" could be the customer or the login, propose one term for each.
- **Test with a case.** Invent a concrete situation at the edge between two terms and ask which one it is.
- **Compare with the code.** When a statement and the code disagree about a term, show both and ask which is right.

## Glossary

Use the project's glossary and format when it has one. Otherwise propose `GLOSSARY.md` at the root, and write it only within authorized scope. Create it when the first term is settled. Add a term in the same change that settles it.

```md
# Reporting

How reports are queried and exported.

**Report**:
A saved query with its filters, owned by one **Workspace**.
_Avoid_: dashboard, view

**Export**:
A file produced from every row a **Report** matches, in report order.
_Avoid_: download, dump
```

- Pick one word where several exist and list the others under `_Avoid_`.
- Define what the thing is in one or two sentences. Leave out how it is built.
- Mark other glossary terms in bold inside a definition.
- Include only terms that belong to this project. General programming words stay out.
- Group terms under headings when clusters appear.

A project with several distinct areas can keep one glossary per area and a short map at the root that lists them and how they relate.

`agentic prose` reads the `_Avoid_` lines and reports those words in changed documents.
