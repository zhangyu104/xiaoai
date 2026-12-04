# 小爱触屏音箱 LX04 进度与今晚实机联调清单

当前云端工程（腾讯云 `43.135.138.182`）、极简黑胶胶囊 `800×480` 前端、广州天河区天气、DeepSeek API 网关与 XiaoMusic 容器均已上线就绪。今晚拿到实体 LX04 并连接电脑后，按下方待办顺序推进即可。

---

## 一、已完成项（云端与本机均已验收）

- [x] **腾讯云防火墙放行**：入站 TCP `8080`（`xiaoai-web`）与 `58090`（`xiaomusic`）已放行并实测公网可达。
- [x] **SSH 免密连接**：已配置本机密钥 `tencent-xiaoai` -> `ubuntu@43.135.138.182`。
- [x] **云端 Docker Compose 双容器上线**（`/opt/xiaoai`）：
  - `xiaoai-web`：`http://43.135.138.182:8080/`（`healthy`，支持 `ffmpeg` 零落盘实时转码）
  - `xiaomusic`：`http://43.135.138.182:58090`（已开启 `XIAOMUSIC_DISABLE_DOWNLOAD=true` 与 16MB `tmpfs`，已开启 Basic Auth 密码保护）
- [x] **天气与日历配置**：默认城市已设为 **广东广州天河区**（`23.1246, 113.3619`），严格不含时间（时分秒）与风力/风向。
- [x] **DeepSeek API 激活**：云端 `.env` 已填入有效 `DEEPSEEK_API_KEY`，`/api/deepseek/ask` 实测返回温和适老纯口语文本。
- [x] **电台流验证**：硅谷云端节点实测「中国之声」(`zgzs`) 与「潮州戏曲」(`czxq`) 全部公网源可达且音频流转码正常。
- [x] **极简黑胶胶囊 UI（800×480）**：大胶囊日历天气 + 右侧黑胶唱片（弧形电台标题、圆心播放/暂停按钮、左右滑动切碟动效、无多余文字与底部提示）已同步上线腾讯云。
- [x] **本机 ADB 工具链**：Windows 本机已预装 Android Platform-Tools (`adb.exe`) 及自动化脚本 [setup_lx04_adb.ps1](scripts/setup_lx04_adb.ps1)。

---

## 二、今晚连接 LX04 后的剩余待办清单（按顺序执行）

### Step 1：插线识别 LX04，确认是否需要刷固件
- [ ] 将 LX04 通过数据线接入电脑，运行 `scripts/setup_lx04_adb.ps1` 检查 `adb devices -l`：
  - **情况 A（设备已在线或屏幕弹窗允许 USB 调试）**：说明固件已开放 ADB，**不需要重刷系统固件**。
  - **情况 B（无设备响应且属于原厂未解锁固件）**：原厂封闭固件未开放 ADB 时，需要先刷入支持 ADB / 第三方 APK 的破解固件（如社区适配的 LX04 开机 ADB 固件），刷完再继续下一步。

### Step 2：安装极简全屏 WebView 浏览器壳子并锁定桌面
- [ ] **是否需要安装并锁定桌面？**：**需要（强烈建议）**。LX04 原厂桌面会自动跳回小米屏保、音乐封面或时钟页；为了给老人长期稳定使用，需安装一个极简全屏 Kiosk 浏览器壳子（如 **Fully Kiosk Browser** 或轻量单页 WebView APK）并设为默认桌面（Launcher）：
  - 首页地址：`http://43.135.138.182:8080/`
  - 开启：**开机自启 / 设为默认桌面（Home Launcher）**、**横屏锁定（800×480）**、**屏幕常亮**、**禁用双指缩放与下拉刷新**。
- [ ] 通过 ADB 启用沉浸全屏模式，隐藏系统状态栏与虚拟导航栏：
  ```bash
  adb shell settings put global policy_control immersive.full=*
  ```

### Step 3：登录 XiaoMusic 后台并获取 LX04 设备 ID (`MI_DID`)
- [ ] 浏览器打开 `http://43.135.138.182:58090`（用户名 `admin`，密码见当前部署记录）。
- [ ] 在设置中登录小米账号（如遇二次验证直接网页扫码确认）。
- [ ] 勾选识别到的 **LX04** 设备并保存，复制它的 `MI_DID`，核对 `music_list_url` 为 `http://xiaoai-web:8080/api/xiaomusic/playlist.json` 且开启禁止下载。
- [ ] 在 XiaoMusic 后台或直接对小爱喊「播放歌曲 中国之声」/「播放歌曲 潮州戏曲」，验证音箱硬件正常发声。

### Step 4：云端写入 `MI_DID` 并激活 DeepSeek 语音口令
- [ ] 将 `MI_DID` 写入腾讯云 `/opt/xiaoai/.env`，把 `PLAYBACK_MODE` 切换为 `xiaomusic`（或 `auto`），执行 `docker compose up -d` 重启生效。
- [ ] 在 XiaoMusic 后台确认 `active_cmd` 包含 `exec`，并在 `user_key_word_dict` 配置好 DeepSeek 语音触发口令（参考 [xiaomusic.setting.example.json](config/xiaomusic.setting.example.json)）。

### Step 5：LX04 实机终验
- [ ] **视觉**：LX04 屏幕严格单屏 `800×480` 居中展示暖米色大胶囊与黑胶光碟，无状态栏遮挡、无滚动条、无时间与风力。
- [ ] **左右滑动切碟**：在黑胶上左右滑动，确认黑胶旋转飞出/旋入动效流畅，可顺畅在「中国之声」与「潮州戏曲」间切换并由 LX04 音箱发声。
- [ ] **播放/暂停**：点击圆心按钮可正常暂停静音与恢复播放。
- [ ] **DeepSeek 语音问答**：在音箱旁测试 DeepSeek 触发口令或 `/api/deepseek/ask`（`speak: true`），确认 LX04 朗读出温和简明的口语回答。
