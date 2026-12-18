# Planet Explorer

A solar system field guide built for the Docker Swarm cloud computing assignment. Browse all eight planets, filter and search the catalog, open a planet's details, and save favorite worlds. Saved planets are shared by all visitors and persist in PostgreSQL.

Repository [Planet Explorer on GitHub](https://github.com/Superalex0102/planet-explorer).

## Architecture

```text
Browser ── HTTP :8080 ──> Frontend (Nginx)
                              │ /api/ over edge overlay
                              ▼
                         Backend (Node.js, 2 replicas)
                              │ PostgreSQL over data overlay
                              ▼
                         Database (PostgreSQL)
                              │
                         Named volume
```

The frontend serves the interface and proxies API requests by the Swarm service name. The backend reads the planet catalog and stores bookmarks in PostgreSQL. Only the frontend port is published. The database is pinned to the node labeled `planet_data=true` because its named volume is local to that node. The API initializes the catalog on startup using a database lock so multiple replicas can start safely.

Planet facts are based on [NASA's planet guide](https://science.nasa.gov/solar-system/planets/). Each detail panel links to the corresponding NASA page. The planet artwork is original procedural illustration. It can be regenerated with `tools/generate_planets.py` using Python, NumPy and Pillow. The generated WebP files are included in the repository.

## Run locally with Docker Swarm

Use PowerShell or Bash 4.3+ with Docker running Linux containers. Run them from the repository root. The local registry is bound to the host's loopback interface and is intended for a single-node demonstration.

### 1. Prepare Swarm and the database configuration

Check the current state first with `docker info`. Run `docker swarm init` only if Swarm is inactive. Then label the database node.

In PowerShell, run

```powershell
$planetNodeId = docker info --format '{{.Swarm.NodeID}}'
docker node update --label-add planet_data=true $planetNodeId
```

In Bash, run

```bash
docker node update --label-add planet_data=true "$(docker info --format '{{.Swarm.NodeID}}')"
```

If `.env` does not exist, copy the example and edit the password to a strong random value.

```powershell
Copy-Item .env.example .env
```

In Bash, use `cp -n .env.example .env`. The file contains `DB_NAME`, `DB_USER` and `DB_PASSWORD`. Use plain, unquoted, single-line values. The local `.env` is ignored by Git. Keep it private.

If reusing an existing database volume, keep its original database name, user and password. Changing these values in `.env` does not update an initialized PostgreSQL database.

### 2. Build and push the images

Start the registry once. If the project registry container already exists, start it with `docker start planet-explorer-registry`.

```powershell
docker run -d --name planet-explorer-registry --restart unless-stopped -p 127.0.0.1:5000:5000 -v planet-explorer-registry-data:/var/lib/registry registry:2.8.3
docker build -t localhost:5000/planet-explorer-frontend:1.0.1 ./frontend
docker build -t localhost:5000/planet-explorer-backend:1.0.2 ./backend
docker push localhost:5000/planet-explorer-frontend:1.0.1
docker push localhost:5000/planet-explorer-backend:1.0.2
```

For multiple nodes, push both images to a registry reachable from every node, then set `PLANET_FRONTEND_IMAGE` and `PLANET_BACKEND_IMAGE` to their full versioned image names before deployment. Label exactly the node that owns the database volume. Private registries may require `docker login` and `docker stack deploy --with-registry-auth`.

### 3. Deploy

In Bash, run

```bash
./tools/deploy.sh
docker stack services planet-explorer
docker stack ps planet-explorer
```

In PowerShell, run

```powershell
.\tools\deploy.ps1
docker stack services planet-explorer
docker stack ps planet-explorer
```

The deployment script reads `.env`, creates the `planet_db_password` Docker secret if needed, and runs `docker stack deploy -c stack.yml planet-explorer` with the database settings loaded. Docker stack deployment does not automatically read `.env`. The password is supplied to the containers through the Docker secret.

The script reuses an existing secret and checks it against a running local backend when available. To rotate a password, update the PostgreSQL role and replace the Swarm secret deliberately before deploying. Swarm secrets cannot be edited in place.

Open [http://localhost:8080](http://localhost:8080). Allow the database and API tasks time to initialize. Stack deployment uses the image references in `stack.yml`; it does not build the Dockerfiles.

### 4. Open a temporary public URL

For the demonstration, start a Cloudflare Quick Tunnel after the local site is working.

```powershell
docker run -d --name planet-explorer-tunnel --add-host host.docker.internal:host-gateway cloudflare/cloudflared:2026.12.0 tunnel --no-autoupdate --url http://host.docker.internal:8080
docker logs planet-explorer-tunnel 2>&1 | grep -Eo "https://[a-z0-9-]+.trycloudflare.com" | tail -1
```

The logs show a temporary `trycloudflare.com` URL. Open it in a browser and check it from another network if possible. The URL changes when the tunnel restarts. Stop the tunnel after the demonstration with `docker stop planet-explorer-tunnel`. To start it again, use `docker start planet-explorer-tunnel` and read the new URL from the logs. Quick Tunnels are intended for development and have no uptime guarantee.

When Cloudflare DNS failed, the demo used localhost.run. The host received HTTP 200 and eight planets. A separate-network check is still required. The free hostname can rotate and requests may be slow.

To start a new fallback tunnel, run `ssh -T -o ServerAliveInterval=30 -R 80:127.0.0.1:8080 nokey@localhost.run`. Keep the session open, use the HTTPS address it prints and press Ctrl+C to stop it after the demo.

## Verify the assignment

1. In the website, save a planet and open **Saved planets** to confirm the write and read.
2. Scale the API with `docker service scale planet-explorer_backend=3`. Inspect `docker stack services planet-explorer` and `docker service ps planet-explorer_backend`. Restore the stack setting with `docker service scale planet-explorer_backend=2`.
3. Identify an API container with `docker ps --filter label=com.docker.swarm.service.name=planet-explorer_backend`. Stop that specific container with `docker stop <container-id>`, then inspect `docker service ps planet-explorer_backend` for the replacement. On a single node, `./tools/check-recovery.sh` automates this step in Bash. It stops one API container and waits up to 45 seconds for a replacement. It uses the active Docker context unless you pass a context name as the first argument.
4. Save a test planet, identify the database container with `docker ps --filter label=com.docker.swarm.service.name=planet-explorer_db`, and stop that container with `docker stop <container-id>`. After the replacement is running, reopen **Saved planets** and confirm the bookmark remains. Remove the test bookmark afterward.
5. Open the public tunnel URL in a browser on another network, such as mobile data.

The recorded results are in [deployment evidence](docs/deployment-evidence.md) and the [short PDF report](output/pdf/planet-explorer-report.pdf).

To regenerate the report, install Python and `reportlab`, then run the following command.

```powershell
python tools/generate_report.py
```

## Limitations and cleanup

- The demo uses one Swarm node. Task replacement is demonstrated, but node failure is not covered.
- Bookmarks are shared and the public demo has no login. Use test data and stop the tunnel when it is no longer needed.
- A local volume does not move with the database task. Back up the volume before changing its node placement.
- `docker stack rm planet-explorer` removes the stack services and networks. Named volumes, the registry container and the external secret remain until explicitly removed.
- Grant the instructor access to the GitHub repository if it is private.
