#!/usr/bin/env python3
# runtime/main_controller.py
"""
主控制器程序
完整系统的入口，整合视觉、传感器和控制
"""
from __future__ import annotations

import argparse
import signal
import sys
import time
from pathlib import Path
from typing import Optional

import yaml

# 添加项目根目录到路径
sys.path.insert(0, str(Path(__file__).parent.parent))

from models.scene_engine_qwen import SceneEngineQwenLocal
from runtime.shared_state import SharedState
from runtime.vision_node import VisionNode
# from runtime.controller_node import ControllerNode  # 后续实现
# from hardware.imu_driver import ImuDriver  # 后续实现


def load_config(config_path: str) -> dict:
    """
    加载YAML配置文件
    
    Args:
        config_path: 配置文件路径
        
    Returns:
        配置字典
    """
    with open(config_path, 'r', encoding='utf-8') as f:
        config = yaml.safe_load(f)
    return config


def parse_args() -> argparse.Namespace:
    """解析命令行参数"""
    parser = argparse.ArgumentParser(
        description="Main Controller: Full ankle exoskeleton control system",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    parser.add_argument(
        "--config",
        type=str,
        default="config/system.yaml",
        help="Path to system configuration file",
    )
    parser.add_argument(
        "--vision-only",
        action="store_true",
        help="Run vision module only (no control)",
    )
    parser.add_argument(
        "--no-debug-window",
        action="store_true",
        help="Disable OpenCV debug window",
    )
    return parser.parse_args()


class MainController:
    """
    主控制器类
    负责初始化和管理所有子系统
    """

    def __init__(self, config: dict):
        """
        初始化主控制器
        
        Args:
            config: 系统配置字典
        """
        self.config = config
        self.shared_state = SharedState()
        
        # 子系统（后续初始化）
        self.scene_engine: Optional[SceneEngineQwenLocal] = None
        self.vision_node: Optional[VisionNode] = None
        # self.controller_node: Optional[ControllerNode] = None
        # self.imu_driver: Optional[ImuDriver] = None
        
        self._running = False

    def initialize(self, vision_only: bool = False, debug_window: bool = True):
        """
        初始化所有子系统
        
        Args:
            vision_only: 仅运行视觉模块
            debug_window: 是否显示调试窗口
        """
        print("=" * 60)
        print("Initializing Main Controller")
        print("=" * 60)

        # 1. 初始化场景引擎
        print("\n[1/N] Loading scene engine...")
        model_config = self.config.get("model", {})
        self.scene_engine = SceneEngineQwenLocal(
            model_path=model_config.get("qwen_path"),
            device=model_config.get("device", "cuda"),
        )

        # 2. 初始化视觉节点
        print("\n[2/N] Initializing vision node...")
        vision_config = self.config.get("vision", {})
        self.vision_node = VisionNode(
            shared_state=self.shared_state,
            scene_engine=self.scene_engine,
            camera_id=vision_config.get("camera_id", 0),
            target_fps=vision_config.get("fps", 5.0),
            display_debug=debug_window,
            crop_ratio=vision_config.get("crop_ratio", 0.3),
        )

        if not vision_only:
            # 3. 初始化传感器驱动（后续实现）
            print("\n[3/N] Initializing sensor drivers...")
            print("  [TODO] IMU driver")
            print("  [TODO] Force sensor driver")
            print("  [TODO] EMG driver")

            # 4. 初始化控制节点（后续实现）
            print("\n[4/N] Initializing controller node...")
            print("  [TODO] Controller node")

        print("\n" + "=" * 60)
        print("Initialization completed")
        print("=" * 60)

    def start(self, vision_only: bool = False):
        """
        启动系统
        
        Args:
            vision_only: 仅运行视觉模块
        """
        print("\nStarting system...")
        
        # 启动视觉节点
        if self.vision_node is not None:
            self.vision_node.start()
        
        if not vision_only:
            # 启动控制节点（后续实现）
            print("  [TODO] Start controller node")
        
        self._running = True
        print("System started successfully.\n")

    def stop(self):
        """停止系统"""
        if not self._running:
            return
        
        print("\n" + "=" * 60)
        print("Stopping system...")
        print("=" * 60)
        
        self._running = False
        
        # 停止各个模块
        if self.vision_node is not None:
            self.vision_node.stop()
        
        # 停止控制节点（后续实现）
        # if self.controller_node is not None:
        #     self.controller_node.stop()
        
        # 释放场景引擎
        if self.scene_engine is not None:
            self.scene_engine.close()
        
        print("System stopped.")

    def run_main_loop(self):
        """
        主循环
        定期打印系统状态
        """
        print("=" * 60)
        print("System is running. Press Ctrl+C to stop.")
        print("=" * 60 + "\n")

        last_print_time = time.time()
        print_interval = 0.5

        try:
            while self._running:
                now = time.time()
                
                # 定期打印状态
                if now - last_print_time >= print_interval:
                    self._print_status()
                    last_print_time = now
                
                time.sleep(0.05)

        except KeyboardInterrupt:
            print("\n[Signal] KeyboardInterrupt received")

    def _print_status(self):
        """打印系统状态"""
        decision = self.shared_state.get_scene()
        
        if decision is not None:
            vision_stats = self.vision_node.get_stats() if self.vision_node else {}
            status = (
                f"[Status] Scene: {decision.scene_id.value:12s} | "
                f"Conf: {decision.confidence:4.2f} | "
                f"Torque: {decision.torque_scale:4.2f} | "
                f"Frames: {vision_stats.get('frame_count', 0):4d}"
            )
            print(status, end="\r", flush=True)
        else:
            print("[Status] Waiting for vision data...", end="\r", flush=True)


def main() -> None:
    """主函数"""
    args = parse_args()

    # 加载配置
    try:
        config = load_config(args.config)
    except FileNotFoundError:
        print(f"Error: Configuration file not found: {args.config}")
        print("Please create a configuration file or use --config to specify path.")
        sys.exit(1)
    except Exception as e:
        print(f"Error: Failed to load configuration: {e}")
        sys.exit(1)

    # 创建主控制器
    controller = MainController(config)

    # 设置信号处理
    def handle_sigint(sig, frame):
        print("\n[Signal] Received interrupt signal")
        controller.stop()
        sys.exit(0)

    signal.signal(signal.SIGINT, handle_sigint)

    # 初始化系统
    try:
        controller.initialize(
            vision_only=args.vision_only,
            debug_window=not args.no_debug_window,
        )
    except Exception as e:
        print(f"Error: Initialization failed: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

    # 启动系统
    try:
        controller.start(vision_only=args.vision_only)
    except Exception as e:
        print(f"Error: Failed to start system: {e}")
        controller.stop()
        sys.exit(1)

    # 运行主循环
    try:
        controller.run_main_loop()
    finally:
        controller.stop()
        print("\nMain controller exited.")


if __name__ == "__main__":
    main()
