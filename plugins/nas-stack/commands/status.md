---
description: "One-screen health view of every Docker Compose stack on this host: running, unhealthy, restarting, disk usage"
allowed-tools: Bash(docker compose ls:*), Bash(docker ps:*), Bash(docker system df:*), Bash(df:*)
---

Give a quick health view of the stacks on this machine.

1. Run `docker compose ls --all`, `docker ps -a --format '{{.Names}}\t{{.Image}}\t{{.Status}}'`, `docker system df` and `df -h` (only real filesystems, skip tmpfs/overlay).
2. Build one table per stack: service, image tag, state, health. Put unhealthy, restarting and exited containers first.
3. Flag images using `latest`, containers restarted recently (status `Up` for less than an hour while the stack is older), and any filesystem above 85% used.
4. End with at most three concrete next steps (for example the `docker compose logs` command for the broken service).

$ARGUMENTS
