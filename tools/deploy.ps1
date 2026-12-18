$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path -Parent $PSScriptRoot
$envPath = Join-Path $projectRoot '.env'

if (-not (Test-Path -LiteralPath $envPath -PathType Leaf)) {
    throw 'Missing .env. Copy .env.example to .env and set the database credentials.'
}

$settings = @{}
foreach ($line in Get-Content -LiteralPath $envPath -Encoding UTF8) {
    if ($line -match '^\s*(#.*)?$') { continue }
    if ($line -notmatch '^([A-Z_][A-Z0-9_]*)=(.*)$') {
        throw 'Invalid .env line. Use KEY=value without quotes or variable expansion.'
    }
    $key = $Matches[1]
    if ($settings.ContainsKey($key)) { throw "Duplicate .env key: $key" }
    $settings[$key] = $Matches[2]
}
foreach ($key in @('DB_NAME', 'DB_USER', 'DB_PASSWORD')) {
    if (-not $settings.ContainsKey($key) -or [string]::IsNullOrWhiteSpace($settings[$key])) {
        throw "Missing $key in .env."
    }
    if ($settings[$key] -ne $settings[$key].Trim()) {
        throw "$key must not have leading or trailing whitespace."
    }
}
if ($settings.DB_PASSWORD -eq 'replace-with-a-random-password') {
    throw 'Replace the example DB_PASSWORD in .env before deploying.'
}

$swarmState = & docker info --format '{{.Swarm.LocalNodeState}}'
if ($LASTEXITCODE -ne 0 -or $swarmState -ne 'active') {
    throw 'Docker Swarm must be running on this manager before deployment.'
}

$secretId = & docker secret inspect planet_db_password --format '{{.ID}}' 2>$null
$secretExists = $LASTEXITCODE -eq 0
if ($secretExists) {
    $containers = @(& docker ps --filter 'label=com.docker.swarm.service.name=planet-explorer_backend' --format '{{.ID}}')
    if ($LASTEXITCODE -ne 0) { throw 'Could not inspect running backend containers.' }
    if ($containers.Count -gt 0) {
        $mountedPassword = & docker exec $containers[0] cat /run/secrets/db_password
        if ($LASTEXITCODE -ne 0 -or $mountedPassword -isnot [string]) {
            throw 'Could not verify the existing database secret.'
        }
        if ($mountedPassword.Trim() -cne $settings.DB_PASSWORD) {
            throw '.env does not match the existing Swarm secret. Restore the original password before deploying.'
        }
        $mountedPassword = $null
    } else {
        Write-Warning 'Reusing the existing Swarm secret. Ensure DB_PASSWORD in .env matches it.'
    }
} else {
    # Send the password directly to Docker without putting it in arguments or adding a newline.
    $start = [Diagnostics.ProcessStartInfo]::new()
    $start.FileName = 'docker'
    $start.Arguments = 'secret create planet_db_password -'
    $start.UseShellExecute = $false
    $start.RedirectStandardInput = $true
    $start.StandardInputEncoding = [Text.UTF8Encoding]::new($false)
    $start.RedirectStandardOutput = $true
    $start.RedirectStandardError = $true
    $process = [Diagnostics.Process]::Start($start)
    try {
        $stdout = $process.StandardOutput.ReadToEndAsync()
        $stderr = $process.StandardError.ReadToEndAsync()
        $bytes = [Text.Encoding]::UTF8.GetBytes($settings.DB_PASSWORD)
        $process.StandardInput.BaseStream.Write($bytes, 0, $bytes.Length)
        $process.StandardInput.Close()
        $process.WaitForExit()
        if ($process.ExitCode -ne 0) {
            throw "Could not create the Swarm database secret. $($stderr.Result)"
        }
    } finally {
        $process.Dispose()
    }
}

$previousName = $env:DB_NAME
$previousUser = $env:DB_USER
try {
    $env:DB_NAME = $settings.DB_NAME
    $env:DB_USER = $settings.DB_USER
    & docker stack deploy -c (Join-Path $projectRoot 'stack.yml') planet-explorer
    if ($LASTEXITCODE -ne 0) { throw 'Docker stack deployment failed.' }
} finally {
    $env:DB_NAME = $previousName
    $env:DB_USER = $previousUser
}
