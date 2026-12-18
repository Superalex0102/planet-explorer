#!/usr/bin/env bash
set -euo pipefail

service=planet-explorer_backend
docker_cmd=(docker)
if [[ -n ${1:-} ]]; then
    docker_cmd+=(--context "$1")
fi

list_containers() {
    "${docker_cmd[@]}" ps --filter "label=com.docker.swarm.service.name=$service" --format '{{.ID}}'
}

ids=$(list_containers)
mapfile -t before <<< "$ids"
if (( ${#before[@]} < 2 )); then
    echo "Expected at least two running local Planet Explorer API containers." >&2
    exit 1
fi

echo "Stopping project API container ${before[0]}"
"${docker_cmd[@]}" container stop "${before[0]}"
deadline=$((SECONDS + 45))
while (( SECONDS < deadline )); do
    sleep 2
    current=$(list_containers)
    mapfile -t after <<< "$current"
    (( ${#after[@]} >= ${#before[@]} )) || continue
    for id in "${after[@]}"; do
        if ! grep -Fxq "$id" <<< "$ids"; then
            echo "Replacement running: $id"
            "${docker_cmd[@]}" service ps "$service" --format '{{.Name}} {{.CurrentState}}'
            exit 0
        fi
    done
done
echo "Swarm did not restore the local API container count within 45 seconds." >&2
exit 1
