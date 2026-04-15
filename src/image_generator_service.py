"""
图片生成服务抽象层
支持多种图片生成服务（MiniMax, NanoBanana, 等）
"""

import os
import json
import base64
import requests
import io
from abc import ABC, abstractmethod
from pathlib import Path
from PIL import Image
from typing import Optional


# ============ 抽象基类 ============
class ImageGeneratorBase(ABC):
    """图片生成服务抽象基类"""

    def __init__(self, api_key: str = None):
        self.api_key = api_key

    @abstractmethod
    def generate_image(self, prompt: str, aspect_ratio: str = "3:4") -> Image.Image:
        """
        生成图片

        Args:
            prompt: 文本描述
            aspect_ratio: 宽高比

        Returns:
            PIL Image 对象
        """
        pass

    @abstractmethod
    def get_supported_ratios(self) -> list[str]:
        """返回支持的宽高比列表"""
        pass

    @abstractmethod
    def get_service_name(self) -> str:
        """返回服务名称"""
        pass


# ============ MiniMax 实现 ============
class MiniMaxImageGenerator(ImageGeneratorBase):
    """MiniMax 图片生成服务"""

    SUPPORTED_RATIOS = ["1:1", "16:9", "4:3", "3:2", "2:3", "3:4", "9:16", "21:9"]

    def __init__(self, api_key: str = None):
        super().__init__(api_key or os.environ.get("ANTHROPIC_API_KEY"))
        self.api_url = "https://api.minimaxi.com/v1/image_generation"

    def generate_image(self, prompt: str, aspect_ratio: str = "3:4") -> Image.Image:
        """使用 MiniMax API 生成图片"""
        if aspect_ratio not in self.SUPPORTED_RATIOS:
            raise ValueError(f"Unsupported aspect ratio: {aspect_ratio}. Supported: {self.SUPPORTED_RATIOS}")

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }

        payload = {
            "model": "image-01",
            "prompt": prompt,
            "aspect_ratio": aspect_ratio,
            "response_format": "base64",
        }

        print(f"[INFO] Calling MiniMax API...")

        response = requests.post(self.api_url, headers=headers, json=payload, timeout=120)
        response.raise_for_status()

        result = response.json()

        # 解析响应
        if result and "data" in result and result["data"] and "image_base64" in result["data"]:
            image_base64_list = result["data"]["image_base64"]
            if not image_base64_list:
                raise ValueError("No image data in response")

            image_base64 = image_base64_list[0]
            image_data = base64.b64decode(image_base64)
            image = Image.open(io.BytesIO(image_data))

            print(f"[OK] Image generated: {image.size}")
            return image
        else:
            raise ValueError(f"Unexpected API response: {result}")

    def get_supported_ratios(self) -> list[str]:
        return self.SUPPORTED_RATIOS

    def get_service_name(self) -> str:
        return "MiniMax"


# ============ NanoBanana 实现（占位）============
class NanoBananaImageGenerator(ImageGeneratorBase):
    """NanoBanana 图片生成服务（Xais AI 中转）"""

    # Xais AI 支持的长宽比
    SUPPORTED_RATIOS = ["1:1", "16:9", "9:16", "3:2", "2:3", "4:3", "3:4", "21:9", "4:5", "5:4"]

    def __init__(self, api_key: str = None):
        super().__init__(api_key or os.environ.get("NANOBANANA_API_KEY"))
        self.api_url = "https://sg2.dchai.cn/v1/chat/completions"
        # 默认使用 2K Pro 模型（T0速度，0.15元/次）
        self.model = "Nano_Banana_Pro_2K_0"
        # 创建 session 禁用代理
        self.session = requests.Session()
        self.session.trust_env = False

    def generate_image(self, prompt: str, aspect_ratio: str = "4:5") -> Image.Image:
        """使用 Xais AI (Nano Banana) 生成图片"""
        if aspect_ratio not in self.SUPPORTED_RATIOS:
            raise ValueError(f"Unsupported aspect ratio: {aspect_ratio}. Supported: {self.SUPPORTED_RATIOS}")

        # 在 prompt 中添加长宽比要求（根据文档要求）
        full_prompt = f"{prompt}\n图片长宽比:{aspect_ratio}"

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }

        payload = {
            "model": self.model,
            "messages": [
                {
                    "role": "user",
                    "content": full_prompt
                }
            ]
        }

        print(f"[INFO] Calling Xais AI (Nano Banana)...")
        print(f"[INFO] Model: {self.model}")
        print(f"[INFO] Aspect ratio: {aspect_ratio}")
        print(f"[DEBUG] API URL: {self.api_url}")
        print(f"[DEBUG] Prompt length: {len(full_prompt)} chars")

        # 添加重试机制（最多重试 2 次）
        max_retries = 2
        retry_delay = 5  # 秒

        for attempt in range(max_retries + 1):
            try:
                print(f"[INFO] Attempt {attempt + 1}/{max_retries + 1}")

                response = self.session.post(
                    self.api_url,
                    headers=headers,
                    json=payload,
                    timeout=300  # 5 分钟超时
                )
                response.raise_for_status()

                result = response.json()

                # 解析响应
                if "choices" in result and len(result["choices"]) > 0:
                    content = result["choices"][0]["message"]["content"]

                    # 从 Markdown 格式中提取图片 URL
                    # 格式: ![任意文本](https://...url...)
                    import re
                    urls = re.findall(r'!\[[^\]]*\]\((https://[^\)]+)\)', content)

                    if not urls:
                        raise ValueError(f"No image URLs found in response: {content[:200]}")

                    # 显示所有生成的图片 URL
                    print(f"[INFO] Found {len(urls)} images:")
                    for i, url in enumerate(urls, 1):
                        print(f"  {i}. {url[:80]}...")

                    # 取第一张图片
                    image_url = urls[0]
                    print(f"[INFO] Using first image")
                    print(f"[INFO] Downloading image from: {image_url[:80]}...")

                    # 下载图片
                    img_response = self.session.get(image_url, timeout=60)
                    img_response.raise_for_status()

                    image = Image.open(io.BytesIO(img_response.content))
                    print(f"[OK] Image generated: {image.size}")
                    return image
                else:
                    raise ValueError(f"Unexpected API response: {result}")

            except requests.exceptions.HTTPError as e:
                if attempt < max_retries:
                    print(f"[WARN] Request failed (attempt {attempt + 1}): {e}")
                    print(f"[INFO] Retrying in {retry_delay} seconds...")
                    import time
                    time.sleep(retry_delay)
                else:
                    print(f"[ERROR] All retry attempts failed")
                    raise
            except Exception as e:
                if attempt < max_retries:
                    print(f"[WARN] Error occurred (attempt {attempt + 1}): {e}")
                    print(f"[INFO] Retrying in {retry_delay} seconds...")
                    import time
                    time.sleep(retry_delay)
                else:
                    print(f"[ERROR] All retry attempts failed")
                    raise

    def get_supported_ratios(self) -> list[str]:
        return self.SUPPORTED_RATIOS

    def get_service_name(self) -> str:
        return "NanoBanana (Xais AI)"


# ============ 工厂函数 ============
def create_image_generator(service: str = "nanobanana", api_key: str = None) -> ImageGeneratorBase:
    """
    创建图片生成器实例

    Args:
        service: 服务名称 ("minimax" | "nanobanana")
        api_key: API key（可选）

    Returns:
        ImageGeneratorBase 实例
    """
    service = service.lower()

    if service == "minimax":
        return MiniMaxImageGenerator(api_key)
    elif service == "nanobanana":
        return NanoBananaImageGenerator(api_key)
    else:
        raise ValueError(f"Unknown service: {service}. Supported: minimax, nanobanana")


# ============ 便捷函数 ============
def generate_image_with_service(
    prompt: str,
    service: str = "nanobanana",
    aspect_ratio: str = "3:4",
    api_key: str = None
) -> Image.Image:
    """
    使用指定服务生成图片

    Args:
        prompt: 文本描述
        service: 服务名称
        aspect_ratio: 宽高比
        api_key: API key

    Returns:
        PIL Image 对象
    """
    generator = create_image_generator(service, api_key)
    return generator.generate_image(prompt, aspect_ratio)


if __name__ == "__main__":
    # 测试
    print("Image Generator Service Layer")
    print("\nSupported services:")
    print("  - minimax")
    print("  - nanobanana (coming soon)")

    # 测试 MiniMax
    try:
        generator = create_image_generator("minimax")
        print(f"\n✅ {generator.get_service_name()} initialized")
        print(f"   Supported ratios: {generator.get_supported_ratios()}")
    except Exception as e:
        print(f"\n❌ Failed to initialize: {e}")
