---
title: Linters and scanners per technology
type: note
summary: Which linter and scanner is mandatory for each technology, the shared configuration to use, the severity that blocks a merge, and links to each tool's documentation.
updated: 2026-12-01
status: current
---

# Linters and scanners per technology

**Example content.** The tools and their documentation links are real; the
"house configuration" column and the blocking rules are fictional and stand
in for your organisation's. Keep the columns: an agent reads this table to
know which check to run and which result stops the work.

| Technology | Tool | Documentation | House configuration | Blocks a merge |
|---|---|---|---|---|
| Terraform | `terraform fmt`, `terraform validate` | <https://developer.hashicorp.com/terraform/cli/commands/fmt> | none needed | any difference or error |
| Terraform | TFLint | <https://github.com/terraform-linters/tflint> | `platform-standards/tflint/.tflint.hcl` | any error |
| IaC security | Trivy (`trivy config`) | <https://trivy.dev/latest/docs/scanner/misconfiguration/> | `platform-standards/trivy/trivy.yaml` | HIGH and CRITICAL |
| Container images | Hadolint | <https://github.com/hadolint/hadolint> | `platform-standards/hadolint/.hadolint.yaml` | any error |
| Container images | Trivy (`trivy image`) | <https://trivy.dev/latest/docs/scanner/vulnerability/> | same as above | CRITICAL with a fix available |
| Kubernetes | kubeconform | <https://github.com/yannh/kubeconform> | `-strict`, schemas for the cluster version in use | any invalid resource |
| Helm | `helm lint` | <https://helm.sh/docs/helm/helm_lint/> | none needed | any error |
| Ansible | ansible-lint | <https://docs.ansible.com/projects/lint/> | profile `production` in `platform-standards/ansible/.ansible-lint` | any violation of the profile |
| YAML | yamllint | <https://yamllint.readthedocs.io/> | `platform-standards/yamllint/.yamllint` | errors (warnings are advisory) |
| GitHub Actions | actionlint | <https://github.com/rhysd/actionlint> | none needed | any error |
| Shell | ShellCheck | <https://www.shellcheck.net/wiki/> | none needed | error and warning levels |
| Python | Ruff | <https://docs.astral.sh/ruff/> | `platform-standards/python/ruff.toml` | any error |
| Prometheus rules | `promtool check rules`, `promtool test rules` | <https://prometheus.io/docs/prometheus/latest/configuration/unit_testing_rules/> | none needed | any error or failing test |
| Secrets in commits | Gitleaks | <https://github.com/gitleaks/gitleaks> | `platform-standards/gitleaks/.gitleaks.toml` | any finding |

## How to use this table

- Run the tool for the technology you touched **before** asking for review.
  The same checks run in CI; finding the problem locally is cheaper.
- `platform-standards` is the (fictional) repository that holds the shared
  configurations. Copy nothing from it: reference it, so an update reaches
  every repository.
- If a tool is not installed on your machine, say that the check did not run.
  Do not replace it with reading the code.
- A rule that is wrong for your case is disabled **inline, with a comment
  that says why**, never in the shared configuration.

## Exceptions

Requests to change a blocking rule go to the review board listed in
[internal tools](../company/tools.md).
