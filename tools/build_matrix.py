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
        m = re.match(r"^\[(PASS|FAIL|SKIP)\] (\[(?:AC\d|交付物|范围)\]) (.+)$", ln)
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

    I = ["# 交互说明（INTERACTION）", "",
         "7 帧各自是独立 HTML，断网双击可打开；`docs/index.html?frame=xxx` 或顶部「画板索引」下拉可直达任一帧。", "",
         "| 编号 | 交互点 | 触发 | 结果 | 对应帧 |", "|---|---|---|---|---|",
         "| I1 | 改折扣率（输入框 `#discountInput`） | 输入 | 超本人权限 10% 时：该行加 `class=\"warn\"`（标黄）、顶部出现「需审批：超出权限 N 个百分点」、"
         "保存按钮文案变「提交审批」并把 `data-save-label` 同步改成「提交审批」；未超则全部回退 | `approval` |",
         "| I2 | 改租期月数（`#months`） | 输入 | 月数 < 12 时「年付」选项 `disabled`、若当前选中年付则回退月付、并显示置灰说明；≥12 恢复可选 | `annual_disabled` |",
         "| I3 | 画板切换 | 顶部下拉 / `?frame=` | 跳到对应 `frames/f_*.html` | 全部 |",
         "| I4 | 增行（`data-action=\"增行\"`） | 点击 | 明细表新增一行（原型占位） | `edit` |",
         "| I5 | 未选房源的引导按钮 | 点击 | 打开房态选择（原型占位） | `s_empty` |",
         "| I6 | 房源被锁定 → 换一个房源 | 点击 | 回房态重选（原型占位） | `s_locked` |",
         "| I7 | 价格规则缺失 → 重试 | 点击 | 重新拉取价格规则（原型占位） | `s_rule_missing` |",
         "| I8 | 保存失败 → 重新保存 | 点击 | 重试保存，页面内容不丢 | `s_save_failed` |", "",
         "## 规则（与工单【本单范围】一致）", "",
         "- 目录价由价格规则自动带出，输入框为只读（`readonly`），不可手改。",
         "- 超权限判定：本人权限 10%（`OWN_DISCOUNT_PCT`）；提示里的 N = 折扣率 − 10，保留一位小数。",
         "- 年付置灰阈值：租期 < 12 个月（`ANNUAL_MIN_MONTHS`）；等于 12 个月可选。",
         "- 金额一律整数分计算再格式化为两位小数；汇总 5 项由明细行实时算出，不写死。", ""]
    open(os.path.join(ROOT, "docs", "INTERACTION.md"), "w", encoding="utf-8", newline="\n").write("\n".join(I))
    print("WROTE docs/VERIFICATION_MATRIX.md 与 docs/INTERACTION.md ｜ 断言行 %d ｜ 注入 %d ｜ 变异 %d"
          % (len(rows), len(INJ.INJECTIONS), len(MU.MUTATIONS)))
    return 0 if r.returncode == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
