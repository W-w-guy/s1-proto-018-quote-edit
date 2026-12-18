# -*- coding: utf-8 -*-
"""注入：往**已生成的交付物**注入缺陷（绝不 regen，否则注入被覆盖）。"""
import hashlib
import os
import shutil
import subprocess
import sys
import tempfile

IGNORE = shutil.ignore_patterns("__pycache__", "*.zip", "report", ".pytest_cache", ".git")

INJECTIONS = [
    ("I01", "docs/frames/f_edit.html", "", "__DEL__"),
    ("I02", "docs/frames/f_approval.html", "", "__DEL__"),
    ("I03", "docs/frames/f_s_error.html", "", "__DEL__"),
    ("I04", "docs/index.html", "", "__DEL__"),
    ("I05", "docs/frames/f_s_save_failed.html", "", "__TRUNC__:500"),
    ("I06", "docs/frames/f_edit.html", "<th>小计</th>", "<th>合计</th>"),
    ("I07", "docs/frames/f_approval.html", 'data-save-label="提交审批"', 'data-save-label="保存"'),
    ("I08", "docs/frames/f_annual_disabled.html", '<option value="年付" disabled>', '<option value="年付">'),
    ("I09", "docs/frames/f_edit.html", '<option value="年付">', '<option value="年付" disabled>'),
    ("I10", "docs/frames/f_approval.html", '<tr class="warn" data-row="0"', '<tr data-row="0"'),
    ("I11", "docs/frames/f_edit.html", 'class="v" data-sum="目录总价">691200.00<',
     'class="v" data-sum="目录总价">691200.0<'),
    ("I12", "docs/frames/f_s_empty.html", 'data-state="empty"', 'data-state="blank"'),
    ("I13", "docs/shots/02_over_limit_warn.png", "", "__DEL__"),
    ("I14", "docs/shots/07_state_save_fail.png", "", "__TRUNC__:300"),
    # --- 本轮新增：覆盖 9 点退回里新增的判据 ---
    ("I15", "docs/frames/f_edit.html", 'id="discountInput"', 'id="discountBox"'),
    ("I16", "docs/frames/f_edit.html", "grid-template-columns:minmax(0,1fr) 430px", "grid-template-columns:1fr"),
    ("I17", "docs/frames/f_edit.html", 'data-action="增行"', 'data-action="加行"'),
    ("I18", "docs/frames/f_edit.html", 'data-action="删行"', 'data-action="移除"'),
    ("I19", "docs/frames/f_edit.html", '<option value="整层">整层</option>',
     '<option value="整层X">整层X</option>'),
    ("I20", "docs/frames/f_edit.html", 'id="validDays"', 'id="validDays" readonly'),
    ("I21", "docs/index.html", '<option value="s_error">s_error</option>',
     '<option value="s_none">s_none</option>'),
    ("I22", "docs/shots/ac2_discount_approval.gif", "", "__DEL__"),
    ("I23", "docs/frames/f_s_error.html", "E-QUOTE-500", "E-QUOTE-999"),
]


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
    r = subprocess.run([sys.executable, os.path.join("tools", "verify.py")], cwd=root, env=env,
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    lines = (r.stdout or "").strip().splitlines()
    return r.returncode, [l for l in lines if l.startswith("[FAIL]")], (lines[-1] if lines else "")


def main():
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    before = _sh(root)
    tmp = tempfile.mkdtemp(prefix="inj_")
    base = os.path.join(tmp, "base")
    shutil.copytree(root, base, ignore=IGNORE)
    rc, fails, tail = _run(base)
    print("[%s] 原件必须全绿：%s" % ("OK" if rc == 0 else "FAIL", tail))
    if rc != 0:
        print("  失败示例 %s" % fails[:2])
        return 1
    caught = missed = invalid = 0
    for iid, rel, old, new in INJECTIONS:
        d = tempfile.mkdtemp(prefix="i1_")
        cand = os.path.join(d, "c")
        shutil.copytree(root, cand, ignore=IGNORE)
        fp = os.path.join(cand, rel.replace("/", os.sep))
        changed = False
        if old == "" and new == "__DEL__":
            if os.path.exists(fp):
                os.remove(fp)
                changed = True
        elif old == "" and new.startswith("__TRUNC__:"):
            n = int(new.split(":")[1])
            if os.path.exists(fp):
                raw = open(fp, "rb").read()[:n]
                open(fp, "wb").write(raw)
                changed = len(raw) == n
        elif os.path.exists(fp):
            src = open(fp, encoding="utf-8").read()
            if old in src:
                open(fp, "w", encoding="utf-8", newline=chr(10)).write(src.replace(old, new, 1))
                changed = open(fp, encoding="utf-8").read() != src
        if not changed:
            print("[INVALID] %s 注入没生效：%s" % (iid, rel))
            invalid += 1
            continue
        rc2, fails2, tail2 = _run(cand)
        if rc2 != 0 and fails2:
            print("[CAUGHT] %s %s -> 测试正确地变红了：%s" % (iid, rel, fails2[0][:110]))
            caught += 1
        elif rc2 != 0:
            print("[WEAK] %s 非零退出但无用例级 FAIL：%s" % (iid, tail2))
            missed += 1
        else:
            print("[MISSED] %s 注入后仍全绿：%s" % (iid, tail2))
            missed += 1
    after = _sh(root)
    diff = [k for k in set(before) | set(after) if before.get(k) != after.get(k)]
    print("[%s] 交付树只读校验 差异=%d %s" % ("OK" if not diff else "FAIL", len(diff), diff[:5]))
    print("INJECT SUMMARY  抓到 %d/%d，未抓 %d，失效 %d" % (caught, len(INJECTIONS), missed, invalid))
    return 0 if (missed == 0 and invalid == 0 and not diff) else 1


if __name__ == "__main__":
    sys.exit(main())
