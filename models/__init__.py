# models/__init__.py
"""
模型和策略模块
包含场景识别引擎、力矩策略等
"""

from .scene_types import SceneID, SceneDecision
from .scene_engine_base import SceneEngine
from .torque_policy import (
    recommend_torque_scale,
    recommend_torque_scale_personalized,
    compute_adaptive_scale,
)

# 尝试导入Qwen引擎（需要torch等依赖）
try:
    from .scene_engine_qwen import SceneEngineQwenLocal, SceneEngineQwenRemote
    _QWEN_AVAILABLE = True
except ImportError:
    _QWEN_AVAILABLE = False
    SceneEngineQwenLocal = None
    SceneEngineQwenRemote = None

__all__ = [
    # 数据类型
    "SceneID",
    "SceneDecision",
    # 引擎接口
    "SceneEngine",
    # 策略函数
    "recommend_torque_scale",
    "recommend_torque_scale_personalized",
    "compute_adaptive_scale",
]

# 只有当Qwen可用时才导出
if _QWEN_AVAILABLE:
    __all__.extend([
        "SceneEngineQwenLocal",
        "SceneEngineQwenRemote",
    ])
