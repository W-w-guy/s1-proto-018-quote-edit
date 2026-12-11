# -*- coding: utf-8 -*-
"""服务端渲染各帧（内容全进 DOM，JS 只做超权限联动与年付置灰）。

★ 每帧一个独立 HTML 落在 docs/frames/，index.html 用 ?frame= 真跳转。
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import engine as E

CSS = """
*{box-sizing:border-box}body{margin:0;background:#0f172a;color:#e2e8f0;
font:13px/1.6 -apple-system,"Segoe UI","Noto Sans CJK SC",sans-serif}
.wrap{max-width:1440px;margin:0 auto;padding:16px 20px 40px}
h1{font-size:17px;margin:0 0 2px}.sub{color:#94a3b8;font-size:12px}
.bar{display:flex;gap:10px;align-items:center;flex-wrap:wrap;margin:12px 0}
.panel{background:#1e293b;border:1px solid #334155;border-radius:10px;padding:12px;margin-bottom:12px}
.ph{font-weight:600;font-size:13px;border-bottom:1px solid #334155;padding-bottom:6px;margin-bottom:10px}
label{display:block;color:#94a3b8;font-size:11px;margin-bottom:3px}
input,select,textarea{width:100%;background:#0f172a;border:1px solid #334155;color:#e2e8f0;
border-radius:6px;padding:5px 7px;font-size:12px}
input[readonly]{background:#111827;color:#94a3b8}
.cols{display:grid;grid-template-columns:repeat(4,1fr);gap:10px}
table{width:100%;border-collapse:collapse;font-size:12px}
th,td{border-bottom:1px solid #334155;padding:6px 7px;text-align:left}
th{color:#94a3b8;font-weight:500;background:#16213b}
td.num{text-align:right;font-variant-numeric:tabular-nums}
tr.warn td{background:#78350f}tr.warn td:first-child{border-left:3px solid #f59e0b}
.notice{border:1px solid #b45309;background:#451a03;border-radius:8px;padding:7px 10px;margin:8px 0}
.btn{background:#2563eb;color:#fff;border:0;border-radius:8px;padding:6px 13px;cursor:pointer;font-size:12px}
.btn.warn{background:#b45309}.btn[disabled]{background:#334155;color:#64748b;cursor:not-allowed}
.sum{display:grid;grid-template-columns:repeat(5,1fr);gap:10px}
.sum .it{background:#16213b;border-radius:8px;padding:8px 10px}
.sum .k{color:#94a3b8;font-size:11px}.sum .v{font-size:15px;font-variant-numeric:tabular-nums}
.state{padding:36px;text-align:center;border:1px dashed #475569;border-radius:10px}
.scode{color:#f87171;font-weight:600}
.tag{background:#334155;border-radius:999px;padding:2px 9px;font-size:11px}
"""


def _head(frame, title):
    return ['<!doctype html><html lang="zh-CN"><head><meta charset="utf-8">',
            '<meta name="viewport" content="width=device-width,initial-scale=1">',
            "<title>%s</title>" % title, "<style>%s</style></head>" % CSS,
            '<body data-cur-frame="%s">' % frame, '<div class="wrap">']


def _nav(cur):
    L = ['<div class="bar">', '<span class="tag">画板索引</span>',
         '<select id="frameJump">']
    for f in E.FRAMES:
        sel = " selected" if f == cur else ""
        L.append('<option value="%s"%s>%s</option>' % (f, sel, f))
    L += ["</select>",
          '<span class="sub">index.html?frame=xxx 或本下拉可直达任一帧（断网可用）</span>', "</div>"]
    return "\n".join(L)


def _rows_html(rows, warn_idx=None):
    L = ["<table id=\"tblQuote\"><thead><tr>"]
    for c in E.COLS:
        L.append("<th>%s</th>" % c)
    L.append("</tr></thead><tbody>")
    if not rows:
        L.append('<tr><td colspan="9" class="sub">尚未选择房源（见未选房源空态画板）</td></tr>')
    for i, r in enumerate(rows):
        cls = ' class="warn"' if warn_idx and i in warn_idx else ""
        L.append("<tr%s data-row=\"%d\" data-listing=\"%s\">" % (cls, i, r["listing"]))
        cells = [r["ptype"], r["listing"], str(r["qty"]), r["unit"], str(r["months"]),
                 E.money(r["list_price"]), "%.1f%%" % r["discount"],
                 E.money(r["deal_price"]), E.money(r["subtotal"])]
        for j, c in enumerate(cells):
            L.append('<td%s>%s</td>' % (' class="num"' if j >= 2 else "", c))
        L.append("</tr>")
    L += ["</tbody></table>"]
    return "\n".join(L)


def _summary_html(s):
    L = ['<div class="sum" id="sumBox">']
    for k in E.SUMMARY:
        v = s[k]
        txt = ("%d" % v) if k == "押金月数" else E.money(v)
        L.append('<div class="it"><div class="k">%s</div><div class="v" data-sum="%s">%s</div></div>'
                 % (k, k, txt))
    L.append("</div>")
    return "\n".join(L)


def _base_rows(discount=8.0, months=12):
    return [{"ptype": "开放工位", "listing": "FANG-DEMO-001", "qty": 4, "unit": "工位·月",
             "months": months, "list_price": 1200.00, "discount": discount,
             "deal_price": 1200.00 * (100 - discount) / 100,
             "subtotal": 4 * 1200.00 * (100 - discount) / 100 * months}]


def render(frame):
    rows = _base_rows()
    warn = None
    notice = ""
    btn = "保存"
    pay_note = ""
    months = 12
    title = "报价单编辑"

    if frame == "approval":
        rows = _base_rows(discount=18.0)
        warn = [0]
        over = E.over_permission(18.0)
        notice = ('<div class="notice" id="approvalNotice" data-approval="1">'
                  '需审批：超出权限 %.1f 个百分点</div>' % over)
        btn = "提交审批"
        title = "超权限折扣：该行标黄 + 顶部需审批提示 + 按钮变提交审批"
    elif frame == "annual_disabled":
        rows = _base_rows(months=6)
        months = 6
        pay_note = '<div class="sub" id="annualNote" data-annual-disabled="1">租期 6 个月 &lt; 12 个月，年付选项已置灰</div>'
        title = "租期少于 12 个月：年付选项置灰"
    elif frame in [s[0] for s in E.STATES]:
        title = dict(E.STATES)[frame]

    L = _head(frame, "报价单编辑原型 · %s" % title)
    L.append("<h1>报价单编辑（SL-QUOTE-EDIT）</h1>")
    L.append('<div class="sub">路径 /sales/quotes/{id}/edit ｜ 全部金额为虚构值 ｜ 示例空间一号站</div>')
    L.append(_nav(frame))

    # 客户信息区（从线索带入不可改）
    L.append('<div class="panel"><div class="ph">客户信息（从线索带入，不可修改）</div>'
             '<div class="cols">'
             '<div><label>关联线索</label><input readonly value="LEAD-DEMO-0007"></div>'
             '<div><label>企业名称</label><input readonly value="示例数据服务有限公司"></div>'
             '<div><label>联系人</label><input readonly value="张三（虚构）"></div>'
             '<div><label>有效期（天）</label><input readonly id="validDays" value="%d"></div>'
             '</div></div>' % E.VALID_DAYS)

    if frame == "s_empty":
        L.append('<div class="panel"><div class="state" id="stateEmpty" data-state="empty">'
                 '<div class="etitle">未选房源</div>'
                 '<div class="sub">请先在房态中选择房源，报价明细会自动带出目录价。</div>'
                 '<button class="btn" data-action="选择房源">选择房源</button></div></div>')
    elif frame == "s_locked":
        L.append('<div class="panel"><div class="state" id="stateLocked" data-state="locked">'
                 '<div class="etitle">房源已被他人锁定</div>'
                 '<div class="sub">房源 FANG-DEMO-002 正被其他业务员锁定，2 小时内不可报价。</div>'
                 '<button class="btn" data-action="换一个房源">换一个房源</button></div></div>')
    elif frame == "s_rule_missing":
        L.append('<div class="panel"><div class="state" id="stateRuleMissing" data-state="rule_missing">'
                 '<div class="scode">E-PRICE-RULE-MISSING</div>'
                 '<div class="etitle">价格规则缺失，无法报价</div>'
                 '<div class="sub">房源 FANG-DEMO-005 未配置价格规则，请联系定价管理员。</div>'
                 '<button class="btn" data-action="重试">重试</button></div></div>')
    elif frame == "s_save_failed":
        L.append('<div class="panel"><div class="state" id="stateSaveFailed" data-state="save_failed">'
                 '<div class="scode">E-QUOTE-SAVE-500</div>'
                 '<div class="etitle">保存失败</div>'
                 '<div class="sub">服务暂时不可用，已保留你填写的全部内容。</div>'
                 '<button class="btn" data-action="重新保存">重新保存</button></div></div>')
    else:
        L.append('<div class="panel"><div class="ph">报价明细（可增删行）</div>')
        L.append(notice)
        L.append(_rows_html(rows, warn))
        L.append('<div class="bar"><button class="btn" data-action="增行">+ 增加一行</button>'
                 '<span class="sub">目录价由价格规则自动带出，不可手改</span></div>')
        L.append("</div>")

        L.append('<div class="panel"><div class="ph">费用汇总（金额以元显示，保留两位小数）</div>')
        L.append(_summary_html(E.compute(rows)))
        L.append("</div>")

        L.append('<div class="panel"><div class="ph">付款方式与备注</div><div class="cols">')
        L.append('<div><label>付款方式</label><select id="payMode" data-months="%d">' % months)
        for p in E.PAY_MODES:
            dis = " disabled" if (p == "年付" and E.pay_disabled(months)) else ""
            L.append('<option value="%s"%s>%s</option>' % (p, dis, p))
        L.append("</select></div>")
        L.append('<div><label>租期月数</label><input id="months" value="%d"></div>' % months)
        L.append('<div><label>备注</label><input id="remark" value="示例备注"></div>')
        L.append("</div>%s</div>" % pay_note)
        L.append('<div class="bar"><button class="btn%s" id="btnSave" data-save-label="%s">%s</button>'
                 '<span class="sub" id="btnState" data-btn-label="%s"></span></div>'
                 % (" warn" if btn == "提交审批" else "", btn, btn, btn))

    # 右侧 PDF 预览（工单交互要求）
    L.append('<div class="panel"><div class="ph">右侧实时预览：报价单 PDF 版式</div>'
             '<div class="sub" id="pdfPreview" data-pdf-preview="1">'
             '示例数据服务有限公司 ｜ 报价明细 %d 行 ｜ 首期应付 %s 元</div></div>'
             % (len(rows), E.money(E.compute(rows)["首期应付"]) if rows else "0.00"))

    L.append("</div>")   # wrap

    js = """
function fb(){ return /\\/frames\\//.test(location.pathname) ? '' : 'frames/'; }
function goFrame(f){
  if(!f || !/^[a-z0-9_]+$/.test(f)) return;
  location.href = fb() + 'f_' + f + '.html';
}
(function(){
  var m = /[?&]frame=([a-z0-9_]+)/i.exec(location.search || '');
  if(m){ location.replace(fb() + 'f_' + m[1].toLowerCase() + '.html'); }
})();
var fj = document.getElementById('frameJump');
if(fj){ fj.addEventListener('change', function(){ goFrame(fj.value); }); }

// AC2：改折扣 → 超权限则该行标黄 + 顶部需审批 + 按钮变提交审批（真联动，不是静态）
var OWN = %(own)s;
function relink(){
  var inp = document.getElementById('discountInput');
  var rows = document.querySelectorAll('#tblQuote tbody tr[data-row]');
  var over = 0;
  rows.forEach(function(tr){
    var d = tr.getAttribute('data-discount');
    if(d !== null && parseFloat(d) > OWN){ tr.classList.add('warn'); over = Math.max(over, parseFloat(d) - OWN); }
    else { tr.classList.remove('warn'); }
  });
  var box = document.getElementById('approvalNotice');
  var btn = document.getElementById('btnSave');
  if(over > 0){
    if(!box){
      box = document.createElement('div');
      box.id = 'approvalNotice'; box.setAttribute('data-approval','1'); box.className = 'notice';
      var tb = document.getElementById('tblQuote');
      tb.parentNode.insertBefore(box, tb);
    }
    box.textContent = '需审批：超出权限 ' + over.toFixed(1) + ' 个百分点';
    document.body.setAttribute('data-need-approval', '1');
    if(btn){ btn.textContent = '提交审批'; btn.classList.add('warn');
             btn.setAttribute('data-save-label','提交审批');
             document.getElementById('btnState').setAttribute('data-btn-label','提交审批'); }
  } else {
    if(box){ box.parentNode.removeChild(box); }
    document.body.setAttribute('data-need-approval', '0');
    if(btn){ btn.textContent = '保存'; btn.classList.remove('warn');
             btn.setAttribute('data-save-label','保存');
             document.getElementById('btnState').setAttribute('data-btn-label','保存'); }
  }
  document.body.setAttribute('data-over-pct', String(over));
}
// 折扣输入框（演示用：改它就会触发上面对账）
var di = document.getElementById('discountInput');
if(di){ di.addEventListener('input', function(){
  var rows = document.querySelectorAll('#tblQuote tbody tr[data-row]');
  rows.forEach(function(tr){ tr.setAttribute('data-discount', di.value); });
  document.body.setAttribute('data-discount', di.value);
  relink();
}); }
relink();

// AC3：租期月数改变 → 年付选项置灰联动（不是只在某一帧写死 disabled）
var mo = document.getElementById('months');
if(mo){ mo.addEventListener('input', function(){
  var n = parseInt(mo.value, 10) || 0;
  var sel = document.getElementById('payMode');
  var changed = false;
  Array.prototype.forEach.call(sel.options, function(o){
    if(o.value === '年付'){
      var dis = n < 12;
      o.disabled = dis;
      if(dis && sel.value === '年付'){ sel.value = '月付'; changed = true; }
    }
  });
  document.body.setAttribute('data-months', String(n));
  document.body.setAttribute('data-annual-disabled', n < 12 ? '1' : '0');
  var note = document.getElementById('annualNote');
  if(n < 12 && !note){
    note = document.createElement('div'); note.id = 'annualNote';
    note.setAttribute('data-annual-disabled','1'); note.className = 'sub';
    document.getElementById('payMode').parentNode.parentNode.appendChild(note);
  }
  if(note){ note.textContent = n < 12 ? ('租期 ' + n + ' 个月 < 12 个月，年付选项已置灰') : ''; }
}); }
""" % {"own": E.OWN_DISCOUNT_PCT}
    L.append("<script>%s</script>" % js)
    L.append("</body></html>")
    return "\n".join(L)


def write_all(root):
    os.makedirs(os.path.join(root, "docs", "frames"), exist_ok=True)
    n = 0
    for f in E.FRAMES:
        p = os.path.join(root, "docs", "frames", "f_%s.html" % f)
        with open(p, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(render(f))
        n += 1
    idx = render("edit")
    with open(os.path.join(root, "docs", "index.html"), "w", encoding="utf-8", newline="\n") as fh:
        fh.write(idx)
    return n + 1
