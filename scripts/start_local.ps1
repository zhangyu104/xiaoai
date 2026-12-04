param(
    [int]$Port = 8080,
    [string]$BindHost = "0.0.0.0"
)

$ErrorActionPreference = "Stop"
$RepoRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
Set-Location $RepoRoot

$EnvFile = Join-Path $RepoRoot ".env"
$EnvExample = Join-Path $RepoRoot ".env.example"
if (-not (Test-Path $EnvFile) -and (Test-Path $EnvExample)) {
    Copy-Item $EnvExample $EnvFile
    Write-Host "[INFO] 已从 .env.example 生成 .env，请按需检查本地配置。" -ForegroundColor Cyan
}

$StationsFile = Join-Path $RepoRoot "config\stations.json"
$StationsExample = Join-Path $RepoRoot "config\stations.example.json"
if (-not (Test-Path $StationsFile) -and (Test-Path $StationsExample)) {
    Copy-Item $StationsExample $StationsFile
    Write-Host "[INFO] 已从 config/stations.example.json 生成 config/stations.json。" -ForegroundColor Cyan
}

$UvicornExe = Join-Path $RepoRoot ".venv\Scripts\uvicorn.exe"
if (-not (Test-Path $UvicornExe)) {
    Write-Host "[ERROR] 未找到 .venv\Scripts\uvicorn.exe，请先创建虚拟环境并安装依赖：" -ForegroundColor Red
    Write-Host "  uv venv .venv --python 3.12"
    Write-Host "  uv pip install --python .venv\Scripts\python.exe -r requirements.txt"
    exit 1
}

Write-Host "[INFO] 启动 LX04 适老化日历与网络收音机本地服务: http://127.0.0.1:$Port/" -ForegroundColor Green
& $UvicornExe backend.main:app --host $BindHost --port $Port
