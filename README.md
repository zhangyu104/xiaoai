# 小爱触屏音箱 LX04 适老化日历 + 网络收音机 Web 系统

专为家中老人打造的 **800×480 横屏单屏** 桌面日历与网络收音机系统，面向 **2核2G 腾讯云 Linux 服务器（无域名，纯 HTTP `IP:端口` 访问）** 设计，完整整合 **XiaoMusic（不下载存盘模式）** 与 **DeepSeek 大模型语音问答**。

---

## 核心特性

1. **极致简明适老化界面（800×480 单屏固定）**
   - 禁用滚动、缩放与文本选择，无底部导航栏、无翻页。
   - 严格**不显示时间（时分秒）**、**不显示风力/风向**，减轻视觉干扰。
   - **左右双栏 + 完全统一的 `24px` 圆角**：
     - **左侧浅暖米色卡片**：超大号加粗公历与星期（如 `12月3日 星期四`）、大号农历与节气（如 `十月廿五 小雪` / `十月廿九 大雪`）、高对比天气图标 + 温度范围（如 `晴 16°~23°`）。
     - **右侧 3 个等高、等间距大按钮**：
       - `中国之声`（播放激活态为深蓝底白字 + 喇叭图标；未激活为白底深边黑字）
       - `潮州戏曲`（同上状态切换）
       - `暂停` / `播放`（暖橙色底白字 + 状态图标）
2. **纯 Python 本地农历与 24 节气引擎**：无外部农历库依赖，支持 1900–2100 年（含闰月与 Jean Meeus 太阳视黄经二十四节气计算）。
3. **零落盘音频流中转**：支持 HLS (`.m3u8`) 通过内存管道转码为 HTTP MP3 流（断开即销毁 `ffmpeg` 子进程）及直接音频流代理，不向云盘写入任何音频文件。
4. **XiaoMusic + DeepSeek 整合**：
   - 自动提供 `/api/xiaomusic/playlist.json`（`type: "radio"`），XiaoMusic 容器启用 `XIAOMUSIC_DISABLE_DOWNLOAD=true` 且将 `/app/music` 挂载为 16MB `tmpfs`。
   - 内置 `/api/deepseek/ask` 与 XiaoMusic 插件 [ask_deepseek.py](file:///home/antigravity/zhangyu104/xiaoai/xiaomusic_plugins/ask_deepseek.py)，自动将回答精简为温和口语纯文本，支持直接调用 LX04 TTS 播报。

---

## 项目目录结构

```text
xiaoai/
├── backend/                     # FastAPI 后端服务
│   ├── main.py                  # 应用入口、中间件与静态页面托管
│   ├── config.py                # 环境变量与电台配置加载
│   ├── http_client.py           # 异步 HTTP 客户端（httpx 优先，自动兼容标准库）
│   ├── routes/
│   │   ├── info.py              # GET /api/info（日历 + 无风力天气）
│   │   ├── radio.py             # 电台列表、播放/暂停/切换、探活与流中转
│   │   ├── xiaomusic.py         # XiaoMusic 网络电台歌单与状态
│   │   └── deepseek.py          # DeepSeek 适老问答与 XiaoMusic Hook
│   └── services/
│       ├── lunar.py             # 1900-2100 农历与 24 节气计算器
│       ├── weather.py           # 天气服务（Open-Meteo / 和风 / 高德 / Mock）
│       ├── radio.py             # 电台状态机与零落盘流媒体管道
│       ├── xiaomusic.py         # XiaoMusic API 客户端
│       └── deepseek.py          # DeepSeek 问答与 TTS 文本清洗
├── frontend/                    # 800×480 适老化单屏前端（零外部 CDN 依赖）
│   ├── index.html
│   ├── styles.css
│   └── app.js
├── config/
│   ├── stations.example.json            # 中国之声 / 潮州戏曲电台源示例
│   └── xiaomusic.setting.example.json   # XiaoMusic 推荐设置与自定义口令示例
├── xiaomusic_plugins/
│   └── ask_deepseek.py          # XiaoMusic 自定义插件：语音口令触发 DeepSeek
├── deploy/
│   ├── install_systemd.sh       # 腾讯云 Linux 裸机 systemd 一键脚本
│   └── systemd/                 # xiaoai-web.service & xiaomusic.service
├── scripts/
│   └── verify_cloud.sh          # 云端接口与音频流一键 curl 校验脚本
├── tests/
│   ├── test_lunar.py            # 农历与节气单元测试
│   └── test_api.py              # 全接口与流媒体集成测试
├── docs/
│   ├── ARCHITECTURE.md          # 架构、内存预算与 DeepSeek/XiaoMusic 原理
│   └── TONIGHT_LX04_CHECKLIST.md # 今晚接入 LX04 实体设备一步步联调清单
├── .env.example                 # 全量占位符配置模板
├── Dockerfile
├── docker-compose.yml
└── requirements.txt
```

---

## 云端快速启动与验证（无需实体 LX04）

### 方式 A：Python 本地 / 云端直接验证

```bash
# 1. 复制示例配置（可选，未创建 .env 时默认以安全占位参数运行）
cp .env.example .env
cp config/stations.example.json config/stations.json

# 2. 启动后端服务
uvicorn backend.main:app --host 0.0.0.0 --port 8080

# 3. 运行自动化单测与接口校验
python3 -m unittest discover -s tests -v
bash scripts/verify_cloud.sh http://127.0.0.1:8080
```

浏览器访问 `http://<服务器IP>:8080/`（若上游公网流在受限网络下无法连接，可在浏览器访问 `http://<服务器IP>:8080/?demo=1` 启用内置零落盘试听流验证界面与按钮交互）。

### 方式 B：Docker Compose 部署（腾讯云 2核2G 推荐）

```bash
cp .env.example .env
cp config/stations.example.json config/stations.json
# 编辑 .env 填入 PUBLIC_BASE_URL、XIAOMUSIC_HOSTNAME、小米账号与 DeepSeek Key
docker compose up -d --build
```

### 方式 C：systemd 裸机常驻部署

```bash
sudo mkdir -p /opt/xiaoai && sudo cp -r . /opt/xiaoai
cd /opt/xiaoai
sudo bash deploy/install_systemd.sh
```

---

## 主要 API 接口一览

| 方法与路径 | 说明 |
| --- | --- |
| `GET /` | 800×480 适老化日历与收音机单屏主页 |
| `GET /api/health` | 服务健康检查与组件配置状态 |
| `GET /api/info` | 获取今日公历星期、农历节气、天气与温度范围（严格无时间、无风力；支持 `?date=YYYY-MM-DD`） |
| `GET /api/radio/stations` | 获取电台清单 |
| `GET /api/radio/state` | 获取当前播放状态与最近播放电台 |
| `POST /api/radio/play` | 播放指定电台（`{"station_id": "zgzs"}` 或 `"czxq"`） |
| `POST /api/radio/pause` | 暂停播放 |
| `POST /api/radio/toggle` | 切换播放 / 暂停 |
| `GET /api/radio/probe/{station_id}` | 实时检测某电台多路直播流可达性与延迟 |
| `GET /api/radio/stream/{station_id}` | 获取纯内存流中转音频流（支持 `?demo=1`） |
| `GET /api/xiaomusic/playlist.json` | 提供给 XiaoMusic 的免下载网络电台歌单 |
| `GET /api/xiaomusic/status` | 查询 XiaoMusic 服务与 LX04 在线状态 |
| `GET /api/deepseek/status` | 查询 DeepSeek 配置状态 |
| `POST /api/deepseek/ask` | 发送适老化问答请求（可选 `speak: true` 推流播报、`mock: true` 离线演练） |
| `GET /api/deepseek/hook` | 供 XiaoMusic `httpget` 口令快速调用 |

---

## 详细文档

- [系统架构与 2核2G 部署说明](file:///home/antigravity/zhangyu104/xiaoai/docs/ARCHITECTURE.md)
- [今晚回家接入 LX04 联调清单](file:///home/antigravity/zhangyu104/xiaoai/docs/TONIGHT_LX04_CHECKLIST.md)
