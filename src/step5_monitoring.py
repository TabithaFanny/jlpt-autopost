"""
US-013: Telegram 告警
US-014: 每日报告生成
"""

import json
import os
import requests
from datetime import datetime
from pathlib import Path
from typing import Optional


# ============ US-013: Telegram 告警 ============
class TelegramAlerter:
    """Telegram 告警器"""

    def __init__(self, bot_token: str = None, chat_id: str = None):
        self.bot_token = bot_token or os.environ.get("TELEGRAM_BOT_TOKEN")
        self.chat_id = chat_id or os.environ.get("TELEGRAM_CHAT_ID")
        self.api_url = f"https://api.telegram.org/bot{self.bot_token}" if self.bot_token else None

    def send_message(self, text: str, parse_mode: str = "Markdown") -> bool:
        """发送消息"""
        if not self.api_url:
            print(f"[WARN] Telegram not configured, skipping: {text[:50]}...")
            return False

        try:
            response = requests.post(
                f"{self.api_url}/sendMessage",
                json={
                    "chat_id": self.chat_id,
                    "text": text,
                    "parse_mode": parse_mode,
                },
                timeout=10
            )
            result = response.json()
            if result.get("ok"):
                print(f"[OK] Telegram message sent")
                return True
            else:
                print(f"[FAIL] Telegram error: {result}")
                return False
        except Exception as e:
            print(f"[FAIL] Telegram send failed: {e}")
            return False

    def send_alert(self, level: str, title: str, details: str, suggestions: list[str] = None) -> bool:
        """
        发送告警

        Args:
            level: P0 / P1 / P2
            title: 告警标题
            details: 详细描述
            suggestions: 建议列表
        """
        level_emoji = {"P0": "🚨", "P1": "⚠️", "P2": "📊"}

        emoji = level_emoji.get(level, "📢")
        date = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        message = f"""{emoji} *JLPT AutoPost - {level} Alert*

*Time:* {date}
*Title:* {title}

*Details:*
{details}
"""

        if suggestions:
            message += "\n*Suggestions:*\n"
            for i, s in enumerate(suggestions, 1):
                message += f"  {i}. {s}\n"

        return self.send_message(message)


class AlertManager:
    """告警管理器（P0/P1/P2 三级响应）"""

    def __init__(self):
        self.alerter = TelegramAlerter()
        self.p0_triggered = False
        self.p1_triggered_today = set()

    def check_p0(self, consecutive_failures: int, failure_threshold: int = 3) -> bool:
        """
        P0: 连续多次全失败 → 立即告警

        Args:
            consecutive_failures: 连续失败次数
            failure_threshold: 触发阈值（默认 3）
        """
        if consecutive_failures >= failure_threshold and not self.p0_triggered:
            self.alerter.send_alert(
                level="P0",
                title="连续发布失败",
                details=f"连续 {consecutive_failures} 次发布全部失败，请立即检查系统！",
                suggestions=[
                    "检查 OpenClaw 连接状态",
                    "检查网络和代理",
                    "检查账号状态"
                ]
            )
            self.p0_triggered = True
            return True
        return False

    def check_p1(self, error: str, profile: str) -> bool:
        """
        P1: 单次重试失败 → 当日告警

        Args:
            error: 错误信息
            profile: 出错的 Profile
        """
        if profile not in self.p1_triggered_today:
            self.alerter.send_alert(
                level="P1",
                title=f"Profile {profile} 重试后仍失败",
                details=f"错误: {error}\nProfile: {profile}",
                suggestions=[
                    "检查该 Profile 的登录状态",
                    "检查是否被平台限流"
                ]
            )
            self.p1_triggered_today.add(profile)
            return True
        return False

    def check_p2(self, success_rate: float, threshold: float = 0.90) -> bool:
        """
        P2: 成功率低于阈值 → 报告中标记

        Args:
            success_rate: 成功率 (0-1)
            threshold: 阈值（默认 0.90 = 90%）
        """
        if success_rate < threshold:
            self.alerter.send_alert(
                level="P2",
                title="成功率低于目标",
                details=f"当前成功率: {success_rate*100:.1f}%\n目标: {threshold*100:.1f}%",
                suggestions=[
                    "检查失败分布的平台",
                    "考虑优化重试机制"
                ]
            )
            return True
        return False

    def reset_daily(self):
        """重置每日状态"""
        self.p0_triggered = False
        self.p1_triggered_today.clear()


# ============ US-014: 每日报告生成 ============
class DailyReportGenerator:
    """每日报告生成器"""

    def __init__(self, reports_dir: str = "reports"):
        self.reports_dir = Path(reports_dir)
        self.reports_dir.mkdir(parents=True, exist_ok=True)

    def generate_report(
        self,
        date: str,
        cards_data: list[dict],
        publish_results: list[dict]
    ) -> dict:
        """
        生成每日报告

        Args:
            date: 日期字符串
            cards_data: 闪卡数据
            publish_results: 发布结果

        Returns:
            报告字典
        """
        # 统计
        total_cards = len(cards_data)
        total_publishes = len(publish_results)
        success_count = sum(1 for r in publish_results if r.get("status") == "success")
        failure_count = total_publishes - success_count
        success_rate = success_count / total_publishes if total_publishes > 0 else 0

        # 按平台统计
        platform_breakdown = {}
        for platform in ["instagram", "xiaohongshu", "video"]:
            platform_results = [r for r in publish_results if r.get("platform") == platform]
            platform_success = sum(1 for r in platform_results if r.get("status") == "success")
            platform_breakdown[platform] = {
                "total": len(platform_results),
                "success": platform_success,
                "fail": len(platform_results) - platform_success
            }

        # 失败详情
        failure_details = []
        for r in publish_results:
            if r.get("status") != "success":
                failure_details.append({
                    "profile": r.get("profile"),
                    "platform": r.get("platform"),
                    "error": r.get("error"),
                    "image": r.get("image"),
                    "timestamp": r.get("timestamp")
                })

        # 建议
        suggestions = self._generate_suggestions(publish_results, success_rate)

        report = {
            "date": date,
            "total_cards": total_cards,
            "total_publishes": total_publishes,
            "success_count": success_count,
            "failure_count": failure_count,
            "success_rate": round(success_rate, 4),
            "platform_breakdown": platform_breakdown,
            "failure_details": failure_details,
            "suggestions": suggestions,
            "generated_at": datetime.now().isoformat()
        }

        return report

    def _generate_suggestions(self, results: list[dict], success_rate: float) -> list[str]:
        """基于失败原因生成建议"""
        suggestions = []

        # 成功率建议
        if success_rate < 0.95:
            suggestions.append("考虑增加重试次数或优化发布逻辑")
        if success_rate < 0.90:
            suggestions.append("成功率较低，建议检查平台限制和账号状态")

        # 平台分布建议
        platform_issues = {}
        for r in results:
            if r.get("status") != "success":
                platform = r.get("platform", "unknown")
                platform_issues[platform] = platform_issues.get(platform, 0) + 1

        for platform, count in platform_issues.items():
            if count >= 3:
                suggestions.append(f"{platform} 失败较多，建议检查该平台的账号或网络")

        if not suggestions:
            suggestions.append("运行正常，保持当前策略")

        return suggestions

    def save_report(self, report: dict, date: str = None) -> Path:
        """保存报告"""
        date = date or datetime.now().strftime("%Y-%m-%d")
        output_path = self.reports_dir / f"{date}.json"

        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(report, f, ensure_ascii=False, indent=2)

        print(f"[OK] Report saved: {output_path}")
        return output_path

    def send_telegram_summary(self, report: dict) -> bool:
        """发送 Telegram 摘要"""
        date = report.get("date", "")
        success_rate = report.get("success_rate", 0)
        success_count = report.get("success_count", 0)
        failure_count = report.get("failure_count", 0)

        alerter = TelegramAlerter()
        message = f"""📊 *Daily JLPT AutoPost Report*

*Date:* {date}
*Success:* {success_count} ({success_rate*100:.1f}%)
*Failed:* {failure_count}

📱 *Platform Breakdown:*
"""

        for platform, stats in report.get("platform_breakdown", {}).items():
            emoji = {"instagram": "📸", "xiaohongshu": "📕", "video": "🎬"}.get(platform, "📱")
            message += f"{emoji} {platform}: {stats['success']}/{stats['total']}\n"

        suggestions = report.get("suggestions", [])
        if suggestions:
            message += "\n💡 *Suggestions:*\n"
            for s in suggestions[:3]:
                message += f"• {s}\n"

        return alerter.send_message(message)


# ============ 便捷入口 ============
def generate_report(date: str, cards_data: list[dict], results: list[dict]) -> dict:
    """US-014 便捷入口"""
    generator = DailyReportGenerator()
    report = generator.generate_report(date, cards_data, results)
    generator.save_report(report, date)
    return report


def send_telegram_summary(report: dict) -> bool:
    """US-013 便捷入口"""
    alerter = TelegramAlerter()
    date = report.get("date", "")
    success_rate = report.get("success_rate", 0)
    success_count = report.get("success_count", 0)
    failure_count = report.get("failure_count", 0)

    message = f"""📊 Daily JLPT Report

Date: {date}
Success: {success_count} ({success_rate*100:.1f}%)
Failed: {failure_count}
"""
    return alerter.send_message(message)


if __name__ == "__main__":
    # 测试
    test_results = [
        {"platform": "instagram", "profile": "ig_1", "status": "success"},
        {"platform": "instagram", "profile": "ig_2", "status": "failed", "error": "timeout"},
        {"platform": "xiaohongshu", "profile": "xhs_1", "status": "success"},
    ]

    test_cards = [{"word": "テスト"}]

    report = generate_report("2026-04-01", test_cards, test_results)
    print(json.dumps(report, ensure_ascii=False, indent=2))
