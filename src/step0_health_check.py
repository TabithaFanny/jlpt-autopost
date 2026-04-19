"""
US-001: 基础设施健康检查
"""

import os
import sys
import subprocess
from pathlib import Path


class HealthChecker:
    """健康检查器"""

    def __init__(self):
        self.checks = []
        self.output_dir = Path("output")
        self.logs_dir = Path("logs")
        self.cards_dir = self.output_dir / "cards"
        self.optimized_dir = self.output_dir / "optimized"

    def run_command(self, cmd: str, timeout: int = 10) -> tuple[bool, str]:
        """执行命令并返回 (成功, 输出)"""
        try:
            result = subprocess.run(
                cmd, shell=True, capture_output=True, text=True, timeout=timeout
            )
            return result.returncode == 0, result.stdout.strip()
        except Exception as e:
            return False, str(e)

    def check_openclaw_version(self) -> bool:
        """检查 OpenClaw CLI 版本"""
        success, output = self.run_command("openclaw --version")
        if success:
            print(f"[OK] OpenClaw: {output}")
            self.checks.append({"name": "openclaw_version", "status": "PASS", "output": output})
        else:
            print(f"[FAIL] OpenClaw: {output}")
            self.checks.append({"name": "openclaw_version", "status": "FAIL", "output": output})
        return success

    def check_profiles(self) -> bool:
        """检查 Profile 列表"""
        success, output = self.run_command("openclaw profile list")
        if success:
            # 过滤空行，统计有效 Profile
            lines = [line.strip() for line in output.split("\n") if line.strip()]
            profile_count = len(lines)
            print(f"[OK] Profiles: {profile_count}")
            self.checks.append({"name": "profiles", "status": "PASS", "count": profile_count})
            return profile_count >= 9
        else:
            print(f"[WARN] Profile list failed: {output}")
            self.checks.append({"name": "profiles", "status": "WARN", "output": output})
            return True  # 警告不阻塞

    def check_connection(self) -> bool:
        """检查 OpenClaw 连接状态（重试 3 次）"""
        for attempt in range(3):
            success, output = self.run_command("openclaw status", timeout=15)
            if success:
                print(f"[OK] OpenClaw connection: OK")
                self.checks.append({"name": "connection", "status": "PASS"})
                return True

        print(f"[FAIL] OpenClaw connection failed after 3 retries")
        self.checks.append({"name": "connection", "status": "FAIL", "attempts": 3})
        return False

    def check_publish_api_compat(self) -> bool:
        """检查发布模块依赖的 OpenClaw 旧 API 是否可用（仅警告，不阻塞）。"""
        success, output = self.run_command("openclaw navigate --help")
        if success and "Usage: openclaw navigate" in output:
            print("[OK] Publish API compatibility: legacy selector commands available")
            self.checks.append({"name": "publisher_api", "status": "PASS"})
            return True

        print("[WARN] Publish API compatibility: current OpenClaw CLI lacks legacy selector commands")
        self.checks.append({"name": "publisher_api", "status": "WARN"})
        return True

    def check_directories(self) -> bool:
        """检查并创建必要目录"""
        dirs = [self.output_dir, self.logs_dir, self.cards_dir, self.optimized_dir]
        all_ok = True
        for d in dirs:
            if d.exists():
                if os.access(d, os.W_OK):
                    print(f"[OK] Directory writable: {d}")
                else:
                    print(f"[FAIL] Directory not writable: {d}")
                    all_ok = False
            else:
                try:
                    d.mkdir(parents=True, exist_ok=True)
                    print(f"[OK] Directory created: {d}")
                except Exception as e:
                    print(f"[FAIL] Cannot create directory {d}: {e}")
                    all_ok = False
        self.checks.append({"name": "directories", "status": "PASS" if all_ok else "FAIL"})
        return all_ok

    def run_all_checks(self) -> dict:
        """
        运行所有检查

        Returns:
            dict: {
                "overall_status": "PASS" | "FAIL",
                "checks": [...],
                "can_continue": bool
            }
        """
        print("=" * 50)
        print("Running Health Checks...")
        print("=" * 50)

        results = []

        # 1. OpenClaw 版本
        results.append(("openclaw_version", self.check_openclaw_version()))

        # 2. Profile 列表
        results.append(("profiles", self.check_profiles()))

        # 3. 连接状态
        results.append(("connection", self.check_connection()))

        # 4. 发布 API 兼容性（警告，不阻塞）
        results.append(("publisher_api", self.check_publish_api_compat()))

        # 5. 目录可写性
        results.append(("directories", self.check_directories()))

        print("=" * 50)

        # 判断整体状态
        critical_failures = [name for name, ok in results if not ok and name in ["openclaw_version", "connection"]]
        warnings = [name for name, ok in results if not ok and name in ["profiles", "publisher_api", "directories"]]

        if critical_failures:
            overall_status = "FAIL"
            can_continue = False
            print(f"[FATAL] Critical failures: {critical_failures}")
        else:
            overall_status = "PASS"
            can_continue = True
            print(f"[OK] All critical checks passed")

        if warnings:
            print(f"[WARN] Warnings: {warnings}")

        return {
            "overall_status": overall_status,
            "checks": self.checks,
            "can_continue": can_continue,
            "critical_failures": critical_failures,
            "warnings": warnings
        }


def run_health_check() -> dict:
    """便捷入口"""
    checker = HealthChecker()
    return checker.run_all_checks()


if __name__ == "__main__":
    result = run_health_check()
    print("\nResult:", result)

    if not result["can_continue"]:
        sys.exit(1)
    sys.exit(0)
