import json, subprocess, sys, os
from pathlib import Path

REPO_ROOT = Path('/Users/wenlong86/xy_github/xy-investment/skills/xy-investment-brain')
SKILLS_DIR = REPO_ROOT / 'skills'
PYTHON = 'python3'

def get_engine_jobs():
    """返回 {(name, schedule_expr): id} 映射"""
    try:
        r = subprocess.run(['openclaw', 'cron', 'list', '--json'],
                         capture_output=True, text=True, timeout=30)
        if r.returncode != 0:
            return None
        data = json.loads(r.stdout)
        result = {}
        for j in data.get('jobs', []):
            name = j.get('name','')
            expr = j.get('schedule',{}).get('expr','')
            if name and expr:
                result[(name, expr)] = j.get('id')
        return result
    except Exception as e:
        print(f"❌ 读引擎失败: {e}", file=sys.stderr)
        return None

def find_configs():
    configs = []
    for root, dirs, files in os.walk(SKILLS_DIR):
        for f in files:
            if f == 'cron_config_openclaw.json':
                path = Path(root) / f
                skill = root.split('skills/')[1]
                with open(path) as fp:
                    d = json.load(fp)
                configs.append({"path": path, "skill": skill, "jobs": d.get("jobs", [])})
    return configs

def build_message(job, abs_repo):
    if "script" in job:
        script_rel = job["script"]
        script_abs = abs_repo / script_rel
        if not script_abs.exists():
            return None, f"脚本不存在: {script_abs}"
        extra_args = " ".join(job.get("args", []))
        cmd = f"{PYTHON} {script_rel}"
        if extra_args:
            cmd += f" {extra_args}"
        if job.get("silent"):
            return f"cd {abs_repo} && {cmd} >> /dev/null 2>&1", None
        return f"cd {abs_repo} && {cmd} >> logs/{job['id']}.log 2>&1", None
    elif "prompt" in job:
        return job["prompt"], None
    return None, "既无 script 也无 prompt"

def register_job(job, abs_repo, dry_run=False):
    msg, err = build_message(job, abs_repo)
    if err:
        print(f"  ❌ {job.get('id'):30s} 跳过: {err}")
        return False
    if dry_run:
        print(f"  🔍 [DRY] {job.get('id'):30s}  {job.get('schedule','')!r}")
        return True
    cmd = [
        "openclaw", "cron", "add",
        "--name", job.get("name") or job.get("id", ""),
        "--cron", job.get("schedule", ""),
        "--message", msg,
        "--channel", "qqbot",
        "--to", "c2c:8E53CE46FB6385E71433D8D0C4CD52BF",
        "--best-effort-deliver",
    ]
    if job.get("silent") and "script" in job:
        cmd.append("--no-deliver")
    if not job.get("enabled", True):
        cmd.append("--disabled")
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
    if r.returncode == 0:
        print(f"  ✅ {job.get('id'):30s}  {job.get('schedule','')!r}")
        return True
    else:
        print(f"  ❌ {job.get('id'):30s} 失败: {r.stderr.strip()[:100]}")
        return False

def main():
    dry_run = "--dry-run" in sys.argv
    list_only = "--list" in sys.argv

    print(f"📂 仓库根: {REPO_ROOT}")
    print(f"📂 子技能配置: {SKILLS_DIR}")

    configs = find_configs()
    local_jobs = []
    for c in configs:
        for j in c["jobs"]:
            jid = j.get("id", "")
            if jid:
                local_jobs.append(j)

    print(f"=== 本地配置统计 ===")
    print(f"  发现 {len(configs)} 份 cron_config_openclaw.json")
    print(f"  共 {len(local_jobs)} 个唯一 job id")

    if list_only:
        for j in local_jobs:
            has_script = "script" in j
            has_prompt = "prompt" in j
            kind = "脚本" if has_script else ("AI" if has_prompt else "❌空")
            print(f"  [{kind:4s}] {j.get('id',''):30s}  {j.get('schedule',''):30s}  ({j.get('name','')[:30]})")
        return

    # 【关键修复】按 (name, schedule) 比对，避免 UUID 不匹配问题
    engine_map = get_engine_jobs()  # {(name, expr): id}
    if engine_map is None:
        sys.exit(1)
    engine_keys = set(engine_map.keys())

    print(f"=== 引擎现状 ===")
    print(f"  OpenClaw cron 已有: {len(engine_keys)} 个唯一任务")

    to_add = []
    to_skip = []
    for j in local_jobs:
        key = (j.get('name',''), j.get('schedule',''))
        if key in engine_keys:
            to_skip.append((j.get('id',''), j.get('schedule','')))
        else:
            to_add.append(j)

    print(f"=== Diff 计划 ===")
    print(f"  跳过（已存在）: {len(to_skip)} 个")
    print(f"  需新增: {len(to_add)} 个")

    if not dry_run:
        success = 0
        for j in to_add:
            abs_repo = REPO_ROOT
            if register_job(j, abs_repo):
                success += 1
        print(f"\n📊 结果: ✅{success}  ❌{len(to_add)-success}  /  共{len(to_add)}")

if __name__ == "__main__":
    main()
