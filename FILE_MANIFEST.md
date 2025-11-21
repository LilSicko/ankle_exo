# 项目文件清单

本文档列出项目中所有文件及其用途。

## 根目录文件

| 文件名 | 用途 | 说明 |
|--------|------|------|
| `README.md` | 项目主文档 | 详细介绍项目架构、安装、使用方法 |
| `QUICKSTART.md` | 快速启动指南 | 5分钟快速上手指南 |
| `PROJECT_SUMMARY.md` | 项目总结 | 已完成工作、技术细节、开发建议 |
| `requirements.txt` | Python依赖 | 所有需要安装的Python包 |
| `setup.sh` | 安装脚本 | 自动化环境配置和依赖安装 |
| `.gitignore` | Git配置 | 忽略临时文件、模型文件等 |

## config/ - 配置文件

| 文件名 | 用途 | 说明 |
|--------|------|------|
| `system.yaml` | 系统配置 | 模型路径、摄像头、传感器、控制参数等 |

## models/ - 模型和策略

| 文件名 | 用途 | 行数 | 说明 |
|--------|------|------|------|
| `__init__.py` | 模块初始化 | ~45 | 导出公共接口 |
| `scene_types.py` | 场景类型定义 | ~70 | SceneID枚举和SceneDecision数据类 |
| `scene_engine_base.py` | 引擎基类 | ~35 | SceneEngine抽象接口 |
| `scene_engine_qwen.py` | Qwen实现 | ~220 | 基于Qwen2.5-Omni的场景识别 |
| `torque_policy.py` | 力矩策略 | ~150 | 规则法和个性化力矩推荐 |

**核心功能:**
- 场景识别: 平地、上楼、下楼、其他
- 置信度评估
- 力矩缩放因子推荐
- 支持个性化调整

## runtime/ - 运行时模块

| 文件名 | 用途 | 行数 | 说明 |
|--------|------|------|------|
| `__init__.py` | 模块初始化 | ~10 | 导出公共接口 |
| `shared_state.py` | 共享状态 | ~70 | 线程安全的状态共享 |
| `vision_node.py` | 视觉节点 | ~210 | 相机采集+场景识别 |
| `demo_vision_only.py` | 视觉演示 | ~150 | 独立运行的视觉识别演示 |
| `main_controller.py` | 主控制器 | ~250 | 完整系统的集成入口 |

**核心功能:**
- 多线程架构
- 实时视觉处理
- 调试可视化
- 系统管理

## hardware/ - 硬件驱动

| 文件名 | 用途 | 行数 | 说明 |
|--------|------|------|------|
| `__init__.py` | 模块初始化 | ~15 | 占位符 |
| `imu_driver.py` | IMU驱动模板 | ~130 | IMU数据读取（待完善） |

**待实现:**
- Force sensor driver
- EMG driver
- Exoskeleton board communication

## tests/ - 测试

| 文件名 | 用途 | 行数 | 说明 |
|--------|------|------|------|
| `test_basic.py` | 基础测试 | ~155 | 模块导入、场景类型、策略、状态测试 |

**测试状态:** ✅ 4/4 tests passed

## docs/ - 文档

| 文件名 | 用途 | 行数 | 说明 |
|--------|------|------|------|
| `examples.md` | 使用示例 | ~600 | 详细的代码示例和应用场景 |

**包含示例:**
- 单图识别
- 批量处理
- 实时视频流
- 力矩策略应用
- 数据记录分析
- 多线程集成
- 错误处理

## 代码统计

```
总文件数: 23
Python文件: 15
配置文件: 1
文档文件: 5
脚本文件: 1

总代码行数: ~2,000+
文档行数: ~1,500+
```

## 目录结构树

```
ankle_exo_project/
├── README.md                     # 项目文档
├── QUICKSTART.md                 # 快速启动
├── PROJECT_SUMMARY.md            # 项目总结
├── requirements.txt              # Python依赖
├── setup.sh                      # 安装脚本
├── .gitignore                    # Git配置
│
├── config/
│   └── system.yaml              # 系统配置
│
├── models/                       # 模型和策略
│   ├── __init__.py
│   ├── scene_types.py           # 场景类型定义
│   ├── scene_engine_base.py     # 引擎基类
│   ├── scene_engine_qwen.py     # Qwen实现
│   └── torque_policy.py         # 力矩策略
│
├── runtime/                      # 运行时模块
│   ├── __init__.py
│   ├── shared_state.py          # 共享状态
│   ├── vision_node.py           # 视觉节点
│   ├── demo_vision_only.py      # 演示程序
│   └── main_controller.py       # 主控制器
│
├── hardware/                     # 硬件驱动
│   ├── __init__.py
│   └── imu_driver.py            # IMU驱动模板
│
├── tests/                        # 测试
│   └── test_basic.py            # 基础测试
│
└── docs/                         # 文档
    └── examples.md              # 使用示例
```

## 核心文件详解

### 1. models/scene_engine_qwen.py
**最重要的文件之一**

功能：
- 封装Qwen2.5-Omni VLM
- 图像预处理
- Prompt工程
- JSON输出解析
- 错误处理

关键方法：
- `__init__()`: 加载模型
- `_run_model()`: 运行推理
- `_parse_output()`: 解析JSON
- `predict()`: 主接口

### 2. runtime/vision_node.py
**视觉处理核心**

功能：
- 相机采集线程
- 图像预处理（裁剪、缩放）
- 调用场景引擎
- 状态更新
- 调试可视化

关键方法：
- `start()`: 启动线程
- `stop()`: 停止线程
- `_loop()`: 主循环
- `_preprocess_frame()`: 预处理
- `_show_debug()`: 调试显示

### 3. models/torque_policy.py
**策略核心**

功能：
- 场景→力矩映射
- 置信度加权
- 个性化调整
- 平滑过渡

关键函数：
- `recommend_torque_scale()`: 基础策略
- `recommend_torque_scale_personalized()`: 个性化
- `compute_adaptive_scale()`: 平滑过渡

## 使用建议

### 新手入门
1. 先看 `QUICKSTART.md`
2. 运行 `tests/test_basic.py`
3. 运行 `demo_vision_only.py`
4. 阅读 `docs/examples.md`

### 开发者
1. 阅读 `README.md` 了解架构
2. 研究 `models/scene_engine_qwen.py`
3. 修改 `torque_policy.py` 实现自定义策略
4. 扩展 `hardware/` 驱动

### 研究者
1. 查看 `PROJECT_SUMMARY.md`
2. 研究算法实现
3. 修改prompt提升识别效果
4. 实验数据记录和分析

## 许可证

[待定]

---

**最后更新**: 2024年11月
