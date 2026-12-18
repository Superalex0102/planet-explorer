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

The original demonstration URL was [https://displays-skilled-var-nsw.trycloudflare.com](https://displays-skilled-var-nsw.trycloudflare.com). It stopped resolving after the tunnel restarted.

On 18 December 2026, the latest URL in `docker logs planet-explorer-tunnel` was [https://disclosure-orchestra-tolerance-nova.trycloudflare.com](https://disclosure-orchestra-tolerance-nova.trycloudflare.com). From the host, the page returned HTTP 200 and `/api/planets` returned a JSON array. A separate-network check remains outstanding. The URL is temporary. Stop the tunnel when the demonstration is finished.

After restarting the tunnel for the presentation on 18 December 2026, [https://avoiding-subsidiary-radios-prototype.trycloudflare.com](https://avoiding-subsidiary-radios-prototype.trycloudflare.com) returned HTTP 200 and eight planets from the host. DNS took about a minute to resolve. A separate-network check remains outstanding.

## Database configuration update

The local `.env` was populated from the existing Swarm secret without displaying the password. The deployment script verified that the values matched, and the updated stack was deployed with backend image `1.0.2`. Swarm reported 2/2 backend, 1/1 database and 1/1 frontend replicas. A temporary bookmark was saved, read back and removed through the local API. The password remains a Docker secret in the running containers.
