# models/torque_policy.py
"""
力矩策略模块
根据场景类型和置信度推荐力矩缩放因子
"""
from __future__ import annotations

from typing import Dict

from .scene_types import SceneID


def recommend_torque_scale(scene_id: SceneID, confidence: float) -> float:
    """
    规则法：根据场景类型和置信度推荐力矩缩放因子
    
    策略说明：
    - 平地：中等助力 (0.5)
    - 上楼：高助力 (0.9)，需要更多动力
    - 下楼：较高助力 (0.7)，需要控制和支撑
    - 其他：低助力 (0.3)，保守策略
    
    置信度调节：
    - 高置信度：使用场景对应的基准值
    - 低置信度：向中性值(0.5)收缩，避免激烈变化
    
    Args:
        scene_id: 场景类型
        confidence: 置信度 [0, 1]
        
    Returns:
        推荐的力矩缩放因子 [0, 1]
        
    Note:
        后续可以：
        1. 基于用户个性化数据调整基准值
        2. 使用学习模型替代规则
        3. 结合EMG等传感器数据动态调整
    """
    # 场景基准力矩缩放因子
    base_map: Dict[SceneID, float] = {
        SceneID.LEVEL: 0.5,       # 平地：中等助力
        SceneID.STAIR_UP: 0.9,    # 上楼：高助力
        SceneID.STAIR_DOWN: 0.7,  # 下楼：较高助力  
        SceneID.OTHER: 0.3,       # 其他：低助力（保守）
    }
    
    # 获取基准值
    base = base_map.get(scene_id, 0.5)

    # 置信度裁剪到合法范围
    c = max(0.0, min(float(confidence), 1.0))

    # 中性点（安全保守值）
    neutral = 0.5

    # 置信度加权：高置信度 -> 接近base，低置信度 -> 接近neutral
    # scale = neutral * (1 - c) + base * c
    scale = neutral + (base - neutral) * c

    # 最终裁剪到[0, 1]
    return max(0.0, min(scale, 1.0))


def recommend_torque_scale_personalized(
    scene_id: SceneID,
    confidence: float,
    user_profile: Dict[str, float]
) -> float:
    """
    个性化力矩策略（扩展版）
    
    Args:
        scene_id: 场景类型
        confidence: 置信度
        user_profile: 用户个性化参数，例如：
            {
                "strength_factor": 0.8,  # 力量因子 [0, 1]
                "fatigue_level": 0.3,     # 疲劳度 [0, 1]
                "preference": 0.7,        # 助力偏好 [0, 1]
            }
            
    Returns:
        个性化力矩缩放因子
        
    Note:
        这是一个占位符实现，实际使用时需要：
        1. 收集用户标定数据
        2. 训练个性化模型
        3. 实时更新用户状态
    """
    # 先获取基础推荐
    base_scale = recommend_torque_scale(scene_id, confidence)
    
    # 应用个性化调整
    strength_factor = user_profile.get("strength_factor", 1.0)
    fatigue_level = user_profile.get("fatigue_level", 0.0)
    preference = user_profile.get("preference", 1.0)
    
    # 简单调整逻辑：
    # - 力量较弱或疲劳时增加助力
    # - 根据用户偏好调整
    adjustment = 1.0 + (1.0 - strength_factor) * 0.2 + fatigue_level * 0.3
    adjustment *= preference
    
    personalized_scale = base_scale * adjustment
    
    # 裁剪到合法范围
    return max(0.0, min(personalized_scale, 1.0))


def compute_adaptive_scale(
    current_scale: float,
    target_scale: float,
    smoothing_factor: float = 0.3
) -> float:
    """
    平滑过渡到目标力矩缩放因子
    避免力矩突变导致不适
    
    Args:
        current_scale: 当前力矩缩放因子
        target_scale: 目标力矩缩放因子
        smoothing_factor: 平滑系数 [0, 1]，越大变化越快
        
    Returns:
        平滑后的力矩缩放因子
    """
    # 指数平滑
    new_scale = current_scale + smoothing_factor * (target_scale - current_scale)
    return max(0.0, min(new_scale, 1.0))
