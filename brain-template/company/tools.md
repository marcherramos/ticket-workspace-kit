---
title: Internal tools and portals
type: tool
summary: Directory of the company portals - what each one is for and how to request something in it (access, environments, certificates, on-call).
updated: 2026-12-01
status: current
---

# Internal tools and portals

**Example content.** Every name and URL below is fictional (`example.com`).
Replace the rows with your organisation's portals and keep the columns: an
agent uses this table to tell you *where* to ask instead of "ask someone".

| Need | Tool | Where | How to request | Typical wait |
|---|---|---|---|---|
| Access to a cloud account or role | Access portal | <https://access.example.com> | Request the role for the account; your lead approves | Same day |
| A new cloud account or environment | Platform service desk | <https://desk.example.com/platform> | Form "New environment"; needs cost centre and owner | 2-3 days |
| Repository or team in GitHub | GitHub org admins | <https://desk.example.com/github> | Form "Repository request"; state visibility and owners | 1 day |
| TLS certificate or DNS record | Network service desk | <https://desk.example.com/network> | Form "DNS / certificate"; attach the hostname and the target | 1-2 days |
| Firewall opening between environments | Network service desk | <https://desk.example.com/network> | Form "Connectivity"; source, destination, port, justification | 3-5 days |
| Secret or service credential | Secret manager | <https://vault.example.com> | Path is `team/<team>/<service>`; access through the access portal | Same day |
| Dashboards and alerts | Observability platform | <https://grafana.example.com> | Folders per team; edit rights through the access portal | Same day |
| On-call schedule and escalation | Paging tool | <https://oncall.example.com> | Ask the service owner to add you to the rotation | - |
| Architecture or security review | Review board | <https://wiki.example.com/review-board> | Add the item to the weekly agenda before Wednesday | 1 week |
| Documentation | Confluence | <https://wiki.example.com> | Space per team; page templates under "Templates" | - |
| Work tracking | Jira | <https://jira.example.com> | Project per team; ticket keys look like `PLAT-123` | - |

## Conventions

- Requests that open network paths or create accounts need the ticket key in
  the justification.
- If a request is blocked for longer than the typical wait, the escalation
  path is the owner listed on the tool's own page.
