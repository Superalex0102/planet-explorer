# Deployment evidence

Recorded on 16 December 2026 using Docker Desktop and a single Swarm manager named `docker-desktop`. The database volume was pinned to that node with the `planet_data=true` label. Both application images were built and pushed to the local registry at `localhost:5000`.

## Service state

The final `docker stack services planet-explorer` output showed

```text
NAME                       MODE         REPLICAS  IMAGE
planet-explorer_backend    replicated   2/2       localhost:5000/planet-explorer-backend:1.0.1
planet-explorer_db         replicated   1/1       postgres:17.5-alpine
planet-explorer_frontend   replicated   1/1       localhost:5000/planet-explorer-frontend:1.0.1
```

The frontend published port 8080. The backend and database had no published ports.

## Checks performed

| Check | Result |
| --- | --- |
| Functional | Saved Mercury in the browser, opened Saved planets, and saw Mercury. Removed the test bookmark afterward. |
| Scaling | Scaled the backend from 2 to 3. `docker stack services` showed `3/3`. Restored it to 2. |
| Task recovery | Stopped one backend container. Swarm showed the completed task and a replacement for the same slot. |
| Persistence | Saved Saturn through the API, stopped the database container, waited for its replacement, and read `saved: true` for Saturn. Removed the test bookmark afterward. |
| Public access | The temporary Cloudflare URL returned HTTP 200 from the host, and its API returned eight planets. A separate mobile network was not tested. |

Selected command outputs

```text
planet-explorer_backend scaled to 3
planet-explorer_backend    replicated   3/3

planet-explorer_backend.1 Complete
planet-explorer_backend.1 Running

planet-explorer_db.1 Complete
planet-explorer_db.1 Running

id      saved
saturn  True
```

The task history entries above are summarized from `docker service ps` outputs. On a single node these checks demonstrate task replacement and volume persistence, with no evidence of node-level failover.

## Public demonstration

On 18 December 2026, the original tunnel address stopped resolving after a restart. From the host, the replacement tunnel returned HTTP 200 and `/api/planets` returned a JSON array. After another restart, DNS took about a minute to resolve. The host then received HTTP 200 and eight planets.

## Database configuration update

The local `.env` was populated from the existing Swarm secret without displaying the password. The deployment script verified that the values matched, and the updated stack was deployed with backend image `1.0.2`. Swarm reported 2/2 backend, 1/1 database and 1/1 frontend replicas. A temporary bookmark was saved, read back and removed through the local API. The password remains a Docker secret in the running containers.

Later on 18 December 2026, the Quick Tunnel returned HTTP 530. The new Quick Tunnel hostnames failed DNS resolution. Docker also failed to resolve host.docker.internal from a bridge container. Adding --add-host host.docker.internal:host-gateway allowed that container to read /healthz successfully.

The fallback SSH tunnel forwarded to 127.0.0.1 port 8080. From the host, the site returned HTTP 200 with the Planet Explorer title and /api/planets returned eight records. A separate-network test remains outstanding.
