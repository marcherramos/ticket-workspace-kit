# Roadmap

Ordered by what would change a decision, not by what is easiest.

## Next

1. **Run the layer B pilot** (B1, B6, B7 in [evaluation](evaluation.md)) and
   publish the result, whatever it is. Until then the kit is unproven.
2. **Test against a live Jira Cloud site**: OAuth through `/mcp`, the tool
   names the guard hook matches, and what a real ticket looks like in
   `ticket.md`.
3. **Skill `close-ticket`**: run the verifier on every task, write the ticket
   summary and the lessons into the brain (index and log), draft the Jira
   comment and ask before posting, clean up clones.
4. **Skill `repo`**: bring a repository into the workspace on a branch named
   after the ticket, check the baseline is clean before touching it, open the
   pull request with `gh`.

## Later

- Profiles: Kubernetes (`kubeconform`), CI/CD (`actionlint`), observability
  (`promtool`).
- Remaining layer B tasks, N = 5, and a container image with the validators so
  a third party can reproduce the run.
- Secret scan in `brain_lint.py`.
- Optional Backlog.md backend for tasks, for teams that want a board.
- Package as a Claude Code plugin so updates do not mean re-running the
  installer.
- A read-only `ticket-context` agent, **only if** measurement shows that
  reading large tickets floods the main context.

## Not planned

- A cast of role agents (analyst, architect, developer, reviewer).
- A long specification chain per ticket.
- Automatic `apply`.
- Storing any credential in the workspace.
