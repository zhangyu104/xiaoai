param(
    [string]$BaseUrl = "http://127.0.0.1:8080"
)

$ErrorActionPreference = "Stop"
$BaseUrl = $BaseUrl.TrimEnd("/")
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8

function Write-Pass {
    param([string]$Message)
    Write-Host "[PASS] $Message" -ForegroundColor Green
}

function Write-Fail {
    param([string]$Message)
    Write-Host "[FAIL] $Message" -ForegroundColor Red
    exit 1
}

function Invoke-Utf8Request {
    param(
        [string]$Uri,
        [string]$Method = "GET",
        [string]$Body = ""
    )
    $req = [System.Net.HttpWebRequest]::Create($Uri)
    $req.Method = $Method
    $req.Timeout = 15000
    if ($Method -ne "GET") {
        if ($Body.Length -gt 0) {
            $req.ContentType = "application/json; charset=utf-8"
            $bytes = [System.Text.Encoding]::UTF8.GetBytes($Body)
            $req.ContentLength = $bytes.Length
            $reqStream = $req.GetRequestStream()
            $reqStream.Write($bytes, 0, $bytes.Length)
            $reqStream.Close()
        } else {
            $req.ContentLength = 0
        }
    }
    $resp = $req.GetResponse()
    try {
        $reader = New-Object System.IO.StreamReader($resp.GetResponseStream(), [System.Text.Encoding]::UTF8)
        return $reader.ReadToEnd()
    } finally {
        $resp.Close()
    }
}

function Invoke-Utf8Json {
    param(
        [string]$Uri,
        [string]$Method = "GET",
        [string]$Body = ""
    )
    $text = Invoke-Utf8Request -Uri $Uri -Method $Method -Body $Body
    return ($text | ConvertFrom-Json)
}

Write-Host "============================================================"
Write-Host "验证本地服务: $BaseUrl"
Write-Host "============================================================"

# 1. /api/health
try {
    $health = Invoke-Utf8Json -Uri "$BaseUrl/api/health"
} catch {
    Write-Fail "/api/health 请求失败: $_"
}
if ($health.status -ne "ok") {
    Write-Fail "/api/health 状态异常: $($health | ConvertTo-Json -Compress)"
}
Write-Host "  /api/health -> $($health | ConvertTo-Json -Compress)"
Write-Pass "/api/health 返回正常 (ffmpeg_available=$($health.ffmpeg_available))"

# 2. /api/info 与 /api/info?date=2026-12-03
try {
    $infoToday = Invoke-Utf8Json -Uri "$BaseUrl/api/info"
    $infoFixed = Invoke-Utf8Json -Uri "$BaseUrl/api/info?date=2026-12-03"
} catch {
    Write-Fail "/api/info 请求失败: $_"
}

foreach ($pair in @(@{ Name = "today"; Data = $infoToday }, @{ Name = "2026-12-03"; Data = $infoFixed })) {
    $d = $pair.Data
    $raw = $d | ConvertTo-Json -Depth 6 -Compress
    if ($raw -match "风" -or $raw.ToLower() -match "wind") {
        Write-Fail "/api/info ($($pair.Name)) 包含禁用风力字段: $raw"
    }
    if ($raw -match "\b\d{1,2}:\d{2}\b") {
        Write-Fail "/api/info ($($pair.Name)) 包含禁用时间字段: $raw"
    }
    if (-not $d.weather.display_text) {
        Write-Fail "/api/info ($($pair.Name)) 缺少天气显示文本: $raw"
    }
}

if ($infoFixed.calendar.gregorian_text -ne "12月3日 星期四") {
    Write-Fail "2026-12-03 公历文本不符合预期: $($infoFixed.calendar.gregorian_text)"
}
if (-not $infoFixed.calendar.lunar_text.StartsWith("十月廿五")) {
    Write-Fail "2026-12-03 农历文本不符合预期: $($infoFixed.calendar.lunar_text)"
}
Write-Host "  /api/info (今日) -> $($infoToday.calendar.gregorian_text) | $($infoToday.calendar.lunar_text) | $($infoToday.weather.display_text)"
Write-Pass "/api/info 结构正确且严格不含时间与风力"

# 3. /api/radio/stations, play, pause
try {
    $stations = Invoke-Utf8Json -Uri "$BaseUrl/api/radio/stations"
    $playResp = Invoke-Utf8Json -Uri "$BaseUrl/api/radio/play" -Method "POST" -Body '{"station_id":"zgzs"}'
    $pauseResp = Invoke-Utf8Json -Uri "$BaseUrl/api/radio/pause" -Method "POST" -Body ""
} catch {
    Write-Fail "收音机状态接口请求失败: $_"
}
if (-not $playResp.is_playing -or $playResp.station_id -ne "zgzs") {
    Write-Fail "POST /api/radio/play 状态异常: $($playResp | ConvertTo-Json -Compress)"
}
if ($pauseResp.is_playing) {
    Write-Fail "POST /api/radio/pause 后仍处于播放状态: $($pauseResp | ConvertTo-Json -Compress)"
}
$stationsList = if ($stations.stations) { @($stations.stations) } else { @($stations) }
Write-Pass "收音机播放/暂停状态机接口正常 (共 $($stationsList.Count) 个电台)"

# 4. 电台源探活 (/api/radio/probe/zgzs & /api/radio/probe/czxq)
foreach ($sid in @("zgzs", "czxq")) {
    try {
        $probe = Invoke-Utf8Json -Uri "$BaseUrl/api/radio/probe/$sid"
        Write-Host "  probe/$sid (any_reachable=$($probe.any_reachable)):"
        foreach ($src in $probe.sources) {
            $code = if ($null -ne $src.status_code) { $src.status_code } else { $src.status }
            Write-Host "    - $($src.url) -> ok=$($src.ok), status=$code, latency_ms=$($src.latency_ms), error=$($src.error)"
        }
    } catch {
        Write-Host "[WARN] probe/$sid 请求异常: $_" -ForegroundColor Yellow
    }
}
Write-Pass "已完成电台上游探活检查"

# 5. 电台音频流输出验证（优先实时流，超时/不可达回落 ?demo=1）
$tmpAudio = [System.IO.Path]::GetTempFileName()
try {
    $liveOk = $false
    $curlCmd = Get-Command curl.exe -ErrorAction SilentlyContinue
    if ($curlCmd) {
        $prevEap = $ErrorActionPreference
        $ErrorActionPreference = "Continue"
        try {
            & curl.exe -sS --max-time 6 "$BaseUrl/api/radio/stream/zgzs" --output $tmpAudio 2>&1 | Out-Null
        } finally {
            $ErrorActionPreference = $prevEap
        }
        $liveBytes = (Get-Item $tmpAudio).Length
        if ($liveBytes -gt 512) {
            $liveOk = $true
            Write-Pass "实时电台流 /api/radio/stream/zgzs 已输出 $liveBytes 字节"
        }
    }
    if (-not $liveOk) {
        if ($curlCmd) {
            $prevEap = $ErrorActionPreference
            $ErrorActionPreference = "Continue"
            try {
                & curl.exe -sS --max-time 3 "$BaseUrl/api/radio/stream/zgzs?demo=1" --output $tmpAudio 2>&1 | Out-Null
            } finally {
                $ErrorActionPreference = $prevEap
            }
        } else {
            try {
                Invoke-WebRequest -Uri "$BaseUrl/api/radio/stream/zgzs?demo=1" -OutFile $tmpAudio -TimeoutSec 3 -UseBasicParsing | Out-Null
            } catch {
                # 无限流在 TimeoutSec 到达时可能抛出超时，但文件已写入部分流数据
            }
        }
        $demoBytes = (Get-Item $tmpAudio).Length
        if ($demoBytes -le 1024) {
            Write-Fail "演示音频流输出字节不足 ($demoBytes)"
        }
        Write-Pass "演示音频流 /api/radio/stream/zgzs?demo=1 已输出 $demoBytes 字节"
    }
} finally {
    Remove-Item -Path $tmpAudio -Force -ErrorAction SilentlyContinue
}

# 6. XiaoMusic 歌单与状态接口
try {
    $xmPlaylistRaw = Invoke-Utf8Json -Uri "$BaseUrl/api/xiaomusic/playlist.json"
    $xmPlaylist = @($xmPlaylistRaw)
    $xmStatus = Invoke-Utf8Json -Uri "$BaseUrl/api/xiaomusic/status"
} catch {
    Write-Fail "XiaoMusic 接口请求失败: $_"
}
if ($xmPlaylist.Count -lt 1 -or @($xmPlaylist[0].musics).Count -ne 2) {
    Write-Fail "XiaoMusic 歌单数量不符合预期: $($xmPlaylist | ConvertTo-Json -Depth 4 -Compress)"
}
foreach ($m in $xmPlaylist[0].musics) {
    if ($m.type -ne "radio") {
        Write-Fail "XiaoMusic 歌单条目 type 非 radio: $($m | ConvertTo-Json -Compress)"
    }
}
Write-Pass "XiaoMusic 歌单与状态接口正常 (reachable=$($xmStatus.reachable))"

# 7. DeepSeek 状态与 Mock 问答接口
try {
    $dsStatus = Invoke-Utf8Json -Uri "$BaseUrl/api/deepseek/status"
    $dsMock = Invoke-Utf8Json -Uri "$BaseUrl/api/deepseek/ask" -Method "POST" -Body '{"question":"天冷要注意什么","mock":true}'
} catch {
    Write-Fail "DeepSeek 接口请求失败: $_"
}
if (-not $dsMock.ok -or -not $dsMock.answer) {
    Write-Fail "DeepSeek Mock 问答失败: $($dsMock | ConvertTo-Json -Compress)"
}
Write-Pass "DeepSeek 状态与 Mock 问答接口正常 (configured=$($dsStatus.configured))"

# 8. 前端首页内容检查
try {
    $html = Invoke-Utf8Request -Uri "$BaseUrl/"
} catch {
    Write-Fail "GET / 前端页面失败: $_"
}
foreach ($kw in @("中国之声", "潮州戏曲", "播放")) {
    if ($html -notmatch [regex]::Escape($kw)) {
        Write-Fail "前端页面缺少关键文案: $kw"
    }
}
foreach ($forbidden in @("风力", "风向", "风速")) {
    if ($html -match [regex]::Escape($forbidden)) {
        Write-Fail "前端页面包含禁用文案: $forbidden"
    }
}
Write-Pass "前端页面 (GET /) 渲染内容校验通过"

Write-Host "============================================================"
Write-Host "全部本地接口与页面校验通过！" -ForegroundColor Green
Write-Host "============================================================"
