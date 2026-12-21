# Share a saved search

[Install the skills](../README.md#install) · [Browse the skill guides](README.md)

A teammate opens yesterday's link to open issues. Should a newly opened issue appear? This example shows how one answer changes both the code and the test. The conversation is illustrative.

![Discover the sharing rule, implement a live search and verify that the same link includes a new open issue.](saved-search.svg)

## 1. Decide what the link means

> **You** · Use discover to help me share a search for open issues with my team.
>
> **Agent** · Should the link show the latest matches? I recommend a live search for a team queue. People can see new work, but the link won't preserve yesterday's report.
>
> **You** · Yes. Show the latest matches. Keep the existing rules for which issues each person can see.

## 2. Build the smallest change

> **You** · Use implement to save the filter in the link. Add a test that opens the same link twice, with a new issue added between visits.

The link stores `status=open`. Each visit filters the issues the viewer can already see. The test should fail if the first visit freezes the result.

## 3. Check what the teammate sees

> **You** · Use verify to reopen the original link after adding an open issue. Check that the closed issue stays hidden.

Run this example in a terminal with Python 3. It uses sample data in memory and leaves your project unchanged.

```sh
python3 - <<'PY'
from urllib.parse import parse_qs, urlsplit

def open_link(link, visible_issues):
    status = parse_qs(urlsplit(link).query)["status"][0]
    return [number for number, state in visible_issues if state == status]

link = "/issues?status=open"
issues = [(12, "open"), (19, "closed")]
first = open_link(link, issues)
issues.append((27, "open"))
second = open_link(link, issues)
print("First visit", first)
print("Same link", second)
assert first == [12]
assert second == [12, 27]
PY
```

Expected output

```text
First visit [12]
Same link [12, 27]
```

A snapshot would still show only issue 12. Returning every issue would include 19. Both mistakes fail the second check. This example tests filtering. In a real app, also open the link as a teammate with different permissions.
