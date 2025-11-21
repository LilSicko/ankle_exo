#!/usr/bin/env python3
# tests/test_basic.py
"""
基础功能测试脚本
"""
import sys
from pathlib import Path

# 添加项目根目录到路径
sys.path.insert(0, str(Path(__file__).parent.parent))


def test_imports():
    """测试模块导入"""
    print("Testing imports...")
    
    try:
        from models import SceneID, SceneDecision, SceneEngine
        print("  ✓ models module")
    except ImportError as e:
        print(f"  ✗ models module: {e}")
        return False
    
    try:
        from runtime import SharedState, VisionNode
        print("  ✓ runtime module")
    except ImportError as e:
        print(f"  ✗ runtime module: {e}")
        return False
    
    return True


def test_scene_types():
    """测试场景类型"""
    print("\nTesting scene types...")
    
    from models import SceneID, SceneDecision
    
    # 测试场景ID
    assert SceneID.LEVEL.value == "level_ground"
    assert SceneID.STAIR_UP.value == "stair_up"
    print("  ✓ SceneID enum")
    
    # 测试from_str
    assert SceneID.from_str("stair_up") == SceneID.STAIR_UP
    assert SceneID.from_str("upstairs") == SceneID.STAIR_UP
    assert SceneID.from_str("flat") == SceneID.LEVEL
    print("  ✓ SceneID.from_str()")
    
    # 测试SceneDecision
    decision = SceneDecision.default()
    assert decision.scene_id == SceneID.LEVEL
    assert decision.confidence == 0.0
    assert decision.torque_scale == 0.5
    print("  ✓ SceneDecision.default()")
    
    return True


def test_torque_policy():
    """测试力矩策略"""
    print("\nTesting torque policy...")
    
    from models import recommend_torque_scale, SceneID
    
    # 测试高置信度上楼
    scale = recommend_torque_scale(SceneID.STAIR_UP, 0.95)
    assert 0.85 <= scale <= 0.95, f"Expected ~0.9, got {scale}"
    print(f"  ✓ STAIR_UP (conf=0.95): {scale:.2f}")
    
    # 测试低置信度上楼
    scale = recommend_torque_scale(SceneID.STAIR_UP, 0.2)
    assert 0.5 <= scale <= 0.65, f"Expected ~0.58, got {scale}"
    print(f"  ✓ STAIR_UP (conf=0.2): {scale:.2f}")
    
    # 测试平地
    scale = recommend_torque_scale(SceneID.LEVEL, 1.0)
    assert scale == 0.5
    print(f"  ✓ LEVEL (conf=1.0): {scale:.2f}")
    
    return True


def test_shared_state():
    """测试共享状态"""
    print("\nTesting shared state...")
    
    from runtime import SharedState
    from models import SceneDecision, SceneID
    import time
    
    state = SharedState()
    
    # 测试初始状态
    assert not state.has_scene()
    assert state.get_scene() is None
    print("  ✓ Initial state")
    
    # 测试更新和读取
    decision = SceneDecision(
        scene_id=SceneID.STAIR_UP,
        confidence=0.9,
        torque_scale=0.85,
        raw_text="test",
        timestamp=time.time(),
    )
    state.update_scene(decision)
    
    assert state.has_scene()
    retrieved = state.get_scene()
    assert retrieved is not None
    assert retrieved.scene_id == SceneID.STAIR_UP
    print("  ✓ Update and retrieve")
    
    # 测试清除
    state.clear()
    assert not state.has_scene()
    print("  ✓ Clear state")
    
    return True


def main():
    """运行所有测试"""
    print("=" * 60)
    print("Running Basic Tests")
    print("=" * 60)
    
    tests = [
        test_imports,
        test_scene_types,
        test_torque_policy,
        test_shared_state,
    ]
    
    results = []
    for test_func in tests:
        try:
            result = test_func()
            results.append(result)
        except Exception as e:
            print(f"\n✗ {test_func.__name__} failed: {e}")
            import traceback
            traceback.print_exc()
            results.append(False)
    
    print("\n" + "=" * 60)
    passed = sum(results)
    total = len(results)
    print(f"Results: {passed}/{total} tests passed")
    print("=" * 60)
    
    return all(results)


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
