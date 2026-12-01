---
name: profile-kubernetes
description: Working rules for Kubernetes manifests, Helm charts and Kustomize overlays in this workspace - how to write, render, validate and review changes before they reach a cluster. Use whenever the task touches a manifest, a chart, a values file, a kustomization, or asks to deploy, scale or debug a workload on Kubernetes.
paths:
  - "**/k8s/**"
  - "**/manifests/**"
  - "**/kubernetes/**"
  - "**/charts/**"
  - "**/Chart.yaml"
  - "**/kustomization.yaml"
  - "**/values*.yaml"
---

# Kubernetes profile

Check `standards/` in the brain for the required labels, the resource policy
and how changes reach a cluster (GitOps or a pipeline) before applying
defaults.

## Before changing anything

1. Find **how this repository deploys**. If a GitOps controller or a pipeline
   applies it, your change is a commit, not a `kubectl apply`.
2. Confirm the cluster and namespace with `kubectl config current-context`.
   Never assume the current context is the one the ticket means.
3. Render the untouched code (`helm template`, `kustomize build`) and
   validate it. Report a broken baseline before editing.

## Writing

- **Requests and limits** on every container. Memory limit equal to request
  unless the brain's standard says otherwise.
- **Liveness and readiness probes** that test the application, not the port.
- **`securityContext`**: `runAsNonRoot`, `readOnlyRootFilesystem` where the
  application allows it, `allowPrivilegeEscalation: false`, drop all
  capabilities.
- **Images by version or digest**, never `latest`.
- **Standard labels** (`app.kubernetes.io/name`, `instance`, `version`,
  `managed-by`) plus the ones the brain requires.
- **Secrets by reference** to the cluster's secret mechanism. No values in
  manifests or in `values.yaml`.
- A `PodDisruptionBudget` and more than one replica for anything that must
  survive a node drain.
- `NetworkPolicy`: state whether the namespace is default-deny and what this
  workload needs opened.

## Validation loop

| Step | Command | Proves |
|---|---|---|
| Render | `helm template <chart> -f <values>` or `kustomize build <dir>` | the templates produce YAML |
| Schema | `kubeconform -strict -summary` on the rendered output | fields and types are valid |
| Chart | `helm lint <chart>` | chart structure |
| Client dry run | `kubectl apply --dry-run=client -f <file>` | the client accepts it |
| Server dry run | `kubectl apply --dry-run=server -f <file>` | admission and quotas accept it |
| Diff | `kubectl diff -f <file>` | what would really change |

The last two need cluster access. If it is not available, say they were
**not run** and leave the commands.

## Reading a diff

List every object that is created, changed or deleted, and call out anything
that restarts pods, changes a selector (which orphans pods) or touches a
`PersistentVolumeClaim`.

## Never

- `kubectl apply`, `delete`, `scale`, `drain`, or `helm upgrade` without
  confirmation (a hook asks; dry runs pass).
- Editing live objects with `kubectl edit` to fix what should be fixed in
  the repository.
- `--force --grace-period=0` to get rid of a stuck pod without knowing why
  it is stuck.
