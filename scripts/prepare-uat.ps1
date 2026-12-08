<#
Prepare a dedicated, local synthetic UAT checkout. With -Start, build and
migrate only the fresh UAT project. Never stop or remove existing resources.
#>
[CmdletBinding()]
param(
    [string]$RuntimeEnvPath,
    [switch]$Start
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$Root = Split-Path -Parent $PSScriptRoot
$Project = 'chatbot-uat'
$Database = 'chatbot_stage9_uat'
$EnvPath = Join-Path $Root '.env'
$Storage = Join-Path $Root 'storage'
$FirstPorts = @{ app = 18030; postgres = 15462; qdrant = 16363 }
$PortKeys = @{ app = 'CHATBOT_APP_PORT'; postgres = 'POSTGRES_HOST_PORT'; qdrant = 'QDRANT_HOST_PORT' }
$Ports = @{}

function Invoke-DockerChecked {
    param([string[]]$Arguments)
    $Result = @(docker @Arguments)
    if ($LASTEXITCODE -ne 0) { throw 'Docker command failed; review local diagnostics.' }
    return $Result
}

# Do not capture or pipe long-running Docker commands on Windows. BuildKit's
# console handling needs native console handles even when progress is plain.
function Invoke-DockerCommand {
    param([string]$Operation, [string[]]$Arguments)
    Write-Host "UAT Docker operation: $Operation"
    & docker @Arguments
    if ($LASTEXITCODE -ne 0) {
        throw "Docker operation '$Operation' failed (exit $LASTEXITCODE). Review local diagnostics."
    }
}

function Read-OptionalRuntimeKey {
    param([string]$Contents, [string]$Name)
    $Entries = [regex]::Matches($Contents, '(?m)^' + [regex]::Escape($Name) + '=([^\r\n]*)')
    if ($Entries.Count -gt 1) { throw "Duplicate $Name entries in the private environment file." }
    if ($Entries.Count -eq 0) { return '' }
    return $Entries[0].Groups[1].Value
}

function Test-UatPortAvailable {
    param([int]$Port, [int[]]$Occupied)
    if ($Occupied -contains $Port) { return $false }
    $Listener = [Net.Sockets.TcpListener]::new([Net.IPAddress]::Loopback, $Port)
    try {
        $Listener.ExclusiveAddressUse = $true
        $Listener.Start()
        return $true
    }
    catch [Net.Sockets.SocketException] {
        return $false
    }
    finally {
        $Listener.Stop()
    }
}

function Find-UatPort {
    param([int]$FirstPort, [int[]]$Occupied)
    foreach ($Candidate in $FirstPort..($FirstPort + 19)) {
        if (Test-UatPortAvailable $Candidate $Occupied) { return $Candidate }
    }
    throw "No available UAT port in range $FirstPort-$($FirstPort + 19)."
}

function Set-Entry {
    param([string]$Contents, [string]$Name, [AllowEmptyString()][string]$Value)
    $Pattern = '(?m)^' + [regex]::Escape($Name) + '=[^\r\n]*'
    if ([regex]::Matches($Contents, $Pattern).Count -ne 1) { throw "Environment template mismatch: $Name" }
    return [regex]::Replace($Contents, $Pattern, ($Name + '=' + $Value))
}

Push-Location $Root
try {
    if ((Split-Path -Leaf $Root) -cne 'chatbot-service-llm-uat') {
        throw 'Use a dedicated checkout named chatbot-service-llm-uat.'
    }
    $Dirty = @(git status --porcelain)
    if ($LASTEXITCODE -ne 0 -or $Dirty.Count -ne 0) { throw 'Checkout is not clean.' }
    $Head = git rev-parse HEAD
    if ($LASTEXITCODE -ne 0) { throw 'Cannot read checkout SHA.' }
    git check-ignore -q -- .env
    if ($LASTEXITCODE -ne 0) { throw 'Private .env must be ignored by Git.' }

    # Shell overrides have precedence over env files; refuse ambiguity.
    $ComposeText = [IO.File]::ReadAllText((Join-Path $Root 'compose.yaml'))
    $Names = @([regex]::Matches($ComposeText, '\$\{([A-Z0-9_]+)') | ForEach-Object { $_.Groups[1].Value })
    foreach ($Name in ($Names + @('DOCKER_HOST', 'DOCKER_CONTEXT') | Sort-Object -Unique)) {
        if (Test-Path "Env:$Name") { throw "Unexpected process override: $Name. Use a fresh PowerShell." }
    }
    if (@(Get-ChildItem Env: | Where-Object { $_.Name -like 'COMPOSE_*' }).Count -ne 0) {
        throw 'Unexpected COMPOSE_* process overrides.'
    }

    $Context = (Invoke-DockerChecked @('context', 'show')) -join ''
    if ($Context -notin @('default', 'desktop-linux')) { throw 'Only the local Docker Desktop context is allowed.' }
    $Endpoint = (Invoke-DockerChecked @('context', 'inspect', $Context, '--format', '{{.Endpoints.docker.Host}}')) -join ''
    if ($Endpoint -notlike 'npipe:*') { throw 'Docker context is not a local Windows named pipe.' }
    if (((Invoke-DockerChecked @('info', '--format', '{{.OSType}}')) -join '') -ne 'linux') {
        throw 'Docker Desktop Linux containers are required.'
    }
    $Containers = @(Invoke-DockerChecked @('ps', '-a', '--filter', "label=com.docker.compose.project=$Project", '--format', '{{.Names}}'))
    $Volumes = @(Invoke-DockerChecked @('volume', 'ls', '-q'))
    $Networks = @(Invoke-DockerChecked @('network', 'ls', '--format', '{{.Name}}'))
    if ($Containers.Count -ne 0 -or
        $Volumes -contains ($Project + '_postgres_data') -or
        $Volumes -contains ($Project + '_qdrant_data') -or
        $Networks -contains ($Project + '_backend')) {
        throw 'UAT project resources already exist. Review status; no automatic reuse or deletion.'
    }
    $Occupied = @(Get-NetTCPConnection -State Listen | Select-Object -ExpandProperty LocalPort)
    if ((Test-Path -LiteralPath $Storage) -and @(Get-ChildItem -LiteralPath $Storage -Force).Count -ne 0) {
        throw 'UAT storage is not empty. Refusing to mix datasets.'
    }

    $ExistingEnv = Test-Path -LiteralPath $EnvPath
    if ($ExistingEnv -and $RuntimeEnvPath) {
        throw 'Private UAT .env already exists. Runtime credentials will not be overwritten.'
    }
    if ($ExistingEnv) {
        # Keep the ports chosen at preparation; never silently change an existing profile.
        $Saved = [IO.File]::ReadAllText($EnvPath)
        foreach ($Service in @('app', 'postgres', 'qdrant')) {
            $First = $FirstPorts[$Service]
            $Port = 0
            $Value = Read-OptionalRuntimeKey $Saved $PortKeys[$Service]
            if (-not [int]::TryParse($Value, [ref]$Port) -or
                $Port -lt $First -or $Port -gt ($First + 19)) {
                throw "Invalid saved UAT port for $Service."
            }
            if (-not (Test-UatPortAvailable $Port $Occupied)) {
                throw "Saved UAT port already in use or unavailable: $Port"
            }
            $Ports[$Service] = $Port
        }
    }
    else {
        foreach ($Service in @('app', 'postgres', 'qdrant')) {
            $Ports[$Service] = Find-UatPort $FirstPorts[$Service] $Occupied
        }
        # Only runtime keys may be reused from an existing private local file.
        # Database password and public API token are always newly generated.
        $Keys = @{}
        if ($RuntimeEnvPath) {
            $Source = [IO.File]::ReadAllText((Resolve-Path -LiteralPath $RuntimeEnvPath).ProviderPath)
            foreach ($Name in @('CHATBOT_LLM_API_KEY', 'CHATBOT_EMBEDDING_API_KEY', 'CHATBOT_RERANKING_API_KEY')) {
                # Match Compose's optional empty runtime key defaults for older .env files.
                $Value = Read-OptionalRuntimeKey $Source $Name
                if ($Value -cnotmatch '^[A-Za-z0-9_-]*$') {
                    throw "Runtime key format requires local manual review: $Name"
                }
                $Keys[$Name] = $Value
            }
        }
        & (Join-Path $Root 'scripts/initialize-development-env.ps1') -EnvPath $EnvPath
        $Contents = [IO.File]::ReadAllText($EnvPath)
        foreach ($Pair in @{
            POSTGRES_DB = $Database
            POSTGRES_HOST_PORT = [string]$Ports.postgres
            QDRANT_HOST_PORT = [string]$Ports.qdrant
            CHATBOT_APP_PORT = [string]$Ports.app
            CHATBOT_STORAGE_HOST_PATH = './storage'
        }.GetEnumerator()) {
            $Contents = Set-Entry $Contents $Pair.Key $Pair.Value
        }
        foreach ($Name in $Keys.Keys) {
            $Contents = Set-Entry $Contents $Name $Keys[$Name]
        }
        [IO.File]::WriteAllText($EnvPath, $Contents, [Text.UTF8Encoding]::new($false))
    }

    # Capture resolved config privately; never print it because it contains secrets.
    $ComposeArgs = @('compose', '--project-name', $Project, '--env-file', $EnvPath, '-f', 'compose.yaml')
    $Config = ((Invoke-DockerChecked ($ComposeArgs + @('config', '--format', 'json'))) -join [Environment]::NewLine) | ConvertFrom-Json
    if ($Config.name -cne $Project -or $Config.services.postgres.environment.POSTGRES_DB -cne $Database -or
        $Config.services.app.environment.ENV_TYPE -cne 'development') { throw 'Unexpected effective UAT configuration.' }
    $ExpectedDb = 'postgresql+asyncpg://chatbot:' + $Config.services.postgres.environment.POSTGRES_PASSWORD + '@postgres:5432/' + $Database
    if ($Config.services.app.environment.CHATBOT_DATABASE_URL -cne $ExpectedDb -or
        $Config.services.app.environment.CHATBOT_QDRANT_URL -cne 'http://qdrant:6333') {
        throw 'Unexpected database or Qdrant target.'
    }
    foreach ($Service in $Ports.Keys) {
        $Bindings = @($Config.services.$Service.ports)
        if ($Bindings.Count -ne 1 -or $Bindings[0].host_ip -cne '127.0.0.1' -or
            [int]$Bindings[0].published -ne $Ports[$Service]) {
            throw "Unexpected port binding: $Service"
        }
    }
    $Mounts = @($Config.services.app.volumes | Where-Object { $_.target -eq '/app/storage' })
    if ($Mounts.Count -ne 1 -or $Mounts[0].type -ne 'bind' -or
        [IO.Path]::GetFullPath($Mounts[0].source) -ine [IO.Path]::GetFullPath($Storage)) {
        throw 'Unexpected UAT storage mount.'
    }
    if ($Config.volumes.postgres_data.name -cne ($Project + '_postgres_data') -or
        $Config.volumes.qdrant_data.name -cne ($Project + '_qdrant_data') -or
        $Config.networks.backend.name -cne ($Project + '_backend')) {
        throw 'Unexpected volume or network names.'
    }
    $AppEnv = $Config.services.app.environment
    if ($AppEnv.CHATBOT_LLM_BASE_URL -cne 'http://host.docker.internal:8080' -or
        $AppEnv.CHATBOT_EMBEDDING_BASE_URL -cne 'http://host.docker.internal:8081' -or
        $AppEnv.CHATBOT_RERANKING_BASE_URL -cne 'http://host.docker.internal:8082') {
        throw 'Only the documented local model endpoints are allowed.'
    }
    if ($AppEnv.CHATBOT_DEV_API_TOKEN -cnotmatch '^[A-Za-z0-9_-]{32,}$' -or
        $Config.services.postgres.environment.POSTGRES_PASSWORD -cnotmatch '^[A-Za-z0-9_-]{32,}$') {
        throw 'Invalid private UAT credentials.'
    }

    Write-Host "UAT preflight: PASS; commit $Head"
    Write-Host "Project chatbot-uat; database chatbot_stage9_uat; app $($Ports.app); PostgreSQL $($Ports.postgres); Qdrant $($Ports.qdrant)."
    Write-Host "Swagger: http://127.0.0.1:$($Ports.app)/docs"
    Write-Host ('Free Windows RAM (MiB): ' + [math]::Round((Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory / 1024))
    docker ps --format 'table {{.Names}}\t{{.Status}}\t{{.Ports}}'
    if ($LASTEXITCODE -ne 0) { throw 'Container inventory failed.' }
    if (-not $Start) {
        Write-Host 'Prepared private UAT .env. No containers started. Review resources before using -Start.'
        return
    }

    New-Item -ItemType Directory -Force -Path $Storage | Out-Null
    $PlainComposeArgs = @('compose', '--ansi', 'never', '--progress', 'plain',
        '--project-name', $Project, '--env-file', $EnvPath, '-f', 'compose.yaml')
    Invoke-DockerCommand -Operation 'Build app image' -Arguments ($PlainComposeArgs + @('build', 'app'))
    Invoke-DockerCommand -Operation 'Start isolated services' -Arguments ($PlainComposeArgs + @('up', '-d', '--no-build', '--wait', '--wait-timeout', '240'))
    Invoke-DockerCommand -Operation 'Upgrade UAT database' -Arguments ($PlainComposeArgs + @('exec', '-T', 'app', 'python', '-m', 'alembic', '-c', 'src/infrastructure/alembic/alembic.ini', 'upgrade', 'head'))
    Invoke-DockerCommand -Operation 'Verify UAT migration' -Arguments ($PlainComposeArgs + @('exec', '-T', 'app', 'python', '-m', 'alembic', '-c', 'src/infrastructure/alembic/alembic.ini', 'current'))
    Invoke-DockerCommand -Operation 'Check infrastructure and LLM' -Arguments ($PlainComposeArgs + @('exec', '-T', 'app', 'python', '-m', 'src.infrastructure.scripts.check_infrastructure', '--llm'))
    $Health = Invoke-RestMethod "http://127.0.0.1:$($Ports.app)/api/v1/health"
    if ($Health.status -cne 'ok') { throw 'UAT liveness failed.' }
    Write-Host 'UAT infrastructure and LLM readiness: PASS. Synthetic seeding and manual UAT remain.'
}
finally {
    Pop-Location
}
