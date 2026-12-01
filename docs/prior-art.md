# Prior art

What this kit borrows, from where, and what it deliberately leaves out. The
projects below were looked at in December 2026; they move fast, so check them
yourself before relying on this page.

## Ideas adopted

| Idea | Source |
|---|---|
| A knowledge base with an `index.md` read first, an append-only `log.md` and a lint step | Andrej Karpathy's "LLM wiki" note: <https://gist.github.com/karpathy/442a6bf555914893e9891c11519de94f> |
| A tool-neutral instruction file at the root of a folder | AGENTS.md: <https://agents.md/> |
| Index entries as "link: one line of what it is for" | llms.txt: <https://llmstxt.org/> |
| Generate, validate with the real tool, patch; one validator per kind of file | <https://github.com/akin-ozer/cc-devops-skills> |
| Closing a piece of work as an explicit step that verifies and archives what was learned | <https://github.com/obra/superpowers>, <https://github.com/Fission-AI/OpenSpec> |
| A short path and a full path depending on the size of the work | <https://github.com/bmad-code-org/BMAD-METHOD> |
| Mechanical validation that everything the instructions reference exists; guard rails as enforced hooks rather than prose | Harness²: <https://arxiv.org/abs/2610.14224> |
| Weighted pass/fail checks by risk level | OpenSSF Scorecard: <https://github.com/ossf/scorecard> |
| Tasks as Markdown files in the repository | <https://github.com/MrLesk/Backlog.md> |

## Related projects worth knowing

- Specification-driven workflows: <https://github.com/github/spec-kit>,
  <https://github.com/buildermethods/agent-os>.
- Terraform skills maintained by the vendor and the community:
  <https://github.com/hashicorp/agent-skills>,
  <https://github.com/antonbabenko/terraform-skill>.
- MCP servers: Atlassian remote server
  (<https://github.com/atlassian/atlassian-mcp-server>), GitHub
  (<https://github.com/github/github-mcp-server>), Terraform
  (<https://github.com/hashicorp/terraform-mcp-server>).

## Left out on purpose

- **Role casts and long specification chains.** They fit greenfield product
  work better than a platform ticket, where the request is usually small and
  the risk is in the execution.
- **A GitHub MCP server as a requirement.** The `gh` CLI covers cloning and
  pull requests with the credentials the engineer already has.
- **Loading the whole knowledge base at session start.** Index first, notes on
  demand.

## Claude Code documentation used

- Hooks: <https://code.claude.com/docs/en/hooks.md>
- Skills: <https://code.claude.com/docs/en/skills.md>
- Subagents: <https://code.claude.com/docs/en/sub-agents.md>
- MCP: <https://code.claude.com/docs/en/mcp.md>
- Memory and instruction files: <https://code.claude.com/docs/en/memory.md>
