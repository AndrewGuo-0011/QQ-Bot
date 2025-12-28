#!/bin/bash
# QQ 机器人启动脚本（Linux 服务器使用）

set -e

# 项目目录（根据实际情况修改）
PROJECT_DIR="/opt/qq-bot"
VENV_DIR="$PROJECT_DIR/venv"

cd "$PROJECT_DIR"

echo "========================================"
echo "启动 QQ 机器人服务"
echo "========================================"

# 检查虚拟环境是否存在
if [ ! -d "$VENV_DIR" ]; then
    echo "虚拟环境不存在，正在创建..."
    python3 -m venv "$VENV_DIR"
fi

# 激活虚拟环境
echo "激活虚拟环境..."
source "$VENV_DIR/bin/activate"

# 检查依赖
echo "检查依赖..."
pip install -q --upgrade pip
pip install -q -r requirements.txt

# 检查环境变量
if [ ! -f ".env" ]; then
    echo "警告：未找到 .env 文件"
    echo "请复制 .env.example 为 .env 并填写配置"
    exit 1
fi

# 加载环境变量
echo "加载环境变量..."
export $(cat .env | grep -v '^#' | xargs)

# 启动机器人
echo "启动机器人服务..."
echo "监听地址：${BOT_HOST:-0.0.0.0}:${BOT_PORT:-8000}"
echo "========================================"

python bot.py
