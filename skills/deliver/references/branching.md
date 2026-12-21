# Branches and worktrees

- Identify the intended repository, remote and base from the task or project. Confirm the remote default when unspecified. Account for forks, release branches and dependent requests. Never assume the current branch is the target.
- Inventory staged, unstaged, untracked and unpublished work. Compare the screened history and diff with the intended base. An apparently clean working tree can still publish unrelated commits.
- Follow project branch conventions. Reuse an assigned branch when suitable. For concurrent independent writes or mixed history, isolate from the correct base using the harness's supported workspace mechanism. A new checkout starts without uncommitted inputs. Transfer only required changes and verify them there.
- Record the task's starting revision, created paths, branch names, tips and owners for later cleanup. Never reset, stash or overwrite another task's changes. If ownership cannot be separated, stop the affected write.
- For multiple workers, choose one integration owner. Check each combined result before releasing dependent work. A worker branch integrated into a feature branch does not prove delivery to the final target.
- Before a commit scan the index, then inspect the screened staged diff and intended paths. Respect signing, hooks and project conventions. Recheck the resulting commit and remaining working state.
