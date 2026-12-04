# -*- coding: utf-8 -*-
"""页面渲染：内容一律由 Python 服务端渲染进 HTML（不靠 JS 填充）。

这条是硬约束：JS 只做交互（切页签、增删行提示），正文与表格必须在不执行 JS 时
就能被 grep 到——否则断网双击打开是空白，截图截到的也只是 JS 偶然跑通的结果。
"""
import engine as E
from kitlib import html as H

BASE_CSS = """
*{box-sizing:border-box}body{margin:0;font:14px/1.6 -apple-system,"Segoe UI","Microsoft YaHei",sans-serif;
background:#f5f6f8;color:#1f2329}
.wrap{display:flex;gap:16px;padding:16px;align-items:flex-start}
.main{flex:1;min-width:0}.side{width:420px;flex:none}
.panel{background:#fff;border:1px solid #e5e6eb;border-radius:6px;padding:14px 16px;margin-bottom:12px}
.panel h3{margin:0 0 10px;font-size:15px}
.req::after{content:" *";color:#d54941}
.row{display:flex;gap:12px;flex-wrap:wrap}
.fld{flex:1;min-width:150px;margin-bottom:8px}
.fld label{display:block;color:#646a73;font-size:12px;margin-bottom:3px}
.fld .val{border:1px solid #d9dbe0;border-radius:4px;padding:6px 8px;background:#fafbfc}
.fld .val.ro{background:#f2f3f5;color:#646a73}
.fld .val.num{text-align:right;font-variant-numeric:tabular-nums}
table{border-collapse:collapse;width:100%;font-size:13px}
th,td{border:1px solid #e5e6eb;padding:7px 8px;text-align:left;vertical-align:middle}
th{background:#f7f8fa;font-weight:600;white-space:nowrap}
td.num,th.num{text-align:right;font-variant-numeric:tabular-nums}
tr.warn td{background:#fff7e8}
tr.warn td:first-child{border-left:3px solid #ed7b2f}
.banner{background:#fff1e9;border:1px solid #ed7b2f;color:#b2551f;border-radius:4px;
padding:8px 12px;margin-bottom:12px;font-weight:600}
.banner.info{background:#e8f3ff;border-color:#0052d9;color:#184b9e;font-weight:400}
.btn{display:inline-block;border:1px solid #d9dbe0;background:#fff;border-radius:4px;
padding:7px 16px;font-size:14px;cursor:pointer}
.btn.pri{background:#0052d9;border-color:#0052d9;color:#fff}
.btn.appr{background:#ed7b2f;border-color:#ed7b2f;color:#fff}
.btn.dis,.opt.dis{opacity:.45;cursor:not-allowed;filter:grayscale(1)}
.opt{display:inline-block;border:1px solid #d9dbe0;border-radius:4px;padding:5px 14px;
margin-right:8px;font-size:13px;background:#fff}
.opt.on{background:#e8f3ff;border-color:#0052d9;color:#0052d9;font-weight:600}
.hint{color:#8a8f99;font-size:12px}
.sum td{font-variant-numeric:tabular-nums}.sum td:first-child{width:130px;color:#646a73}
.sum tr.tot td{background:#f7f8fa;font-weight:700;font-size:15px}
.state{background:#fff;border:1px dashed #d9dbe0;border-radius:6px;padding:38px 20px;text-align:center}
.state .big{font-size:30px;margin-bottom:8px}
.badge{display:inline-block;border-radius:10px;padding:1px 9px;font-size:12px;
background:#fff1e9;color:#b2551f;border:1px solid #ed7b2f;margin-left:6px}
.pdf{background:#fff;border:1px solid #d9dbe0;border-radius:4px;padding:18px;font-size:12px}
.pdf h4{margin:0 0 10px;font-size:15px;text-align:center;letter-spacing:2px}
.pdf .kv{color:#646a73}.pdf table{font-size:11px}
.pdf th,.pdf td{padding:4px 6px}
.frames{display:flex;flex-wrap:wrap;gap:12px;padding:16px}
.frame{background:#fff;border:1px solid #e5e6eb;border-radius:6px;padding:10px;
width:calc(50% - 6px)}
.frame h4{margin:0 0 8px;font-size:13px;color:#0052d9}
.frame .mini{transform-origin:top left}
.tag{font-size:11px;color:#8a8f99}
"""


def _field(label, val, ro=False, cls=""):
    return ('<div class="fld"><label>%s</label><div class="val%s%s">%s</div></div>'
            % (label, " ro" if ro else "", " num" if cls == "num" else "", H.esc(val)))


NUM_COLS = ("数量", "租期月数", "目录价", "折扣率", "成交单价", "小计")


def _head_section():
    h = E.QUOTE_HEAD
    title = ('<div class="panel"><h3>报价单 %s <span class="tag">SL-QUOTE-EDIT · '
             '/sales/quotes/%s/edit</span></h3><div class="row">'
             % (H.esc(h["quote_no"]), H.esc(h["quote_no"])))
    body = (_field("关联线索", h["lead"], ro=True) + _field("企业名称", h["enterprise"], ro=True)
            + _field("联系人", h["contact"], ro=True) + _field("负责销售", h["owner"], ro=True))
    return (title + body + '</div><div class="hint">客户信息区从线索带入，不可编辑。</div></div>')


def _th(name):
    c = ' class="num"' if name in NUM_COLS else ""
    return "<th%s>%s</th>" % (c, name)


def _lines_table(lines, role, warn_ids):
    th = "".join(_th(n) for n in E.COLUMN_NAMES)
    out = []
    for ln in lines:
        meta = E.LISTINGS[ln["listing"]]
        deal = E.deal_unit_fen(meta["catalog_fen"], ln["discount_bp"])
        st = E.subtotal_fen(meta["catalog_fen"], ln["discount_bp"],
                            ln["qty"], ln["term_months"])
        is_warn = ln["line_id"] in warn_ids
        cls = ' class="warn"' if is_warn else ""
        badge = '<span class="badge">需审批</span>' if is_warn else ""
        out.append('<tr%s data-line="%s" data-warn="%d">'
                   '<td>%s%s</td><td>%s</td><td class="num">%d</td><td>%s</td>'
                   '<td class="num">%d</td><td class="num">%s</td>'
                   '<td class="num">%.2f%%</td><td class="num">%s</td>'
                   '<td class="num">%s</td></tr>'
                   % (cls, ln["line_id"], 1 if is_warn else 0,
                      H.esc(meta["product"]), badge, H.esc(ln["listing"]), ln["qty"],
                      H.esc(meta["unit"]), ln["term_months"], E.yuan(meta["catalog_fen"]),
                      ln["discount_bp"] / 100.0, E.yuan(deal), E.yuan(st)))
    return ('<div class="panel"><h3>报价明细</h3>'
            '<table class="tbl" data-colcount="9" data-cols="%s">'
            '<thead><tr>%s</tr></thead><tbody>%s</tbody></table>'
            '<div class="hint">目录价由价格规则自动带出，不可手改；每行可删除，表尾可新增行。</div>'
            '</div>' % ("|".join(E.COLUMN_NAMES), th, "".join(out)))


def _summary(s):
    n = E.SUMMARY_NAMES
    rows = [(n[0], E.yuan(s["catalog_total_fen"])),
            (n[1], E.yuan(s["discount_total_fen"])),
            (n[2], E.yuan(s["property_fee_fen"])),
            (n[3], "%d 个月" % s["deposit_months"]),
            (n[4], E.yuan(s["first_payment_fen"]))]
    body = "".join('<tr data-sum="%s"><td>%s</td><td class="num">%s</td></tr>' % (k, k, v)
                   for k, v in rows)
    return ('<div class="panel"><h3>费用汇总</h3>'
            '<table class="sum" data-sumcount="5" data-sums="%s">%s</table></div>'
            % ("|".join(E.SUMMARY_NAMES), body))


def _pay_and_term(term_months):
    opts = []
    for m in E.PAY_METHODS:
        dis = (m == "年付" and E.annual_disabled(term_months))
        cls = "opt" + (" dis" if dis else (" on" if m == "月付" else ""))
        attr = ' disabled="disabled" aria-disabled="true"' if dis else ' aria-disabled="false"'
        opts.append('<span class="%s" data-pay="%s"%s>%s</span>' % (cls, m, attr, m))
    return ('<div class="panel"><h3>付款方式与有效期</h3>'
            '<div class="fld"><label>付款方式</label>%s</div>'
            '<div class="row">%s%s</div>'
            '<div class="hint" data-annual-rule="1">租期少于 %d 个月时年付选项置灰。</div>'
            '</div>' % ("".join(opts),
                        _field("租期月数", "%d 个月" % term_months),
                        _field("有效期", "%d 天（默认）" % E.VALID_DAYS),
                        E.ANNUAL_MIN_MONTHS))


def _remark():
    return ('<div class="panel"><h3>备注</h3><div class="fld">'
            '<div class="val ro">本报价单为虚构示例，金额与房源均非真实数据；'
            '折扣超出本人权限时需提交审批。</div></div></div>')


def _pdf_preview(lines, s):
    rows = []
    for ln in lines:
        meta = E.LISTINGS[ln["listing"]]
        st = E.subtotal_fen(meta["catalog_fen"], ln["discount_bp"], ln["qty"], ln["term_months"])
        rows.append("<tr><td>%s</td><td>%s</td><td class=\"num\">%d</td><td>%s</td>"
                    "<td class=\"num\">%d</td><td class=\"num\">%s</td><td class=\"num\">%s</td></tr>"
                    % (H.esc(meta["product"]), H.esc(ln["listing"]), ln["qty"],
                       H.esc(meta["unit"]), ln["term_months"],
                       E.yuan(E.deal_unit_fen(meta["catalog_fen"], ln["discount_bp"])),
                       E.yuan(st)))
    tot = ('<tr><td colspan="6">首期应付</td><td class="num">%s</td></tr>'
           % E.yuan(s["first_payment_fen"]))
    return ('<div class="panel"><h3>右侧实时预览（PDF 版式）</h3><div class="pdf" data-pdf="1">'
            '<h4>报 价 单</h4>'
            '<div class="kv">客户：%s ｜ 联系人：%s ｜ 有效期：%d 天</div>'
            '<table><thead><tr><th>产品</th><th>房源</th><th>数量</th><th>单位</th>'
            '<th>租期</th><th>成交单价</th><th>小计</th></tr></thead>'
            '<tbody>%s%s</tbody></table>'
            '<div class="kv" style="margin-top:8px">目录总价 %s ／ 折扣总额 %s ／ 物业费 %s ／ '
            '押金 %d 个月</div></div></div>'
            % (H.esc(E.QUOTE_HEAD["enterprise"]), H.esc(E.QUOTE_HEAD["contact"]),
               E.VALID_DAYS, "".join(rows), tot, E.yuan(s["catalog_total_fen"]),
               E.yuan(s["discount_total_fen"]), E.yuan(s["property_fee_fen"]),
               s["deposit_months"]))


def _banner(over_bp_by_line, role):
    """顶部审批提示。over_bp_by_line: [(line_id, 超出百分点), ...]"""
    if not over_bp_by_line:
        return ""
    gap = max(g for _, g in over_bp_by_line)
    limit = E.ROLE_DISCOUNT_LIMIT_BP.get(role, 0) / 100.0
    return ('<div class="banner" data-banner="approval">需审批：超出权限 %.0f 个百分点'
            '<span class="tag">（%s 折扣上限 %.0f%%，本单最低折扣对应超出 %d bp）</span></div>'
            % (gap, role, limit, int(round(gap * 100))))


def _actions(needs_approval):
    if needs_approval:
        return ('<div class="panel" data-actions="1"><span class="btn appr" '
                'data-save-label="提交审批">提交审批</span>'
                '<span class="btn dis" data-save-label="保存">保存（暂不可用）</span>'
                '<div class="hint">存在超出本人权限的折扣行，保存按钮已变为「提交审批」。</div></div>')
    return ('<div class="panel" data-actions="1"><span class="btn pri" '
            'data-save-label="保存">保存</span>'
            '<span class="btn" data-save-label="取消">取消</span></div>')


def _state_frame(kind):
    m = {
        "nolisting": ("未选房源", "明细表还没有任何一行，先选择一个房源再报价。",
                      "去选择房源", "data-state=\"empty-listing\""),
        "locked": ("房源已被他人锁定", "房源 C-1502 已被 招商顾问乙 锁定至 2026-05-20 18:00，"
                                     "当前无法加入报价。", "换一个房源", "data-state=\"locked\""),
        "nopricerule": ("价格规则缺失，无法报价", "房源 F-0999 在当前生效期内没有匹配的价格规则，"
                                                "目录价无法带出，本行不能加入报价。",
                        "联系价格管理员", "data-state=\"no-rule\""),
        "savefail": ("保存失败", "网络异常：请求超时（虚构）。本次修改未落库，请重试。",
                     "重试保存", "data-state=\"save-fail\""),
        "error": ("页面加载失败", "接口返回 500（虚构）。", "重新加载", "data-state=\"error\""),
        "loading": ("加载中", "正在读取报价单与房源价格规则……", "骨架屏", "data-state=\"loading\""),
    }
    t, d, btn, attr = m[kind]
    return ('<div class="state" %s><div class="big">%s</div><div>%s</div>'
            '<div style="margin-top:16px"><span class="btn">%s</span></div></div>'
            % (attr, t, d, btn))


def build(frame="main"):
    """渲染一帧。frame 决定这一帧展示什么状态。"""
    role = E.QUOTE_HEAD["role"]
    lines = list(E.CASES)
    term = lines[0]["term_months"]

    if frame == "over":
        lines = [dict(l) for l in E.CASES]
        lines[1]["discount_bp"] = 1500          # 15%：超出招商顾问 5% 上限
    elif frame == "annual6":
        lines = [dict(l, term_months=6) for l in E.CASES]
        term = 6
    elif frame == "annual12":
        lines = [dict(l, term_months=12) for l in E.CASES]
        term = 12

    warn = []
    for ln in lines:
        ov, gap = E.over_limit(ln["discount_bp"], role)
        if ov:
            warn.append((ln["line_id"], gap))
    s = E.compute_summary(lines, role)
    warn_ids = {lid for lid, _ in warn}

    if frame in ("nolisting", "locked", "nopricerule", "savefail", "error", "loading"):
        body = ('<div class="wrap"><div class="main">' + _head_section()
                + _state_frame(frame) + '</div><div class="side">'
                + _pdf_preview([], dict(catalog_total_fen=0, discount_total_fen=0,
                                        property_fee_fen=0, deposit_months=0,
                                        first_payment_fen=0)) + '</div></div>')
        return H.page("报价单编辑 · %s" % frame, BASE_CSS, body,
                      data_json='{"frame":"%s"}' % frame)

    savefail_banner = ('<div class="banner" data-banner="save-fail">保存失败：请求超时（虚构）'
                       '，本次修改未落库。<span class="btn" style="margin-left:12px">重试</span></div>'
                       if frame == "savefail" else "")
    body = ('<div class="wrap"><div class="main">'
            + _head_section() + _banner(warn, role) + savefail_banner
            + _lines_table(lines, role, warn_ids) + _summary(s)
            + _pay_and_term(term) + _remark() + _actions(s["needs_approval"])
            + '</div><div class="side">' + _pdf_preview(lines, s) + '</div></div>')
    return H.page("报价单编辑 · %s" % frame, BASE_CSS, body,
                  data_json='{"frame":"%s","needs_approval":%s}'
                            % (frame, "true" if s["needs_approval"] else "false"))


FRAMES = ["main", "over", "annual12", "annual6", "nolisting", "locked",
          "nopricerule", "savefail", "loading", "error"]
