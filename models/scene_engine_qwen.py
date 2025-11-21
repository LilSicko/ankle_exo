# models/scene_engine_qwen.py
"""
基于Qwen2.5-Omni的场景识别引擎实现
"""
from __future__ import annotations

import json
import time
from typing import Tuple, Optional

import numpy as np
import torch
from PIL import Image

try:
    from transformers import (
        Qwen2_5OmniForConditionalGeneration,
        Qwen2_5OmniProcessor,
    )
    QWEN_AVAILABLE = True
except ImportError:
    QWEN_AVAILABLE = False
    print("[Warning] Qwen2.5-Omni not available. Install transformers with Qwen support.")

from .scene_engine_base import SceneEngine
from .scene_types import SceneID, SceneDecision
from .torque_policy import recommend_torque_scale


class SceneEngineQwenLocal(SceneEngine):
    """
    使用本地Qwen2.5-Omni模型进行场景识别
    
    工作流程：
    1. 接收BGR图像
    2. 转换为PIL Image
    3. 构造prompt并调用VLM
    4. 解析JSON输出
    5. 生成SceneDecision
    """

    def __init__(
        self,
        model_path: str,
        device: str = "cuda",
        max_new_tokens: int = 64,
        torch_dtype = torch.bfloat16,
    ):
        """
        初始化Qwen场景引擎
        
        Args:
            model_path: Qwen2.5-Omni模型路径
            device: 运行设备 ("cuda", "cpu", 或 "auto")
            max_new_tokens: 最大生成token数
            torch_dtype: 模型数据类型
        """
        if not QWEN_AVAILABLE:
            raise ImportError(
                "Qwen2.5-Omni not available. "
                "Please install: pip install transformers --break-system-packages"
            )

        self.device = device
        self.max_new_tokens = max_new_tokens

        print(f"[SceneEngineQwen] Loading model from {model_path}...")
        self.processor = Qwen2_5OmniProcessor.from_pretrained(model_path)
        self.model = Qwen2_5OmniForConditionalGeneration.from_pretrained(
            model_path,
            torch_dtype=torch_dtype,
            device_map=device,
        )
        self.model.eval()
        print(f"[SceneEngineQwen] Model loaded on {device}")

        # 系统提示词
        self.system_prompt = (
            "You are an expert perception module for an ankle exoskeleton robot. "
            "Your task is to identify the terrain type from egocentric walking scenes."
        )

        # 用户提示词 - 详细说明分类任务
        self.user_prompt = (
            "You see an egocentric walking scene captured by a wearable camera.\n"
            "Classify the CURRENT terrain into ONE of the following categories:\n\n"
            "- `level_ground`: flat indoor or outdoor ground, corridors, sidewalks\n"
            "- `stair_up`: walking upstairs or about to walk upstairs (stairs going up ahead)\n"
            "- `stair_down`: walking downstairs or about to walk downstairs (stairs going down ahead)\n"
            "- `other`: all other cases (ramps, obstacles, clutter, uneven terrain, etc.)\n\n"
            "IMPORTANT: Return ONLY a valid JSON object in this exact format:\n"
            "{\"scene_id\": \"...\", \"confidence\": 0.0}\n\n"
            "Where:\n"
            "- scene_id must be one of: level_ground, stair_up, stair_down, other\n"
            "- confidence is a number between 0.0 and 1.0\n\n"
            "Do NOT include any other text. Output ONLY the JSON."
        )

    @torch.inference_mode()
    def _run_model(self, frame_bgr: np.ndarray) -> str:
        """
        运行Qwen模型进行推理
        
        Args:
            frame_bgr: BGR格式图像
            
        Returns:
            模型生成的原始文本
        """
        # BGR -> RGB 转换
        img_rgb = frame_bgr[..., ::-1].copy()
        pil_img = Image.fromarray(img_rgb)

        # 构造消息
        messages = [
            {
                "role": "system",
                "content": [{"type": "text", "text": self.system_prompt}],
            },
            {
                "role": "user",
                "content": [
                    {"type": "image", "image": pil_img},
                    {"type": "text", "text": self.user_prompt},
                ],
            },
        ]

        # 处理输入
        inputs = self.processor(
            messages=messages,
            return_tensors="pt",
        ).to(self.device)

        # 生成输出
        output_ids = self.model.generate(
            **inputs,
            max_new_tokens=self.max_new_tokens,
            do_sample=False,
        )

        # 解码生成的token（仅新生成的部分）
        gen_ids = output_ids[:, inputs["input_ids"].shape[1]:]
        text = self.processor.batch_decode(
            gen_ids,
            skip_special_tokens=True,
        )[0]

        return text.strip()

    def _parse_output(self, text: str) -> Tuple[SceneID, float]:
        """
        从模型输出文本中解析JSON
        
        Args:
            text: 模型生成的文本
            
        Returns:
            (scene_id, confidence) 元组
        """
        # 尝试提取JSON部分
        start = text.find("{")
        end = text.rfind("}")
        if start != -1 and end != -1 and end > start:
            json_str = text[start : end + 1]
        else:
            json_str = text

        # 默认值
        scene_id = SceneID.OTHER
        conf = 0.0

        try:
            data = json.loads(json_str)
            
            # 解析scene_id
            raw_sid = str(data.get("scene_id", "")).lower().strip()
            scene_id = SceneID.from_str(raw_sid)

            # 解析confidence
            conf_val = data.get("confidence", 0.0)
            conf = float(conf_val)
            
            # 裁剪到合法范围
            conf = max(0.0, min(conf, 1.0))

        except (json.JSONDecodeError, ValueError, KeyError) as e:
            print(f"[SceneEngineQwen] Failed to parse output: {e}")
            print(f"[SceneEngineQwen] Raw text: {text[:100]}")
            # 使用默认值

        return scene_id, conf

    def predict(self, frame_bgr: np.ndarray) -> SceneDecision:
        """
        预测场景类型
        
        Args:
            frame_bgr: BGR格式图像
            
        Returns:
            场景决策结果
        """
        try:
            # 运行模型
            raw_text = self._run_model(frame_bgr)
            
            # 解析输出
            scene_id, conf = self._parse_output(raw_text)
            
            # 计算推荐力矩缩放因子
            torque_scale = recommend_torque_scale(scene_id, conf)
            
            # 返回决策
            return SceneDecision(
                scene_id=scene_id,
                confidence=conf,
                torque_scale=torque_scale,
                raw_text=raw_text,
                timestamp=time.time(),
            )
            
        except Exception as e:
            print(f"[SceneEngineQwen] Prediction error: {e}")
            # 返回默认安全决策
            return SceneDecision.default()

    def close(self):
        """释放模型资源"""
        if hasattr(self, 'model'):
            del self.model
        if hasattr(self, 'processor'):
            del self.processor
        if torch.cuda.is_available():
            torch.cuda.empty_cache()
        print("[SceneEngineQwen] Resources released")


class SceneEngineQwenRemote(SceneEngine):
    """
    使用远程API的Qwen场景引擎（占位符）
    可以用于连接云端VLM服务
    """

    def __init__(self, api_key: str, base_url: str):
        """
        初始化远程API引擎
        
        Args:
            api_key: API密钥
            base_url: API基础URL
        """
        self.api_key = api_key
        self.base_url = base_url
        raise NotImplementedError("Remote API engine not implemented yet")

    def predict(self, frame_bgr: np.ndarray) -> SceneDecision:
        """远程API预测（待实现）"""
        raise NotImplementedError
