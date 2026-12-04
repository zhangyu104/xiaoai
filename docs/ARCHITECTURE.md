# 系统架构与 2核2G 云端部署方案说明

## 1. 整体架构图

```mermaid
flowchart LR
    LX04["小爱触屏音箱 LX04\n(800×480 WebView + 硬件扬声器)"]
    WEB["xiaoai-web (FastAPI + Uvicorn)\n端口 8080 (纯 HTTP IP:Port)"]
    XM["XiaoMusic 容器\n端口 58090 (不下载存盘模式)"]
    RADIO["公网电台源\n(中国之声 / 潮州戏曲 m3u8/mp3)"]
    WEATHER["天气 API\n(Open-Meteo / 和风 / 高德)"]
    DEEPSEEK["DeepSeek API\n(deepseek-chat)"]
    XIAOMI["小米云端接口 (MiService)"]

    LX04 -- "GET / & /api/info & /api/radio/play" --> WEB
    LX04 -- "拉流播放 HTTP audio/mpeg" --> WEB
    WEB -- "农历 + 节气 (本地纯 Python 算法)" --> WEB
    WEB -- "获取温度与天气状况 (无风力)" --> WEATHER
    WEB -- "ffmpeg 内存管道转码 / 透传 (零落盘)" --> RADIO
    WEB -- "PLAYBACK_MODE=xiaomusic 下发 /playurl & /device/stop" --> XM
    WEB -- "DeepSeek 适老口语问答" --> DEEPSEEK
    XM -- "读取电台列表 GET /api/xiaomusic/playlist.json" --> WEB
    XM -- "语音口令触发 exec#ask_deepseek" --> WEB
    XM -- "控制 LX04 播放 / TTS 播报" --> XIAOMI
    XIAOMI -- "推流或 TTS 播报" --> LX04
```

## 2. 腾讯云 2核2G 内存预算规划

为保障 2核2G Linux 云服务器长期稳定不 OOM，全部服务做了严格的单进程与内存上限控制：

| 组件 | 部署形态 | 内存限制 | 磁盘写入策略 |
| --- | --- | --- | --- |
| `xiaoai-web` | FastAPI + Uvicorn 单 Worker (`--workers 1`) | Docker `mem_limit: 256m` / systemd `MemoryMax=256M` | 零音频落盘；`ffmpeg` 仅在拉流期间存活，断开即自动 `terminate`；并发限制 `RADIO_MAX_CONCURRENT_STREAMS=4` |
| `xiaomusic` | `hanxi/xiaomusic` | Docker `mem_limit: 512m` / systemd `MemoryMax=512M` | `XIAOMUSIC_DISABLE_DOWNLOAD=true` + `/app/music` 挂载为 16MB `tmpfs` 内存盘，物理杜绝下载占盘 |
| 系统与内核余量 | Ubuntu / Debian / CentOS | ~1.2 GB 余量 | 确保系统升级与突发网络转码不触发 OOM |

## 3. XiaoMusic 免下载存盘原理

1. **禁止本地下载**：在 Docker Compose 与 systemd 中强制设置 `XIAOMUSIC_DISABLE_DOWNLOAD=true`，且不挂载持久化的音乐下载目录，Docker 中直接将 `/app/music` 挂载为 `tmpfs: size=16m`。
2. **网络电台歌单**：`xiaoai-web` 提供 `GET /api/xiaomusic/playlist.json`，返回符合 XiaoMusic 规范的 JSON：
   ```json
   [
     {
       "name": "适老电台",
       "musics": [
         {
           "name": "中国之声",
           "url": "http://YOUR_SERVER_IP:8080/api/radio/stream/zgzs",
           "type": "radio"
         },
         {
           "name": "潮州戏曲",
           "url": "http://YOUR_SERVER_IP:8080/api/radio/stream/czxq",
           "type": "radio"
         }
       ]
     }
   ]
   ```
3. **为什么要通过服务端中转电台流？**
   - 许多公网广播源是 `.m3u8`（HLS 分片）或跳转 HTTPS 链接，LX04 原生老版本 Android 播放器直接拉流容易卡顿或报证书错误。
   - `xiaoai-web` 在服务器内存管道中通过 `ffmpeg` 实时将 `.m3u8` 转为稳定的 HTTP MP3 流（`http://YOUR_SERVER_IP:8080/api/radio/stream/{id}`），纯 HTTP 直连无域名也可稳定播发。
   - 同时支持切换 `PLAYBACK_MODE=browser`（网页 `<audio>` 播，适合手机/电脑/云端调试）或 `PLAYBACK_MODE=xiaomusic`（点击触屏按钮直接让 LX04 音箱本体发声）。

## 4. DeepSeek 大模型整合方案（轻量零额外容器）

相比再跑一个独立的 Node.js `mi-gpt` 容器（会额外吃掉 200~400MB 内存），本方案直接在 `xiaoai-web` 中内置轻量 DeepSeek 网关，与 XiaoMusic 无缝联动：

1. **API 网关**：`POST /api/deepseek/ask` 与 `GET /api/deepseek/hook?q=...&speak=1`
   - 使用适老化 System Prompt，限制回复长度（默认 `DEEPSEEK_MAX_CHARS=120`），并自动清理 Markdown 符号（`*`、`#`、列表编号等），输出温和自然的纯口语文本，防止小爱 TTS 读出“星号、井号”等杂音。
   - 当 `speak=true` 且配置好 `MI_DID` 后，自动调用 XiaoMusic `/playtts` 让 LX04 朗读回复。
2. **XiaoMusic 自定义语音口令插件**：仓库自带 [ask_deepseek.py](file:///home/antigravity/zhangyu104/xiaoai/xiaomusic_plugins/ask_deepseek.py)，已自动挂载到 XiaoMusic 容器 `/app/plugins/ask_deepseek.py`。
   - 只需在 XiaoMusic Web 控制台将 `user_key_word_dict` 加入配置（参考 [xiaomusic.setting.example.json](file:///home/antigravity/zhangyu104/xiaoai/config/xiaomusic.setting.example.json)），对音箱喊出对应口令即可触发 DeepSeek 问答并 TTS 播报。
3. **可选扩展（连续自由对话）**：如果后续希望“不预设关键词、任何一句话都走 DeepSeek”，可在 2G 内存允许范围内或搭配家用路由额外开启 `xiaogpt` / `mi-gpt`（只需指向同一个 DeepSeek Key）。
