---
name: profile-containers
description: Working rules for container images and local container stacks with Docker or Podman - how to write, build, scan and run them in this workspace. Use whenever the task touches a Dockerfile, a Containerfile, a compose file, an image build, a registry or a container that has to be run locally to test something.
paths:
  - "**/Dockerfile*"
  - "**/Containerfile*"
  - "**/compose*.y*ml"
  - "**/docker-compose*.y*ml"
---

# Containers profile

## Which runtime

`.workspace.json` records the runtime found on this machine
(`container_runtime`: `docker` or `podman`). Use that one in every command.
The commands below say `docker`; `podman` accepts the same arguments for
build, run, images and compose (`podman compose`). If neither is installed,
say that builds and runs cannot be verified here.

Check `standards/` in the brain for the approved base images, the registry and
the tagging convention before choosing your own.

## Writing an image

- **Pin the base image** by version, and by digest where the brain's standard
  asks for it. Never `latest`.
- **Multi-stage builds**: compilers and package caches stay in the build
  stage; the final stage holds only what runs.
- **Run as a non-root user** with an explicit `USER`. If the process needs a
  privileged port, change the port, not the user.
- **One process per image**, started with the exec form of `CMD` or
  `ENTRYPOINT` so signals reach it.
- **Order layers by how often they change**: dependencies before source, so
  the cache survives a code edit.
- **No secrets in the image**: not in `ENV`, not in `ARG`, not copied in. Use
  build secrets (`--secret`) or inject at run time.
- A `.dockerignore` that excludes `.git`, local environments and credentials.
- A `HEALTHCHECK` or an orchestrator probe; say which one applies.

## Validation loop

| Step | Command | Proves |
|---|---|---|
| Lint | `hadolint Dockerfile` (if installed) | common Dockerfile mistakes |
| Build | `docker build -t <name>:dev .` | the image actually builds |
| Smoke run | `docker run --rm <name>:dev <cmd>` | the entry point starts and exits as expected |
| Scan | `trivy image <name>:dev` (if installed) | known vulnerabilities in the result |
| Compose | `docker compose config -q` | the compose file is valid |

Tag local builds `:dev` or with the ticket key. Report the image size and the
user it runs as; both are easy to regress.

## Running things to test

- Containers you start for a test are yours to stop: use `--rm`, name them
  after the ticket, and remove the ones you created when the task ends.
- Bind-mount only the workspace, never the home directory or the container
  socket.
- Use the workspace's containers to run a tool that is not installed (for
  example a linter image) when the brain's standard allows it, and say that
  the check ran in a container.

## Never

- `docker push` or `podman push` without confirmation (a hook asks).
- `system prune`, `volume prune` or `volume rm`: they delete data that may not
  be yours (a hook asks).
- `--privileged`, or mounting the container socket, to make something work.
- Credentials in the image, the compose file or the build arguments.
