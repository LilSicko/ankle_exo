# 使用示例

本文档提供常见使用场景的代码示例。

## 1. 基础场景识别

### 1.1 单张图片识别

```python
import cv2
from models import SceneEngineQwenLocal

# 初始化引擎
engine = SceneEngineQwenLocal(
    model_path="/path/to/Qwen2_5-Omni-3B",
    device="cuda"
)

# 读取图片
image = cv2.imread("test_image.jpg")

# 识别场景
decision = engine.predict(image)

# 输出结果
print(f"场景类型: {decision.scene_id.value}")
print(f"置信度: {decision.confidence:.2f}")
print(f"推荐力矩缩放: {decision.torque_scale:.2f}")
print(f"原始输出: {decision.raw_text}")

# 清理
engine.close()
```

### 1.2 批量图片识别

```python
import cv2
from pathlib import Path
from models import SceneEngineQwenLocal

engine = SceneEngineQwenLocal(
    model_path="/path/to/Qwen2_5-Omni-3B",
    device="cuda"
)

# 处理目录下所有图片
image_dir = Path("test_images")
results = []

for img_path in image_dir.glob("*.jpg"):
    image = cv2.imread(str(img_path))
    decision = engine.predict(image)
    
    results.append({
        "file": img_path.name,
        "scene": decision.scene_id.value,
        "confidence": decision.confidence,
        "torque_scale": decision.torque_scale,
    })
    
    print(f"{img_path.name}: {decision.scene_id.value} ({decision.confidence:.2f})")

engine.close()

# 保存结果
import pandas as pd
df = pd.DataFrame(results)
df.to_csv("recognition_results.csv", index=False)
```

## 2. 实时视频流识别

### 2.1 使用VisionNode

```python
from runtime import SharedState, VisionNode
from models import SceneEngineQwenLocal
import time

# 初始化
shared_state = SharedState()
engine = SceneEngineQwenLocal(
    model_path="/path/to/Qwen2_5-Omni-3B"
)

vision_node = VisionNode(
    shared_state=shared_state,
    scene_engine=engine,
    camera_id=0,
    target_fps=5.0,
    display_debug=True,
)

# 启动
vision_node.start()

try:
    # 运行10秒
    start_time = time.time()
    while time.time() - start_time < 10:
        decision = shared_state.get_scene()
        if decision:
            print(f"当前场景: {decision.scene_id.value}")
        time.sleep(0.5)
finally:
    vision_node.stop()
    engine.close()
```

### 2.2 自定义处理循环

```python
import cv2
from models import SceneEngineQwenLocal

engine = SceneEngineQwenLocal(
    model_path="/path/to/Qwen2_5-Omni-3B"
)

cap = cv2.VideoCapture(0)
frame_count = 0

try:
    while True:
        ret, frame = cap.read()
        if not ret:
            break
        
        # 每5帧识别一次
        if frame_count % 5 == 0:
            decision = engine.predict(frame)
            
            # 在图像上显示结果
            text = f"{decision.scene_id.value} ({decision.confidence:.2f})"
            cv2.putText(frame, text, (10, 30),
                       cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)
        
        cv2.imshow("Scene Recognition", frame)
        frame_count += 1
        
        if cv2.waitKey(1) & 0xFF == ord('q'):
            break
finally:
    cap.release()
    cv2.destroyAllWindows()
    engine.close()
```

## 3. 力矩策略应用

### 3.1 基础策略

```python
from models import recommend_torque_scale, SceneID

# 不同场景的推荐力矩
scenes = [
    (SceneID.LEVEL, 0.9),
    (SceneID.STAIR_UP, 0.95),
    (SceneID.STAIR_DOWN, 0.8),
    (SceneID.OTHER, 0.4),
]

for scene_id, confidence in scenes:
    scale = recommend_torque_scale(scene_id, confidence)
    print(f"{scene_id.value:12s} (conf={confidence:.2f}): torque_scale={scale:.2f}")
```

### 3.2 平滑过渡

```python
from models import compute_adaptive_scale

# 当前力矩
current_torque = 0.5

# 目标力矩
target_torque = 0.9

# 平滑过渡（模拟多个控制周期）
for i in range(10):
    current_torque = compute_adaptive_scale(
        current_scale=current_torque,
        target_scale=target_torque,
        smoothing_factor=0.3
    )
    print(f"Step {i+1}: {current_torque:.3f}")
```

### 3.3 个性化策略

```python
from models import recommend_torque_scale_personalized, SceneID

# 用户配置
user_profile = {
    "strength_factor": 0.7,  # 力量较弱
    "fatigue_level": 0.4,    # 中等疲劳
    "preference": 0.8,       # 偏好较高助力
}

# 获取个性化推荐
scale = recommend_torque_scale_personalized(
    scene_id=SceneID.STAIR_UP,
    confidence=0.9,
    user_profile=user_profile
)

print(f"个性化力矩缩放: {scale:.2f}")
```

## 4. 数据记录和分析

### 4.1 记录识别结果

```python
import cv2
import time
import json
from pathlib import Path
from models import SceneEngineQwenLocal

# 创建输出目录
output_dir = Path("data/recordings")
output_dir.mkdir(parents=True, exist_ok=True)

# 初始化
engine = SceneEngineQwenLocal(
    model_path="/path/to/Qwen2_5-Omni-3B"
)
cap = cv2.VideoCapture(0)

# 记录数据
session_id = time.strftime("%Y%m%d_%H%M%S")
log_file = output_dir / f"session_{session_id}.jsonl"

frame_count = 0
start_time = time.time()

with open(log_file, 'w') as f:
    while time.time() - start_time < 60:  # 记录1分钟
        ret, frame = cap.read()
        if not ret:
            continue
        
        if frame_count % 5 == 0:
            decision = engine.predict(frame)
            
            # 记录数据
            record = {
                "timestamp": time.time(),
                "frame_id": frame_count,
                "scene_id": decision.scene_id.value,
                "confidence": decision.confidence,
                "torque_scale": decision.torque_scale,
            }
            f.write(json.dumps(record) + '\n')
            f.flush()
        
        frame_count += 1

cap.release()
engine.close()

print(f"记录保存到: {log_file}")
```

### 4.2 分析记录数据

```python
import json
import pandas as pd
import matplotlib.pyplot as plt

# 读取数据
log_file = "data/recordings/session_20240101_120000.jsonl"
data = []
with open(log_file, 'r') as f:
    for line in f:
        data.append(json.loads(line))

df = pd.DataFrame(data)

# 统计分析
print("场景分布:")
print(df['scene_id'].value_counts())

print("\n平均置信度:")
print(df.groupby('scene_id')['confidence'].mean())

# 绘图
fig, axes = plt.subplots(2, 1, figsize=(10, 8))

# 场景时序
axes[0].plot(df['timestamp'] - df['timestamp'].iloc[0], 
             df['scene_id'].astype('category').cat.codes)
axes[0].set_ylabel('Scene ID')
axes[0].set_title('Scene Detection Over Time')
axes[0].grid(True)

# 置信度分布
df.boxplot(column='confidence', by='scene_id', ax=axes[1])
axes[1].set_ylabel('Confidence')
axes[1].set_title('Confidence Distribution by Scene')

plt.tight_layout()
plt.savefig('analysis_results.png')
print("\n图表保存到: analysis_results.png")
```

## 5. 多线程集成

### 5.1 视觉 + 控制双线程

```python
import threading
import time
from runtime import SharedState, VisionNode
from models import SceneEngineQwenLocal

def control_loop(shared_state, stop_event):
    """控制线程"""
    print("[Control] Started")
    
    while not stop_event.is_set():
        # 获取最新场景
        decision = shared_state.get_scene_with_default()
        
        # 模拟控制逻辑
        torque_command = decision.torque_scale * 50.0  # 最大50Nm
        
        print(f"[Control] Scene={decision.scene_id.value}, "
              f"Torque={torque_command:.1f}Nm")
        
        time.sleep(0.01)  # 100Hz控制频率
    
    print("[Control] Stopped")

# 初始化
shared_state = SharedState()
engine = SceneEngineQwenLocal(
    model_path="/path/to/Qwen2_5-Omni-3B"
)

vision_node = VisionNode(
    shared_state=shared_state,
    scene_engine=engine,
    camera_id=0,
    target_fps=5.0,
)

# 启动视觉线程
vision_node.start()

# 启动控制线程
stop_event = threading.Event()
control_thread = threading.Thread(
    target=control_loop,
    args=(shared_state, stop_event),
    daemon=True
)
control_thread.start()

# 运行10秒
try:
    time.sleep(10)
finally:
    stop_event.set()
    control_thread.join(timeout=1)
    vision_node.stop()
    engine.close()
```

## 6. 错误处理和容错

```python
from models import SceneEngineQwenLocal, SceneDecision
import cv2

engine = SceneEngineQwenLocal(
    model_path="/path/to/Qwen2_5-Omni-3B"
)

cap = cv2.VideoCapture(0)

# 容错策略
last_valid_decision = SceneDecision.default()
error_count = 0
max_errors = 10

while True:
    ret, frame = cap.read()
    
    # 处理读帧失败
    if not ret:
        error_count += 1
        print(f"[Warning] Failed to read frame ({error_count}/{max_errors})")
        
        if error_count >= max_errors:
            print("[Error] Too many errors, stopping")
            break
        
        time.sleep(0.1)
        continue
    
    # 重置错误计数
    error_count = 0
    
    try:
        # 尝试识别
        decision = engine.predict(frame)
        last_valid_decision = decision
        
    except Exception as e:
        print(f"[Warning] Prediction failed: {e}")
        # 使用上一次有效的决策
        decision = last_valid_decision
    
    # 使用决策
    print(f"Using: {decision.scene_id.value}")
    
    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

cap.release()
engine.close()
```

## 7. 性能监控

```python
import time
from models import SceneEngineQwenLocal
import cv2

engine = SceneEngineQwenLocal(
    model_path="/path/to/Qwen2_5-Omni-3B"
)

cap = cv2.VideoCapture(0)

# 性能统计
inference_times = []
frame_count = 0

for i in range(50):  # 测试50帧
    ret, frame = cap.read()
    if not ret:
        continue
    
    # 计时
    start = time.time()
    decision = engine.predict(frame)
    elapsed = time.time() - start
    
    inference_times.append(elapsed)
    frame_count += 1
    
    print(f"Frame {frame_count}: {elapsed*1000:.1f}ms")

cap.release()
engine.close()

# 统计
import numpy as np
times = np.array(inference_times)
print(f"\n性能统计 (n={len(times)}):")
print(f"  平均: {times.mean()*1000:.1f}ms")
print(f"  中位数: {np.median(times)*1000:.1f}ms")
print(f"  最小: {times.min()*1000:.1f}ms")
print(f"  最大: {times.max()*1000:.1f}ms")
print(f"  标准差: {times.std()*1000:.1f}ms")
print(f"  等效FPS: {1/times.mean():.1f}")
```
