# watcher_supervisor.ps1 - equivalente Windows do LaunchAgent do macOS
#
# Mantem o watcher.py rodando: religa sozinho se o processo cair e garante que
# o Evolution API (Docker) esteja de pe antes de iniciar o watcher. Se o Docker
# Desktop demorar a subir depois do logon, o script espera e tenta de novo.
#
# Registrado via Agendador de Tarefas do Windows com gatilho "ao fazer logon"
# (equivalente ao RunAtLoad + KeepAlive do launchagent_template.plist).
# Nao precisa substituir nenhum placeholder: o caminho sai de $env:USERPROFILE.
# Mantenha este arquivo so com caracteres ASCII (o PowerShell 5.1 le o arquivo
# sem BOM como ANSI e estraga acentos).

$ErrorActionPreference = 'Continue'

$agentDir      = Join-Path $env:USERPROFILE 'meu-agente'
$evolutionDir  = Join-Path $agentDir 'evolution-api'
$watcherScript = Join-Path $agentDir 'watcher.py'
$supervisorLog = Join-Path $agentDir 'watcher-supervisor.log'
$watcherErrLog = Join-Path $agentDir 'watcher-stderr.log'
$watcherOutLog = Join-Path $agentDir 'watcher-stdout.log'

$DockerWaitSeconds = 900   # espera maxima pelo Docker Desktop no primeiro start
$MinDelay          = 10    # espera inicial entre reinicios do watcher
$MaxDelay          = 300   # teto do backoff
$StableSeconds     = 60    # rodou mais que isso = execucao estavel, zera o backoff

if (-not (Test-Path $agentDir)) { New-Item -ItemType Directory -Path $agentDir -Force | Out-Null }

function Log($msg) {
    try {
        "$(Get-Date -Format o) $msg" | Out-File -FilePath $supervisorLog -Append -Encoding utf8
    } catch { }
}

# Rotacao simples: log acima de 5 MB vira .old
try {
    if ((Test-Path $supervisorLog) -and ((Get-Item $supervisorLog).Length -gt 5MB)) {
        Move-Item -Path $supervisorLog -Destination "$supervisorLog.old" -Force
    }
} catch { }

# Garante uma unica instancia em todas as sessoes do Windows (tarefa agendada + execucao manual nao podem duplicar o watcher)
$createdNew = $false
$mutex = New-Object System.Threading.Mutex($true, 'Global\MeuAgenteWatcherSupervisor', [ref]$createdNew)
if (-not $createdNew) {
    Log "Ja existe um supervisor rodando. Saindo."
    exit 0
}

Log "Supervisor iniciado."

function Test-Docker {
    try {
        docker info 2>&1 | Out-Null
        return ($LASTEXITCODE -eq 0)
    } catch {
        return $false
    }
}

function Start-DockerDesktop {
    try {
        if (Get-Process -Name 'Docker Desktop' -ErrorAction SilentlyContinue) { return }
        $exe = Join-Path $env:ProgramFiles 'Docker\Docker\Docker Desktop.exe'
        if (Test-Path $exe) {
            Log "Docker Desktop nao esta aberto. Abrindo..."
            Start-Process -FilePath $exe | Out-Null
        }
    } catch {
        Log "Aviso: nao foi possivel abrir o Docker Desktop: $_"
    }
}

# Espera o Docker responder (ate $waitSeconds) e sobe o Evolution API.
# Devolve $true se o `docker compose up -d` terminou com sucesso.
function Ensure-Evolution([int]$waitSeconds) {
    if (-not (Test-Path (Join-Path $evolutionDir 'docker-compose.yml'))) {
        if (-not $script:composeMissingLogged) {
            Log "Aviso: docker-compose.yml do Evolution API nao encontrado em $evolutionDir. Rode o passo de instalacao do Evolution (setup/install_evolution.py)."
            $script:composeMissingLogged = $true
        }
        return $false
    }
    $deadline = (Get-Date).AddSeconds($waitSeconds)
    $launched = $false
    while (-not (Test-Docker)) {
        if (-not $launched) { Start-DockerDesktop; $launched = $true }
        if ((Get-Date) -ge $deadline) {
            if ($waitSeconds -gt 0) { Log "Aviso: Docker ainda nao respondeu. Vou continuar tentando enquanto o watcher roda." }
            return $false
        }
        Start-Sleep -Seconds 10
    }
    for ($i = 1; $i -le 3; $i++) {
        try {
            Push-Location $evolutionDir
            try {
                docker compose up -d 2>&1 | ForEach-Object { Log "docker: $_" }
                $code = $LASTEXITCODE
            } finally {
                Pop-Location
            }
            if ($code -eq 0) {
                Log "Evolution API verificado/iniciado."
                return $true
            }
            Log "Aviso: docker compose up -d saiu com codigo $code (tentativa $i de 3)."
        } catch {
            Log "Aviso: falha ao iniciar o Evolution API (tentativa $i de 3): $_"
        }
        Start-Sleep -Seconds 15
    }
    return $false
}

# Acha um Python 3 que funciona. O atalho "python" da Microsoft Store falha no teste e e ignorado.
function Find-Python {
    try {
        $v = & python -c "import sys; print(sys.version_info[0])" 2>$null
        if ($LASTEXITCODE -eq 0 -and "$v".Trim() -eq '3') { return @{ Exe = 'python'; Args = @() } }
    } catch { }
    try {
        $v = & py -3 -c "import sys; print(sys.version_info[0])" 2>$null
        if ($LASTEXITCODE -eq 0 -and "$v".Trim() -eq '3') { return @{ Exe = 'py'; Args = @('-3') } }
    } catch { }
    return $null
}

$script:composeMissingLogged = $false
$evolutionOk = Ensure-Evolution $DockerWaitSeconds
$delay = $MinDelay

# Loop de supervisao: reinicia o watcher.py sozinho se ele cair (equivalente ao KeepAlive),
# com espera crescente (10s, 20s, 40s... ate 5 min) enquanto ele falhar logo ao iniciar.
while ($true) {
    if (-not $evolutionOk) { $evolutionOk = Ensure-Evolution 0 }

    $py = Find-Python
    if (-not $py) {
        Log "Python 3 nao encontrado. Nova tentativa em ${delay}s..."
        Start-Sleep -Seconds $delay
        $delay = [Math]::Min($delay * 2, $MaxDelay)
        continue
    }

    Log "Iniciando watcher.py..."
    $started = Get-Date
    try {
        $argList = @($py.Args) + @('"' + $watcherScript + '"')
        $p = Start-Process -FilePath $py.Exe -ArgumentList $argList -WorkingDirectory $agentDir `
             -WindowStyle Hidden -PassThru `
             -RedirectStandardOutput $watcherOutLog -RedirectStandardError $watcherErrLog
        # Enquanto o watcher roda, continua tentando subir o Evolution (Docker pode demorar mais que a espera inicial)
        while (-not $p.WaitForExit(60000)) {
            if (-not $evolutionOk) { $evolutionOk = Ensure-Evolution 0 }
        }
        Log "watcher.py encerrou (codigo de saida $($p.ExitCode))."
        if (Test-Path $watcherErrLog) {
            Get-Content -Path $watcherErrLog -Tail 15 -ErrorAction SilentlyContinue | ForEach-Object { Log "watcher: $_" }
        }
    } catch {
        Log "watcher.py falhou ao iniciar: $_"
    }

    $ranFor = ((Get-Date) - $started).TotalSeconds
    if ($ranFor -ge $StableSeconds) { $delay = $MinDelay }
    Log "Reiniciando em ${delay}s..."
    Start-Sleep -Seconds $delay
    if ($ranFor -lt $StableSeconds) { $delay = [Math]::Min($delay * 2, $MaxDelay) }
}
