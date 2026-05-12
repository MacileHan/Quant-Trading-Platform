# 不依赖 npm.ps1（避免 ExecutionPolicy 拦截）：始终调用 npm.cmd
$nodeDir = Join-Path $env:ProgramFiles "nodejs"
$npmCmd = Join-Path $nodeDir "npm.cmd"
if (-not (Test-Path $npmCmd)) {
    Write-Error "未找到 npm.cmd。请先安装 Node.js LTS：winget install -e --id OpenJS.NodeJS.LTS"
    exit 1
}
$env:Path = "$nodeDir;$env:Path"
Set-Location $PSScriptRoot
& $npmCmd run dev
