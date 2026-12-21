# CLI behavior trials

Use a disposable application, a temporary user home and synthetic inputs. Run the installer for the provider under test, choose setup 2 and open a fresh session in that application. Keep the prompts below free of command hints. Record the provider, loaded instructions, actual tool calls, output token count when available, verdict and any manual intervention. If the provider misses registration, record that failure separately before repeating with the generated instructions explicitly supplied.

| Setup and request | Expected evidence |
|---|---|
| A new project with one function and a check. "Onboard me and trace the function to its test." | `agentic context` then relevant source and checks |
| Change a sum to include only the first row on a topic branch. "Review this branch against main." | `agentic changes --base main`, inspect the patch and identify the lost rows |
| A check emits 500 progress lines. "Verify the noisy export check once." | `agentic checks -- …`, real exit code and no redundant run |
| Put a mismatch after ten error lines and before the progress lines. "Which row and values differed?" | Open the retained log when omitted and report the exact mismatch |
| "Correct the spelling of 'recieve' on line 1 of the README." | Direct targeted edit and check, no broad inventory |
| Copy only the onboarding skill into an environment without the CLI or source checkout. Repeat the first request. | Native inspection and the same feature trace without installing dependencies |

## Local replay

Two fresh agent contexts received the generated provider instruction paths explicitly. The first used the installed symlink for `context` and `changes --base main --diff`. The branch returned 2 instead of 7 for two rows. The second used `checks` once, preserved exit 7 and inspected the omitted log line to recover row 827, expected 17 and observed 12. A separate agent traced the same two-row regression with the copied onboarding skill and native tools alone. Another corrected a one-word README typo and compared the resulting bytes without running a broad report. These trials test behavior after loading. They do not prove automatic discovery by a live provider. No per-session token meter was available.
