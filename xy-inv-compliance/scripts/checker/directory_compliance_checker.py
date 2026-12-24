import os
import re
from datetime import datetime
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent.parent.parent

ALLOWED_SUB_SKILL_PREFIX = "xy-"

FORBIDDEN_ROOT_DIRS = {
    "push_queue", "common", "reports", "data", "logs", "config", "deprecated",
    "modules", "scripts", "web", "backflow"
}

FORBIDDEN_SUB_SKILL_FILES = "xy_inv_"

CORRECT_PUSH_QUEUE_PATH = "data/openclaw/_push/queue"


class DirectoryComplianceChecker:
    def __init__(self):
        self.violations = []
        self.warnings = []
        self.passed = []

    def add_violation(self, category, message, path=None):
        self.violations.append({
            "category": category,
            "message": message,
            "path": str(path) if path else None,
            "timestamp": datetime.now().isoformat()
        })

    def add_warning(self, category, message, path=None):
        self.warnings.append({
            "category": category,
            "message": message,
            "path": str(path) if path else None,
            "timestamp": datetime.now().isoformat()
        })

    def add_pass(self, category, message):
        self.passed.append({
            "category": category,
            "message": message,
            "timestamp": datetime.now().isoformat()
        })

    def check_root_directory(self):
        for item in PROJECT_ROOT.iterdir():
            if item.name.startswith('.'):
                continue
            if item.name in ["back-20260614", "skills"]:
                continue
            if item.is_dir() and item.name in FORBIDDEN_ROOT_DIRS:
                self.add_violation("ROOT_DIR_VIOLATION",
                                  f"根目录禁止存在 {item.name}/ 目录，应迁移到对应子技能",
                                  item)

    def check_skills_directory(self):
        skills_dir = PROJECT_ROOT / "skills"
        if not skills_dir.exists():
            self.add_violation("SKILLS_DIR_MISSING", "skills/ 目录不存在")
            return

        for item in skills_dir.iterdir():
            if item.name.startswith('.') or item.name == "__pycache__":
                continue

            if item.is_file():
                if item.name.startswith(FORBIDDEN_SUB_SKILL_FILES):
                    self.add_violation("SUB_SKILL_FILE_VIOLATION",
                                      f"禁止存在 {item.name} 文件，应删除（误操作产物）",
                                      item)
                elif item.name == "__init__.py":
                    self.add_pass("INIT_FILE_OK",
                                  "skills/__init__.py 是全局查找器，自动映射xy_inv_xxx到xy-inv-xxx")
                continue

            if item.is_dir():
                if not item.name.startswith(ALLOWED_SUB_SKILL_PREFIX):
                    self.add_violation("SUB_SKILL_NAMING_VIOLATION",
                                      f"子技能目录命名不规范: {item.name}，应为 {ALLOWED_SUB_SKILL_PREFIX}xxx",
                                      item)
                else:
                    self.check_sub_skill_structure(item)

    def check_sub_skill_structure(self, skill_dir):
        required_files = ["SKILL.md"]
        for req_file in required_files:
            if not (skill_dir / req_file).exists():
                self.add_warning("SKILL_MD_MISSING",
                                 f"子技能缺少 SKILL.md: {skill_dir.name}",
                                 skill_dir)

        for item in skill_dir.iterdir():
            if item.name.startswith('.'):
                continue

            if item.is_dir() and item.name == "push_queue":
                self.add_violation("PUSH_QUEUE_LOCATION_VIOLATION",
                                  f"push_queue/ 应放在 {CORRECT_PUSH_QUEUE_PATH}/ 下，而非 {skill_dir.name}/push_queue/",
                                  item)

            if item.is_file():
                if item.name == "__init__.py":
                    self.add_warning("SUB_SKILL_INIT_FILE",
                                     f"子技能内 __init__.py 非必需: {skill_dir.name}",
                                     item)

        self.check_sub_skill_data_structure(skill_dir)

    def check_sub_skill_data_structure(self, skill_dir):
        data_dir = skill_dir / "data"
        if not data_dir.exists():
            return

        for role_dir in data_dir.iterdir():
            if role_dir.is_dir() and role_dir.name not in ["openclaw", "hermes", "shared"]:
                self.add_warning("DATA_ROLE_VIOLATION",
                                 f"data/ 下目录应为 openclaw/hermes/shared: {skill_dir.name}/data/{role_dir.name}",
                                 role_dir)

    def check_all(self):
        self.check_root_directory()
        self.check_skills_directory()

    def generate_report(self):
        report = []
        report.append("=" * 70)
        report.append("📋 目录规范合规检查报告")
        report.append(f"生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        report.append("=" * 70)
        report.append("")

        if self.passed:
            report.append("✅ 通过项:")
            for item in self.passed:
                report.append(f"  - [{item['category']}] {item['message']}")
            report.append("")

        if self.warnings:
            report.append("⚠️ 警告项:")
            for item in self.warnings:
                path_info = f" ({item['path']})" if item['path'] else ""
                report.append(f"  - [{item['category']}] {item['message']}{path_info}")
            report.append("")

        if self.violations:
            report.append("❌ 违规项:")
            for item in self.violations:
                path_info = f" ({item['path']})" if item['path'] else ""
                report.append(f"  - [{item['category']}] {item['message']}{path_info}")
            report.append("")

        total = len(self.passed) + len(self.warnings) + len(self.violations)
        report.append("=" * 70)
        report.append(f"检查结果: {len(self.passed)} 通过 | {len(self.warnings)} 警告 | {len(self.violations)} 违规")
        report.append("=" * 70)

        return "\n".join(report)

    def has_violations(self):
        return len(self.violations) > 0


def main():
    checker = DirectoryComplianceChecker()
    checker.check_all()
    report = checker.generate_report()
    print(report)

    if checker.has_violations():
        exit(1)
    else:
        exit(0)


if __name__ == "__main__":
    main()