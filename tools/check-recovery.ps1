param([string]$DockerContext = "desktop-linux")

$ErrorActionPreference = "Stop"
$service = "planet-explorer_backend"
$filter = "label=com.docker.swarm.service.name=$service"
$before = @(docker --context $DockerContext ps --filter $filter --format '{{.ID}}')
if ($LASTEXITCODE -ne 0 -or $before.Count -lt 2) {
    throw "Expected at least two running Planet Explorer API containers."
}

$stopped = $before[0]
Write-Output "Stopping project API container $stopped"
docker --context $DockerContext container stop $stopped
if ($LASTEXITCODE -ne 0) { throw "Could not stop the selected API container." }

$deadline = (Get-Date).AddSeconds(45)
do {
    Start-Sleep -Seconds 2
    $after = @(docker --context $DockerContext ps --filter $filter --format '{{.ID}}')
    if ($LASTEXITCODE -ne 0) { throw "Could not inspect API containers." }
    $replacement = @($after | Where-Object { $_ -notin $before })
    if ($after.Count -ge $before.Count -and $replacement.Count -gt 0) {
        Write-Output "Replacement running: $($replacement -join ', ')"
        docker --context $DockerContext service ps $service --format '{{.Name}} {{.CurrentState}}'
        exit $LASTEXITCODE
    }
} while ((Get-Date) -lt $deadline)
throw "Swarm did not restore the previous number of API containers within 45 seconds."
