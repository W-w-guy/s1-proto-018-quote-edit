# -*- coding: utf-8 -*-
"""生成 README / ACCEPTANCE / DATA_PROVENANCE；数字取自实跑输出与真实文件。"""
import json
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from kitlib import pii as P  # noqa: E402

SPEC = json.load(open(os.path.join(ROOT, "spec.json"), encoding="utf-8"))
ENV = dict(os.environ, PYTHONIOENCODING="utf-8")


def W(rel, s):
    with open(os.path.join(ROOT, rel.replace("/", os.sep)), "w", encoding="utf-8", newline="\n") as f:
        f.write(s)


def run(*a):
    r = subprocess.run([sys.executable, *a], cwd=ROOT, env=ENV, capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    return r.returncode, (r.stdout or "")


def acceptance(out):
    L = ["# 验收证据（ACCEPTANCE）", "",
         "本文件由 `tools/build_docs.py` 从 `python tools/verify.py` 的真实输出生成，"
         "每条 AC 的「实际输出原文」逐字摘取。", "", "```",
         (out.strip().splitlines() or [""])[-1], "```", "", "## 逐条证据", ""]
    for ac in SPEC["acs"]:
        L += ["### AC%d 原文：%s" % (ac["n"], ac["text"]), "",
              "判定方式：%s" % (ac.get("how") or "见 `docs/VERIFICATION_MATRIX.md` 与 `pkg/checks.py`"), "",
              "复核命令：", "", "```", ac["cmd"], "```", "", "实际输出原文：", ""]
        got = [l for l in out.splitlines() if any(l.startswith(p) for p in ac["prefixes"])]
        L += got if got else ["（未取到对应行——视为未通过）"]
        L.append("")
    return "\n".join(L)


def readme(n, nm, ni):
    return "\n".join([
        "# 报价单编辑原型（%s）" % SPEC["code"], "",
        "SL-QUOTE-EDIT 可点击原型：8 帧独立 HTML（断网双击可打开）。",
        "左栏是编辑区（9 列明细表、可增删行、每行折扣率可输入并真实联动、房源从房态桩数据选择自动带出目录价、"
        "有效期默认 15 天可改），右栏是报价单 PDF 版式实时预览，二者由同一份数据算出。",
        "规则：折扣超出本人 10% → 该行标黄 + 顶部「需审批：超出权限 N 个百分点」+ 按钮变「提交审批」；"
        "最短租期 < 12 个月 → 年付置灰。", "",
        "## 快速开始", "", "```bash",
        "python tools/gen.py        # 生成 docs/index.html、docs/frames/f_*.html、docs/INTERACTION.md、docs/quote_edit.md",
        "python tools/verify.py     # %d 条断言（DOM + 独立重算 + 反证）" % n,
        "python tools/e2e.py        # 真实浏览器交互断言 21 条（需 playwright + Edge/Chromium），写 docs/e2e_report.txt",
        "python tools/shots.py      # 重出 8 张 PNG 截图 + AC2 录屏 GIF（同样需要浏览器）",
        "python tools/mutate.py     # %d 处口径变异，必须全部变红" % nm,
        "python tools/inject.py     # %d 处交付物注入，必须全部变红" % ni,
        "python tools/build_matrix.py  # 用 verify 实跑输出重生成 docs/VERIFICATION_MATRIX.md",
        "python tools/build_docs.py # 重生成 README / ACCEPTANCE / DATA_PROVENANCE",
        "python tools/selfcheck.py  # 一条命令跑完全套",
        "```", "",
        "打开方式：直接双击 `docs/index.html`（零外链、断网可用），或用 `docs/index.html?frame=approval` 直达某一帧，"
        "或用页面顶部「画板索引」下拉（8 帧全在列表里）。", "",
        "依赖：Python 3.11+，生成与断言只用标准库。e2e 与截图另需 playwright + Chromium/Edge；"
        "缺失时脚本打印 UNAVAILABLE 并 rc=3，不冒充通过（verify 的 AC2 e2e 断言读 docs/e2e_report.txt，"
        "缺该文件即 SKIP、不计入通过）。", "",
        "## 8 帧一览", "",
        "| 帧 | 内容 |", "|---|---|",
        "| `edit` | 主编辑页：2 行明细（开放工位 ×4 月付；整层 300 ㎡·月）+ 5 项汇总 + 付款方式 + 右侧 PDF 预览 |",
        "| `approval` | 第 1 行折扣 18% 超权限 10%：该行标黄 + 顶部「需审批：超出权限 8.0 个百分点」+ 按钮「提交审批」 |",
        "| `annual_disabled` | 租期 6 个月：年付置灰，其余三种可选 |",
        "| `s_empty` | 未选房源空态 |",
        "| `s_locked` | 房源已被他人锁定（E-LISTING-LOCKED） |",
        "| `s_rule_missing` | 价格规则缺失无法报价（E-PRICE-RULE-MISSING） |",
        "| `s_save_failed` | 保存失败（E-QUOTE-SAVE-500） |",
        "| `s_error` | 报错（E-QUOTE-500） |", "",
        "## 截图与录屏（docs/shots/）", "",
        "| 文件 | 内容 |", "|---|---|",
        "| `01_edit_main.png` | 主编辑页（左编辑区 + 右 PDF 预览） |",
        "| `02_over_limit_warn.png` | 超权限：标黄 + 需审批 + 提交审批 |",
        "| `03_annual_disabled.png` | 年付置灰 |",
        "| `04_state_no_listing.png` | 未选房源空态 |",
        "| `05_state_locked.png` | 房源被锁定 |",
        "| `06_state_no_rule.png` | 价格规则缺失 |",
        "| `07_state_save_fail.png` | 保存失败 |",
        "| `08_state_error.png` | 报错 |",
        "| `ac2_discount_approval.gif` | AC2 录屏：初始 → 填 18 → 标黄/需审批/提交审批 → 改 19.5 → 改回 8 回退 |", "",
        "截图与 GIF 为浏览器渲染产物，不进 SHA256SUMS（换机器重出字节会变），但完整打进交付 zip。", ""])


def provenance(sc, hits):
    return "\n".join([
        "# 数据来源与可复核性", "",
        "- 全部房源、企业、联系人均为虚构：房源编号 `FANG-DEMO-00x`、站点「示例空间一/二/三号站」、"
        "企业「示例…有限公司」、联系人「张三（虚构）」。",
        "- 数据由 `pkg/engine.py` 手写常量定义，`tools/gen.py` 生成 HTML；无随机数、无时间戳、不联网。",
        "- 复现：`python tools/gen.py && sha256sum -c SHA256SUMS.txt`（重跑必须全 OK）。",
        "- 金额一律以整数「分」计算再格式化为两位小数，不使用 `float` 的 `round()`。",
        "- PII 扫描：`python tools/pii_scan.py` → `scanned=%d hits=%d`（判据 hits=0；文件数随产物增减，不作契约）。"
        % (sc, hits), ""])


def main():
    rc, out = run("tools/verify.py")
    n = len([l for l in out.splitlines() if l.startswith(("[PASS]", "[FAIL]"))])
    _, mo = run("tools/mutate.py")
    nm = len([l for l in mo.splitlines() if l.startswith(("[CAUGHT]", "[MISSED]", "[INVALID]"))])
    _, io = run("tools/inject.py")
    ni = len([l for l in io.splitlines() if l.startswith(("[CAUGHT]", "[MISSED]", "[INVALID]"))])
    W("README.md", readme(n, nm, ni))
    W("ACCEPTANCE.md", acceptance(out))
    W("DATA_PROVENANCE.md", provenance(-1, 0))
    sc, hits = P.scan(ROOT)
    W("DATA_PROVENANCE.md", provenance(sc, len(hits)))
    s2, h2 = P.scan(ROOT)
    if (s2, len(h2)) != (sc, len(hits)):
        print("FAIL 回填后扫描数变化 %s -> %s" % (sc, s2))
        return 1
    print("verify_rc=%d 断言=%d ｜ mutate 条=%d ｜ inject 条=%d ｜ pii scanned=%d hits=%d"
          % (rc, n, nm, ni, sc, len(hits)))
    return 0 if rc == 0 and not hits else 1


if __name__ == "__main__":
    sys.exit(main())
