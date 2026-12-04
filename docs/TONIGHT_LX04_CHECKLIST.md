# 今晚回家接入小爱触屏音箱 LX04 联调清单

当前云端工程、前端 800×480 界面、后端接口与配置模板均已就绪。今晚拿到实体 LX04 设备后，按以下顺序操作即可一次跑通。

---

## 第一步：准备腾讯云服务器与防火墙（纯 HTTP IP + 端口）

1. 登录腾讯云控制台，确保安全组放行入站 TCP 端口：
   - `8080`：`xiaoai-web`（适老日历与收音机前端 + API + 音频流中转）
   - `58090`：`xiaomusic`（Web 管理后台与推流接口）
   > **安全提醒**：`58090` 暴露公网 IP 时，务必在 `.env` 中启用密码保护（`XIAOMUSIC_DISABLE_HTTPAUTH=false` 并修改 `XIAOMUSIC_HTTPAUTH_PASSWORD`），以免陌生人扫描控制你的音箱。
2. 在腾讯云服务器上克隆代码并准备配置：
   ```bash
   git clone https://github.com/zhangyu104/xiaoai.git /opt/xiaoai
   cd /opt/xiaoai
   cp .env.example .env
   cp config/stations.example.json config/stations.json
   ```

---

## 第二步：填入真实参数（`.env`）

编辑 `/opt/xiaoai/.env`，将以下示例占位符替换为真实值：

- **服务器公网 IP**：
  ```env
  PUBLIC_BASE_URL=http://<你的腾讯云公网IP>:8080
  XIAOMUSIC_HOSTNAME=http://<你的腾讯云公网IP>
  ```
- **XiaoMusic 安全账号与小米账号**：
  ```env
  XIAOMUSIC_DISABLE_HTTPAUTH=false
  XIAOMUSIC_HTTPAUTH_USERNAME=admin
  XIAOMUSIC_HTTPAUTH_PASSWORD=<设置强密码>
  XIAOMUSIC_USERNAME=admin
  XIAOMUSIC_PASSWORD=<同上强密码>
  MI_USER=<小米账号手机号或邮箱>
  MI_PASS=<小米账号密码>
  ```
  > `MI_DID` 先留空或暂不动，下一步启动 XiaoMusic 后即可从后台直接复制真实的 LX04 设备 ID。
- **DeepSeek API Key（可选，用于语音智能问答）**：
  ```env
  DEEPSEEK_API_KEY=sk-<你的真实DeepSeek密钥>
  ```
- **天气参数**：默认使用免 Key 的 `openmeteo`（默认坐标为广州天河 `23.1246, 113.3619`）。若需使用和风天气/高德天气，修改 `WEATHER_PROVIDER` 和 `WEATHER_API_KEY` 即可。

---

## 第三步：启动云端容器并验证后端（Docker Compose 方式）

1. 启动服务：
   ```bash
   cd /opt/xiaoai
   docker compose up -d --build
   docker compose ps
   ```
   *(若服务器未装 Docker，也可用 `sudo bash deploy/install_systemd.sh` 通过 systemd 裸机部署。)*
2. 在云端跑一键校验脚本：
   ```bash
   bash scripts/verify_cloud.sh http://127.0.0.1:8080
   ```
3. 测试真实公网电台流连通性：
   ```bash
   curl -s http://127.0.0.1:8080/api/radio/probe/zgzs | python3 -m json.tool
   curl -s http://127.0.0.1:8080/api/radio/probe/czxq | python3 -m json.tool
   ```
   - 如果某条 `czxq`（潮州戏曲）默认公网源在当前地区失效，只需编辑 `/opt/xiaoai/config/stations.json` 将可用的直播流地址填入 `"urls"` 列表最前面，然后重启 `docker compose restart xiaoai-web` 即可。

---

## 第四步：关联 LX04 设备 ID (`MI_DID`) 并启用硬件播放

1. 浏览器打开 XiaoMusic 控制台：`http://<你的腾讯云公网IP>:58090`（使用你设定的账号密码登录）。
2. 在设置页面确认小米账号已成功登录，在设备列表中找到你的 **LX04（小爱触屏音箱）** 的 `DID`，复制该 ID。
3. 若小米账号首次登录遇到人机验证或二维码登录，可直接在 XiaoMusic 后台页面完成扫码登录，凭证会自动保存在 `./xiaomusic_conf/` 下。
4. 回到 `/opt/xiaoai/.env`，填入 `MI_DID` 并将播放模式切换为硬件控制（或 `auto`）：
   ```env
   MI_DID=<刚才复制的LX04设备DID>
   PLAYBACK_MODE=xiaomusic
   ```
   重启应用使配置生效：
   ```bash
   docker compose up -d
   ```
5. 验证联动状态：
   ```bash
   curl -s http://127.0.0.1:8080/api/xiaomusic/status | python3 -m json.tool
   ```
   确认 `"reachable": true` 且 `"mi_did_configured": true`。

---

## 第五步：将 LX04 屏幕打开至适老日历收音机界面

1. **前置确认**：LX04 需已开启 ADB 调试或刷入可打开第三方全屏 WebView / 浏览器的环境。
2. 在电脑端通过 ADB 连接 LX04，测试从音箱浏览器打开网页：
   ```bash
   # 打开系统内置浏览器或第三方全屏 Kiosk 浏览器（示例包名按你机子实际安装的为准）
   adb shell am start -a android.intent.action.VIEW -d "http://<你的腾讯云公网IP>:8080/"
   ```
3. 隐藏系统状态栏与虚拟导航栏（全屏 Immersive 沉浸模式，确保严格 800×480 单屏显示）：
   ```bash
   adb shell settings put global policy_control immersive.full=*
   ```
4. 如果你刷机安装了支持开机自启的全屏 WebView App（如 Fully Kiosk Browser 或自建 WebView APK），将首页地址设为：
   `http://<你的腾讯云公网IP>:8080/`
   并开启：
   - 屏幕常亮 / 夜间防烧屏调暗（可选）
   - 禁用双指缩放、禁止下拉刷新、横屏锁定

---

## 第六步：最终实体联调验收表

- [ ] **视觉检查（800×480）**：左卡片米色底 + 右侧 3 按钮完全等高、等距、统一 `24px` 圆角；无滚动条、无时钟（时分秒）、无风力/风向显示。
- [ ] **农历与节气核对**：日期、星期、农历、节气显示清晰无折行。
- [ ] **点击「中国之声」**：按钮变为深蓝底白字 + 喇叭图标，暖橙按钮变为「暂停」，LX04 音箱清晰传出中国之声广播，服务器磁盘无音乐下载文件生成。
- [ ] **点击「潮州戏曲」**：深蓝高亮切换至「潮州戏曲」，音箱切换播放潮州戏曲广播。
- [ ] **点击「暂停 / 播放」**：点击暂停后深蓝高亮消失、按钮恢复「播放」、音箱静音停止；再点「播放」立即恢复刚才收听的电台。
- [ ] **DeepSeek 问答联调**：
  ```bash
  curl -s -X POST http://127.0.0.1:8080/api/deepseek/ask \
    -H "Content-Type: application/json" \
    -d '{"question":"明天早上适合出去散步吗","speak":true}' | python3 -m json.tool
  ```
  确认 LX04 音箱语音播报出精简温和的纯文本回答。
