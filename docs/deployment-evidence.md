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

The Cloudflare Quick Tunnel URL at verification time was [https://displays-skilled-var-nsw.trycloudflare.com](https://displays-skilled-var-nsw.trycloudflare.com). Check `docker logs planet-explorer-tunnel` for the current address. The URL is temporary. Stop the tunnel when the demonstration is finished.
