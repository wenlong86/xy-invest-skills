#!/usr/bin/env python3
"""
策略规则加载器 - 按SOP分工：小龙只读、只认stable版

核心原则：
- 小龙(OpenClaw)加载执行：只认带 `-stable` 后缀的安全版本
- 小马(Hermes)迭代输出：可以读/写所有版本
- 小树(Trae)开发测试：可以加载非stable版做回归
"""

import os
import re
import json
import sys
from pathlib import Path
from typing import Dict, Any, List, Optional
from skills.xy_inv_tools.modules.core.platform_detector import is_openclaw, is_hermes, is_trae, get_nickname

SKILL_DIR = Path(__file__).parent.parent.parent
STRATEGY_RULES_DIR = SKILL_DIR / "strategy_rules"


class StrategyLoader:
    """策略规则加载器 - SOP闭环质量门禁控制"""

    def __init__(self, strategy_dir: str = None):
        self.rule_dir = Path(strategy_dir) if strategy_dir else STRATEGY_RULES_DIR
        self.rule_dir.mkdir(parents=True, exist_ok=True)
        self._is_openclaw_runtime = is_openclaw()
        self._is_hermes_runtime = is_hermes()
        self._is_trae_runtime = is_trae()

    def list_versions(self, include_nonstable: bool = False) -> List[str]:
        """
        列出可用的策略版本
        - OpenClaw小龙生产环境：只返回 x.y.z-stable 版本
        - Hermes/Trae 开发测试：可以看到所有版本
        """
        all_files = []
        for f in self.rule_dir.glob("params_v*.py"):
            all_files.append(f.stem.replace("params_", ""))
        for f in self.rule_dir.glob("params_v*.json"):
            all_files.append(f.stem.replace("params_", ""))
        
        versions = sorted(set(all_files), reverse=True)
        
        if self._is_openclaw_runtime and not include_nonstable:
            stable_only = [v for v in versions if "-stable" in v]
            print(f"[{get_nickname()}] 生产环境只加载stable版: {stable_only}")
            return stable_only
        
        return versions

    def load_latest(self, force_nonstable: bool = False) -> Optional[Dict]:
        """
        加载最新版本策略
        - OpenClaw小龙=只认最新的-stable版（安全第一，没有stable宁可不加载）
        - Hermes小马/Trae小树=可加载开发版做测试
        """
        versions = self.list_versions(include_nonstable=force_nonstable)
        if not versions:
            print(f"⚠️  [{get_nickname()}] 未找到符合条件的策略版本!")
            if self._is_openclaw_runtime:
                print(f"   (小龙生产环境要求必须有-stable后缀，否则返回默认参数)")
            return self._get_default_params()
        
        latest_ver = versions[0]
        print(f"✅ [{get_nickname()}] 选中策略版本: {latest_ver}")
        return self.load_version(latest_ver)

    def load_version(self, version: str) -> Optional[Dict]:
        """加载指定版本的策略"""
        param_file = self.rule_dir / f"params_{version}.json"
        if param_file.exists():
            with open(param_file, "r", encoding="utf-8") as f:
                params = json.load(f)
                params["__version__"] = version
                return params
        
        param_py = self.rule_dir / f"params_{version}.py"
        if param_py.exists():
            try:
                import importlib.util
                spec = importlib.util.spec_from_file_location(f"params_{version}", param_py)
                mod = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(mod)
                params = {k: getattr(mod, k) for k in dir(mod) if not k.startswith("_")}
                params["__version__"] = version
                params["__file__"] = str(param_py)
                return params
            except Exception as e:
                print(f"❌ 加载py版本策略失败: {e}")
        
        return None

    def save_version(self, version: str, params: Dict, make_stable: bool = False) -> str:
        """
        保存策略版本（Hermes小马/Trae小树专用，小龙生产环境禁止调用）
        """
        if self._is_openclaw_runtime:
            raise RuntimeError(f"[{get_nickname()}] 小龙是执行者，禁止在OpenClaw分支修改策略规则！")
        
        params_to_save = {k: v for k, v in params.items() if not k.startswith("__")}
        final_ver = f"{version}-stable" if make_stable else version
        
        param_file = self.rule_dir / f"params_{final_ver}.json"
        with open(param_file, "w", encoding="utf-8") as f:
            json.dump(params_to_save, f, indent=2, ensure_ascii=False)
        
        print(f"💾 [{get_nickname()}] 策略版本已保存: {final_ver}")
        return final_ver

    def promote_to_stable(self, dev_version: str) -> str:
        """
        测试通过后把开发版晋升为stable版（Trae+小马联合测试通过后调用）
        """
        params = self.load_version(dev_version)
        if not params:
            raise ValueError(f"版本不存在: {dev_version}")
        
        if "-stable" in dev_version:
            return dev_version
        
        ver_prefix = dev_version.replace("-stable", "")
        return self.save_version(ver_prefix, params, make_stable=True)

    def _get_default_params(self) -> Dict:
        """默认兜底参数（小龙找不到stable版时临时用）"""
        return {
            "__version__": "fallback_default",
            "STRATEGY_VERSION": "fallback_default",
            "MAX_POSITION_RATIO": 0.15,
            "STOP_LOSS_THRESHOLD": -0.08,
            "MAX_DAILY_DRAWDOWN": -0.03,
            "STOCK_FILTERS": {"pe": (0, 50), "pb": (0, 5)},
            "__notice__": "未找到策略规则文件，使用默认兜底参数，请检查strategy_rules目录"
        }


if __name__ == "__main__":
    print("=" * 60)
    print(f"🏭 策略规则加载器自检")
    print(f"   - 当前身份: {get_nickname()}")
    print(f"   - 规则目录: {STRATEGY_RULES_DIR}")
    print("=" * 60)
    
    loader = StrategyLoader()
    
    print("\n📋 可见版本列表:")
    for v in loader.list_versions(include_nonstable=True):
        print(f"   - {v}")
    
    print("\n🔍 尝试加载最新:")
    params = loader.load_latest()
    if params:
        ver = params.get('__version__', 'unknown')
        print(f"   已加载: {ver}")
        for k, v in list(params.items())[:8]:
            if not k.startswith("__"):
                print(f"     {k} = {v}")
    
    print("\n" + "=" * 60)
    if loader._is_openclaw_runtime:
        print("✅ 当前=小龙(OpenClaw)：只会加载带-stable后缀的安全版")
    elif loader._is_hermes_runtime:
        print("✅ 当前=小马(Hermes)：可以迭代/保存/测试所有版本")
    else:
        print("✅ 当前=小树(Trae)：开发/测试/打stable版专用")
    print("=" * 60)
