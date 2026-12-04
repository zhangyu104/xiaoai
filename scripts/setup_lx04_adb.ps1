param(
    [string]$Url = "",
    [bool]$ApplyImmersive = $true
)

$ErrorActionPreference = "Stop"
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8

function Resolve-AdbExe {
    $cmd = Get-Command adb -ErrorAction SilentlyContinue
    if ($cmd) {
        return $cmd.Source
    }
    $candidates = @(
        (Join-Path $env:LOCALAPPDATA "Microsoft\WinGet\Links\adb.exe")
    )
    $pkgDirs = Get-ChildItem (Join-Path $env:LOCALAPPDATA "Microsoft\WinGet\Packages") -Directory -Filter "Google.PlatformTools*" -ErrorAction SilentlyContinue
    foreach ($dir in $pkgDirs) {
        $found = Get-ChildItem $dir.FullName -Recurse -Filter "adb.exe" -ErrorAction SilentlyContinue | Select-Object -First 1
        if ($found) {
            $candidates += $found.FullName
        }
    }
    foreach ($path in $candidates) {
        if ($path -and (Test-Path $path)) {
            return $path
        }
    }
    return $null
}

$adb = Resolve-AdbExe
if (-not $adb) {
    Write-Host "[ERROR] 未找到 adb.exe，请先安装 Google.PlatformTools 或配置 Android Platform-Tools 到 PATH。" -ForegroundColor Red
    exit 1
}

Write-Host "[INFO] 使用 ADB: $adb" -ForegroundColor Cyan
$devicesOutput = & $adb devices -l
$devicesOutput | ForEach-Object { Write-Host "  $_" }

$onlineLines = @($devicesOutput | Where-Object { $_ -match "\bdevice\b" -and $_ -notmatch "^List of devices" })
$unauthorizedLines = @($devicesOutput | Where-Object { $_ -match "\bunauthorized\b" })

if ($unauthorizedLines.Count -gt 0) {
    Write-Host "[WARN] 检测到未授权设备，请在 LX04 屏幕上确认允许 USB/ADB 调试授权。" -ForegroundColor Yellow
    exit 2
}
if ($onlineLines.Count -eq 0) {
    Write-Host "[WARN] 当前未检测到已连接的 LX04 ADB 设备，请检查数据线与 ADB 调试开关。" -ForegroundColor Yellow
    exit 2
}

Write-Host "[INFO] 查询设备分辨率..." -ForegroundColor Cyan
& $adb shell wm size

Write-Host "[INFO] 查询已安装浏览器/Kiosk 相关包名..." -ForegroundColor Cyan
$pkgs = & $adb shell pm list packages
$matched = @($pkgs | Where-Object { $_ -match "browser|chrome|webview|kiosk|fully|via|firefox|xiaoai" })
if ($matched.Count -gt 0) {
    $matched | ForEach-Object { Write-Host "  $_" }
} else {
    Write-Host "  (未匹配到常见浏览器包名，可用 adb shell pm list packages 查看全部包名)"
}

if ($Url) {
    if ($ApplyImmersive) {
        Write-Host "[INFO] 启用全屏沉浸模式 (隐藏状态栏与导航栏)..." -ForegroundColor Cyan
        & $adb shell settings put global policy_control "immersive.full=*"
    }
    Write-Host "[INFO] 打开目标网址: $Url" -ForegroundColor Green
    & $adb shell am start -a android.intent.action.VIEW -d "$Url"
} else {
    Write-Host "[INFO] 未传入 -Url 参数，已完成设备检查；传入 -Url http://<IP>:8080/ 即可自动全屏打开。" -ForegroundColor Green
}
