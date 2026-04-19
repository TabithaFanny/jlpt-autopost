"""
US-008~US-010: 多平台发布
US-011: 多 Profile 矩阵发布
US-012: 重试机制
"""

import os
import time
import random
import subprocess
import shlex
from datetime import datetime
from pathlib import Path
from typing import Optional, TYPE_CHECKING

if TYPE_CHECKING:
    from .events import EventEmitter


def _env_flag(name: str, default: bool = False) -> bool:
    value = os.environ.get(name)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def _env_int(name: str, default: int, min_value: int = 0) -> int:
    value = os.environ.get(name)
    if value is None or value.strip() == "":
        return default
    try:
        parsed = int(value)
    except ValueError:
        return default
    return max(min_value, parsed)


# ============ OpenClaw 封装 ============
class OpenClawBrowser:
    """OpenClaw 浏览器控制封装"""
    _capabilities_cache: Optional[dict] = None

    def __init__(self, profile_name: str = None, screenshot_dir: str = "logs"):
        self.profile_name = profile_name
        self.screenshot_dir = Path(screenshot_dir)
        self.screenshot_dir.mkdir(parents=True, exist_ok=True)
        self.capabilities = self.detect_capabilities()

    @classmethod
    def detect_capabilities(cls) -> dict:
        """检测当前 OpenClaw CLI 能力并缓存结果。"""
        if cls._capabilities_cache is not None:
            return cls._capabilities_cache

        capabilities = {
            "has_profile_subcommand": False,
            "has_profile_option": False,
            "has_legacy_selector_commands": False,
        }

        try:
            root = subprocess.run(
                "openclaw --help",
                shell=True,
                capture_output=True,
                text=True,
                timeout=10,
            )
            root_help = f"{root.stdout}\n{root.stderr}"
            capabilities["has_profile_option"] = "--profile <name>" in root_help
            capabilities["has_profile_subcommand"] = "profile *" in root_help
        except Exception:
            pass

        try:
            nav_help = subprocess.run(
                "openclaw navigate --help",
                shell=True,
                capture_output=True,
                text=True,
                timeout=10,
            )
            # 旧版 selector API 会出现独立 navigate 命令用法；
            # 新版会回到总帮助页，不包含该 usage。
            text = f"{nav_help.stdout}\n{nav_help.stderr}"
            capabilities["has_legacy_selector_commands"] = "Usage: openclaw navigate" in text
        except Exception:
            pass

        cls._capabilities_cache = capabilities
        return capabilities

    def _run(self, cmd: str, timeout: int = 60) -> tuple[bool, str]:
        """执行 OpenClaw 命令"""
        try:
            # 新版 OpenClaw 没有 `profile` 子命令，需用全局 `--profile` 选项隔离状态
            if (
                self.profile_name
                and cmd.startswith("openclaw ")
                and self.capabilities.get("has_profile_option")
                and not self.capabilities.get("has_profile_subcommand")
            ):
                cmd = cmd.replace(
                    "openclaw ",
                    f"openclaw --profile {shlex.quote(self.profile_name)} ",
                    1,
                )

            result = subprocess.run(
                cmd, shell=True, capture_output=True, text=True, timeout=timeout
            )
            output = result.stdout.strip()
            if not output:
                output = result.stderr.strip()
            return result.returncode == 0, output
        except Exception as e:
            return False, str(e)

    def supports_legacy_selector_commands(self) -> bool:
        return bool(self.capabilities.get("has_legacy_selector_commands"))

    def switch_profile(self, name: str) -> bool:
        """切换 Profile"""
        self.profile_name = name
        if self.capabilities.get("has_profile_subcommand"):
            success, output = self._run(f"openclaw profile switch --name {name}")
            if success:
                print(f"[OK] Switched to profile: {name}")
            else:
                print(f"[FAIL] Profile switch failed: {output}")
            return success

        if self.capabilities.get("has_profile_option"):
            print(f"[INFO] Using --profile mode: {name}")
            return True

        print("[FAIL] Profile switch failed: neither profile subcommand nor --profile option is available")
        return False

    def navigate(self, url: str, timeout: int = 30) -> bool:
        """导航到 URL"""
        success, output = self._run(f'openclaw navigate --url "{url}"', timeout=timeout)
        if success:
            print(f"[OK] Navigated to: {url}")
        else:
            print(f"[FAIL] Navigate failed: {output}")
        return success

    def click(self, selector: str, timeout: int = 10) -> bool:
        """点击元素"""
        success, output = self._run(f'openclaw click --selector "{selector}"', timeout=timeout)
        if success:
            print(f"[OK] Clicked: {selector}")
        else:
            print(f"[WARN] Click failed: {output}")
        return success

    def type_text(self, selector: str, text: str, speed: int = 50) -> bool:
        """输入文本（模拟打字速度）"""
        # 转义特殊字符
        text_escaped = text.replace('"', '\\"')
        success, output = self._run(
            f'openclaw type --selector "{selector}" --text "{text_escaped}" --speed {speed}',
            timeout=max(30, len(text) * 2)
        )
        if success:
            print(f"[OK] Typed: {text[:30]}...")
        else:
            print(f"[WARN] Type failed: {output}")
        return success

    def paste_text(self, selector: str, text: str) -> bool:
        """粘贴文本（直接粘贴，不模拟打字）"""
        text_escaped = text.replace('"', '\\"')
        success, output = self._run(f'openclaw paste --selector "{selector}" --text "{text_escaped}"', timeout=10)
        return success

    def upload(self, selector: str, input_path: str) -> bool:
        """上传文件"""
        # 确保路径是英文
        input_path = str(Path(input_path).resolve())
        success, output = self._run(
            f'openclaw upload --input "{input_path}"',
            timeout=30
        )
        if success:
            print(f"[OK] Uploaded: {input_path}")
        else:
            print(f"[FAIL] Upload failed: {output}")
        return success

    def wait(self, selector: str, timeout: int = 5000) -> bool:
        """等待元素出现"""
        success, output = self._run(
            f'openclaw wait --selector "{selector}" --timeout {timeout}',
            timeout=timeout // 1000 + 5
        )
        return success

    def screenshot(self, name: str = None) -> Path:
        """截图"""
        if name is None:
            name = datetime.now().strftime("%Y%m%d_%H%M%S")
        path = self.screenshot_dir / f"{name}.png"
        success, output = self._run(f'openclaw screenshot --path "{path}"', timeout=10)
        if success:
            print(f"[OK] Screenshot: {path}")
        else:
            print(f"[WARN] Screenshot failed: {output}")
        return path

    def scroll(self, distance: int = 300) -> bool:
        """滚动页面"""
        success, output = self._run(f"openclaw scroll --distance {distance}", timeout=10)
        return success

    def random_delay(self, min_sec: int = 40, max_sec: int = 180):
        """随机延迟（拟人操作）"""
        delay = random.randint(min_sec, max_sec)
        print(f"[INFO] Random delay: {delay}s")
        time.sleep(delay)


# ============ 各平台发布器 ============
class InstagramPublisher:
    """Instagram 发布器"""

    BASE_URL = "instagram.com"

    def __init__(self, browser: OpenClawBrowser):
        self.browser = browser

    def publish(self, image_path: Path, caption: str, hashtags: list[str] = None) -> dict:
        """
        发布到 Instagram

        Returns:
            {"status": "success" | "failed", "error": str, "screenshot": Path}
        """
        result = {"status": "failed", "error": None, "screenshot": None}

        try:
            # 1. 导航到 Instagram
            if not self.browser.navigate(self.BASE_URL):
                result["error"] = "Navigation failed"
                result["screenshot"] = self.browser.screenshot("ig_nav_failed")
                return result

            self.browser.random_delay(2, 5)

            # 2. 点击"+"按钮（新建帖子）
            # 注意：selector 需要根据实际页面调整
            selectors_to_try = [
                'svg[aria-label="New post"]',
                'button[data-testid="new-post-button"]',
                '//div[@role="menu"]//span[text()="Post"]',
            ]
            clicked = False
            for sel in selectors_to_try:
                if self.browser.click(sel):
                    clicked = True
                    break

            if not clicked:
                result["error"] = "Could not find post button"
                return result

            self.browser.random_delay(2, 4)

            # 3. 上传图片
            if not self.browser.upload("[type='file']", str(image_path)):
                result["error"] = "Upload failed"
                result["screenshot"] = self.browser.screenshot("ig_upload_failed")
                return result

            self.browser.random_delay(3, 6)

            # 4. 点击"Next"
            next_selectors = ['button:contains("Next")', "[aria-label='Next']"]
            for sel in next_selectors:
                self.browser.click(sel)
                time.sleep(1)

            self.browser.random_delay(2, 4)

            # 5. 输入文案
            caption_text = caption + "\n\n" + "\n".join(hashtags or [])
            self.browser.paste_text("textarea", caption_text)

            self.browser.random_delay(2, 3)

            # 6. 点击"Share"
            share_selectors = ['button:contains("Share")', "[aria-label='Share']"]
            for sel in share_selectors:
                if self.browser.click(sel):
                    break

            # 7. 等待发布成功
            time.sleep(5)

            # 8. 截图确认
            result["screenshot"] = self.browser.screenshot(f"ig_{datetime.now().strftime('%Y%m%d_%H%M%S')}")
            result["status"] = "success"
            print(f"[OK] Instagram publish success")

        except Exception as e:
            result["error"] = str(e)
            result["screenshot"] = self.browser.screenshot("ig_error")

        return result


class XiaohongshuPublisher:
    """小红书发布器"""

    BASE_URL = "xiaohongshu.com"

    def __init__(self, browser: OpenClawBrowser):
        self.browser = browser

    def publish(self, image_path: Path, title: str, body: str, hashtags: list[str] = None) -> dict:
        """发布到小红书"""
        result = {"status": "failed", "error": None, "screenshot": None}

        try:
            # 1. 导航
            if not self.browser.navigate(self.BASE_URL):
                result["error"] = "Navigation failed"
                return result

            self.browser.random_delay(2, 5)

            # 2. 点击发布按钮
            publish_selectors = ["button:contains('发布')", "[class*='publish']"]
            for sel in publish_selectors:
                if self.browser.click(sel):
                    break

            self.browser.random_delay(2, 4)

            # 3. 上传图片
            # 小红书可能需要先点击上传区域
            upload_selectors = ["[class*='upload']", "[class*='image']", "input[type='file']"]
            for sel in upload_selectors:
                if self.browser.upload(sel, str(image_path)):
                    break

            self.browser.random_delay(3, 6)

            # 4. 输入标题
            title_input = "[placeholder*='标题']"
            self.browser.type_text(title_input, title, speed=30)

            self.browser.random_delay(1, 2)

            # 5. 输入正文
            body_input = "[class*='content']"
            full_body = body + "\n\n" + " ".join(hashtags or [])
            self.browser.paste_text(body_input, full_body)

            self.browser.random_delay(2, 3)

            # 6. 点击发布
            submit_selectors = ["button:contains('发布')", "[class*='submit']"]
            for sel in submit_selectors:
                if self.browser.click(sel):
                    break

            self.browser.random_delay(3, 5)

            result["screenshot"] = self.browser.screenshot(f"xhs_{datetime.now().strftime('%Y%m%d_%H%M%S')}")
            result["status"] = "success"
            print(f"[OK] Xiaohongshu publish success")

        except Exception as e:
            result["error"] = str(e)
            result["screenshot"] = self.browser.screenshot("xhs_error")

        return result


class WechatVideoPublisher:
    """微信视频号发布器"""

    BASE_URL = "channels.weixin.qq.com"

    def __init__(self, browser: OpenClawBrowser):
        self.browser = browser

    def publish(self, image_path: Path, title: str) -> dict:
        """发布到微信视频号"""
        result = {"status": "failed", "error": None, "screenshot": None}

        try:
            # 1. 导航
            if not self.browser.navigate(self.BASE_URL):
                result["error"] = "Navigation failed"
                return result

            self.browser.random_delay(3, 6)

            # 2. 点击发表按钮
            publish_selectors = ["button:contains('发表')", "[class*='publish']"]
            for sel in publish_selectors:
                if self.browser.click(sel):
                    break

            self.browser.random_delay(2, 4)

            # 3. 上传图片
            upload_selectors = ["input[type='file']", "[class*='upload']"]
            for sel in upload_selectors:
                if self.browser.upload(sel, str(image_path)):
                    break

            self.browser.random_delay(3, 5)

            # 4. 输入标题
            title_input = "[placeholder*='标题']"
            self.browser.type_text(title_input, title, speed=30)

            self.browser.random_delay(2, 3)

            # 5. 处理二维码（这个步骤通常需要人工介入或特殊处理）
            # 这里只是等待和截图
            print("[INFO] Waiting for QR code scan...")
            time.sleep(10)

            result["screenshot"] = self.browser.screenshot(f"vhs_{datetime.now().strftime('%Y%m%d_%H%M%S')}")
            result["status"] = "success"

        except Exception as e:
            result["error"] = str(e)
            result["screenshot"] = self.browser.screenshot("vhs_error")

        return result


# ============ US-011: 多 Profile 矩阵发布 ============
class MultiProfilePublisher:
    """多 Profile 矩阵发布器"""

    # Profile 配置
    PROFILES = {
        "instagram": [
            {"name": "ig_profile_1", "platform": "instagram"},
            {"name": "ig_profile_2", "platform": "instagram"},
            {"name": "ig_profile_3", "platform": "instagram"},
        ],
        "xiaohongshu": [
            {"name": "xhs_profile_1", "platform": "xiaohongshu"},
            {"name": "xhs_profile_2", "platform": "xiaohongshu"},
            {"name": "xhs_profile_3", "platform": "xiaohongshu"},
        ],
        "video": [
            {"name": "vhs_profile_1", "platform": "video"},
            {"name": "vhs_profile_2", "platform": "video"},
            {"name": "vhs_profile_3", "platform": "video"},
        ],
    }

    def __init__(self, screenshot_dir: str = "logs"):
        self.screenshot_dir = Path(screenshot_dir)
        self.screenshot_dir.mkdir(parents=True, exist_ok=True)
        self.skip_publish = _env_flag("SKIP_PUBLISH", default=False)
        self.publish_dry_run = _env_flag("PUBLISH_DRY_RUN", default=False)
        self.auto_dry_run_on_unsupported = _env_flag("PUBLISH_AUTO_DRY_RUN_ON_UNSUPPORTED", default=True)
        self.retry_delay_seconds = _env_int("PUBLISH_RETRY_DELAY_SECONDS", default=30, min_value=0)
        self.post_delay_min_seconds = _env_int("PUBLISH_POST_DELAY_MIN_SECONDS", default=40, min_value=0)
        self.post_delay_max_seconds = _env_int("PUBLISH_POST_DELAY_MAX_SECONDS", default=120, min_value=0)
        if self.post_delay_max_seconds < self.post_delay_min_seconds:
            self.post_delay_max_seconds = self.post_delay_min_seconds

        capability_probe = OpenClawBrowser(screenshot_dir=self.screenshot_dir)
        self.legacy_selector_supported = capability_probe.supports_legacy_selector_commands()
        if not self.skip_publish and not self.publish_dry_run and not self.legacy_selector_supported:
            warning = (
                "OpenClaw CLI does not support legacy selector commands "
                "(navigate/click/type with CSS selectors)."
            )
            if self.auto_dry_run_on_unsupported:
                self.publish_dry_run = True
                print(f"[WARN] {warning} Auto-fallback to PUBLISH_DRY_RUN=1")
            else:
                print(f"[WARN] {warning} Real publish will fail until publisher adapter is upgraded.")

        if self.skip_publish:
            print("[INFO] Publish mode enabled: SKIP_PUBLISH=1 (skip external publish commands)")
        elif self.publish_dry_run:
            print("[INFO] Publish mode enabled: PUBLISH_DRY_RUN=1 (simulate publish results)")

    def publish_single(
        self,
        profile: dict,
        image_path: Path,
        content: dict,
        events=None,
    ) -> dict:
        """发布到单个 Profile"""
        from .events import EventEmitter

        profile_name = profile["name"]
        platform = profile["platform"]

        # 发射事件
        if events and isinstance(events, EventEmitter):
            events.profile_start(profile_name, platform, str(image_path))

        # 本地验证模式：跳过实际发布调用，直接返回模拟成功结果
        if self.skip_publish or self.publish_dry_run:
            mode = "skip_publish" if self.skip_publish else "dry_run"
            result = {
                "status": "success",
                "error": None,
                "screenshot": None,
                "simulated": True,
                "mode": mode,
            }
            print(f"[SIM] {mode}: {platform}/{profile_name} -> {image_path.name}")
            if events and isinstance(events, EventEmitter):
                events.profile_success(profile_name, platform, "")
            return result

        browser = OpenClawBrowser(profile_name=profile_name, screenshot_dir=self.screenshot_dir)

        if not browser.supports_legacy_selector_commands():
            result = {
                "profile": profile_name,
                "platform": platform,
                "status": "failed",
                "error": "OpenClaw legacy selector commands unsupported by current CLI",
            }
            if events and isinstance(events, EventEmitter):
                events.profile_failed(profile_name, platform, result["error"])
            return result

        # 切换 Profile
        if not browser.switch_profile(profile_name):
            result = {"profile": profile_name, "platform": platform, "status": "failed", "error": "Profile switch failed"}
            if events and isinstance(events, EventEmitter):
                events.profile_failed(profile_name, platform, "Profile switch failed")
            return result

        # 根据平台发布
        if platform == "instagram":
            caption = content.get("caption", "")
            hashtags = content.get("hashtags", [])
            publisher = InstagramPublisher(browser)
            result = publisher.publish(image_path, caption, hashtags)

        elif platform == "xiaohongshu":
            title = content.get("title", "")
            body = content.get("body", "")
            hashtags = content.get("hashtags", [])
            publisher = XiaohongshuPublisher(browser)
            result = publisher.publish(image_path, title, body, hashtags)

        elif platform == "video":
            title = content.get("title", "")
            publisher = WechatVideoPublisher(browser)
            result = publisher.publish(image_path, title)

        else:
            result = {"profile": profile_name, "platform": platform, "status": "failed", "error": "Unknown platform"}

        # 发射结果事件
        if events and isinstance(events, EventEmitter):
            if result.get("status") == "success":
                events.profile_success(profile_name, platform, str(result.get("screenshot", "")))
            else:
                events.profile_failed(profile_name, platform, result.get("error", "Unknown error"))

        return result

    def publish_all(
        self,
        image_paths: list[Path],
        cards_data: list[dict],
        copy_data: dict = None,
        events=None,
    ) -> list[dict]:
        """
        发布到所有 Profile

        Args:
            image_paths: 图片路径列表
            cards_data: 闪卡数据
            copy_data: 小红书文案数据
            events: EventEmitter 实例（可选）

        Returns:
            发布结果列表
        """
        from .events import EventEmitter

        results = []
        date = datetime.now().strftime("%Y-%m-%d")

        # 准备内容
        caption = f"JLPT Daily 🌸 Learn Japanese with us!"
        hashtags = copy_data.get("hashtags", []) if copy_data else []

        for platform, profiles in self.PROFILES.items():
            # 发射平台开始事件
            if events and isinstance(events, EventEmitter):
                events.platform_start(platform, [p["name"] for p in profiles])

            for profile in profiles:
                print(f"\n{'='*50}")
                print(f"Publishing to {platform}: {profile['name']}")

                # 为每个图片发布
                for i, img_path in enumerate(image_paths):
                    card_data = cards_data[i] if i < len(cards_data) else cards_data[-1]
                    content = {
                        "title": copy_data.get("title", f"JLPT Daily {date}") if platform == "xiaohongshu" else f"JLPT {card_data.get('word', '')}",
                        "body": copy_data.get("body", "") if platform == "xiaohongshu" else "",
                        "caption": caption,
                        "hashtags": hashtags,
                    }

                    # 重试机制
                    result = None
                    for attempt in range(3):  # 最多 3 次（含初始）
                        if attempt > 0:
                            print(f"[RETRY] Attempt {attempt + 1} for {profile['name']}")
                            if events and isinstance(events, EventEmitter):
                                events.profile_retry(
                                    profile["name"],
                                    platform,
                                    attempt + 1,
                                    delay=self.retry_delay_seconds,
                                )
                            if self.retry_delay_seconds > 0:
                                time.sleep(self.retry_delay_seconds)

                        result = self.publish_single(profile, img_path, content, events)

                        if result.get("status") == "success":
                            break

                    results.append({
                        "profile": profile["name"],
                        "platform": platform,
                        "image": str(img_path),
                        "status": result.get("status", "failed"),
                        "error": result.get("error"),
                        "screenshot": str(result.get("screenshot", "")),
                        "simulated": result.get("simulated", False),
                        "mode": result.get("mode", "normal"),
                        "timestamp": datetime.now().isoformat(),
                    })

                    # 发布间隔
                    if not (self.skip_publish or self.publish_dry_run):
                        time.sleep(random.randint(self.post_delay_min_seconds, self.post_delay_max_seconds))

            # 发射平台完成事件
            if events and isinstance(events, EventEmitter):
                platform_success = sum(1 for r in results if r.get("platform") == platform and r.get("status") == "success")
                platform_failed = sum(1 for r in results if r.get("platform") == platform and r.get("status") != "success")
                events.platform_complete(platform, platform_success, platform_failed)

        return results


# ============ 便捷入口 ============
def publish_all(
    image_paths: list[Path],
    cards_data: list[dict],
    copy_data: dict = None,
    events=None,
) -> list[dict]:
    """US-011 + US-012 便捷入口"""
    publisher = MultiProfilePublisher()
    return publisher.publish_all(image_paths, cards_data, copy_data, events)


if __name__ == "__main__":
    print("Multi-platform publisher module loaded")
    print("Available function: publish_all(image_paths, cards_data, copy_data)")
