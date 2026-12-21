# Merge and verify integration

Immediately before merging, confirm permission for this request, target, method and side effects. Check whether landing triggers deployment. If that consequence is outside the grant, stop before merging. Never trigger a separate deployment under a pull request alone.

Read the current head, base, checks, approvals and mergeability again. If the head changed, return to readiness. If the base changed materially, test the proposed integration again. Each dependent request needs its own authorization and readiness checks. If a prerequisite remains open outside the assignment, stop and identify it. Otherwise merge in dependency order and recheck each new base. Follow the project merge method and use a head precondition when available. Never override a failing requirement.

A successful command can mean queued or automatic merge enabled. Read the host state until confirmed or report pending. Confirm the intended target and landed revision, including squash or rebase results. A check result carries over a rebase only when `git patch-id` gives the same value for the commit before and after and the base did not change the affected behavior. For an already merged request resume here. A closed unmerged request is not delivered.

Run relevant target checks and exercise the affected behavior at the landed revision in an isolated or otherwise safe checkout. If the branch advanced, distinguish the landed result from its current tip. Do not disturb another working tree. Report a failed or unavailable check separately from confirmed merge status. Preserve recovery resources, investigate within scope and seek authorization for a revert or follow-up publication.
