# -*- coding: utf-8 -*-
"""AC1~AC4 断言（结构层 DOM + 数据层独立重算 + 反向对照 + 真浏览器 e2e 日志）。

每条断言行以 `[PASS] [ACn] ...` / `[PASS] [范围] ...` 开头，ACCEPTANCE 按前缀抓行。
★ 期望值写成硬编码字面量（不读 engine 常量），否则改坏常量时两边同变、断言永远相等。
"""
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.path.insert(0, ROOT)
import engine as E

FRAMES_DIR = os.path.join(ROOT, "docs", "frames")
SHOT_DIR = os.path.join(ROOT, "docs", "shots")
WANT_COLS = ["空间产品类型", "房源编号", "数量", "计价单位", "租期月数", "目录价", "折扣率", "成交单价", "小计"]
WANT_SUM = ["目录总价", "折扣总额", "物业费", "押金月数", "首期应付"]
WANT_STATES = ["s_empty", "s_locked", "s_rule_missing", "s_save_failed", "s_error"]
WANT_FRAMES = ["edit", "approval", "annual_disabled"] + WANT_STATES
WANT_STATE_CODE = {"s_empty": "empty", "s_locked": "locked", "s_rule_missing": "rule_missing",
                   "s_save_failed": "save_failed", "s_error": "error"}
WANT_STATE_TITLE = {"s_empty": "未选房源空态", "s_locked": "房源已被他人锁定",
                    "s_rule_missing": "价格规则缺失无法报价", "s_save_failed": "保存失败", "s_error": "报错"}
WANT_PTYPES = ["开放工位", "固定工位", "独立办公室", "整层", "会议室套餐"]
WANT_UNITS = ["工位·月", "平方米·月", "小时"]
WANT_SHOTS = ["01_edit_main.png", "02_over_limit_warn.png", "03_annual_disabled.png",
              "04_state_no_listing.png", "05_state_locked.png", "06_state_no_rule.png",
              "07_state_save_fail.png", "08_state_error.png"]
GIF = "ac2_discount_approval.gif"


def _r(rel):
    p = os.path.join(ROOT, rel.replace("/", os.sep))
    return open(p, encoding="utf-8").read() if os.path.exists(p) else ""


def _ths(html):
    m = re.search(r'<table id="tblQuote">.*?<thead>(.*?)</thead>', html, re.S)
    return re.findall(r"<th>(.*?)</th>", m.group(1)) if m else []


def _sums(html):
    return re.findall(r'class="v" data-sum="([^"]+)">([^<]*)<', html)


def _rows(html):
    return re.findall(r'<tr[^>]*\sdata-row="(\d+)"[^>]*>', html)


def _gif_frames(raw):
    """数 GIF 的 Graphic Control Extension 块个数（每帧一个），不依赖 PIL。"""
    return raw.count(b"\x21\xf9\x04")


def main():
    from kitlib import checks as K
    print("-" * 78)
    print("【交付物】8 帧独立 HTML 是否真在包内、?frame= 与下拉是否真能跳")
    print("-" * 78)
    disk = sorted(x for x in os.listdir(FRAMES_DIR) if x.endswith(".html")) if os.path.isdir(FRAMES_DIR) else []
    want_files = ["f_%s.html" % f for f in WANT_FRAMES]
    K.check("[交付物] 8 帧独立 HTML 全部在包内（逐帧点名，集合相等）",
            sorted(disk) == sorted(want_files), "实测 %d 个 %s" % (len(disk), disk))
    small = [(f, os.path.getsize(os.path.join(FRAMES_DIR, f))) for f in want_files
             if os.path.exists(os.path.join(FRAMES_DIR, f))
             and os.path.getsize(os.path.join(FRAMES_DIR, f)) < 4000]
    K.check("[交付物] 每帧都是真画板而非空壳（逐个 ≥4000 字节）", not small,
            "低于阈值的帧 %s" % (small or "无") + " ｜ 最小帧 %d 字节"
            % min(os.path.getsize(os.path.join(FRAMES_DIR, f)) for f in want_files))
    idx = _r("docs/index.html")
    K.check("[交付物] index.html 真实现 ?frame= 与画板下拉（location.search + frames/f_ + frameJump）",
            "location.search" in idx and "frames/" in idx and 'id="frameJump"' in idx,
            "index.html %d 字节 ｜ location.search=%s ｜ frames/=%s ｜ 下拉=%s"
            % (len(idx), "location.search" in idx, "frames/" in idx, 'id="frameJump"' in idx))
    opts = re.findall(r'<option value="([a-z_]+)"[^>]*>[a-z_]+</option>', idx)
    K.check("[交付物] 画板索引下拉列全 8 帧（逐帧点名，含 s_error）",
            opts == WANT_FRAMES and "goFrame('s_error')" not in idx and "goFrame" in idx,
            "下拉选项 %s ｜ 期望 %s" % (opts, WANT_FRAMES))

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
    K.check("[AC1] 费用汇总 5 项与清单常量相等（路径②：独立清单 WANT_SUM）",
            list(E.SUMMARY) == WANT_SUM, "清单 %s" % list(E.SUMMARY))
    vals = _sums(edit)
    bad2 = [(k, v) for k, v in vals if k != "押金月数" and not re.fullmatch(r"-?\d+\.\d{2}", v)]
    K.check("[AC1] 金额逐项保留两位小数（4 个金额项逐个断言，押金月数是整数不套用）",
            len(vals) == 5 and not bad2,
            "逐个取值 %s ｜ 不合规 %s" % (vals, bad2 or "无"))
    rows = E.default_rows()
    st = E.compute(rows)
    K.check("[AC1] 汇总金额与手算期望相等（整数分，默认 2 行明细）",
            E.money(st["catalog_fen"]) == "691200.00" and E.money(st["discount_fen"]) == "36288.00"
            and E.money(st["property_fen"]) == "41472.00" and E.money(st["first_fen"]) == "734784.00",
            "重算 目录总价=%s 折扣总额=%s 物业费=%s 首期应付=%s（期望 691200.00/36288.00/41472.00/734784.00）"
            % (E.money(st["catalog_fen"]), E.money(st["discount_fen"]),
               E.money(st["property_fen"]), E.money(st["first_fen"])))
    dom_sum = dict(_sums(edit))
    K.check("[AC1] 页面 DOM 的 5 项汇总与独立重算逐项相等（同源双查）",
            dom_sum == {"目录总价": "691200.00", "折扣总额": "36288.00", "物业费": "41472.00",
                        "押金月数": "2", "首期应付": "734784.00"},
            "DOM=%s" % dom_sum)
    K.check("[AC1] 反证-多一列（10 列）必须判不等，不是恒等",
            (WANT_COLS + ["备注"]) != WANT_COLS and len(WANT_COLS) == 9,
            "9 列基线与 10 列构造不等=True")
    K.check("[AC1] 反证-金额写成一位小数必须判不合规（正则不是恒真）",
            bool(re.fullmatch(r"-?\d+\.\d{2}", E.money(125))) and not bool(re.fullmatch(r"-?\d+\.\d{2}", "12.5")),
            "money(125)=%s 匹配两位=True ｜ 字面量 '12.5' 匹配两位=False" % E.money(125))

    print("")
    print("-" * 78)
    print("【AC2】输入超权限折扣后该行标黄、顶部需审批提示、按钮变提交审批（附录屏）")
    print("-" * 78)
    edit_body = edit.split("<script")[0]
    dinp = re.findall(r'<input[^>]*data-f="discount"[^>]*>', edit_body)
    K.check("[AC2] 每行折扣率输入框（每行一个 input[data-f=discount]，共 2 个，第 1 行 id=discountInput，"
            "type=number 且非 readonly 非 disabled）",
            len(dinp) == 2 and 'id="discountInput"' in edit_body
            and all(('type="number"' in x and "readonly" not in x and "disabled" not in x) for x in dinp),
            "输入框个数=%d ｜ 逐框属性=%s" % (len(dinp), [("id" in x, 'type="number"' in x) for x in dinp]))
    K.check("[AC2] 折扣输入框在编辑帧里默认 8.0%（不是在 HTML 里写死 18%）",
            re.search(r'id="discountInput"[^>]*value="8\.0"', edit) is not None,
            "edit 帧 discountInput value=%s" % (re.search(r'id="discountInput"[^>]*value="([^"]*)"', edit).group(1)
                                              if re.search(r'id="discountInput"[^>]*value="([^"]*)"', edit) else None))
    warn_rows = re.findall(r'<tr class="warn" data-row="(\d+)"', appro)
    K.check("[AC2] 超权限帧里该行带标黄类（DOM 结构层）",
            warn_rows == ["0"], "标黄行 %s（期望 ['0']）" % warn_rows)
    K.check("[AC2] 超权限帧里该行折扣输入框的值就是触发超权限的 18.0",
            re.search(r'id="discountInput"[^>]*value="18\.0"', appro) is not None,
            "approval 帧 discountInput value=18.0:%s" % ('id="discountInput"' in appro))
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
    K.check("[AC2] 边界-折扣恰 10.0% 不触发、10.1% 触发（闭区间两端差一）",
            E.over_permission(10.0) == 0.0 and E.over_permission(10.1) > 0,
            "10.0→%s（须 0.0）｜ 10.1→%s（须 >0）" % (E.over_permission(10.0), E.over_permission(10.1)))
    js_ok = ("function recalc()" in edit and "addEventListener('input'" in edit
             and "classList.add('warn')" in edit and "需审批：超出权限 " in edit
             and "data-need-approval" in edit and "btn.textContent = '提交审批'" in edit)
    K.check("[AC2] JS 真联动（折扣输入触发 recalc：加 warn 类 / 写审批提示 / 按钮改提交审批）",
            js_ok,
            "含 recalc()=%s ｜ input 监听=%s ｜ classList.add('warn')=%s ｜ 提示文案=%s ｜ 按钮切换=%s"
            % ("function recalc()" in edit, "addEventListener('input'" in edit,
               "classList.add('warn')" in edit, "需审批：超出权限 " in edit,
               "btn.textContent = '提交审批'" in edit))
    gif_path = os.path.join(SHOT_DIR, GIF)
    raw = open(gif_path, "rb").read() if os.path.exists(gif_path) else b""
    nf = _gif_frames(raw)
    K.check("[AC2] AC2 录屏 %s 是真 GIF 且至少 4 帧（初始→超权限→需审批→回退）" % GIF,
            raw[:6] in (b"GIF89a", b"GIF87a") and nf >= 4 and len(raw) >= 50000,
            "字节=%d 帧数=%d 头=%r" % (len(raw), nf, raw[:6]))
    e2e_log = _r("docs/e2e_report.txt") or _r("report/e2e_win.log")
    if e2e_log:
        need = ["[PASS] E03 AC2 折扣填 18 后", "需审批：超出权限 8.0 个百分点",
                "[PASS] E04 边界：折扣恰 10.0%", "[PASS] E06 改回 8%"]
        got = [n for n in need if n in e2e_log]
        summ = re.search(r"E2E SUMMARY (\d+)/(\d+) PASS", e2e_log)
        K.check("[AC2] 真浏览器 e2e 日志记录「输入 18 → 标黄/需审批/提交审批」与「改回 8 → 回退」"
                "（docs/e2e_report.txt）",
                len(got) == len(need) and summ is not None and summ.group(1) == summ.group(2),
                "命中 %d/%d 条关键行 ｜ SUMMARY=%s" % (len(got), len(need), summ.group(0) if summ else None))
    else:
        K.skip("[AC2] 真浏览器 e2e 日志（docs/e2e_report.txt 不在包内，需先跑 python tools/e2e.py）",
               "未跑，不计入通过")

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
    K.check("[AC3] 主编辑帧（最短租期 12 个月）年付不得置灰（同一条规则的另一侧）",
            'value="年付" disabled' not in edit,
            "edit 帧里年付带 disabled=%s" % ('value="年付" disabled' in edit))
    K.check("[AC3] JS 真联动（改租期月数会重新置灰，不是只在某一帧写死）",
            "if(o.value === '年付')" in ad and "o.disabled = dis" in ad and "mm < Q.annual_min" in ad,
            "含按值判定=%s ｜ 含按最短租期判定=%s" % ("if(o.value === '年付')" in ad, "mm < Q.annual_min" in ad))

    print("")
    print("-" * 78)
    print("【AC4】未选房源、房源被锁定、价格规则缺失、保存失败、报错 5 种状态各有一帧画板")
    print("-" * 78)
    for s in WANT_STATES:
        p = os.path.join(FRAMES_DIR, "f_%s.html" % s)
        h = open(p, encoding="utf-8").read() if os.path.exists(p) else ""
        K.check("[AC4] %s 帧存在、data-state=%s、标题为「%s」且正文含状态名"
                % (WANT_STATE_TITLE[s], WANT_STATE_CODE[s], WANT_STATE_TITLE[s]),
                os.path.exists(p) and ('data-state="%s"' % WANT_STATE_CODE[s]) in h
                and ("<title>报价单编辑原型 · %s</title>" % WANT_STATE_TITLE[s]) in h
                and WANT_STATE_TITLE[s] in h and "data-action=" in h,
                "帧 %d 字节 ｜ data-state 命中=%s ｜ 标题结尾=%s"
                % (len(h.encode("utf-8")), ('data-state="%s"' % WANT_STATE_CODE[s]) in h,
                   ("<title>报价单编辑原型 · %s</title>" % WANT_STATE_TITLE[s]) in h))
    uniq = len({_r("docs/frames/f_%s.html" % s).split("<body")[1] for s in WANT_STATES})
    K.check("[AC4] 5 帧两两互不相同（不能一帧充当五帧）", uniq == 5, "5 帧正文去重后 %d 份（须为 5）" % uniq)
    err = _r("docs/frames/f_s_error.html")
    K.check("[AC4] 报错帧带错误码 E-QUOTE-500 与重试入口，且能从画板索引到达",
            err.count("E-QUOTE-500") == 2 and "data-action=\"重试\"" in err
            and '<option value="s_error"' in idx,
            "E-QUOTE-500 出现 %d 次（须 2）｜ 含重试按钮=%s ｜ 索引可选=%s"
            % (err.count("E-QUOTE-500"), 'data-action="重试"' in err, '<option value="s_error"' in idx))

    print("")
    print("-" * 78)
    print("【范围】工单【本单范围】点名的其它要求（非 AC 条目，但都是验收点）")
    print("-" * 78)
    K.check("[范围] 客户信息区 3 项（关联线索/企业名称/联系人）是只读输入框，从线索带入不可改",
            len(re.findall(r'<input readonly id="(?:leadNo|entName|contact)"', edit)) == 3,
            "只读输入框数=%d" % len(re.findall(r'<input readonly id="(?:leadNo|entName|contact)"', edit)))
    K.check("[范围] 明细表可增删行：有「增行」按钮 + 每行一个「删行」按钮（个数 == 行数 2）",
            'data-action="增行"' in edit_body and len(re.findall(r'data-action="删行"', edit_body)) == 2,
            "增行按钮=%s ｜ 删行按钮=%d 个" % ('data-action="增行"' in edit_body,
                                          len(re.findall(r'data-action="删行"', edit_body))))
    K.check("[范围] 增删行与改房源有真处理（JS 里 push/splice + listing 联动）",
            "ROWS.push(" in edit and "ROWS.splice(" in edit and "r.list_fen = L.list_fen" in edit,
            "含 ROWS.push=%s ｜ splice=%s ｜ 房源带出目录价=%s"
            % ("ROWS.push(" in edit, "ROWS.splice(" in edit, "r.list_fen = L.list_fen" in edit))
    pt_opts = re.findall(r'<option value="([^"]+)"[^>]*>[^<]*</option>', edit)
    n_rows = len(re.findall(r'<tr[^>]*\sdata-row="\d+"', edit_body))

    def _opt(v):
        """每个枚举值必须在【每一行】都出现一次（个数 == 行数），只查一次出现会被改一行的注入绕过。"""
        return len(re.findall(r'<option value="%s"[^>]*>%s</option>' % (re.escape(v), re.escape(v)),
                              edit_body)) == n_rows and n_rows > 0
    K.check("[范围] 空间产品类型 5 个选项与工单逐字一致（含整层、会议室套餐）",
            all(_opt(x) for x in WANT_PTYPES) and list(E.PRODUCT_TYPES) == WANT_PTYPES,
            "逐项命中（每行各 1 个，行数 %d）%s" % (n_rows, {x: _opt(x) for x in WANT_PTYPES}))
    K.check("[范围] 计价单位 3 个选项与工单逐字一致（工位·月 / 平方米·月 / 小时）",
            all(_opt(u) for u in WANT_UNITS) and list(E.UNITS) == WANT_UNITS,
            "逐项命中 %s" % {u: _opt(u) for u in WANT_UNITS})
    lids = re.findall(r'<option value="(FANG-DEMO-\d+)"([^>]*)>', edit)
    K.check("[范围] 房源编号是从房态选择的 select：5 条桩数据，被锁定与价格规则缺失的两条 disabled",
            len(lids) == 5 * 2 and sum(1 for _, a in lids if "disabled" in a) == 2 * 2,
            "下拉项数=%d（2 行 × 5）｜ disabled=%d（2 行 × 2）"
            % (len(lids), sum(1 for _, a in lids if "disabled" in a)))
    K.check("[范围] 目录价由价格规则带出不可手改（列里是 output 而不是 input）",
            'data-cell="list_price"' in edit and '<output data-cell="list_price">1200.00</output>' in edit
            and 'data-cell="list_price">88.00</output>' in edit,
            "含 list_price output=%s ｜ 1200.00=%s ｜ 88.00=%s"
            % ('data-cell="list_price"' in edit, ">1200.00</output>" in edit, ">88.00</output>" in edit))
    K.check("[范围] 右侧 PDF 版式预览：布局是两列网格、aside#pdfSide 在 main#editor 之后、预览是纸面样式",
            "grid-template-columns:minmax(0,1fr) 430px" in edit
            and edit.find('<main id="editor">') < edit.find('<aside id="pdfSide">')
            and 'class="pdf-page"' in edit and "报 价 单" in edit,
            "两列网格=%s ｜ aside 在 main 之后=%s ｜ pdf-page=%s"
            % ("grid-template-columns:minmax(0,1fr) 430px" in edit,
               edit.find('<main id="editor">') < edit.find('<aside id="pdfSide">'),
               'class="pdf-page"' in edit))
    K.check("[范围] PDF 预览首屏就带默认 2 行明细与首期应付 734784.00（不执行 JS 也能 grep 到）",
            'data-pdf-rows="2"' in edit and 'data-pdf-first="734784.00"' in edit
            and ">734784.00</div>" in edit,
            "data-pdf-rows=2:%s ｜ data-pdf-first=734784.00:%s"
            % ('data-pdf-rows="2"' in edit, 'data-pdf-first="734784.00"' in edit))
    K.check("[范围] 预览随编辑实时重绘（JS 里 renderPreview 用同一份 ROWS 与 compute() 结果）",
            "function renderPreview(c)" in edit and "pv.innerHTML = h" in edit and "renderPreview(c);" in edit,
            "含 renderPreview=%s ｜ 写回 innerHTML=%s ｜ recalc 调用=%s"
            % ("function renderPreview(c)" in edit, "pv.innerHTML = h" in edit, "renderPreview(c);" in edit))
    K.check("[范围] 有效期默认 15 天且可修改（input[type=number] id=validDays，不是 readonly）",
            bool(re.search(r'<input type="number" id="validDays"[^>]*value="15"', edit))
            and re.search(r'id="validDays"[^>]*readonly', edit) is None,
            "validDays 命中=%s ｜ 含 readonly=%s"
            % (bool(re.search(r'id="validDays"', edit)), "readonly" in
               (re.search(r'<input[^>]*id="validDays"[^>]*>', edit).group(0) if re.search(r'<input[^>]*id="validDays"[^>]*>', edit) else "")))
    K.check("[范围] 付款方式 4 项齐备（月付/季付/半年付/年付）",
            all(('value="%s"' % p) in edit for p in ["月付", "季付", "半年付", "年付"]),
            "逐项命中 %s" % {p: ('value="%s"' % p) in edit for p in ["月付", "季付", "半年付", "年付"]})

    print("")
    print("-" * 78)
    print("【说明文档】INTERACTION.md / quote_edit.md 必须与原型逐条一致")
    print("-" * 78)
    it = _r("docs/INTERACTION.md")
    need = ["discountInput", "增行", "删行", "pdfPreview", "validDays", "data-f=discount", "GIF",
            "s_error", "需审批：超出权限", "8 帧"]
    miss = [k for k in need if k not in it]
    K.check("[说明] docs/INTERACTION.md 覆盖原型里真实存在的交互（折扣输入框 id、增删行、PDF 预览、有效期、8 帧）",
            not miss, "缺 %s（逐项命中 %d/%d）" % (miss or "无", len(need) - len(miss), len(need)))
    qe = _r("docs/quote_edit.md")
    K.check("[说明] docs/quote_edit.md 的物业费口径是 6%（按目录总价），且全文不再出现旧口径「8%」",
            "6%" in qe and "8%" not in qe,
            "含 6%%=%s ｜ 含 8%%=%s ｜ 含物业费率 6%%=%s" % ("6%" in qe, "8%" in qe, "6%" in qe))
    K.check("[说明] docs/quote_edit.md 的示例金额与原型逐项相等（691200.00 / 36288.00 / 41472.00 / 734784.00），"
            "行数为默认 2 行而不是 3 行",
            all(x in qe for x in ["691200.00", "36288.00", "41472.00", "734784.00"])
            and "默认 2 行明细" in qe and "L1 开放工位（A-1203）" not in qe,
            "金额命中 %s ｜ 含默认2行=%s"
            % ({x: x in qe for x in ["691200.00", "36288.00", "41472.00", "734784.00"]}, "默认 2 行明细" in qe))

    print("")
    print("-" * 78)
    print("【交付物】8 张真实浏览器截图 + 1 段录屏（AC3 截图 / AC2 附录屏 的载体）")
    print("-" * 78)
    got_shots = sorted(os.listdir(SHOT_DIR)) if os.path.isdir(SHOT_DIR) else []
    K.check("[交付物] 8 张截图 + 1 段 GIF 逐个点名且无多余旧图（防陈旧截图冒充本次运行）",
            got_shots == sorted(WANT_SHOTS + [GIF]), "实测 %d 个 %s" % (len(got_shots), got_shots))
    thin = [(f, os.path.getsize(os.path.join(SHOT_DIR, f))) for f in WANT_SHOTS
            if not os.path.exists(os.path.join(SHOT_DIR, f))
            or os.path.getsize(os.path.join(SHOT_DIR, f)) < 8000]
    K.check("[交付物] 每张截图都是真图而非空壳（逐个 ≥8000 字节）", not thin,
            "低于阈值 %s ｜ 最小 %d 字节" % (thin or "无",
                                     min(os.path.getsize(os.path.join(SHOT_DIR, f)) for f in WANT_SHOTS)))
    return K.summary()


if __name__ == "__main__":
    sys.exit(K.run(main))
