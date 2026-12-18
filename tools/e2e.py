# -*- coding: utf-8 -*-
"""真实浏览器端到端验证（playwright + Edge/Chromium）：逐条断言 DOM 状态在点击/输入后真的变了。

用法：python tools/e2e.py            # 跑交互断言，打印 E2E SUMMARY n/n PASS
缺 playwright 或浏览器时打印 UNAVAILABLE 并 rc=3（未跑不等于通过）。
输出会被 report/e2e_win.log 收录，verify.py 的 [E2E] 断言读这份日志。
"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FRAMES = os.path.join(ROOT, "docs", "frames")
OUT = []


def url(name):
    return "file:///" + os.path.join(FRAMES, name).replace("\\", "/")


def check(name, cond, detail=""):
    OUT.append((name, bool(cond), detail))
    print("[%s] E2E %s ｜ %s" % ("PASS" if cond else "FAIL", name, detail))
    return bool(cond)


JS_STATE = """() => ({
  rows: document.querySelectorAll('#tblQuote tbody tr[data-row]').length,
  sum: Array.from(document.querySelectorAll('#sumBox [data-sum]')).map(e=>e.textContent),
  btn: document.getElementById('btnSave').textContent,
  btnlabel: document.getElementById('btnSave').getAttribute('data-save-label'),
  notice: (document.getElementById('approvalNotice')||{}).textContent || null,
  warn: Array.from(document.querySelectorAll('#tblQuote tbody tr[data-row]')).map(t=>t.classList.contains('warn')),
  need: document.body.getAttribute('data-need-approval'),
  over: document.body.getAttribute('data-over-pct'),
  pdf: document.getElementById('pdfPreview').getAttribute('data-pdf-first'),
  pdfrows: document.getElementById('pdfPreview').getAttribute('data-pdf-rows'),
  months: document.body.getAttribute('data-months'),
  annual: document.body.getAttribute('data-annual-disabled'),
  valid: document.getElementById('validDays').value
})"""

ANSEL_DIS = """() => document.querySelector('#payMode option[value="年付"]').disabled"""


def main():
    try:
        from playwright.sync_api import sync_playwright
    except Exception as e:
        print("UNAVAILABLE playwright 未安装：%s（未跑，不算通过）" % type(e).__name__)
        return 3
    with sync_playwright() as pw:
        b = None
        for kw in ({"channel": "msedge"}, {}):
            try:
                b = pw.chromium.launch(headless=True, **kw)
                break
            except Exception:
                continue
        if b is None:
            print("UNAVAILABLE 本机起不了 Chromium/Edge 无头浏览器（未跑，不算通过）")
            return 3
        pg = b.new_page(viewport={"width": 1560, "height": 1000})
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(url("f_edit.html"))
        pg.wait_for_timeout(250)
        st = lambda: pg.evaluate(JS_STATE)
        s0 = st()

        check("E01 首屏 2 行明细 + 9 列 + 汇总 5 项由引擎同源渲染",
              s0["rows"] == 2 and pg.evaluate("document.querySelectorAll('#tblQuote thead th').length") == 9
              and s0["sum"] == ["691200.00", "36288.00", "41472.00", "2", "734784.00"],
              "行数=%s 表头列数=%s 汇总=%s" % (s0["rows"], pg.evaluate("document.querySelectorAll('#tblQuote thead th').length"), s0["sum"]))

        box = pg.evaluate("""() => { const a=document.getElementById('editor').getBoundingClientRect();
                                        const b=document.getElementById('pdfSide').getBoundingClientRect();
                                        return [Math.round(a.left), Math.round(a.right), Math.round(b.left), Math.round(b.width),
                                                 Math.round(document.querySelector('.layout').getBoundingClientRect().width)]; }""")
        check("E02 预览区在编辑区右侧（bbox 左边界 > 编辑区右边界）且是 PDF 纸面版式",
              box[2] >= box[1] and box[3] >= 300
              and pg.evaluate("document.querySelectorAll('#pdfPreview .pdf-page').length") == 1
              and "报 价 单" in pg.inner_text("#pdfPreview"),
              "编辑区 [%s..%s] 预览区左边界=%s 宽=%s 布局宽=%s ｜ pdf-page=%s"
              % (box[0], box[1], box[2], box[3], box[4],
                 pg.evaluate("document.querySelectorAll('#pdfPreview .pdf-page').length")))

        # ---- AC2：折扣输入超权限 ----
        pg.fill("#discountInput", "18")
        pg.wait_for_timeout(200)
        s1 = st()
        check("E03 AC2 折扣填 18 后：第 1 行标黄 + 顶部「需审批：超出权限 8.0 个百分点」+ 按钮变「提交审批」",
              s1["warn"] == [True, False] and s1["notice"] == "需审批：超出权限 8.0 个百分点"
              and s1["btn"] == "提交审批" and s1["btnlabel"] == "提交审批" and s1["need"] == "1",
              "warn=%s notice=%r btn=%r label=%r need=%r" % (s1["warn"], s1["notice"], s1["btn"], s1["btnlabel"], s1["need"]))
        check("E03b 超权限后金额同步重算（折扣总额 36288.00→42048.00、首期应付 734784.00→729024.00、PDF 预览同步）",
              s1["sum"][1] == "42048.00" and s1["sum"][4] == "729024.00" and s1["pdf"] == "729024.00",
              "折扣总额=%s 首期应付=%s pdf=%s" % (s1["sum"][1], s1["sum"][4], s1["pdf"]))
        check("E03c 提示位于页面顶部（noticeArea 在 layout 之前，DOM 顺序在前）",
              pg.evaluate("""() => { const n=document.getElementById('approvalNotice');
                                      const l=document.querySelector('.layout');
                                      return !!(n && (n.compareDocumentPosition(l) & Node.DOCUMENT_POSITION_FOLLOWING)); }"""),
              "approvalNotice 在 layout 之前")
        pg.fill("#discountInput", "10")
        pg.wait_for_timeout(150)
        s2 = st()
        check("E04 边界：折扣恰 10.0% 不触发（无标黄/无提示/按钮仍是保存）",
              s2["warn"] == [False, False] and s2["notice"] is None and s2["btn"] == "保存",
              "warn=%s notice=%r btn=%r" % (s2["warn"], s2["notice"], s2["btn"]))
        pg.fill("#discountInput", "10.1")
        pg.wait_for_timeout(150)
        s3 = st()
        check("E05 边界：10.1% 触发（超出 0.1 个百分点）",
              s3["warn"] == [True, False] and s3["notice"] == "需审批：超出权限 0.1 个百分点" and s3["over"] == "0.1",
              "warn=%s notice=%r over=%r" % (s3["warn"], s3["notice"], s3["over"]))
        pg.fill("#discountInput", "8")
        pg.wait_for_timeout(150)
        s4 = st()
        check("E06 改回 8% → 标黄与提示消失、按钮恢复「保存」、金额回到 734784.00",
              s4["warn"] == [False, False] and s4["notice"] is None and s4["btn"] == "保存"
              and s4["need"] == "0" and s4["sum"][4] == "734784.00",
              "warn=%s notice=%r btn=%r 首期应付=%s" % (s4["warn"], s4["notice"], s4["btn"], s4["sum"][4]))

        # ---- 增删行 ----
        pg.click("#btnAddRow")
        pg.wait_for_timeout(150)
        s5 = st()
        check("E07 点「+ 增加一行」后明细 2→3 行，目录总价 691200.00→748800.00，PDF 预览行数同步",
              s5["rows"] == 3 and s5["sum"][0] == "748800.00" and s5["pdfrows"] == "3",
              "rows=%s 目录总价=%s pdfrows=%s" % (s5["rows"], s5["sum"][0], s5["pdfrows"]))
        pg.click('#tblQuote tbody tr[data-row="2"] [data-action="删行"]')
        pg.wait_for_timeout(150)
        s6 = st()
        check("E08 点第 3 行「删除」后 3→2 行，目录总价回到 691200.00",
              s6["rows"] == 2 and s6["sum"][0] == "691200.00",
              "rows=%s 目录总价=%s" % (s6["rows"], s6["sum"][0]))

        # ---- 房源/产品/单位联动 ----
        pg.select_option('#tblQuote tbody tr[data-row="1"] select[data-f="listing"]', "FANG-DEMO-003")
        pg.wait_for_timeout(200)
        row1 = pg.evaluate("""() => { const tr=document.querySelector('#tblQuote tbody tr[data-row="1"]');
          return [tr.getAttribute('data-ptype'), tr.querySelector('select[data-f=unit]').value,
                  tr.querySelector('[data-cell=list_price]').textContent,
                  document.querySelectorAll('#sumBox [data-sum]')[4].textContent]; }""")
        check("E09 改房源编号为 FANG-DEMO-003 → 产品类型「独立办公室」/计价单位「平方米·月」/目录价 95.00 自动带出，首期应付 788488.00",
              row1 == ["独立办公室", "平方米·月", "95.00", "788488.00"], "实测=%s" % row1)
        pg.select_option('#tblQuote tbody tr[data-row="1"] select[data-f="listing"]', "FANG-DEMO-004")
        pg.wait_for_timeout(150)
        opts = pg.evaluate("""() => { const sel=document.querySelector('#tblQuote tbody tr[data-row="0"] select[data-f=listing]');
          return Array.from(sel.options).map(o=>o.value+':'+(o.disabled?'disabled':'ok')); }""")
        check("E10 房源下拉取自房态 5 条，被锁定与价格规则缺失的两条 disabled",
              opts == ["FANG-DEMO-001:ok", "FANG-DEMO-002:disabled", "FANG-DEMO-003:ok",
                       "FANG-DEMO-004:ok", "FANG-DEMO-005:disabled"], "逐项=%s" % opts)
        pt = pg.evaluate("""() => Array.from(document.querySelector('#tblQuote tbody tr[data-row="0"] select[data-f=ptype]').options).map(o=>o.value)""")
        un = pg.evaluate("""() => Array.from(document.querySelector('#tblQuote tbody tr[data-row="0"] select[data-f=unit]').options).map(o=>o.value)""")
        check("E11 空间产品类型 5 个选项、计价单位 3 个选项与工单点名逐字一致（含整层/会议室套餐/平方米·月）",
              pt == ["开放工位", "固定工位", "独立办公室", "整层", "会议室套餐"]
              and un == ["工位·月", "平方米·月", "小时"], "产品类型=%s 计价单位=%s" % (pt, un))

        # ---- 数量 → 汇总与预览同步 ----
        pg.fill('#tblQuote tbody tr[data-row="0"] input[data-f="qty"]', "8")
        pg.wait_for_timeout(150)
        s7 = st()
        check("E12 改第 1 行数量 4→8：首期应付 734784.00→794432.00 且与右侧 PDF 预览 data-pdf-first 相等",
              s7["sum"][4] == "794432.00" and s7["pdf"] == "794432.00",
              "汇总=%s pdf=%s" % (s7["sum"][4], s7["pdf"]))
        pg.fill('#tblQuote tbody tr[data-row="0"] input[data-f="qty"]', "4")
        pg.wait_for_timeout(120)

        # ---- AC3 年付置灰 ----
        pg.fill('#tblQuote tbody tr[data-row="0"] input[data-f="months"]', "6")
        pg.wait_for_timeout(150)
        dis1 = pg.evaluate(ANSEL_DIS)
        other_enabled = pg.evaluate("""() => Array.from(document.querySelector('#payMode').options).filter(o=>o.value!=='年付').every(o=>!o.disabled)""")
        check("E13 AC3 把租期改到 6 个月：年付 option 变 disabled，其余三种仍可选",
              dis1 is True and other_enabled is True, "年付 disabled=%s 其余可选=%s" % (dis1, other_enabled))
        pg.fill('#tblQuote tbody tr[data-row="0"] input[data-f="months"]', "12")
        pg.wait_for_timeout(150)
        check("E14 AC3 改回 12 个月：年付恢复可选（同一条规则的另一侧）",
              pg.evaluate(ANSEL_DIS) is False, "年付 disabled=%s" % pg.evaluate(ANSEL_DIS))

        # ---- 有效期 ----
        vd = pg.evaluate("""() => { const el=document.getElementById('validDays');
          return [el.value, el.readOnly, el.disabled, el.type]; }""")
        check("E15 有效期输入框默认 15 天且可修改（不是 readonly）",
              vd == ["15", False, False, "number"], "实测 value/readOnly/disabled/type=%s" % vd)
        pg.fill("#validDays", "20")
        pg.wait_for_timeout(150)
        check("E16 把有效期改成 20 → body[data-valid-days]=20 且 PDF 预览页眉出现「有效期：20 天」",
              pg.evaluate("document.body.getAttribute('data-valid-days')") == "20"
              and "有效期：20 天" in pg.inner_text("#pdfPreview"),
              "data-valid-days=%s 预览含20天=%s"
              % (pg.evaluate("document.body.getAttribute('data-valid-days')"), "有效期：20 天" in pg.inner_text("#pdfPreview")))

        # ---- 目录价不可手改 ----
        ro = pg.evaluate("""() => { const c=document.querySelector('#tblQuote tbody tr[data-row="0"] [data-cell=list_price]');
          return [c.tagName, c.querySelectorAll('input,select').length]; }""")
        check("E17 目录价列是不可编辑的 output（没有 input/select，价格规则带出不可手改）",
              ro == ["OUTPUT", 0], "标签=%s 子输入数=%s" % (ro[0], ro[1]))

        # ---- 8 帧都能打开、无 JS 报错；报错帧在索引里 ----
        frames = ["f_edit.html", "f_approval.html", "f_annual_disabled.html", "f_s_empty.html",
                  "f_s_locked.html", "f_s_rule_missing.html", "f_s_save_failed.html", "f_s_error.html"]
        bad_frames = []
        for f in frames:
            pg.goto(url(f))
            pg.wait_for_timeout(120)
            if not os.path.exists(os.path.join(FRAMES, f)):
                bad_frames.append(f + ":missing")
        err = pg.goto(url("f_s_error.html"))
        pg.wait_for_timeout(150)
        code = pg.evaluate("(document.getElementById('stateError')||{}).getAttribute ? document.getElementById('stateError').getAttribute('data-state') : null")
        txt = pg.inner_text("body")
        pg.goto(url("f_edit.html"))
        pg.wait_for_timeout(150)
        opts2 = pg.evaluate("() => Array.from(document.querySelectorAll('#frameJump option')).map(o=>o.value)")
        check("E18 8 帧都在包内、画板索引下拉列全 8 帧（含 s_error），报错帧 data-state=error 且含 E-QUOTE-500",
              not bad_frames and opts2 == ["edit", "approval", "annual_disabled", "s_empty", "s_locked",
                                           "s_rule_missing", "s_save_failed", "s_error"]
              and code == "error" and "E-QUOTE-500" in txt,
              "索引选项=%s ｜ 报错帧 data-state=%r ｜ 含 E-QUOTE-500=%s" % (opts2, code, "E-QUOTE-500" in txt))
        check("E19 全程无 JS 运行时报错（pageerror 计数 0）", len(errs) == 0, "pageerror=%s" % errs[:2])
        b.close()
    bad = [x for x in OUT if not x[1]]
    print("E2E SUMMARY %d/%d PASS" % (len(OUT) - len(bad), len(OUT)))
    # 落一份可随交付包走的报告（docs/ 会进 zip；report/ 不进）
    rp = os.path.join(ROOT, "docs", "e2e_report.txt")
    with open(rp, "w", encoding="utf-8", newline="\n") as f:
        f.write("E2E 真实浏览器（playwright + Edge/Chromium 无头）运行记录\n")
        f.write("被断言对象：docs/frames/*.html（8 帧）；截图与录屏由 tools/shots.py 产出\n")
        for name, ok, detail in OUT:
            f.write("[%s] %s ｜ %s\n" % ("PASS" if ok else "FAIL", name, detail))
        f.write("E2E SUMMARY %d/%d PASS\n" % (len(OUT) - len(bad), len(OUT)))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
