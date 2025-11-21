#!/bin/bash
# setup.sh
# 踝关节外骨骼系统安装脚本

set -e  # 遇到错误立即退出

echo "========================================"
echo "踝关节外骨骼控制系统 - 安装脚本"
echo "========================================"

# 检查Python版本
echo ""
echo "[1/5] 检查Python版本..."
python_version=$(python3 --version 2>&1 | awk '{print $2}')
echo "当前Python版本: $python_version"

if ! python3 -c 'import sys; exit(0 if sys.version_info >= (3, 8) else 1)'; then
    echo "错误: 需要Python 3.8或更高版本"
    exit 1
fi
echo "✓ Python版本检查通过"

# 创建虚拟环境
echo ""
echo "[2/5] 创建虚拟环境..."
if [ ! -d "venv" ]; then
    python3 -m venv venv
    echo "✓ 虚拟环境创建完成"
else
    echo "✓ 虚拟环境已存在"
fi

# 激活虚拟环境
echo ""
echo "[3/5] 激活虚拟环境..."
source venv/bin/activate
echo "✓ 虚拟环境已激活"

# 升级pip
echo ""
echo "[4/5] 升级pip..."
pip install --upgrade pip

# 安装依赖
echo ""
echo "[5/5] 安装依赖包..."
pip install -r requirements.txt --break-system-packages

echo ""
echo "========================================"
echo "安装完成!"
echo "========================================"
echo ""
echo "下一步："
echo "1. 下载Qwen2.5-Omni模型:"
echo "   huggingface-cli download Qwen/Qwen2_5-Omni-3B"
echo ""
echo "2. 修改配置文件:"
echo "   编辑 config/system.yaml，设置模型路径"
echo ""
echo "3. 运行测试:"
echo "   source venv/bin/activate"
echo "   python tests/test_basic.py"
echo ""
echo "4. 运行视觉演示:"
echo "   python runtime/demo_vision_only.py --model-path /path/to/model"
echo ""
