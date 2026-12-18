# Project Agent Guide

## Project goal

Build and document a working multi-container web application deployed with **Docker Swarm** for the Cloud Computing project assignment. The application topic and programming language are open; it must support a real user action, such as creating and retrieving a record.

Treat the assignment brief (`Docker_Swarm_projektfeladat`) as the source for project acceptance criteria. This file converts those criteria into working instructions and a completion checklist. Requirements below describe the intended deliverable; do not report an item as complete until repository or runtime evidence supports it.

## How to work in this repository

1. Start by reading this file, then inspect the repository, current branch, README, and existing application/configuration before making changes.
2. Preserve any working implementation and conventions already present. If the repository is empty, choose a small, demonstrable application and a suitable stack; do not imply that prior implementation exists.
3. Keep the design reproducible and explainable in a live demonstration. Prefer the simplest architecture that meets every required criterion.
4. Implement work in the order below. Keep documentation and checklists aligned with what is actually implemented and verified.
5. If a necessary credential, account, cloud resource, or user-only decision blocks deployment, finish all independent local work first and state the exact remaining action.

## Required application and architecture

- Provide a usable web application with at least one real operation that writes data and lets the user read it back.
- Deploy at least **three different cooperating application services** in Swarm. A typical design is web frontend, API/backend, and database. Three replicas of one service do not count as three different services. A tunnel or standalone helper container does not count as an application service.
- Run at least three application containers in total. At least one stateless service must support two or more replicas.
- Use at least one project-owned Dockerfile and a project-owned application image. Pin image versions; avoid floating tags such as `latest` in reproducible deployment configuration.
- Provide a Swarm-compatible YAML stack file (normally `stack.yml`) with at least three services, an overlay network, and a persistent database volume.
- Let services discover one another by service name. Publish only the web entry point needed by users.
- Configure health checks and restart behavior. Keep the replicated service stateless so replicas can be replaced safely.
- A single Swarm node is acceptable. Multiple nodes are optional; do not describe single-node task replacement as node-level fault tolerance.

## Work plan

### 1. Inspect and plan

- Identify the chosen user workflow, service boundaries, ports, data model, and persistent state.
- Check the project structure and available tooling before choosing implementation details.
- Record the architecture and dependencies in the README as they are established.

### 2. Implement the application

- Build the user-facing workflow and data read/write path.
- Add the necessary service code, Dockerfile(s), and pinned base/runtime image versions.
- Keep database state in a named persistent volume and configure internal service-to-service networking.
- Keep credentials out of source control. Use Docker secrets or an appropriate secret mechanism for deployment; provide safe example configuration without real secrets.

### 3. Prepare and deploy with Swarm

- Build the required images and publish them to a registry reachable by the Swarm node(s), such as Docker Hub or GHCR, when needed.
- Reference images in the stack file. `docker stack deploy` deploys image references; it does not build Dockerfiles.
- Initialize/check Swarm and deploy the stack from a manager node. Use `docker stack deploy -c <stack-file> <stack-name>` and inspect the resulting services and tasks.
- `docker compose up` alone does not satisfy the deployment requirement.

### 4. Provide public access

- Make the running application reachable over a public HTTP(S) URL from outside the local network.
- An eligible free option is Cloudflare Quick Tunnel pointing at the Swarm application's published web port (for example, `cloudflared tunnel --url http://localhost:<port>`). A free VM or another free tunnel is also acceptable if the actual Swarm application is reachable.
- A Quick Tunnel is only a gateway; the application still runs in Swarm. Its URL is temporary, so document the current URL and ensure the host and tunnel remain running for the demonstration. Do not claim a URL is live unless it has been checked.
- No paid subscription is required. Stop a public tunnel when it is no longer needed after the demonstration.

### 5. Verify and capture evidence

Record commands, screenshots, or outputs for each required check. Distinguish tests that ran from checks that remain blocked or unverified.

- **Functionality:** create at least one record through the web UI and read it back through the UI.
- **Scaling:** increase replicas of a stateless service (for example, from two to three) and show the desired/current task state.
- **Task recovery:** stop one task container of a stateless service and show Swarm starting a replacement. On one node, describe this only as task recovery, not node fault tolerance.
- **Persistence:** recreate/restart the database container on the same node and verify the previously written data remains.
- **External access:** open the public URL from outside the host network, preferably from a second network or mobile connection.
- Confirm the deployed stack has three distinct application services, service-name communication, the overlay network, database volume, health checks, restart policies, and only the intended public entry point.

## Required submission materials

- A Git repository (or another accessible Git host) containing the complete source, Dockerfile(s), stack file, and safe configuration examples.
- `README.md` covering application purpose, architecture diagram, prerequisites, build and deploy steps, testing, public URL, and known limitations.
- A short PDF report covering architecture, service roles, deployment, test outcomes, and screenshots or command outputs.
- Submission details containing both the repository link and public application URL. If the repository is private, grant the instructor access.
- A demonstration-ready system and an explanation of the configuration, scaling, and recovery behavior.

## Completion checklist

- [x] User can create and retrieve application data.
- [x] Three distinct cooperating application services run, with at least three application containers total.
- [x] Project-owned Dockerfile and application image use pinned versions.
- [x] Swarm stack file has three or more services, overlay networking, persistent database storage, health checks, restart policy, and only the required web port published.
- [x] Services communicate by service name; at least one stateless service has two or more replicas.
- [x] Stack has been deployed with Docker Swarm and service/task state has been inspected.
- [ ] Public HTTP(S) access has been tested from outside the host network and the current URL is documented.
- [x] Functional write/read, scaling, stateless task replacement, and same-node database persistence have evidence.
- [x] README and short PDF report are complete and consistent with observed results.
- [x] No passwords, tokens, or personal data are committed; the live demo can be explained and run.

Evidence and the remaining external network check are recorded in `docs/deployment-evidence.md`.

## Reporting standard

When finishing a task, summarize the concrete files or behavior changed, the verification actually performed, and any unchecked acceptance criteria or deployment blockers. Never invent deployment status, public URLs, test results, screenshots, or evidence.
