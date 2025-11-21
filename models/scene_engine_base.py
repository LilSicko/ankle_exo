# models/scene_engine_base.py
"""
场景引擎抽象基类
定义统一的场景识别引擎接口
"""
from __future__ import annotations

from abc import ABC, abstractmethod

import numpy as np

from .scene_types import SceneDecision


class SceneEngine(ABC):
    """
    所有视觉+场景识别模型的统一接口
    不同的实现可以是：本地CNN、本地VLM、远程API等
    """

    @abstractmethod
    def predict(self, frame_bgr: np.ndarray) -> SceneDecision:
        """
        预测场景类型
        
        Args:
            frame_bgr: BGR格式的图像帧 (OpenCV格式)
            
        Returns:
            场景决策结果
            
        Note:
            实现时需要保证线程安全，或确保在单线程中调用
        """
        raise NotImplementedError

    def close(self):
        """
        释放资源
        子类可以重写此方法来释放模型、关闭连接等
        """
        pass

    def __enter__(self):
        """上下文管理器支持"""
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """上下文管理器退出时自动清理"""
        self.close()
