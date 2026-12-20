# Automata development rules
1. Work milestone by milestone.
2. Inspect existing code before making changes.
3. Preserve previous working functionality.
4. Never replace working implementations unnecessarily.
5. Write production-quality, modular and typed code.
6. Do not fabricate test results or benchmark metrics.
7. Implement meaningful tests for every new feature.
8. Run relevant tests, linting and builds after every milestone.
9. Fix regressions before completing a milestone.
10. Update README, architecture documentation and milestone progress.
11. Create meaningful atomic Git commits for completed units of work.
12. Commit and push every successfully completed milestone to GitHub.
13. Verify that the pushed commit exists on the remote repository.
14. Never commit secrets, credentials or sensitive enterprise data.
15. Never force push or rewrite existing Git history.
16. Report authentication, CI/CD and deployment blockers explicitly.
17. Do not begin the next milestone without user approval.

## Mandatory context management

### AT THE START OF EVERY SESSION
1. Read AGENTS.md.
2. Read all files in docs/context/.
3. Read the architecture and roadmap documentation.
4. Inspect the latest Git commits.
5. Check the current repository status.
6. Understand the existing implementation before changing anything.
7. Identify the current milestone.
8. Do not repeat completed work.

### AT THE END OF EVERY SESSION
1. Update CURRENT_STATE.md.
2. Append a concise entry to SESSION_LOG.md.
3. Record new architectural decisions in DECISIONS.md.
4. Update NEXT_STEPS.md.
5. Update PROJECT_CONTEXT.md if requirements have changed.
6. Record actual test results and unresolved blockers.
7. Update milestone documentation.
8. Commit all relevant changes.
9. Push the completed work and updated context files to GitHub.
10. Verify the remote push.

### CONTEXT MANAGEMENT RULES
- Never fabricate completed work.
- Never store credentials or secrets.
- Keep documentation synchronized with actual code.
- Preserve historical architectural decisions.
- Avoid unnecessary duplication.
- Keep current-state files concise and accurate.
- Treat source code and verified tests as the source of truth.
- Do not begin a new milestone without user approval.

Context paths above refer to docs/context/. Keep PROJECT_CONTEXT.md for durable
requirements, CURRENT_STATE.md for the concise implementation snapshot,
DECISIONS.md for append-only decisions, SESSION_LOG.md for chronological evidence,
and NEXT_STEPS.md for pending work. Link detailed technical documentation instead
of duplicating it. Separate historical test evidence from checks run this session.
Record a verified baseline commit; identify the containing context commit through
Git history rather than trying to embed a file's own resulting commit hash.
