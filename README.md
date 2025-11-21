# 踝关节外骨骼控制系统

基于视觉大模型（Qwen2.5-Omni）的踝关节外骨骼智能控制系统。

## 项目概述

本项目是一个完整的踝关节外骨骼上位机控制程序，主要特点：

- **视觉感知**：使用Qwen2.5-Omni视觉语言模型进行场景识别（平地、上楼、下楼等）
- **智能决策**：根据场景类型和置信度动态调整助力策略
- **多模态融合**：整合视觉、IMU、力传感器、sEMG等多源信息
- **实时控制**：高频率控制循环，保证系统响应性和安全性

## 系统架构

```
视觉模块 (5Hz)                传感器模块 (100-1000Hz)
    |                              |
    v                              v
场景识别引擎 ──────────┐    传感器数据融合
(Qwen2.5-Omni)         |          |
    |                  v          v
    |              共享状态 ←──────┤
    └──────────────→  |           |
                      v           v
                 控制决策模块 ←────┘
                      |
                      v
                 下位机通信
                      |
                      v
                 电机控制
```

## 目录结构

```
ankle_exo_project/
├── README.md                    # 项目说明（本文件）
├── requirements.txt             # Python依赖
├── config/                      # 配置文件
│   └── system.yaml             # 系统配置
├── models/                      # 模型和策略
│   ├── scene_types.py          # 场景类型定义
│   ├── scene_engine_base.py    # 场景引擎基类
│   ├── scene_engine_qwen.py    # Qwen实现
│   └── torque_policy.py        # 力矩策略
├── runtime/                     # 运行时模块
│   ├── shared_state.py         # 共享状态
│   ├── vision_node.py          # 视觉节点
│   ├── demo_vision_only.py     # 视觉演示程序
│   └── main_controller.py      # 主控制器
├── hardware/                    # 硬件驱动（待实现）
├── data_collection/             # 数据采集（待实现）
├── training/                    # 模型训练（待实现）
└── evaluation/                  # 评估脚本（待实现）
```

## 快速开始

### 1. 环境配置

```bash
# 创建虚拟环境（推荐）
python -m venv venv
source venv/bin/activate  # Linux/Mac
# 或 venv\Scripts\activate  # Windows

# 安装依赖
pip install -r requirements.txt --break-system-packages
```

### 2. 下载Qwen2.5-Omni模型

```bash
# 从HuggingFace下载
# 方法1：使用huggingface-cli
huggingface-cli download Qwen/Qwen2_5-Omni-3B

# 方法2：使用git-lfs
git lfs install
git clone https://huggingface.co/Qwen/Qwen2_5-Omni-3B

# 记录模型路径，后续需要使用
```

### 3. 配置系统

编辑 `config/system.yaml`，修改以下关键参数：

```yaml
model:
  qwen_path: "/path/to/Qwen2_5-Omni-3B"  # 修改为实际路径
  device: "cuda"  # 或 "cpu"

vision:
  camera_id: 0  # 摄像头ID
  fps: 5.0      # 识别帧率
```

### 4. 运行视觉演示

首先测试视觉模块是否正常工作：

```bash
cd ankle_exo_project

# 运行视觉演示（带调试窗口）
python runtime/demo_vision_only.py \
  --model-path /path/to/Qwen2_5-Omni-3B \
  --camera-id 0 \
  --fps 5

# 不显示窗口（纯命令行输出）
python runtime/demo_vision_only.py \
  --model-path /path/to/Qwen2_5-Omni-3B \
  --no-debug-window
```

按 `Ctrl+C` 或在窗口中按 `q` 键退出。

### 5. 运行完整系统

```bash
# 使用配置文件运行
python runtime/main_controller.py --config config/system.yaml

# 仅运行视觉模块（不启动控制）
python runtime/main_controller.py --config config/system.yaml --vision-only

# 不显示调试窗口
python runtime/main_controller.py --config config/system.yaml --no-debug-window
```

## 核心模块说明

### 1. 场景类型 (`models/scene_types.py`)

定义了四种基本场景：
- `LEVEL`：平地
- `STAIR_UP`：上楼
- `STAIR_DOWN`：下楼
- `OTHER`：其他（坡道、障碍物等）

场景决策包含：
- `scene_id`：场景类型
- `confidence`：置信度 [0, 1]
- `torque_scale`：推荐力矩缩放因子 [0, 1]
- `raw_text`：模型原始输出
- `timestamp`：时间戳

### 2. 场景引擎 (`models/scene_engine_qwen.py`)

使用Qwen2.5-Omni VLM进行场景识别：

```python
from models import SceneEngineQwenLocal

# 初始化引擎
engine = SceneEngineQwenLocal(
    model_path="/path/to/Qwen2_5-Omni-3B",
    device="cuda"
)

# 预测场景
import cv2
frame = cv2.imread("test_image.jpg")
decision = engine.predict(frame)

print(f"Scene: {decision.scene_id}")
print(f"Confidence: {decision.confidence}")
print(f"Torque Scale: {decision.torque_scale}")
```

### 3. 力矩策略 (`models/torque_policy.py`)

根据场景和置信度推荐助力强度：

```python
from models import recommend_torque_scale, SceneID

# 高置信度上楼场景
scale = recommend_torque_scale(SceneID.STAIR_UP, confidence=0.95)
# scale ≈ 0.9 (高助力)

# 低置信度上楼场景
scale = recommend_torque_scale(SceneID.STAIR_UP, confidence=0.3)
# scale ≈ 0.62 (向中性值收缩)
```

### 4. 视觉节点 (`runtime/vision_node.py`)

负责相机采集和场景识别：

- 指定频率采集图像
- 预处理（裁剪、缩放）
- 调用场景引擎
- 更新共享状态
- 可选显示调试窗口

### 5. 共享状态 (`runtime/shared_state.py`)

线程安全的状态共享：

```python
from runtime import SharedState

state = SharedState()

# 视觉线程更新
state.update_scene(decision)

# 控制线程读取
decision = state.get_scene()
```

## 开发指南

### 添加新的场景引擎

继承 `SceneEngine` 基类：

```python
from models.scene_engine_base import SceneEngine
from models.scene_types import SceneDecision

class MyCustomEngine(SceneEngine):
    def predict(self, frame_bgr) -> SceneDecision:
        # 实现你的识别逻辑
        ...
        return decision
```

### 自定义力矩策略

修改 `models/torque_policy.py`：

```python
def recommend_torque_scale(scene_id, confidence):
    # 自定义规则
    base_map = {
        SceneID.LEVEL: 0.4,      # 修改基准值
        SceneID.STAIR_UP: 0.95,
        ...
    }
    ...
```

### 集成硬件驱动

在 `hardware/` 目录下实现驱动：

```python
# hardware/imu_driver.py
class ImuDriver:
    def __init__(self, port, baudrate):
        ...
    
    def read_data(self):
        # 返回IMU数据
        ...
```

## 性能优化

### GPU内存优化

```yaml
# config/system.yaml
model:
  device: "cuda"
  # 使用更小的模型或量化版本
```

### 降低计算负载

```yaml
vision:
  fps: 3.0  # 降低识别频率
  resize_shape: [320, 240]  # 使用更小的图像
```

## 故障排查

### 1. 无法打开摄像头

```bash
# 检查可用摄像头
ls /dev/video*

# 测试摄像头
python -c "import cv2; cap = cv2.VideoCapture(0); print(cap.isOpened())"
```

### 2. CUDA内存不足

```python
# 使用CPU
python demo_vision_only.py --device cpu

# 或减小batch size、使用fp16
```

### 3. 模型加载失败

```bash
# 检查模型路径
ls /path/to/Qwen2_5-Omni-3B

# 检查transformers版本
pip show transformers
```

## 待实现功能

- [ ] 传感器数据融合控制模块
- [ ] 下位机通信协议
- [ ] 数据采集和标注工具
- [ ] 个性化模型训练
- [ ] 性能评估脚本
- [ ] GUI控制界面
- [ ] 远程监控和诊断

## 参考文献

- Qwen2.5-Omni: [HuggingFace Model Card](https://huggingface.co/Qwen/Qwen2_5-Omni-3B)
- 相关论文和技术报告（待添加）

## 许可证

[指定许可证类型]

## 联系方式

[添加联系信息]

---

**注意事项**：
1. 本系统涉及人体可穿戴设备，务必进行充分的安全测试
2. 建议在专业监督下进行实验
3. 遵守相关法律法规和伦理规范
