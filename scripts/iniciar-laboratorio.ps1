$ErrorActionPreference = 'Stop'
$raiz = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
Set-Location -LiteralPath $raiz
$venvPython = Join-Path $raiz '.venv\Scripts\python.exe'
$npmBin = (Get-Command npm.cmd -ErrorAction SilentlyContinue).Source
$nodeBin = (Get-Command node.exe -ErrorAction SilentlyContinue).Source
$runtimeDir = Join-Path $raiz '.runtime'

function Verificar-Porta([int]$porta) {
    $client = [Net.Sockets.TcpClient]::new()
    try { $client.Connect('127.0.0.1', $porta); return $true }
    catch { return $false }
    finally { $client.Dispose() }
}

try {
    if (-not (Get-Command python -ErrorAction SilentlyContinue)) { throw 'Python não encontrado no PATH.' }
    if (-not $npmBin -or -not $nodeBin) { throw 'Node.js/npm não encontrado no PATH.' }
    $version = (& python -c "import sys; print(f'{sys.version_info.major}.{sys.version_info.minor}')")
    if ([version]$version -lt [version]'3.12') { throw "Python $version encontrado; este projeto precisa de 3.12 ou superior." }
    if ((Verificar-Porta 8000) -or (Verificar-Porta 5173)) { throw 'A porta 8000 ou 5173 já está em uso. Feche o outro servidor e tente novamente.' }

    if (-not (Test-Path -LiteralPath $venvPython)) {
        Write-Host 'Criando ambiente Python...' -ForegroundColor Cyan
        & python -m venv (Join-Path $raiz '.venv')
        if ($LASTEXITCODE -ne 0) { throw 'Falha ao criar o ambiente Python.' }
    }
    $sitePackages = Join-Path $raiz '.venv\Lib\site-packages'
    if (-not (Test-Path -LiteralPath (Join-Path $sitePackages 'django')) -or -not (Test-Path -LiteralPath (Join-Path $sitePackages 'rest_framework'))) {
        Write-Host 'Instalando dependências Python (primeira execução)...' -ForegroundColor Cyan
        $venvPip = Join-Path $raiz '.venv\Scripts\pip.exe'
        if (Test-Path -LiteralPath $venvPip) {
            & $venvPip install -r (Join-Path $raiz 'requirements.txt')
        } else {
            & python -m pip --python $venvPython install -r (Join-Path $raiz 'requirements.txt')
        }
        if ($LASTEXITCODE -ne 0) { throw 'Falha ao instalar dependências Python. Confira a conexão com a internet.' }
    }
    $viteBin = Join-Path $raiz 'frontend\node_modules\.bin\vite.cmd'
    if (-not (Test-Path -LiteralPath $viteBin)) {
        Write-Host 'Instalando dependências da interface (primeira execução)...' -ForegroundColor Cyan
        Push-Location (Join-Path $raiz 'frontend')
        try {
            & $npmBin ci --no-audit --no-fund
            if ($LASTEXITCODE -ne 0) { throw 'Falha ao instalar dependências npm. Confira a conexão com a internet.' }
        } finally { Pop-Location }
    }
    Write-Host 'Preparando banco de dados...' -ForegroundColor Cyan
    & $venvPython manage.py migrate --noinput
    if ($LASTEXITCODE -ne 0) { throw 'Falha nas migrações do banco.' }
    & $venvPython manage.py check
    if ($LASTEXITCODE -ne 0) { throw 'Falha na checagem do Django.' }

    New-Item -ItemType Directory -Force -Path $runtimeDir | Out-Null
    $backend = Start-Process -FilePath $venvPython -ArgumentList @('manage.py','runserver','127.0.0.1:8000','--noreload') -WorkingDirectory $raiz -WindowStyle Hidden -RedirectStandardOutput (Join-Path $runtimeDir 'backend.log') -RedirectStandardError (Join-Path $runtimeDir 'backend-error.log') -PassThru
    $frontend = Start-Process -FilePath $nodeBin -ArgumentList @('node_modules/vite/bin/vite.js','--host','127.0.0.1','--strictPort') -WorkingDirectory (Join-Path $raiz 'frontend') -WindowStyle Hidden -RedirectStandardOutput (Join-Path $runtimeDir 'frontend.log') -RedirectStandardError (Join-Path $runtimeDir 'frontend-error.log') -PassThru
    @{ backend = $backend.Id; frontend = $frontend.Id } | ConvertTo-Json | Set-Content -LiteralPath (Join-Path $runtimeDir 'processos.json') -Encoding UTF8
    $pronto = $false
    for ($i = 0; $i -lt 40; $i++) {
        if ((Verificar-Porta 8000) -and (Verificar-Porta 5173)) { $pronto = $true; break }
        Start-Sleep -Milliseconds 500
    }
    if (-not $pronto) { throw "Os servidores não iniciaram. Veja os logs em $runtimeDir" }
    $url = 'http://127.0.0.1:5173/'
    Write-Host "Orbe Acadêmico pronto: $url" -ForegroundColor Green
    Write-Host 'Para encerrar, execute PARAR.cmd. Seus dados ficam em db.sqlite3.'
    Start-Process $url
} catch {
    Write-Error $_.Exception.Message
    exit 1
}
