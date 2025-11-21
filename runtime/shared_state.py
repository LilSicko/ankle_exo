# runtime/shared_state.py
"""
共享状态模块
线程安全的多线程共享数据结构
"""
from __future__ import annotations

from dataclasses import dataclass, field
from threading import Lock
from typing import Optional

from models.scene_types import SceneDecision


@dataclass
class SharedState:
    """
    多线程共享的系统状态
    
    主要用于：
    - 视觉线程更新最新场景决策
    - 控制线程读取最新场景决策
    
    使用Lock保证线程安全
    """
    _lock: Lock = field(default_factory=Lock, init=False, repr=False)
    _latest_scene: Optional[SceneDecision] = field(default=None, init=False)

    def update_scene(self, decision: SceneDecision) -> None:
        """
        更新最新场景决策（由视觉线程调用）
        
        Args:
            decision: 新的场景决策
        """
        with self._lock:
            self._latest_scene = decision

    def get_scene(self) -> Optional[SceneDecision]:
        """
        获取最新场景决策（由控制线程调用）
        
        Returns:
            最新的场景决策，如果还没有则返回None
        """
        with self._lock:
            return self._latest_scene

    def get_scene_with_default(self) -> SceneDecision:
        """
        获取最新场景决策，如果没有则返回默认值
        
        Returns:
            最新场景决策或默认决策
        """
        scene = self.get_scene()
        if scene is None:
            return SceneDecision.default()
        return scene

    def clear(self) -> None:
        """清除状态"""
        with self._lock:
            self._latest_scene = None

    def has_scene(self) -> bool:
        """检查是否有场景决策"""
        with self._lock:
            return self._latest_scene is not None
