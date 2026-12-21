# Contribute to Agentic Dev

Start with a request that gave the wrong result. A useful report might say, "I asked for a review and the agent edited the file."

## Report a problem

[Open an issue](https://github.com/romanlew/skills/issues/new) with the smallest prompt that shows the problem, your agent, your setup and what you expected. Include the skill names the agent loaded and what it did. Replace real project details with sample data. Keep transcripts, credentials and private paths out of the report.

For a security concern, follow the [private reporting instructions](SECURITY.md).

## Change a skill

Read the [maintainer instructions](AGENTS.md) and [writing standard](WRITING.md). Keep a change focused on one outcome.

1. Try a prompt that should use the skill and a similar prompt that should skip it. Record what happens.
2. Edit the skill and its guide. Update the [skill index](docs/README.md) if the description changes.
3. Repeat both prompts. For routing or handoff changes, run the matching [behavior trial](tests/trials/README.md) and record the counts. Live trials use your agent account and can cost money.

## Run the checks

Use Python 3.10 or newer with PyYAML, Git and Bash. Run these commands from the repository root.

```sh
python3 -m unittest discover -s tests
python3 scripts/agentic skills validate
python3 scripts/agentic prose --all
```

The external scanner tests run when `AGENTIC_TEST_GITLEAKS` points to the directory containing the Gitleaks executable. The [CI workflow](.github/workflows/check.yml) runs them on GitHub.

Open a pull request with the original problem, the change and the checks you ran. Mention any skipped checks and why.
