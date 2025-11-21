# runtime/vision_node.py
"""
视觉节点模块
负责相机采集、场景识别和状态更新
"""
from __future__ import annotations

import threading
import time
from typing import Optional

import cv2
import numpy as np

from models.scene_engine_base import SceneEngine
from models.scene_types import SceneDecision
from .shared_state import SharedState


class VisionNode:
    """
    视觉处理节点
    
    职责：
    1. 以指定频率从摄像头采集图像
    2. 预处理图像（裁剪、缩放等）
    3. 调用场景引擎进行识别
    4. 更新共享状态
    5. 可选显示调试窗口
    """

    def __init__(
        self,
        shared_state: SharedState,
        scene_engine: SceneEngine,
        camera_id: int = 0,
        target_fps: float = 5.0,
        display_debug: bool = False,
        crop_ratio: float = 0.3,
        resize_shape: tuple = (640, 480),
    ):
        """
        初始化视觉节点
        
        Args:
            shared_state: 共享状态对象
            scene_engine: 场景识别引擎
            camera_id: 摄像头ID
            target_fps: 目标帧率
            display_debug: 是否显示调试窗口
            crop_ratio: 裁剪比例（裁掉上部分比例）
            resize_shape: 缩放后的尺寸 (width, height)
        """
        self.shared_state = shared_state
        self.engine = scene_engine
        self.camera_id = camera_id
        self.target_fps = target_fps
        self.display_debug = display_debug
        self.crop_ratio = crop_ratio
        self.resize_shape = resize_shape

        self._cap: Optional[cv2.VideoCapture] = None
        self._thread: Optional[threading.Thread] = None
        self._running: bool = False
        self._frame_count: int = 0
        self._error_count: int = 0

    def start(self) -> None:
        """
        启动视觉节点
        打开摄像头并启动后台线程
        
        Raises:
            RuntimeError: 如果无法打开摄像头
        """
        self._cap = cv2.VideoCapture(self.camera_id)
        if not self._cap.isOpened():
            raise RuntimeError(f"Cannot open camera {self.camera_id}")

        # 设置摄像头属性（可选）
        self._cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
        self._cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)

        self._running = True
        self._thread = threading.Thread(target=self._loop, daemon=True, name="VisionNode")
        self._thread.start()
        print(f"[VisionNode] Started (camera={self.camera_id}, fps={self.target_fps})")

    def stop(self) -> None:
        """
        停止视觉节点
        停止线程并释放资源
        """
        print("[VisionNode] Stopping...")
        self._running = False
        
        if self._thread is not None:
            self._thread.join(timeout=2.0)
            if self._thread.is_alive():
                print("[VisionNode] Warning: Thread did not stop gracefully")
        
        if self._cap is not None:
            self._cap.release()
        
        if self.display_debug:
            cv2.destroyAllWindows()
        
        print(f"[VisionNode] Stopped (frames processed: {self._frame_count}, errors: {self._error_count})")

    def _loop(self) -> None:
        """
        主循环：采集图像 -> 识别 -> 更新状态
        """
        interval = 1.0 / self.target_fps
        next_time = time.time()

        while self._running:
            now = time.time()
            
            # 等待到下一帧时间
            if now < next_time:
                sleep_time = max(0.0, next_time - now)
                time.sleep(sleep_time)
                continue
            
            next_time = now + interval

            # 读取一帧
            ret, frame_bgr = self._cap.read()
            if not ret:
                self._error_count += 1
                if self._error_count % 10 == 0:
                    print(f"[VisionNode] Warning: Failed to read frame (errors: {self._error_count})")
                continue

            # 预处理
            frame_bgr = self._preprocess_frame(frame_bgr)

            # 场景识别
            try:
                decision = self.engine.predict(frame_bgr)
                self._frame_count += 1
            except Exception as e:
                self._error_count += 1
                print(f"[VisionNode] Scene engine error: {e}")
                continue

            # 更新共享状态
            self.shared_state.update_scene(decision)

            # 调试显示
            if self.display_debug:
                self._show_debug(frame_bgr, decision)

    def _preprocess_frame(self, frame_bgr: np.ndarray) -> np.ndarray:
        """
        预处理图像
        
        Args:
            frame_bgr: 原始BGR图像
            
        Returns:
            预处理后的图像
            
        Note:
            处理步骤：
            1. 裁剪上部分（保留地面/楼梯区域）
            2. 缩放到固定尺寸
        """
        h, w = frame_bgr.shape[:2]
        
        # 裁掉上半部分，只保留地面/楼梯区域
        crop_start = int(h * self.crop_ratio)
        crop = frame_bgr[crop_start:, :]
        
        # 缩放到固定尺寸
        resized = cv2.resize(crop, self.resize_shape)
        
        return resized

    def _show_debug(self, frame_bgr: np.ndarray, decision: SceneDecision) -> None:
        """
        显示调试窗口
        
        Args:
            frame_bgr: 预处理后的图像
            decision: 场景决策
        """
        disp = frame_bgr.copy()
        
        # 添加文本信息
        text_lines = [
            f"Scene: {decision.scene_id.value}",
            f"Confidence: {decision.confidence:.2f}",
            f"Torque Scale: {decision.torque_scale:.2f}",
            f"Frame: {self._frame_count}",
        ]
        
        y_offset = 30
        for line in text_lines:
            cv2.putText(
                disp,
                line,
                (10, y_offset),
                fontFace=cv2.FONT_HERSHEY_SIMPLEX,
                fontScale=0.7,
                color=(0, 255, 0),
                thickness=2,
            )
            y_offset += 35

        # 显示窗口
        cv2.imshow("VisionNode Debug", disp)
        key = cv2.waitKey(1)
        
        # 按 'q' 键退出
        if key == ord('q'):
            print("[VisionNode] User requested stop via 'q' key")
            self._running = False

    def get_stats(self) -> dict:
        """
        获取统计信息
        
        Returns:
            包含帧数、错误数等信息的字典
        """
        return {
            "frame_count": self._frame_count,
            "error_count": self._error_count,
            "is_running": self._running,
        }
