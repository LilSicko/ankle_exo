# 快速启动指南

本指南帮助您在5分钟内运行起来！

## 前置条件

- Python 3.8+
- CUDA（如果使用GPU）
- 摄像头（内置或USB）

## 方式1: 使用安装脚本（推荐）

```bash
# 进入项目目录
cd ankle_exo_project

# 运行安装脚本
bash setup.sh

# 激活虚拟环境
source venv/bin/activate
```

## 方式2: 手动安装

```bash
# 创建虚拟环境
python3 -m venv venv
source venv/bin/activate  # Linux/Mac
# 或 venv\Scripts\activate  # Windows

# 安装依赖
pip install -r requirements.txt --break-system-packages
```

## 下载模型

```bash
# 使用HuggingFace CLI
huggingface-cli download Qwen/Qwen2_5-Omni-3B

# 或使用git-lfs
git lfs install
git clone https://huggingface.co/Qwen/Qwen2_5-Omni-3B
```

记住模型保存的路径！

## 配置系统

编辑 `config/system.yaml`:

```yaml
model:
  qwen_path: "/path/to/Qwen2_5-Omni-3B"  # 改成实际路径
  device: "cuda"  # 或 "cpu"
```

## 运行测试

```bash
# 测试基础功能
python tests/test_basic.py

# 应该看到: Results: 4/4 tests passed
```

## 运行演示

```bash
# 方法1: 使用命令行参数
python runtime/demo_vision_only.py \
  --model-path /path/to/Qwen2_5-Omni-3B \
  --camera-id 0 \
  --fps 5

# 方法2: 使用配置文件
python runtime/main_controller.py \
  --config config/system.yaml \
  --vision-only
```

## 预期输出

运行成功后，您应该看到：

```
[SceneEngineQwen] Loading model from /path/to/model...
[SceneEngineQwen] Model loaded on cuda
[VisionNode] Started (camera=0, fps=5.0)

System is running. Press Ctrl+C to stop.
[Status] Scene: level_ground | Conf: 0.95 | Torque Scale: 0.50
```

如果开启了调试窗口，还会看到实时视频和场景标注。

## 常见问题

### Q: 提示 "No module named 'torch'"
A: 依赖未安装，运行 `pip install -r requirements.txt --break-system-packages`

### Q: 提示 "Cannot open camera"
A: 
1. 检查摄像头是否被占用
2. 尝试不同的camera-id: `--camera-id 1`
3. 检查权限: `ls /dev/video*`

### Q: CUDA out of memory
A: 
1. 使用CPU: `--device cpu`
2. 关闭其他占用GPU的程序
3. 使用更小的模型

### Q: 模型加载失败
A:
1. 确认模型路径正确
2. 确认模型文件完整
3. 检查transformers版本: `pip show transformers`

## 下一步

1. 查看 `docs/examples.md` 学习更多用法
2. 阅读 `README.md` 了解系统架构
3. 修改 `models/torque_policy.py` 自定义策略
4. 集成您的硬件驱动

## 获取帮助

```bash
# 查看命令行帮助
python runtime/demo_vision_only.py --help
python runtime/main_controller.py --help
```

## 停止程序

按 `Ctrl+C` 或在调试窗口按 `q` 键

---

祝您使用愉快！🚀
