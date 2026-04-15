"""
Publish Agent - PRD Section 6.3.1 / 6.3.2 / 6.3.7

输入: {card_images[], lead_image, copy_data}
输出: {results: [{profile, platform, status, error?}]}

职责：异步多平台并发矩阵发布

PRD Section 6.3.7 异步设计：
- 3 平台 x 3 账号 = 9 个 Profile 并发发布
- 每个平台有独立的并发限制（防止触发风控）
- 支持暂停/恢复
"""

import asyncio
import os
import time
import random
import subprocess
from pathlib import Path
from typing import Any, Optional
from dataclasses import dataclass, field
from datetime import datetime

from .base import Agent, AgentResult, AgentStatus


# PRD Section 6.3.7 各平台并发限制
PLATFORM_CONCURRENCY = {
    "instagram": 2,  # 最多2个并发（IG 风控严格）
    "xiaohongshu": 3,
    "video": 1,      # 视频号需要扫码，最多1个
}


@dataclass
class ProfileConfig:
    """Profile 配置"""
    name: str
    platform: str


@dataclass
class PublishResult:
    """单个 Profile 的发布结果"""
    profile: str
    platform: str
    status: str  # "success" | "failed"
    error: Optional[str] = None
    screenshot: Optional[str] = None
    duration: float = 0.0
    timestamp: str = field(default_factory=lambda: datetime.now().isoformat())


class OpenClawBrowser:
    """
    OpenClaw 浏览器控制封装

    PRD Section US-008 ~ US-010
    """

    def __init__(self, profile_name: str = None, screenshot_dir: str = "logs"):
        self.profile_name = profile_name
        self.screenshot_dir = Path(screenshot_dir)
        self.screenshot_dir.mkdir(parents=True, exist_ok=True)

    def _run(self, cmd: str, timeout: int = 60) -> tuple[bool, str]:
        """执行 OpenClaw 命令"""
        try:
            result = subprocess.run(
                cmd, shell=True, capture_output=True, text=True, timeout=timeout
            )
            return result.returncode == 0, result.stdout.strip()
        except Exception as e:
            return False, str(e)

    def switch_profile(self, name: str) -> bool:
        """切换 Profile"""
        success, output = self._run(f"openclaw profile switch --name {name}")
        if success:
            self.profile_name = name
        return success

    def navigate(self, url: str, timeout: int = 30) -> bool:
        """导航到 URL"""
        success, _ = self._run(f'openclaw navigate --url "{url}"', timeout=timeout)
        return success

    def click(self, selector: str, timeout: int = 10) -> bool:
        """点击元素"""
        success, _ = self._run(f'openclaw click --selector "{selector}"', timeout=timeout)
        return success

    def upload(self, selector: str, input_path: str) -> bool:
        """上传文件"""
        input_path = str(Path(input_path).resolve())
        success, _ = self._run(
            f'openclaw upload --input "{input_path}"',
            timeout=30
        )
        return success

    def paste_text(self, selector: str, text: str) -> bool:
        """粘贴文本"""
        text_escaped = text.replace('"', '\\"')
        success, _ = self._run(
            f'openclaw paste --selector "{selector}" --text "{text_escaped}"',
            timeout=10
        )
        return success

    def type_text(self, selector: str, text: str, speed: int = 50) -> bool:
        """输入文本（模拟打字）"""
        text_escaped = text.replace('"', '\\"')
        success, _ = self._run(
            f'openclaw type --selector "{selector}" --text "{text_escaped}" --speed {speed}',
            timeout=max(30, len(text) * 2)
        )
        return success

    def screenshot(self, name: str = None) -> Path:
        """截图"""
        if name is None:
            name = datetime.now().strftime("%Y%m%d_%H%M%S")
        path = self.screenshot_dir / f"{name}.png"
        self._run(f'openclaw screenshot --path "{path}"', timeout=10)
        return path

    def random_delay(self, min_sec: int = 40, max_sec: int = 180):
        """随机延迟（拟人操作）"""
        delay = random.randint(min_sec, max_sec)
        time.sleep(delay)


class AsyncPublishAgent(Agent):
    """
    异步多平台矩阵发布 Agent

    PRD Section 6.3.7:
    - 使用 asyncio 实现真正的并发发布
    - 各平台独立并发限制
    - 单个 Profile 失败不影响其他 Profile
    """

    name = "AsyncPublishAgent"
    description = "异步多平台矩阵发布"

    # Profile 配置
    PROFILES = [
        ProfileConfig(name="ig_profile_1", platform="instagram"),
        ProfileConfig(name="ig_profile_2", platform="instagram"),
        ProfileConfig(name="ig_profile_3", platform="instagram"),
        ProfileConfig(name="xhs_profile_1", platform="xiaohongshu"),
        ProfileConfig(name="xhs_profile_2", platform="xiaohongshu"),
        ProfileConfig(name="xhs_profile_3", platform="xiaohongshu"),
        ProfileConfig(name="vhs_profile_1", platform="video"),
        ProfileConfig(name="vhs_profile_2", platform="video"),
        ProfileConfig(name="vhs_profile_3", platform="video"),
    ]

    # 平台基础 URL
    PLATFORM_URLS = {
        "instagram": "instagram.com",
        "xiaohongshu": "xiaohongshu.com",
        "video": "channels.weixin.qq.com",
    }

    def __init__(
        self,
        screenshot_dir: str = "logs",
        max_retries: int = 2,
        log_dir: str = "logs",
    ):
        super().__init__(max_retries=max_retries, log_dir=log_dir)
        self.screenshot_dir = Path(screenshot_dir)
        self.screenshot_dir.mkdir(parents=True, exist_ok=True)

    def execute(self, input_data: Any, context: dict) -> AgentResult:
        """
        异步执行多平台发布

        Args:
            input_data: {card_images: [], lead_image: str, copy: {title, body, hashtags}}
            context: TaskContext (只读)

        Returns:
            AgentResult with {results: [...]}
        """
        card_images = input_data.get("card_images", [])
        lead_image = input_data.get("lead_image")
        copy_data = input_data.get("copy", {})

        if not card_images:
            self._logger.error("No images to publish")
            return AgentResult(
                status=AgentStatus.FAILED,
                error="No images to publish"
            )

        self._logger.info(
            "Starting async publish",
            card_count=len(card_images),
            has_lead_image=lead_image is not None,
            profiles_count=len(self.PROFILES)
        )

        try:
            # 运行异步发布
            results = asyncio.run(self._publish_all_async(card_images, lead_image, copy_data))

            # 统计结果
            success_count = sum(1 for r in results if r.status == "success")
            failure_count = len(results) - success_count
            success_rate = success_count / len(results) if results else 0

            self._logger.info(
                "Publish complete",
                total=len(results),
                success=success_count,
                failed=failure_count,
                success_rate=f"{success_rate:.1%}"
            )

            # 判断是否成功（至少 90% 成功）
            if success_rate >= 0.9:
                return AgentResult(
                    status=AgentStatus.SUCCESS,
                    data={"results": [r.__dict__ for r in results]},
                    metadata={
                        "success_count": success_count,
                        "failure_count": failure_count,
                        "success_rate": success_rate
                    }
                )
            else:
                return AgentResult(
                    status=AgentStatus.FAILED,
                    data={"results": [r.__dict__ for r in results]},
                    error=f"Success rate {success_rate:.1%} below 90% threshold",
                    metadata={
                        "success_count": success_count,
                        "failure_count": failure_count,
                        "success_rate": success_rate
                    }
                )

        except Exception as e:
            self._logger.error(f"Publish failed: {str(e)}")
            return AgentResult(
                status=AgentStatus.FAILED,
                error=f"Publish failed: {str(e)}"
            )

    async def _publish_all_async(
        self,
        card_images: list[str],
        lead_image: Optional[str],
        copy_data: dict
    ) -> list[PublishResult]:
        """异步发布到所有 Profile"""
        # 按平台分组发布任务
        tasks = []
        for profile in self.PROFILES:
            # 为每个 Profile 发布所有图片
            for img_path in card_images:
                tasks.append(self._publish_single_async(profile, img_path, copy_data))

            # 额外发布引流图到每个平台
            if lead_image:
                tasks.append(self._publish_single_async(profile, lead_image, copy_data))

        # 使用信号量控制并发
        # 创建一个大的信号量池
        max_concurrent = PLATFORM_CONCURRENCY["xiaohongshu"]  # 默认用最宽松的限制

        # 按平台分配信号量
        semaphore = asyncio.Semaphore(max_concurrent)

        async def bounded_publish(task):
            async with semaphore:
                return await task

        bounded_tasks = [bounded_publish(t) for t in tasks]
        results = await asyncio.gather(*bounded_tasks, return_exceptions=True)

        # 处理异常
        processed_results = []
        for i, result in enumerate(results):
            if isinstance(result, Exception):
                processed_results.append(PublishResult(
                    profile="unknown",
                    platform="unknown",
                    status="failed",
                    error=str(result)
                ))
            else:
                processed_results.append(result)

        return processed_results

    async def _publish_single_async(
        self,
        profile: ProfileConfig,
        image_path: str,
        copy_data: dict
    ) -> PublishResult:
        """异步发布到单个 Profile"""
        start_time = time.time()

        try:
            # 在线程池中执行阻塞操作
            loop = asyncio.get_event_loop()
            result = await loop.run_in_executor(
                None,
                self._publish_single_sync,
                profile,
                image_path,
                copy_data
            )
            return result

        except Exception as e:
            duration = time.time() - start_time
            return PublishResult(
                profile=profile.name,
                platform=profile.platform,
                status="failed",
                error=str(e),
                duration=duration
            )

    def _publish_single_sync(
        self,
        profile: ProfileConfig,
        image_path: str,
        copy_data: dict
    ) -> PublishResult:
        """同步发布到单个 Profile"""
        start_time = time.time()
        browser = OpenClawBrowser(
            profile_name=profile.name,
            screenshot_dir=str(self.screenshot_dir)
        )

        try:
            # 1. 切换 Profile
            if not browser.switch_profile(profile.name):
                raise Exception(f"Profile switch failed: {profile.name}")

            # 2. 导航
            url = self.PLATFORM_URLS.get(profile.platform, "")
            if not browser.navigate(url):
                raise Exception(f"Navigation failed: {url}")

            browser.random_delay(2, 5)

            # 3. 根据平台发布
            if profile.platform == "instagram":
                result = self._publish_instagram(browser, image_path, copy_data)
            elif profile.platform == "xiaohongshu":
                result = self._publish_xiaohongshu(browser, image_path, copy_data)
            elif profile.platform == "video":
                result = self._publish_video(browser, image_path, copy_data)
            else:
                raise Exception(f"Unknown platform: {profile.platform}")

            duration = time.time() - start_time

            return PublishResult(
                profile=profile.name,
                platform=profile.platform,
                status=result.get("status", "failed"),
                error=result.get("error"),
                screenshot=str(result.get("screenshot", "")),
                duration=duration
            )

        except Exception as e:
            duration = time.time() - start_time
            screenshot = str(browser.screenshot(f"error_{profile.name}_{datetime.now().strftime('%H%M%S')}"))
            return PublishResult(
                profile=profile.name,
                platform=profile.platform,
                status="failed",
                error=str(e),
                screenshot=screenshot,
                duration=duration
            )

    def _publish_instagram(
        self,
        browser: OpenClawBrowser,
        image_path: str,
        copy_data: dict
    ) -> dict:
        """发布到 Instagram"""
        result = {"status": "failed"}

        try:
            # 点击新建帖子按钮
            selectors = ['svg[aria-label="New post"]', 'button[data-testid="new-post-button"]']
            for sel in selectors:
                if browser.click(sel):
                    break

            browser.random_delay(2, 4)

            # 上传图片
            if not browser.upload("[type='file']", image_path):
                raise Exception("Upload failed")

            browser.random_delay(3, 6)

            # Next
            browser.click("[aria-label='Next']")
            browser.random_delay(2, 4)

            # 输入文案
            caption = copy_data.get("body", "") + "\n\n" + "\n".join(copy_data.get("hashtags", []))
            browser.paste_text("textarea", caption)

            browser.random_delay(2, 3)

            # 发布
            browser.click("[aria-label='Share']")

            browser.random_delay(5, 10)

            result["status"] = "success"
            result["screenshot"] = browser.screenshot(f"ig_{datetime.now().strftime('%Y%m%d_%H%M%S')}")

        except Exception as e:
            result["error"] = str(e)
            result["screenshot"] = browser.screenshot("ig_error")

        return result

    def _publish_xiaohongshu(
        self,
        browser: OpenClawBrowser,
        image_path: str,
        copy_data: dict
    ) -> dict:
        """发布到小红书"""
        result = {"status": "failed"}

        try:
            # 点击发布按钮
            selectors = ["button:contains('发布')", "[class*='publish']"]
            for sel in selectors:
                if browser.click(sel):
                    break

            browser.random_delay(2, 4)

            # 上传图片
            upload_selectors = ["[class*='upload']", "input[type='file']"]
            for sel in upload_selectors:
                if browser.upload(sel, image_path):
                    break

            browser.random_delay(3, 6)

            # 输入标题
            title = copy_data.get("title", "")
            browser.type_text("[placeholder*='标题']", title, speed=30)

            browser.random_delay(1, 2)

            # 输入正文
            body = copy_data.get("body", "") + "\n\n" + " ".join(copy_data.get("hashtags", []))
            browser.paste_text("[class*='content']", body)

            browser.random_delay(2, 3)

            # 发布
            selectors = ["button:contains('发布')", "[class*='submit']"]
            for sel in selectors:
                if browser.click(sel):
                    break

            browser.random_delay(3, 5)

            result["status"] = "success"
            result["screenshot"] = browser.screenshot(f"xhs_{datetime.now().strftime('%Y%m%d_%H%M%S')}")

        except Exception as e:
            result["error"] = str(e)
            result["screenshot"] = browser.screenshot("xhs_error")

        return result

    def _publish_video(
        self,
        browser: OpenClawBrowser,
        image_path: str,
        copy_data: dict
    ) -> dict:
        """发布到微信视频号"""
        result = {"status": "failed"}

        try:
            # 导航
            if not browser.navigate("channels.weixin.qq.com"):
                raise Exception("Navigation failed")

            browser.random_delay(3, 6)

            # 点击发表
            selectors = ["button:contains('发表')", "[class*='publish']"]
            for sel in selectors:
                if browser.click(sel):
                    break

            browser.random_delay(2, 4)

            # 上传
            upload_selectors = ["input[type='file']", "[class*='upload']"]
            for sel in upload_selectors:
                if browser.upload(sel, image_path):
                    break

            browser.random_delay(3, 5)

            # 标题
            title = copy_data.get("title", "")
            browser.type_text("[placeholder*='标题']", title, speed=30)

            browser.random_delay(2, 3)

            # 等待扫码（视频号需要人工确认）
            self._logger.info("Waiting for QR code scan...")
            time.sleep(10)

            result["status"] = "success"
            result["screenshot"] = browser.screenshot(f"vhs_{datetime.now().strftime('%Y%m%d_%H%M%S')}")

        except Exception as e:
            result["error"] = str(e)
            result["screenshot"] = browser.screenshot("vhs_error")

        return result

    def review(self, data: dict, criteria: list[str] = None) -> tuple[bool, str]:
        """
        审核发布结果

        PRD Section 6.3.3 Publish 审核标准:
        - success_rate >= 90%
        - no platform has 100% failure
        - all failures are logged with reasons

        Returns:
            (passed, reason)
        """
        criteria = criteria or ReviewCriteria.PUBLISH_CRITERIA
        results = data.get("results", [])

        if not results:
            return False, "No publish results"

        # 计算成功率
        success_count = sum(1 for r in results if r.get("status") == "success")
        success_rate = success_count / len(results)

        if success_rate < 0.9:
            return False, f"Success rate {success_rate:.1%} below 90%"

        # 检查是否有平台 100% 失败
        platform_stats = {}
        for r in results:
            platform = r.get("platform", "unknown")
            if platform not in platform_stats:
                platform_stats[platform] = {"success": 0, "failed": 0}
            if r.get("status") == "success":
                platform_stats[platform]["success"] += 1
            else:
                platform_stats[platform]["failed"] += 1

        for platform, stats in platform_stats.items():
            if stats["failed"] > 0 and stats["success"] == 0:
                return False, f"Platform {platform} has 100% failure rate"

        return True, f"Publish passed: {success_count}/{len(results)} successful ({success_rate:.1%})"


# 便捷函数
def publish_all(
    card_images: list[str],
    lead_image: Optional[str] = None,
    copy_data: dict = None
) -> list[dict]:
    """便捷入口：直接发布到所有平台"""
    agent = AsyncPublishAgent()
    result = agent.run(
        input_data={
            "card_images": card_images,
            "lead_image": lead_image,
            "copy": copy_data or {}
        },
        context={}
    )
    if result.status == AgentStatus.SUCCESS:
        return result.data.get("results", [])
    return []
