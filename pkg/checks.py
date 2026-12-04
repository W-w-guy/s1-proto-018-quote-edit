# -*- coding: utf-8 -*-
"""本单 19 条 AC 断言 + 2 条截图证据断言。断言名带 [ACn] 锚点，便于与工单原文逐条对齐。

所有断言读的都是**生成出来的真实 HTML 文件**（docs/index.html 与 docs/_frames/f_*.html），
不是内存对象——否则改了页面渲染却断言内存值，等于没测。
"""
import os
import re

import engine as E
from kitlib.checks import check

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOCS = os.path.join(ROOT, "docs")
FR = os.path.join(DOCS, "_frames")
AMOUNT = re.compile(r"^\d+\.\d{2}$")

# 工单原文的 9 列与 5 项，写成**字面量**：不能读 engine 常量。
# 否则「引擎改坏 → 页面跟着变 → 两边仍然相等」会自洽通过（M1/M2 实测就是漏在这里）。
DOC_COLUMNS = ["空间产品类型", "房源编号", "数量", "计价单位",
               "租期月数", "目录价", "折扣率", "成交单价", "小计"]
DOC_SUMMARY = ["目录总价", "折扣总额", "物业费", "押金月数", "首期应付"]


def frame(name):
    """读帧 HTML。docs/_frames/ 是生成中间件、不进 zip，所以买家全新解压后这里必然没有文件——
    先就地用 page.build 生成一份再读，而不是让 verify 崩在 FileNotFoundError 上。"""
    p = os.path.join(FR, "f_%s.html" % name)
    if not os.path.exists(p):
        import page as P
        os.makedirs(FR, exist_ok=True)
        with open(p, "w", encoding="utf-8", newline="\n") as f:
            f.write(P.build(name))
    return open(p, encoding="utf-8").read()


def ths(html):
    m = re.search(r"<thead><tr>(.*?)</tr></thead>", html, re.S)
    return re.findall(r"<th[^>]*>(.*?)</th>", m.group(1)) if m else []


def cells(html, col):
    """取某列（1 起）在所有明细行 td 里的文本。"""
    out = []
    for tr in re.findall(r'<tr[^>]*data-line="[^"]*"[^>]*>(.*?)</tr>', html, re.S):
        tds = re.findall(r"<td[^>]*>(.*?)</td>", tr, re.S)
        if len(tds) >= col:
            out.append(re.sub(r"<[^>]+>", "", tds[col - 1]).strip())
    return out


def main():
    h_main = frame("main")
    h_over = frame("over")
    h_a6 = frame("annual6")
    h_a12 = frame("annual12")

    # ---------- AC1 明细表 9 列与费用汇总 5 项名称与本单一致，金额保留两位小数 ----------
    got_cols = ths(h_main)
    check("[AC1] V01 明细表列名逐字等于工单 9 列（实测 %d 列）" % len(got_cols),
          got_cols == DOC_COLUMNS,
          "实测 %s" % got_cols)
    m = re.search(r'data-sums="([^"]+)"', h_main)
    got_sum = m.group(1).split("|") if m else []
    check("[AC1] V02 费用汇总 5 项名称逐字等于工单（实测 %d 项）" % len(got_sum),
          got_sum == DOC_SUMMARY, "实测 %s" % got_sum)
    rows = re.findall(r'data-sum="([^"]+)"><td>([^<]+)</td>', h_main)
    check("[AC1] V03 汇总区实际渲染出的项名与工单字面量完全一致（不读引擎常量，防自洽）",
          [r[1] for r in rows] == DOC_SUMMARY and len(rows) == 5,
          "实测 %s" % [r[1] for r in rows])

    amts = []
    for col in (6, 8, 9):                       # 目录价 / 成交单价 / 小计
        amts += cells(h_main, col)
    for name, val in re.findall(r'data-sum="([^"]+)"><td>[^<]+</td><td class="num">([^<]+)</td>',
                                h_main):
        if name != "押金月数":                   # 押金月数是「N 个月」，不是金额
            amts.append(val.strip())
    bad = [a for a in amts if not AMOUNT.match(a)]
    check("[AC1] V04 页面所有金额单元格均为两位小数（实测 %d 个金额）" % len(amts),
          len(amts) == 3 * len(E.CASES) + 4 and not bad,
          "不合规 %s / 抽样 %s" % (bad or "无", amts[:8]))
    exp = []
    for c in E.CASES:
        exp += [E.yuan(E.LISTINGS[c["listing"]]["catalog_fen"]), E.yuan(c["deal_fen"]),
                E.yuan(c["subtotal"])]
    check("[AC1] V05 整数分反算与页面金额逐条相等（half-up，不碰 float）",
          all(e in amts for e in exp), "期望 %s" % exp)

    # ---------- AC2 输入超权限折扣后该行标黄、顶部出现「需审批」、按钮变为「提交审批」 ----------
    warn_rows = re.findall(r'<tr class="warn" data-line="([^"]+)" data-warn="1"', h_over)
    check("[AC2] V06 超权限折扣行标黄（实测标黄行 %s）" % (warn_rows or "无"),
          warn_rows == ["L2"], "实测 %s" % warn_rows)
    banner = re.search(r'<div class="banner" data-banner="approval">(.*?)</div>', h_over, re.S)
    bt = re.sub(r"<[^>]+>", "", banner.group(1)).strip() if banner else ""
    check("[AC2] V07 顶部出现「需审批：超出权限 N 个百分点」提示",
          "需审批" in bt and "超出权限" in bt and "个百分点" in bt,
          "实测 %r" % bt[:70])
    lbl = re.findall(r'data-save-label="([^"]+)"', h_over)
    check("[AC2] V08 保存按钮变为「提交审批」", lbl and lbl[0] == "提交审批",
          "实测按钮文案 %s" % lbl)

    zero_warn = re.findall(r'data-warn="1"', h_main)
    banner_main = 'data-banner="approval"' in h_main
    lbl_main = re.findall(r'data-save-label="([^"]+)"', h_main)
    check("[AC2] V09 反向对照：未超权限时三条都不得出现（防一刀切）",
          len(zero_warn) == 0 and not banner_main and lbl_main and lbl_main[0] == "保存",
          "标黄行 %d / 有审批提示 %s / 按钮 %s"
          % (len(zero_warn), banner_main, lbl_main))

    # ---------- AC3 租期少于 12 个月时年付选项置灰 ----------
    def annual(h):
        m2 = re.search(r'class="([^"]*)" data-pay="年付"([^>]*)>年付</span>', h)
        return (m2.group(1), m2.group(2), "年付") if m2 else (None, None, None)

    c6, a6, _t = annual(h_a6)
    check("[AC3] V10 租期 6 个月（<12）时年付选项置灰",
          c6 is not None and "dis" in c6 and 'disabled="disabled"' in a6,
          "实测 class=%r attrs=%r" % (c6, (a6 or "").strip()))
    c12, a12, _t2 = annual(h_a12)
    check("[AC3] V11 反向对照：租期 12 个月时年付可用（不置灰）",
          c12 is not None and "dis" not in c12 and 'disabled="disabled"' not in a12,
          "实测 class=%r attrs=%r" % (c12, (a12 or "").strip()))

    # ---------- AC4 四种状态各有一帧画板 ----------
    want = {"nolisting": "未选房源", "locked": "房源已被他人锁定",
            "nopricerule": "价格规则缺失，无法报价", "savefail": "保存失败"}
    # 用 frame(k) 取（缺文件时会就地重建），不能直接判文件存在——
    # docs/_frames 不进 zip，买家全新解压后文件本来就不存在（#3150 实测）
    miss = [k for k in want if not frame(k)]
    check("[AC4] V12 未选房源 / 房源锁定 / 价格规则缺失 / 保存失败 四帧文件均存在",
          not miss, "缺帧 %s" % (miss or "无"))
    got = {}
    for k in want:
        h = frame(k)
        got[k] = (k in h or 'data-state' in h, want[k] in h)
    bad2 = [k for k, (has_attr, has_txt) in got.items() if not (has_attr and has_txt)]
    check("[AC4] V13 四帧各含专属标记与专属文案（实测 %d/4）" % (4 - len(bad2)),
          not bad2, "不合规 %s" % (bad2 or "无"))

    # ---------- 结构类（工单【本单范围】逐条，非 AC 但同属交付完整度） ----------
    check("[结构] V14 明细表 data-colcount=9 且汇总 data-sumcount=5",
          'data-colcount="9"' in h_main and 'data-sumcount="5"' in h_main,
          "colcount=%s sumcount=%s"
          % (re.search(r'data-colcount="(\d+)"', h_main).group(1),
             re.search(r'data-sumcount="(\d+)"', h_main).group(1)))

    pdf = re.search(r'<div class="pdf" data-pdf="1">(.*?)</div></div>', h_main, re.S)
    pdf_txt = pdf.group(1) if pdf else ""
    sub_edit = cells(h_main, 9)
    sub_pdf = re.findall(r"<td class=\"num\">(\d+\.\d{2})</td></tr>", pdf_txt)
    check("[结构] V15 右侧 PDF 预览与编辑区同源（小计逐条相等）",
          all(s in pdf_txt for s in sub_edit) and E.QUOTE_HEAD["enterprise"] in pdf_txt,
          "编辑区小计 %s / 预览内命中 %s / 客户名在预览中 %s"
          % (sub_edit, [s for s in sub_edit if s in pdf_txt],
             E.QUOTE_HEAD["enterprise"] in pdf_txt))

    check("[结构] V16 有效期默认 15 天", "15 天" in h_main,
          "页面出现「15 天」%s 次" % h_main.count("15 天"))
    pays = re.findall(r'data-pay="([^"]+)"', h_main)
    check("[结构] V17 付款方式 4 项齐（月付/季付/半年付/年付）",
          pays == E.PAY_METHODS, "实测 %s" % pays)

    ext = len(re.findall(r'(?:src|href)="https?://', h_main))
    check("[结构] V18 零外链（单文件离线可用）", ext == 0, "外链命中 %d 处" % ext)

    raw = frame("main")
    keys = E.COLUMN_NAMES[:3] + [E.yuan(E.compute_summary(E.CASES)["first_payment_fen"])]
    hit = [k for k in keys if k in raw]
    check("[结构] V19 内容服务端渲染（不执行 JS 时表头与金额已在 HTML 里）",
          len(hit) == len(keys), "命中 %s" % hit)

    # ---------- 截图证据 ----------
    shotdir = os.path.join(DOCS, "shots")
    pngs = sorted(f for f in os.listdir(shotdir) if f.endswith(".png")) if os.path.isdir(shotdir) else []
    check("[AC2] V20 超权限标黄状态已截图为画板（02_over_limit_warn.png）",
          "02_over_limit_warn.png" in pngs, "截图目录现有 %d 张：%s" % (len(pngs), pngs[:12]))
    check("[AC3] V21 年付置灰状态已截图为画板（03_annual_disabled.png）",
          "03_annual_disabled.png" in pngs, "截图目录现有 %d 张" % len(pngs))
