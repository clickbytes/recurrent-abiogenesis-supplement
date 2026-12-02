# Repository agent instructions

Write repository and publication text in English. Follow `C:\Users\ppotepa\.codex\RTK.md`; prefix shell commands with `rtk`. If `.codegraph/` exists, use CodeGraph before broad code searches; sync only a stale existing index and never initiate indexing without the user.

## Coordination

For substantial research, implementation and review tasks, the coordinator delegates distinct tasks and integrates their results. Use at most four concurrent agents including the coordinator. The default helper is `gpt-6.2-sol` with medium reasoning. Short answers, status updates and individual operations remain with the coordinator.

Every assignment states objective, inputs, allowed files, allocated identifiers, completion criteria and expected report. A file has one owner at a time. The coordinator owns shared indexes, edition configuration, synthesis and final evidence tables, and all Git operations (branch, commit, merge, tag and push).

Every included source card requires an independent second agent to open the publication and cited figures or tables. Independent screeners save their own assessments before seeing the other's decisions. Use batches of 50 title/abstract records and five full texts. Record uncertainty, inaccessible material and disagreements. Do not equate retrieval, extraction or implementation with scientific verification.

Handoffs report results, personally inspected sources, changed files, checks, unresolved issues and proposed status. Maintain `research/tasks.md` to support resumption. The coordinator resolves scientific disagreements and assesses publication readiness.

## Research and release safeguards

Preserve existing source, claim and question identifiers. Follow `PROTO-001` for selection and extraction. Keep discovery records, publications, studies and observation series distinct. Never invent retrieval counts, evidence locations or completed reviews. Keep full-text working copies in ignored `work/` and redistribute only permitted inputs.

Before commits or authenticated GitHub writes run `& "$env:USERPROFILE\.codex\scripts\repo-check.ps1"` from this repository (through RTK). Add `-CheckRemoteAuth` for SSH origins. Stop on MISMATCH; explain incomplete checks on REVIEW. Never automatically switch accounts or alter identity or credentials. CLI login alone does not establish HTTPS Git authentication unless Git uses its credential helper.

Release only after scientific review, clean Windows and Linux previews for the final branch commit, PDF visual review, package/link/checksum verification and the identity guard. Retain the reviewed edition branch; merge with a merge commit and tag the configured edition. Record blockers rather than claiming completion.
