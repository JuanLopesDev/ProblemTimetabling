$ErrorActionPreference = 'Stop'
$raiz = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$arquivo = Join-Path $raiz '.runtime\processos.json'
if (-not (Test-Path -LiteralPath $arquivo)) {
    Write-Host 'Nenhuma execução registrada nesta pasta.'
    exit 0
}
$processos = Get-Content -LiteralPath $arquivo -Raw | ConvertFrom-Json
foreach ($processId in @($processos.backend, $processos.frontend)) {
    if ($processId) {
        $processo = Get-Process -Id ([int]$processId) -ErrorAction SilentlyContinue
        if ($processo) { Stop-Process -Id ([int]$processId) -Force }
    }
}
Remove-Item -LiteralPath $arquivo
Write-Host 'Servidores do Orbe encerrados. O banco de dados foi mantido.' -ForegroundColor Green
