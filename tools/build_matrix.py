# -*- coding: utf-8 -*-
"""生成 docs/VERIFICATION_MATRIX.md 与 docs/INTERACTION.md（均取自实跑输出与代码清单）。"""
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ENV = dict(os.environ, PYTHONIOENCODING="utf-8")
sys.path.insert(0, os.path.join(ROOT, "tools"))


def main():
    r = subprocess.run([sys.executable, "tools/verify.py"], cwd=ROOT, env=ENV, capture_output=True,
                       text=True, encoding="utf-8", errors="replace")
    out = r.stdout or ""
    rows = []
    for ln in out.splitlines():
        m = re.match(r"^\[(PASS|FAIL|SKIP)\] (\[(?:AC\d|交付物|范围|说明)\]) (.+)$", ln)
        if m:
            rows.append((m.group(1), m.group(2), m.group(3)[:120]))
    import inject as INJ
    import mutate as MU

    L = ["# 验证矩阵", "",
         "本表由 `tools/build_matrix.py` 从 `python tools/verify.py` 的实跑 stdout 生成；"
         "注入与变异条目取自代码清单。", "", "## 一、逐条 AC 的断言", ""]
    cur = None
    for st, ac, name in rows:
        if ac != cur:
            L += ["", "### %s" % ac, "", "| 状态 | 断言 |", "|---|---|"]
            cur = ac
        L.append("| %s | %s |" % (st, name.replace("|", "/")))
    L += ["", "## 二、交付物存在性", "",
          "7 帧 HTML 逐帧点名 + 每帧 ≥6000 字节（防空壳）+ index.html 的 ?frame= 与下拉 + 无死链。", "",
          "## 三、缺陷注入（%d 处）" % len(INJ.INJECTIONS), "",
          "| 编号 | 目标文件 | 注入 |", "|---|---|---|"]
    for iid, rel, old, new in INJ.INJECTIONS:
        if old == "" and new == "__DEL__":
            what = "删除文件"
        elif old == "" and new.startswith("__TRUNC__:"):
            what = "截断到 %s 字节" % new.split(":")[1]
        else:
            what = "`%s` → `%s`" % (old[:40], new[:40])
        L.append("| %s | `%s` | %s |" % (iid, rel, what))
    L += ["", "## 四、口径变异（%d 处）" % len(MU.MUTATIONS), "",
          "变异改**口径代码**（改完先重跑 gen 让 7 帧产物跟上）；注入改**已生成的 HTML**（绝不 regen）。", "",
          "| 编号 | 目标文件 | 改法 |", "|---|---|---|"]
    for mid, rel, old, new in MU.MUTATIONS:
        L.append("| %s | `%s` | `%s` → `%s` |" % (mid, rel, old[:36], new[:36]))
    L += ["", "## 五、阈值与处置", "",
          "- 通过线：verify 100% PASS 且 0 SKIP；mutate 全抓、MISSED 0、INVALID 0；inject 全抓；PII hits=0。",
          "- 任一 MISSED：先问「数据里有没有能走到该分支的输入」，再怀疑断言；补定向用例后重跑。",
          "- 变异与注入全程比对交付树 sha256，差异必须为 0（防变异残留进包）。",
          "- 跨平台：Windows 与 Ubuntu 各跑一遍，日志在 `report/`。", ""]
    p = os.path.join(ROOT, "docs", "VERIFICATION_MATRIX.md")
    open(p, "w", encoding="utf-8", newline="\n").write("\n".join(L))

    # ★ INTERACTION.md 只由 pkg/render.py（tools/gen.py）生成，本脚本不再写它——
    #   两份生成器各写一遍必然漂移（上一版就是这样把 gen 的正确文案覆盖回旧文案）。
    print("WROTE docs/VERIFICATION_MATRIX.md ｜ 断言行 %d ｜ 注入 %d ｜ 变异 %d"
          % (len(rows), len(INJ.INJECTIONS), len(MU.MUTATIONS)))
    return 0 if r.returncode == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
