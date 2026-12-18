# -*- coding: utf-8 -*-
"""变异：改口径代码 → 先重跑 gen 让 8 帧产物跟上 → 断言必须变红。"""
import hashlib
import os
import shutil
import subprocess
import sys
import tempfile

MUTATIONS = [
    ("M01", "pkg/engine.py", '"目录价", "折扣率", "成交单价", "小计"]', '"目录价", "折扣率", "成交价", "小计"]'),
    ("M02", "pkg/engine.py", 'SUMMARY = ["目录总价", "折扣总额", "物业费", "押金月数", "首期应付"]',
     'SUMMARY = ["目录总价", "折扣总额", "物业费", "首期应付"]'),
    ("M03", "pkg/engine.py", "OWN_DISCOUNT_PCT = 10.0", "OWN_DISCOUNT_PCT = 20.0"),
    ("M04", "pkg/engine.py", "ANNUAL_MIN_MONTHS = 12     # 租期少于 12 个月时年付置灰",
     "ANNUAL_MIN_MONTHS = 6     # 租期少于 12 个月时年付置灰"),
    ("M05", "pkg/engine.py", "    return int(months) < ANNUAL_MIN_MONTHS", "    return int(months) <= ANNUAL_MIN_MONTHS"),
    ("M06", "pkg/engine.py", '    return "%s%d.%02d" % (sign, v // 100, v % 100)',
     '    return "%s%d.%d" % (sign, v // 100, v % 100)'),
    ("M07", "pkg/engine.py", "    over = float(discount) - OWN_DISCOUNT_PCT", "    over = float(discount) - 0"),
    ("M08", "pkg/engine.py", '    ("s_error", "报错", "error"),', '    ("s_error", "错误", "error"),'),
    ("M09", "pkg/page.py", "<tr%s data-row=", "<tr%s-x data-row="),
    ("M10", "pkg/engine.py", "DEPOSIT_MONTHS = 2         # 押金月数", "DEPOSIT_MONTHS = 3         # 押金月数"),
    ("M11", "pkg/engine.py", "VALID_DAYS = 15            # 有效期默认 15 天（可修改）",
     "VALID_DAYS = 30            # 有效期默认 15 天（可修改）"),
    ("M12", "pkg/engine.py", 'UNITS = ["工位·月", "平方米·月", "小时"]', 'UNITS = ["工位·月", "平方米·月"]'),
    ("M13", "pkg/engine.py", 'PRODUCT_TYPES = ["开放工位", "固定工位", "独立办公室", "整层", "会议室套餐"]',
     'PRODUCT_TYPES = ["开放工位", "固定工位", "独立办公室", "会议室套餐"]'),
    ("M14", "pkg/engine.py", "PROPERTY_FEE_BP = 600      # 物业费 = 目录总价 × 6%",
     "PROPERTY_FEE_BP = 800      # 物业费 = 目录总价 × 6%"),
    ("M15", "pkg/page.py", ".layout{display:grid;grid-template-columns:minmax(0,1fr) 430px;gap:16px;align-items:start}",
     ".layout{display:grid;grid-template-columns:1fr;gap:16px;align-items:start}"),
    ("M16", "pkg/page.py", 'disc_id = \' id="discountInput"\' if i == 0 else ""', 'disc_id = ""'),
    ("M17", "pkg/page.py", 'class="del" data-action="删行" data-del="%d"', 'class="del" data-action="移除" data-del="%d"'),
    ("M18", "pkg/page.py", 'id="btnAddRow" data-action="增行"', 'id="btnAddRow" data-action="加行"'),
    ("M19", "pkg/page.py", 'data-pdf-preview="1" data-pdf-rows="%d" data-pdf-first="%s"',
     'data-pdf-preview="1" data-pdf-rows="%d" data-pdf-summary="%s"'),
    ("M20", "pkg/engine.py", '         "months": 24, "list_price": "88.00", "discount": 5.0},',
     '         "months": 24, "list_price": "88.00", "discount": 15.0},'),
    ("M21", "pkg/page.py", "<input type=\"number\" id=\"validDays\" min=\"1\" step=\"1\" value=\"%d\"></div>'",
     "<input type=\"number\" id=\"validDays\" readonly min=\"1\" step=\"1\" value=\"%d\"></div>'"),
]

IGNORE = shutil.ignore_patterns("__pycache__", "*.zip", ".pytest_cache", ".git", "_frames")


def _sh(root):
    out = {}
    skip_top = ("report", "docs/shots")
    for dp, dns, fns in os.walk(root):
        dns[:] = [d for d in dns if d not in ("__pycache__", "report", ".pytest_cache", ".git")]
        for fn in fns:
            p = os.path.join(dp, fn)
            rel = os.path.relpath(p, root).replace(os.sep, "/")
            if rel.startswith(skip_top):
                continue
            out[rel] = hashlib.sha256(open(p, "rb").read()).hexdigest()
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
    shutil.copytree(root, base, ignore=IGNORE)
    rc, fails, tail = _run(base)
    print("[%s] 原件必须全绿：%s" % ("OK" if rc == 0 else "FAIL", tail))
    if rc != 0:
        print("  失败示例 %s" % fails[:2])
        return 1
    caught = missed = invalid = 0
    for mid, rel, old, new in MUTATIONS:
        d = tempfile.mkdtemp(prefix="m1_")
        cand = os.path.join(d, "c")
        shutil.copytree(root, cand, ignore=IGNORE)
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
