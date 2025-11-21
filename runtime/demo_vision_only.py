#!/usr/bin/env python3
# runtime/demo_vision_only.py
"""
视觉演示程序
只测试摄像头采集和场景识别功能，不涉及控制
"""
from __future__ import annotations

import argparse
import signal
import sys
import time
from pathlib import Path

# 添加项目根目录到路径
sys.path.insert(0, str(Path(__file__).parent.parent))

from models.scene_engine_qwen import SceneEngineQwenLocal
from runtime.shared_state import SharedState
from runtime.vision_node import VisionNode


def parse_args() -> argparse.Namespace:
    """解析命令行参数"""
    parser = argparse.ArgumentParser(
        description="Demo: Camera + Qwen2.5-Omni scene recognition",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    parser.add_argument(
        "--model-path",
        type=str,
        required=True,
        help="Path to local Qwen2.5-Omni model directory",
    )
    parser.add_argument(
        "--camera-id",
        type=int,
        default=0,
        help="OpenCV camera index (0 for default camera)",
    )
    parser.add_argument(
        "--fps",
        type=float,
        default=5.0,
        help="Target FPS for vision processing",
    )
    parser.add_argument(
        "--no-debug-window",
        action="store_true",
        help="Disable OpenCV debug window",
    )
    parser.add_argument(
        "--device",
        type=str,
        default="cuda",
        choices=["cuda", "cpu", "auto"],
        help="Device for model inference",
    )
    parser.add_argument(
        "--crop-ratio",
        type=float,
        default=0.3,
        help="Crop ratio for upper part of image (0.3 = remove top 30%%)",
    )
    return parser.parse_args()


def main() -> None:
    """主函数"""
    args = parse_args()

    print("=" * 60)
    print("Vision-Only Demo: Scene Recognition with Qwen2.5-Omni")
    print("=" * 60)
    print(f"Model Path: {args.model_path}")
    print(f"Camera ID: {args.camera_id}")
    print(f"Target FPS: {args.fps}")
    print(f"Device: {args.device}")
    print(f"Debug Window: {not args.no_debug_window}")
    print("=" * 60)

    # 初始化共享状态
    shared_state = SharedState()

    # 初始化场景引擎
    print("\n[1/3] Loading scene engine...")
    try:
        engine = SceneEngineQwenLocal(
            model_path=args.model_path,
            device=args.device,
        )
    except Exception as e:
        print(f"Error: Failed to load model: {e}")
        sys.exit(1)

    # 初始化视觉节点
    print("\n[2/3] Initializing vision node...")
    vision_node = VisionNode(
        shared_state=shared_state,
        scene_engine=engine,
        camera_id=args.camera_id,
        target_fps=args.fps,
        display_debug=not args.no_debug_window,
        crop_ratio=args.crop_ratio,
    )

    # 设置信号处理（Ctrl+C优雅退出）
    stop_flag = {"stop": False}

    def handle_sigint(sig, frame):
        print("\n\n[Signal] Received interrupt signal")
        stop_flag["stop"] = True

    signal.signal(signal.SIGINT, handle_sigint)

    # 启动视觉节点
    print("\n[3/3] Starting vision node...")
    try:
        vision_node.start()
    except Exception as e:
        print(f"Error: Failed to start vision node: {e}")
        engine.close()
        sys.exit(1)

    print("\n" + "=" * 60)
    print("System is running. Press Ctrl+C to stop.")
    print("=" * 60 + "\n")

    # 主循环：定期打印状态
    last_print_time = time.time()
    print_interval = 0.5  # 每0.5秒打印一次

    try:
        while not stop_flag["stop"]:
            now = time.time()
            
            # 定期打印状态
            if now - last_print_time >= print_interval:
                decision = shared_state.get_scene()
                if decision is not None:
                    # 使用 \r 实现原地更新（单行刷新）
                    status = (
                        f"[Status] Scene: {decision.scene_id.value:12s} | "
                        f"Conf: {decision.confidence:4.2f} | "
                        f"Torque Scale: {decision.torque_scale:4.2f} | "
                        f"Frames: {vision_node.get_stats()['frame_count']:4d}"
                    )
                    print(status, end="\r", flush=True)
                else:
                    print("[Status] Waiting for first frame...", end="\r", flush=True)
                
                last_print_time = now
            
            time.sleep(0.05)  # 短暂休眠，避免CPU占用过高

    except KeyboardInterrupt:
        print("\n[Signal] KeyboardInterrupt received")
    
    finally:
        # 清理资源
        print("\n\n" + "=" * 60)
        print("Shutting down...")
        print("=" * 60)
        
        vision_node.stop()
        engine.close()
        
        # 打印最终统计
        stats = vision_node.get_stats()
        print(f"\nFinal Statistics:")
        print(f"  Total Frames Processed: {stats['frame_count']}")
        print(f"  Total Errors: {stats['error_count']}")
        
        if stats['frame_count'] > 0:
            error_rate = stats['error_count'] / stats['frame_count'] * 100
            print(f"  Error Rate: {error_rate:.2f}%")
        
        print("\nDemo completed successfully.")


if __name__ == "__main__":
    main()
