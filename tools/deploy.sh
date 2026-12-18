#!/usr/bin/env bash

set -euo pipefail

project_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
env_path="$project_root/.env"

fail() {
    echo "Error: $*" >&2
    exit 1
}

if [[ ! -f "$env_path" ]]; then
    fail "Missing .env. Copy .env.example to .env and set the database credentials."
fi

declare -A settings

# Read .env without executing or expanding its contents.
while IFS= read -r line || [[ -n "$line" ]]; do
    line="${line%$'\r'}"

    if [[ "$line" =~ ^[[:space:]]*(#.*)?$ ]]; then
        continue
    fi

    if [[ ! "$line" =~ ^([A-Z_][A-Z0-9_]*)=(.*)$ ]]; then
        fail "Invalid .env line. Use KEY=value without quotes or variable expansion."
    fi

    key="${BASH_REMATCH[1]}"
    value="${BASH_REMATCH[2]}"

    if [[ -v "settings[$key]" ]]; then
        fail "Duplicate .env key: $key"
    fi

    settings["$key"]="$value"
done < "$env_path"

# Validate required settings.
for key in DB_NAME DB_USER DB_PASSWORD; do
    value="${settings[$key]:-}"

    if [[ -z "$value" || "$value" =~ ^[[:space:]]*$ ]]; then
        fail "Missing $key in .env."
    fi

    if [[ "$value" =~ ^[[:space:]] || "$value" =~ [[:space:]]$ ]]; then
        fail "$key must not have leading or trailing whitespace."
    fi
done

if [[ "${settings[DB_PASSWORD]}" == "replace-with-a-random-password" ]]; then
    fail "Replace the example DB_PASSWORD in .env before deploying."
fi

# Check Docker Swarm.
swarm_state="$(docker info --format '{{.Swarm.LocalNodeState}}')"

if [[ "$swarm_state" != "active" ]]; then
    fail "Docker Swarm must be running before deployment."
fi

if [[ "$(docker info --format '{{.Swarm.ControlAvailable}}')" != "true" ]]; then
    fail "This node must be a Swarm manager."
fi

# Create or verify the database secret.
if docker secret inspect planet_db_password >/dev/null 2>&1; then
    containers="$(docker ps \
        --filter 'label=com.docker.swarm.service.name=planet-explorer_backend' \
        --format '{{.ID}}')"

    container="${containers%%$'\n'*}"

    if [[ -n "$container" ]]; then
        mounted_password="$(docker exec "$container" cat /run/secrets/db_password)"

        if [[ "$mounted_password" != "${settings[DB_PASSWORD]}" ]]; then
            fail ".env does not match the existing Swarm secret. Restore the original password before deploying."
        fi

        unset mounted_password
    else
        echo "Warning: Reusing existing Swarm secret. Ensure DB_PASSWORD in .env matches it." >&2
    fi
else
    echo "Creating database secret..."

    printf '%s' "${settings[DB_PASSWORD]}" |
        docker secret create planet_db_password -
fi

# Deploy the stack.
echo "Deploying Planet Explorer..."

unset DB_PASSWORD

DB_NAME="${settings[DB_NAME]}" \
DB_USER="${settings[DB_USER]}" \
docker stack deploy \
    -c "$project_root/stack.yml" \
    planet-explorer

echo "Deployment submitted successfully."
