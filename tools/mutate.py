# -*- coding: utf-8 -*-
"""变异：改口径代码 → 先重跑 gen 让 7 帧产物跟上 → 断言必须变红。"""
import hashlib
import os
import shutil
import subprocess
import sys
import tempfile

MUTATIONS = [
    ("M01", "pkg/engine.py", 'COLS = ["空间产品类型", "房源编号", "数量", "计价单位", "租期月数", "目录价", "折扣率", "成交单价", "小计"]',
     'COLS = ["空间产品类型", "房源编号", "数量", "计价单位", "租期月数", "目录价", "折扣率", "成交单价"]'),
    ("M02", "pkg/engine.py", 'SUMMARY = ["目录总价", "折扣总额", "物业费", "押金月数", "首期应付"]',
     'SUMMARY = ["目录总价", "折扣总额", "物业费", "首期应付"]'),
    ("M03", "pkg/engine.py", "OWN_DISCOUNT_PCT = 10.0", "OWN_DISCOUNT_PCT = 20.0"),
    ("M04", "pkg/engine.py", "ANNUAL_MIN_MONTHS = 12", "ANNUAL_MIN_MONTHS = 6"),
    ("M05", "pkg/engine.py", "    return int(months) < ANNUAL_MIN_MONTHS", "    return int(months) <= ANNUAL_MIN_MONTHS"),
    ("M06", "pkg/engine.py", '    return "%s%d.%02d" % (sign, cents // 100, cents % 100)',
     '    return "%s%d.%d" % (sign, cents // 100, (cents % 100) // 10)'),
    ("M07", "pkg/engine.py", "    over = float(discount) - OWN_DISCOUNT_PCT", "    over = float(discount) - 0"),
    ("M08", "pkg/engine.py", '    ("s_rule_missing", "价格规则缺失无法报价"),', '    ("s_rule_missing", "价格规则缺失"),'),
    ("M09", "pkg/page.py", "<tr%s data-row=", "<tr%s-x data-row="),
    ("M10", "pkg/engine.py", "DEPOSIT_MONTHS = 2", "DEPOSIT_MONTHS = 3"),
    ("M11", "pkg/engine.py", "VALID_DAYS = 15          # 有效期默认 15 天", "VALID_DAYS = 30          # 有效期默认 30 天"),
    ("M12", "pkg/engine.py", 'UNITS = ["工位·月", "平方米·月", "小时"]', 'UNITS = ["工位·月", "平方米·月"]'),
]


def _sh(root):
    out = {}
    for dp, dns, fns in os.walk(root):
        dns[:] = [d for d in dns if d not in ("__pycache__", "report", ".pytest_cache", ".git")]
        for fn in fns:
            p = os.path.join(dp, fn)
            out[os.path.relpath(p, root).replace(os.sep, "/")] = hashlib.sha256(open(p, "rb").read()).hexdigest()
    return out


def _run(root):
    env = dict(os.environ, PYTHONIOENCODING="utf-8")
    subprocess.run([sys.executable, os.path.join("tools", "gen.py")], cwd=root, env=env,
                   capture_output=True, text=True, encoding="utf-8", errors="replace")
    r = subprocess.run([sys.executable, os.path.join("tools", "verify.py")], cwd=root, env=env,
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    lines = (r.stdout or "").strip().splitlines()
    return r.returncode, [l for l in lines if l.startswith("[FAIL]")], (lines[-1] if lines else "")


def main():
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    before = _sh(root)
    tmp = tempfile.mkdtemp(prefix="mut_")
    base = os.path.join(tmp, "base")
    shutil.copytree(root, base, ignore=shutil.ignore_patterns("__pycache__", "*.zip", "report",
                                                             ".pytest_cache", ".git"))
    rc, fails, tail = _run(base)
    print("[%s] 原件必须全绿：%s" % ("OK" if rc == 0 else "FAIL", tail))
    if rc != 0:
        print("  失败示例 %s" % fails[:2])
        return 1
    caught = missed = invalid = 0
    for mid, rel, old, new in MUTATIONS:
        d = tempfile.mkdtemp(prefix="m1_")
        cand = os.path.join(d, "c")
        shutil.copytree(root, cand, ignore=shutil.ignore_patterns("__pycache__", "*.zip", "report",
                                                                 ".pytest_cache", ".git"))
        fp = os.path.join(cand, rel.replace("/", os.sep))
        src = open(fp, encoding="utf-8").read() if os.path.exists(fp) else ""
        if old not in src:
            print("[INVALID] %s 锚点没命中：%s" % (mid, rel))
            invalid += 1
            continue
        open(fp, "w", encoding="utf-8", newline=chr(10)).write(src.replace(old, new, 1))
        if open(fp, encoding="utf-8").read() == src:
            print("[INVALID] %s 写入未改变内容" % mid)
            invalid += 1
            continue
        rc2, fails2, tail2 = _run(cand)
        if rc2 != 0 and fails2:
            print("[CAUGHT] %s -> 测试正确地变红了：%s" % (mid, fails2[0][:120]))
            caught += 1
        elif rc2 != 0:
            print("[WEAK] %s 非零退出但无用例级 FAIL：%s" % (mid, tail2))
            missed += 1
        else:
            print("[MISSED] %s 改坏后仍全绿：%s" % (mid, tail2))
            missed += 1
    after = _sh(root)
    diff = [k for k in set(before) | set(after) if before.get(k) != after.get(k)]
    print("[%s] 交付树只读校验 差异=%d %s" % ("OK" if not diff else "FAIL", len(diff), diff[:5]))
    print("MUTATION SUMMARY  CAUGHT %d / MISSED %d / INVALID %d（共 %d 条）"
          % (caught, missed, invalid, len(MUTATIONS)))
    return 0 if (missed == 0 and invalid == 0 and not diff) else 1


if __name__ == "__main__":
    sys.exit(main())
