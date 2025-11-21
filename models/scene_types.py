# models/scene_types.py
"""
场景类型定义模块
定义统一的场景类别和场景决策结果的数据结构
"""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Optional
import time


class SceneID(str, Enum):
    """场景类别枚举"""
    LEVEL = "level_ground"
    STAIR_UP = "stair_up"
    STAIR_DOWN = "stair_down"
    OTHER = "other"

    @classmethod
    def from_str(cls, s: str) -> "SceneID":
        """
        从字符串解析场景ID
        
        Args:
            s: 场景描述字符串
            
        Returns:
            对应的SceneID枚举值
        """
        s = s.lower().strip()
        if "stair_up" in s or "upstairs" in s or "stair up" in s:
            return cls.STAIR_UP
        if "stair_down" in s or "downstairs" in s or "stair down" in s:
            return cls.STAIR_DOWN
        if "level" in s or "flat" in s or "ground" in s:
            return cls.LEVEL
        return cls.OTHER


@dataclass
class SceneDecision:
    """
    场景决策结果
    包含场景类型、置信度、推荐力矩缩放因子等信息
    """
    scene_id: SceneID          # 场景类型
    confidence: float          # 置信度 [0, 1]
    torque_scale: float        # 推荐力矩缩放因子 [0, 1]
    raw_text: str              # 模型原始输出文本（调试用）
    timestamp: float           # 时间戳

    @classmethod
    def default(cls) -> "SceneDecision":
        """
        创建默认的安全决策
        当没有有效场景输出时使用
        
        Returns:
            默认的平地场景决策
        """
        return cls(
            scene_id=SceneID.LEVEL,
            confidence=0.0,
            torque_scale=0.5,
            raw_text="",
            timestamp=time.time(),
        )

    def __str__(self) -> str:
        """格式化输出"""
        return (
            f"SceneDecision(scene={self.scene_id.value}, "
            f"conf={self.confidence:.2f}, "
            f"torque={self.torque_scale:.2f})"
        )
