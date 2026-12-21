# Scoped cleanup

Only remove resources explicitly assigned for cleanup or created for this task under a cleanup grant. Cleanup alone never authorizes integrating missing work. An integrated worker workspace may be retired earlier if its destination has been verified and the same checks hold.

1. List actual worktrees and branch references. Match exact paths, owners and tips with the task record. Check active jobs, sessions, locks, dependent requests and other checkouts. Preserve primary, current, shared, active, protected or uncertain resources.
2. Confirm integration and verification at the intended destination. Check for later commits. For squash or rebase, corroborate the merged request's source head and landed result. A closed request or similar branch name is insufficient.
3. Inspect staged, unstaged, untracked and ignored files for work that could be lost. Keep anything uncertain. Do not stash, force removal or recursively delete leftovers. Release harness-managed workspaces through the owning harness only.
4. Recheck immediately before removal. Treat worktree removal, local branch deletion and remote branch deletion as separate decisions. Use normal guarded removal. If it refuses, preserve the resource and report why. For remote deletion require explicit scope and a host operation conditional on the verified tip. If the tip moved or the host cannot enforce that condition atomically, retain the branch. Never remove the target branch.
5. List remaining resources again. Report what was removed, already absent or retained and why. If verification is pending or failed, defer cleanup of affected resources.
