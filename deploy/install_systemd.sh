#!/usr/bin/env bash
set -euo pipefail

# 腾讯云 Linux（Ubuntu/Debian/CentOS 兼容思路，默认 Ubuntu/Debian）裸机 systemd 一键部署脚本
# 使用前请将本仓库放到 /opt/xiaoai 并先配置好 /opt/xiaoai/.env

APP_DIR="${APP_DIR:-/opt/xiaoai}"

if [[ $EUID -ne 0 ]]; then
  echo "请使用 root 或 sudo 运行此脚本，例如: sudo bash deploy/install_systemd.sh"
  exit 1
fi

echo "[1/5] 安装系统基础依赖 (python3, venv, ffmpeg, curl)..."
if command -v apt-get >/dev/null 2>&1; then
  apt-get update
  apt-get install -y --no-install-recommends python3 python3-venv python3-pip ffmpeg curl
elif command -v dnf >/dev/null 2>&1; then
  dnf install -y python3 python3-pip ffmpeg curl
elif command -v yum >/dev/null 2>&1; then
  yum install -y python3 python3-pip ffmpeg curl
fi

echo "[2/5] 准备运行目录与配置文件..."
mkdir -p "${APP_DIR}/xiaomusic_conf" "${APP_DIR}/config"
if [[ ! -f "${APP_DIR}/.env" && -f "${APP_DIR}/.env.example" ]]; then
  cp "${APP_DIR}/.env.example" "${APP_DIR}/.env"
  echo "已生成默认 ${APP_DIR}/.env，请稍后填入真实服务器 IP、小米账号与 DeepSeek Key。"
fi
if [[ ! -f "${APP_DIR}/config/stations.json" && -f "${APP_DIR}/config/stations.example.json" ]]; then
  cp "${APP_DIR}/config/stations.example.json" "${APP_DIR}/config/stations.json"
fi

echo "[3/5] 创建 Python 虚拟环境并安装依赖..."
python3 -m venv "${APP_DIR}/.venv"
"${APP_DIR}/.venv/bin/pip" install --upgrade pip
"${APP_DIR}/.venv/bin/pip" install -r "${APP_DIR}/requirements.txt"
# 若需要用 systemd 跑 XiaoMusic，可取消下一行注释：
# "${APP_DIR}/.venv/bin/pip" install -U xiaomusic

echo "[4/5] 安装 systemd 服务单元..."
cp "${APP_DIR}/deploy/systemd/xiaoai-web.service" /etc/systemd/system/xiaoai-web.service
cp "${APP_DIR}/deploy/systemd/xiaomusic.service" /etc/systemd/system/xiaomusic.service
systemctl daemon-reload

echo "[5/5] 启动 xiaoai-web 服务..."
systemctl enable --now xiaoai-web.service
systemctl status xiaoai-web.service --no-pager || true

echo ""
echo "部署完成！若同时通过 systemd 运行 XiaoMusic，请先安装 xiaomusic 并配置好 .env 后执行："
echo "  systemctl enable --now xiaomusic.service"
