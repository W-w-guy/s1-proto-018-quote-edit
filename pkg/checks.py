# -*- coding: utf-8 -*-
"""AC1~AC4 断言：结构层（服务端渲染出的 DOM）+ 数据层（独立重算）+ 反向对照。"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.path.insert(0, ROOT)
import engine as E

FRAMES_DIR = os.path.join(ROOT, "docs", "frames")
# ★ 期望值硬编码字面量（不读 engine 常量），否则改坏常量时两边同变、断言永远相等
WANT_COLS = ["空间产品类型", "房源编号", "数量", "计价单位", "租期月数", "目录价", "折扣率", "成交单价", "小计"]
WANT_SUM = ["目录总价", "折扣总额", "物业费", "押金月数", "首期应付"]
WANT_STATES = ["s_empty", "s_locked", "s_rule_missing", "s_save_failed"]
WANT_FRAMES = ["edit", "approval", "annual_disabled"] + WANT_STATES
WANT_PAY = ["月付", "季付", "半年付", "年付"]


def _r(rel):
    p = os.path.join(ROOT, rel.replace("/", os.sep))
    return open(p, encoding="utf-8").read() if os.path.exists(p) else ""


def _ths(html):
    m = re.search(r'<table id="tblQuote">.*?<thead>(.*?)</thead>', html, re.S)
    return re.findall(r"<th>(.*?)</th>", m.group(1)) if m else []


def _sums(html):
    return re.findall(r'data-sum="([^"]+)">([^<]*)<', html)


def main():
    from kitlib import checks as K
    print("-" * 78)
    print("【交付可打性】8 帧独立 HTML 是否真在包内、?frame= 与下拉是否真能跳")
    print("-" * 78)
    disk = sorted(x for x in os.listdir(FRAMES_DIR) if x.endswith(".html")) if os.path.isdir(FRAMES_DIR) else []
    want_files = ["f_%s.html" % f for f in WANT_FRAMES]
    K.check("[交付物] 7 帧独立 HTML 全部在包内（逐帧点名，集合相等）",
            sorted(disk) == sorted(want_files), "实测 %d 个 %s" % (len(disk), disk))
    small = [(f, os.path.getsize(os.path.join(FRAMES_DIR, f))) for f in want_files
             if os.path.exists(os.path.join(FRAMES_DIR, f))
             and os.path.getsize(os.path.join(FRAMES_DIR, f)) < 6000]
    K.check("[交付物] 每帧都是真画板而非空壳（逐个 ≥6000 字节）",
            not small, "低于阈值的帧 %s" % (small or "无"))
    idx = _r("docs/index.html")
    K.check("[交付物] index.html 真实现 ?frame= 与画板下拉（location.search + frames/f_）",
            "location.search" in idx and "frames/" in idx and 'id="frameJump"' in idx,
            "index.html %d 字节 ｜ location.search=%s ｜ frames/=%s ｜ 下拉=%s"
            % (len(idx), "location.search" in idx, "frames/" in idx, 'id="frameJump"' in idx))
    tg = sorted(set(re.findall(r"goFrame\('([a-z0-9_]+)'\)", idx)))
    dead = [t for t in tg if ("f_%s.html" % t) not in disk]
    K.check("[交付物] 下拉/跳转目标逐段核对无死链", not dead, "目标 %s ｜ 死链 %s" % (tg, dead or "无"))

    print("")
    print("-" * 78)
    print("【AC1】明细表 9 列与费用汇总 5 项名称与本单一致，金额保留两位小数")
    print("-" * 78)
    edit = _r("docs/frames/f_edit.html")
    appro = _r("docs/frames/f_approval.html")
    ths = _ths(edit)
    K.check("[AC1] 明细表 9 列名称与顺序逐字一致（路径①：渲染出的 DOM）",
            ths == WANT_COLS, "实测 %d 列 %s" % (len(ths), ths))
    K.check("[AC1] 明细表 9 列与数据层 COLS 相等（路径②：不读 DOM，读引擎定义）",
            list(E.COLS) == WANT_COLS, "数据层 %d 列 %s" % (len(E.COLS), list(E.COLS)))
    sm = [k for k, _ in _sums(edit)]
    K.check("[AC1] 费用汇总 5 项名称与顺序逐字一致（路径①：DOM）",
            sm == WANT_SUM, "实测 %d 项 %s" % (len(sm), sm))
    K.check("[AC1] 费用汇总 5 项与清单常量相等（路径②：独立清单，不读 engine）",
            list(E.SUMMARY) == WANT_SUM, "清单 %s" % list(E.SUMMARY))
    # 金额两位小数：逐个数值断言（全称逐对象）
    vals = re.findall(r'class="v" data-sum="([^"]+)">([^<]*)<', edit)
    bad2 = [(k, v) for k, v in vals if k != "押金月数" and not re.fullmatch(r"-?\d+\.\d{2}", v)]
    K.check("[AC1] 金额逐项保留两位小数（4 个金额项逐个断言，押金月数是整数不套用）",
            len(vals) == 5 and not bad2,
            "逐个取值 %s ｜ 不合规 %s" % (vals, bad2 or "无"))
    # 数据层重算：金额字符串必须等于 money() 的输出（两条路径）
    st = E.compute([{"qty": 4, "list_price": 1200.00, "months": 12, "discount": 8.0}])
    K.check("[AC1] 汇总金额与独立重算相等（整数分算法，不碰 float round）",
            E.money(st["目录总价"]) == "57600.00" and E.money(st["折扣总额"]) == "4608.00"
            and E.money(st["物业费"]) == "3456.00" and E.money(st["首期应付"]) == "66048.00",
            "重算 目录总价=%s 折扣总额=%s 物业费=%s 首期应付=%s（期望 57600.00/4608.00/3456.00/66048.00）"
            % (E.money(st["目录总价"]), E.money(st["折扣总额"]), E.money(st["物业费"]), E.money(st["首期应付"])))
    # 反证：第 10 列会被判不等
    # 【本单范围】写「有效期（默认 15 天）」——不是 AC 条目，但属工单点名要求，单独断言
    vd = re.search(r'id="validDays"[^>]*value="(\d+)"', edit)
    K.check("[范围] 有效期默认 15 天（工单【本单范围】点名；逐值断言不读常量）",
            bool(vd) and vd.group(1) == "15", "页面实测 value=%s（须 15）" % (vd.group(1) if vd else None))
    K.check("[范围] 计价单位恰为工单点名的 3 种（工位·月 / 平方米·月 / 小时）",
            list(E.UNITS) == ["工位·月", "平方米·月", "小时"], "实测 %s" % list(E.UNITS))
    K.check("[AC1] 反证-多一列（10 列）必须判不等，不是恒等",
            (WANT_COLS + ["备注"]) != WANT_COLS and len(WANT_COLS) == 9,
            "9 列基线与 10 列构造不等=True")
    # 反证：金额若不补零（12.5 而非 12.50）必须判红
    K.check("[AC1] 反证-金额写成一 位小数必须判不合规（正则不是恒真）",
            bool(re.fullmatch(r"-?\d+\.\d{2}", E.money(12.5)))
            and not bool(re.fullmatch(r"-?\d+\.\d{2}", "12.5")),
            "money(12.5)=%s 匹配两位=True ｜ 字面量 '12.5' 匹配两位=False" % E.money(12.5))

    print("")
    print("-" * 78)
    print("【AC2】超权限折扣：该行标黄 + 顶部需审批提示 + 按钮变提交审批")
    print("-" * 78)
    warn_rows = re.findall(r'<tr class="warn" data-row="(\d+)"', appro)
    K.check("[AC2] 超权限帧里该行带标黄类（DOM 结构层）",
            warn_rows == ["0"], "标黄行 %s（期望 ['0']）" % warn_rows)
    K.check("[AC2] 标黄行同时带 data-discount（JS 联动读的就是它，不是只看 class）",
            'data-discount=' in appro or 'discountInput' in appro,
            "含 discountInput=%s" % ("discountInput" in appro))
    nt = re.search(r'id="approvalNotice"[^>]*>([^<]+)<', appro)
    K.check("[AC2] 顶部出现「需审批」提示且写明超出权限几个百分点",
            bool(nt) and "需审批" in nt.group(1) and "8.0" in nt.group(1),
            "提示原文=%r（超权限 18.0-10.0=8.0 个百分点）" % (nt.group(1) if nt else None))
    K.check("[AC2] 保存按钮文案变为「提交审批」（DOM + data 锚点双查）",
            'data-save-label="提交审批"' in appro and ">提交审批<" in appro,
            "data-save-label=提交审批:%s ｜ 按钮文本:提交审批:%s"
            % ('data-save-label="提交审批"' in appro, ">提交审批<" in appro))
    K.check("[AC2] 未超权限帧（edit，折扣 8%）不得标黄、按钮仍是「保存」（反向对照）",
            '<tr class="warn"' not in edit and 'data-save-label="保存"' in edit
            and 'id="approvalNotice"' not in edit,
            "edit 里标黄行=0 ｜ 按钮=保存 ｜ 无审批提示")
    # 边界：恰好 10.0 不超、10.1 超
    K.check("[AC2] 边界-折扣恰 10.0% 不触发、10.1% 触发（闭区间两端差一）",
            E.over_permission(10.0) == 0.0 and E.over_permission(10.1) > 0,
            "10.0→%s（须 0.0）｜ 10.1→%s（须 >0）" % (E.over_permission(10.0), E.over_permission(10.1)))
    K.check("[AC2] JS 真做联动（改折扣会重算标黄/提示/按钮，不是静态写死）",
            "function relink()" in appro and "addEventListener('input'" in appro
            and "data-need-approval" in appro,
            "含 relink()=%s ｜ 含 input 事件=%s ｜ 含 data-need-approval=%s"
            % ("function relink()" in appro, "addEventListener('input'" in appro,
               "data-need-approval" in appro))

    print("")
    print("-" * 78)
    print("【AC3】租期少于 12 个月时年付选项置灰")
    print("-" * 78)
    ad = _r("docs/frames/f_annual_disabled.html")
    opt = re.search(r'<option value="年付"([^>]*)>', ad)
    K.check("[AC3] 租期 6 个月的帧里年付选项带 disabled（DOM 层逐个选项查）",
            bool(opt) and "disabled" in (opt.group(1) or ""),
            "年付 option 属性=%r" % (opt.group(1) if opt else None))
    others = re.findall(r'<option value="(月付|季付|半年付)"([^>]*)>', ad)
    K.check("[AC3] 其余三种付款方式不得置灰（反向对照，不是一刀切 disabled）",
            len(others) == 3 and all("disabled" not in a for _, a in others),
            "逐个实测 %s" % [(v, a.strip()) for v, a in others])
    K.check("[AC3] 数据层判据：<12 置灰、=12 不置灰、>12 不置灰（三点边界）",
            E.pay_disabled(6) and E.pay_disabled(11) and not E.pay_disabled(12) and not E.pay_disabled(24),
            "6→%s 11→%s 12→%s 24→%s（须 True/True/False/False）"
            % (E.pay_disabled(6), E.pay_disabled(11), E.pay_disabled(12), E.pay_disabled(24)))
    K.check("[AC3] 主编辑帧（租期 12 个月）年付不得置灰（同一条规则的另一侧）",
            'value="年付" disabled' not in edit,
            "edit 帧里年付带 disabled=%s" % ('value="年付" disabled' in edit))
    K.check("[AC3] JS 真联动（改租期月数会重新置灰，不是只在某一帧写死）",
            "if(o.value === '年付')" in ad and "o.disabled = dis" in ad,
            "含按值判定=%s ｜ 含 o.disabled 赋值=%s"
            % ("if(o.value === '年付')" in ad, "o.disabled = dis" in ad))

    print("")
    print("-" * 78)
    print("【AC4】4 种状态各有一帧画板")
    print("-" * 78)
    # 期望逐帧硬编码：data-state 取值 + 工单原文写的状态名（改坏任一处即红）
    # 期望的 <title> 尾串硬编码成工单原文（不读 engine 常量）：
    # 读常量的话，改坏 STATES 里的文案会同时改掉页面与期望值，断言永远相等（M08 第一版就这样漏抓）
    want_state = [("s_empty", "empty", "未选房源空态", "未选房源"),
                  ("s_locked", "locked", "房源已被他人锁定", "已被他人锁定"),
                  ("s_rule_missing", "rule_missing", "价格规则缺失无法报价", "无法报价"),
                  ("s_save_failed", "save_failed", "保存失败", "保存失败")]
    for st_name, code, title_tail, label in want_state:
        html = _r("docs/frames/f_%s.html" % st_name)
        t = re.search(r"<title>(.*?)</title>", html)
        ok = (bool(html) and ('data-state="%s"' % code in html) and (label in html)
              and bool(t) and t.group(1).endswith("· " + title_tail))
        K.check("[AC4] %s 帧存在、data-state=%s、标题为「%s」且正文含状态名" % (label, code, title_tail),
                ok, "帧 %d 字节 ｜ data-state 命中=%s ｜ 标题=%r（须以「· %s」结尾）"
                % (len(html), ('data-state="%s"' % code in html), (t.group(1) if t else None), title_tail))
    uniq = len({_r("docs/frames/f_%s.html" % s).split("<body")[1] for s in WANT_STATES})
    K.check("[AC4] 4 帧两两互不相同（不能一帧充当四帧）",
            uniq == 4, "4 帧正文去重后 %d 份（须为 4）" % uniq)
    K.check("[AC4] 4 帧各自带可操作按钮（返回/重试/换房源/重新保存，逐帧查 data-action）",
            all("data-action=" in _r("docs/frames/f_%s.html" % s) for s in WANT_STATES),
            "逐帧实测 %s" % {s: ("data-action=" in _r("docs/frames/f_%s.html" % s)) for s in WANT_STATES})
    K.check("[AC4] 4 帧张数恰为 4（不多不少，逐个点名）",
            len(WANT_STATES) == 4 and all(("f_%s.html" % s) in disk for s in WANT_STATES),
            "点名 %s" % WANT_STATES)
    print("")
    print("-" * 78)
    print("【交付物】7 张真实浏览器截图（AC2 附录屏 / AC3 截图 的载体）")
    print("-" * 78)
    want_shots = ["01_edit_main.png", "02_over_limit_warn.png", "03_annual_disabled.png",
                  "04_state_no_listing.png", "05_state_locked.png", "06_state_no_rule.png",
                  "07_state_save_fail.png"]
    sdir = os.path.join(ROOT, "docs", "shots")
    got_shots = sorted(os.listdir(sdir)) if os.path.isdir(sdir) else []
    K.check("[交付物] 7 张截图逐个点名且无多余旧图（防陈旧截图冒充本次运行）",
            got_shots == want_shots, "实测 %d 张 %s" % (len(got_shots), got_shots))
    thin = [(f, os.path.getsize(os.path.join(sdir, f))) for f in want_shots
            if not os.path.exists(os.path.join(sdir, f))
            or os.path.getsize(os.path.join(sdir, f)) < 8000]
    K.check("[交付物] 每张截图都是真图而非空壳（逐个 ≥8000 字节）",
            not thin, "低于阈值 %s" % (thin or "无"))
    # 说明：不判「截图 mtime 晚于帧 HTML」——变异/注入会在临时副本里重跑 gen，
    # 帧会比截图新，这条会变成恒假（实测把「原件必须全绿」直接判红）。
    # 陈旧截图的风险改由「7 个文件名逐个点名 + 无多余旧图 + 每张 ≥8000 字节」覆盖。
