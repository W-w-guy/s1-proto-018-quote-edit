# -*- coding: utf-8 -*-
"""服务端渲染：可点击原型（左编辑区 + 右侧 PDF 版式预览）+ 状态画板 + 交互脚本。

★ 内容全部服务端渲染进 DOM（不执行 JS 也能 grep 到表头、金额与预览）；
  JS 负责：每行折扣率输入 → 标黄/需审批提示/按钮变提交审批；增删行；改房源带出目录价；
  改数量/租期重算小计与 5 项汇总；右侧 PDF 预览实时同步；租期 <12 月年付置灰；有效期可改。
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import engine as E

CSS = """
*{box-sizing:border-box}body{margin:0;background:#0f172a;color:#e2e8f0;
font:13px/1.55 -apple-system,"Segoe UI","Noto Sans CJK SC","Microsoft YaHei",sans-serif}
.wrap{max-width:1560px;margin:0 auto;padding:14px 18px 30px}
h1{font-size:17px;margin:0 0 2px}.sub{color:#94a3b8;font-size:12px}
.bar{display:flex;gap:10px;align-items:center;flex-wrap:wrap;margin:10px 0}
.layout{display:grid;grid-template-columns:minmax(0,1fr) 430px;gap:16px;align-items:start}
.panel{background:#1e293b;border:1px solid #334155;border-radius:10px;padding:12px;margin-bottom:12px}
.ph{font-weight:600;font-size:13px;border-bottom:1px solid #334155;padding-bottom:6px;margin-bottom:10px}
label{display:block;color:#94a3b8;font-size:11px;margin-bottom:3px}
input,select,textarea{width:100%;background:#0f172a;border:1px solid #334155;color:#e2e8f0;
border-radius:6px;padding:4px 6px;font-size:12px}
input[readonly]{background:#111827;color:#94a3b8}
output{display:inline-block;font-variant-numeric:tabular-nums}
.cols{display:grid;grid-template-columns:repeat(4,1fr);gap:10px}
table{width:100%;border-collapse:collapse;font-size:12px}
th,td{border-bottom:1px solid #334155;padding:5px 6px;text-align:left;vertical-align:top}
th{color:#94a3b8;font-weight:500;background:#16213b;white-space:nowrap}
td.num{text-align:right;font-variant-numeric:tabular-nums}
td select,td input{min-width:0}
tr.warn td{background:#78350f}
tr.warn td:first-child{box-shadow:inset 3px 0 0 #f59e0b}
.notice{border:1px solid #f59e0b;background:#451a03;color:#fde68a;border-radius:8px;padding:8px 12px;margin:0 0 10px;font-weight:600}
.btn{background:#2563eb;color:#fff;border:0;border-radius:8px;padding:6px 13px;cursor:pointer;font-size:12px}
.btn.warn{background:#b45309}.btn[disabled]{background:#334155;color:#64748b;cursor:not-allowed}
.btn.ghost{background:#334155}
.del{background:#334155;color:#cbd5e1;border:0;border-radius:5px;padding:2px 6px;font-size:11px;cursor:pointer;margin-top:3px}
.sum{display:grid;grid-template-columns:repeat(5,1fr);gap:10px}
.sum .it{background:#16213b;border-radius:8px;padding:8px 10px}
.sum .k{color:#94a3b8;font-size:11px}.sum .v{font-size:15px;font-variant-numeric:tabular-nums}
.state{padding:34px;text-align:center;border:1px dashed #475569;border-radius:10px}
.etitle{font-size:15px;font-weight:600;margin:6px 0}
.scode{color:#f87171;font-weight:600}
.tag{background:#334155;border-radius:999px;padding:2px 9px;font-size:11px}
aside#pdfSide{position:sticky;top:10px}
.pdf-page{background:#fff;color:#111827;border-radius:4px;padding:16px 16px 12px;
box-shadow:0 6px 18px rgba(0,0,0,.45);font-family:Georgia,"Songti SC","SimSun",serif}
.pdf-hd{display:flex;justify-content:space-between;align-items:baseline;border-bottom:2px solid #111827;padding-bottom:6px}
.pdf-t{font-size:19px;font-weight:700;letter-spacing:3px}
.pdf-s{font-size:10px;color:#6b7280;letter-spacing:1px}
.pdf-meta{font-size:11px;color:#374151;margin:8px 0 10px;line-height:1.7}
.pdf-tbl{width:100%;border-collapse:collapse;font-size:10px}
.pdf-tbl th,.pdf-tbl td{border-bottom:.5px solid #9ca3af;padding:3px 3px;text-align:left;color:#111827}
.pdf-tbl th{background:#f3f4f6;font-weight:600}
.pdf-tbl td.n,.pdf-tbl th.n{text-align:right;font-variant-numeric:tabular-nums}
.pdf-tbl tr.warn td{background:#fef3c7}
.pdf-sum{display:grid;grid-template-columns:repeat(5,1fr);gap:4px;margin-top:10px;font-size:10px}
.pdf-sum .k{color:#6b7280}.pdf-sum .v{font-weight:700;font-size:11px;font-variant-numeric:tabular-nums}
.pdf-ft{margin-top:10px;border-top:1px solid #d1d5db;padding-top:6px;font-size:9px;color:#6b7280}
"""


def esc(x):
    return (str(x).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
            .replace('"', "&quot;"))


def _head(title, frame):
    return ('<!doctype html><html lang="zh-CN"><head><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width,initial-scale=1">'
            '<title>%s</title><style>%s</style></head>'
            '<body data-cur-frame="%s" data-need-approval="0" data-rows="0">'
            '<div class="wrap">' % (esc(title), CSS, esc(frame)))


def _nav(cur):
    L = ['<div class="bar"><span class="tag">画板索引</span>',
         '<select id="frameJump" style="width:auto">']
    for f in E.FRAMES:
        sel = " selected" if f == cur else ""
        L.append('<option value="%s"%s>%s</option>' % (f, sel, f))
    L += ['</select>',
          '<span class="sub">index.html?frame=xxx 或本下拉可直达任一帧（断网可用）</span>',
          '</div>']
    return "".join(L)


def _row_html(r, i):
    lopts = []
    for L in E.LISTINGS:
        dis = "" if L["status"] == "unlocked" else " disabled"
        label = "%s · %s · %s" % (L["id"], L["site"], L["ptype"])
        if dis:
            label += "（%s）" % E.LISTING_STATUS_TEXT[L["status"]]
        lopts.append('<option value="%s"%s%s>%s</option>'
                     % (L["id"], " selected" if L["id"] == r["listing"] else "", dis, esc(label)))
    popts = "".join('<option value="%s"%s>%s</option>'
                    % (p, " selected" if p == r["ptype"] else "", esc(p)) for p in E.PRODUCT_TYPES)
    uopts = "".join('<option value="%s"%s>%s</option>'
                    % (u, " selected" if u == r["unit"] else "", esc(u)) for u in E.UNITS)
    warn = ' class="warn"' if E.over_permission(r["discount"]) > 0 else ""
    disc_id = ' id="discountInput"' if i == 0 else ""
    lf = E.fen(r["list_price"])
    return (
        '<tr%s data-row="%d" data-listing="%s" data-ptype="%s" data-discount="%s">'
        '<td><select data-f="ptype">%s</select>'
        '<button type="button" class="del" data-action="删行" data-del="%d">删除</button></td>'
        '<td><select data-f="listing">%s</select></td>'
        '<td class="num"><input type="number" data-f="qty" min="1" step="1" value="%d"></td>'
        '<td><select data-f="unit">%s</select></td>'
        '<td class="num"><input type="number" data-f="months" min="1" step="1" value="%d"></td>'
        '<td class="num"><output data-cell="list_price">%s</output></td>'
        '<td class="num"><input type="number" class="disc" data-f="discount"%s min="0" max="100" '
        'step="0.1" value="%s">%%</td>'
        '<td class="num" data-cell="deal_price">%s</td>'
        '<td class="num" data-cell="subtotal">%s</td>'
        '</tr>'
        % (warn, i, esc(r["listing"]), esc(r["ptype"]), r["discount"], popts, i, "".join(lopts),
           int(r["qty"]), uopts, int(r["months"]), E.money(lf), disc_id, r["discount"],
           E.money(E.deal_unit_fen(lf, r["discount"])), E.money(E.subtotal_fen(r))))


def _table_html(rows):
    L = ['<table id="tblQuote"><thead><tr>']
    for c in E.COLS:
        L.append("<th>%s</th>" % c)
    L.append("</tr></thead><tbody id=\"tbodyQuote\">")
    if not rows:
        L.append('<tr><td colspan="9" class="sub">尚未选择房源（见未选房源空态画板）</td></tr>')
    for i, r in enumerate(rows):
        L.append(_row_html(r, i))
    L.append("</tbody></table>")
    return "".join(L)


def _sum_html(c):
    vals = {"目录总价": E.money(c["catalog_fen"]), "折扣总额": E.money(c["discount_fen"]),
            "物业费": E.money(c["property_fen"]), "押金月数": str(c["deposit_months"]),
            "首期应付": E.money(c["first_fen"])}
    L = ['<div class="sum" id="sumBox">']
    for k in E.SUMMARY:
        L.append('<div class="it"><div class="k">%s</div><div class="v" data-sum="%s">%s</div></div>'
                 % (k, k, vals[k]))
    L.append("</div>")
    return "".join(L)


def _pdf_page(rows, c, valid_days):
    """右侧 PDF 版式预览（服务端首屏渲染；JS 之后用同源数据重绘）。"""
    h = ['<div class="pdf-page">',
         '<div class="pdf-hd"><div class="pdf-t">报 价 单</div>'
         '<div class="pdf-s">QUOTATION · SL-QUOTE-EDIT</div></div>',
         '<div class="pdf-meta">企业：示例数据服务有限公司　｜　联系人：张三（虚构）　｜　有效期：%d 天</div>'
         % valid_days,
         '<table class="pdf-tbl"><thead><tr>']
    for i, col in enumerate(E.COLS):
        h.append('<th%s>%s</th>' % (' class="n"' if i >= 2 else "", col))
    h.append("</tr></thead><tbody>")
    for r in rows:
        lf = E.fen(r["list_price"])
        cls = ' class="warn"' if E.over_permission(r["discount"]) > 0 else ""
        h.append('<tr%s><td>%s</td><td>%s</td><td class="n">%d</td><td>%s</td><td class="n">%d</td>'
                 '<td class="n">%s</td><td class="n">%.1f%%</td><td class="n">%s</td><td class="n">%s</td></tr>'
                 % (cls, esc(r["ptype"]), esc(r["listing"]), int(r["qty"]), esc(r["unit"]),
                    int(r["months"]), E.money(lf), r["discount"],
                    E.money(E.deal_unit_fen(lf, r["discount"])), E.money(E.subtotal_fen(r))))
    h.append("</tbody></table>")
    vals = {"目录总价": E.money(c["catalog_fen"]), "折扣总额": E.money(c["discount_fen"]),
            "物业费": E.money(c["property_fen"]), "押金月数": str(c["deposit_months"]),
            "首期应付": E.money(c["first_fen"])}
    h.append('<div class="pdf-sum">')
    for k in E.SUMMARY:
        h.append('<div><div class="k">%s</div><div class="v" data-pdf-sum="%s">%s</div></div>'
                 % (k, k, vals[k]))
    h.append('</div><div class="pdf-ft">本报价单为虚构原型数据，金额单位为元，保留两位小数；'
             '物业费按目录总价 6%% 计；押金 %d 个月。</div>' % E.DEPOSIT_MONTHS)
    h.append('</div>')
    return "".join(h)


def _state_panel(frame):
    st = E.STATE_BY_FRAME[frame]
    title = st[1]
    if frame == "s_empty":
        return ('<div class="panel"><div class="state" id="stateEmpty" data-state="empty">'
                '<div class="etitle">未选房源空态</div>'
                '<div class="sub">还没有选择任何房源，报价明细为空。请从房态中选择房源，目录价会按价格规则自动带出。</div>'
                '<p><button class="btn" data-action="选择房源">从房态选择房源</button> '
                '<a class="sub" href="f_edit.html">回到编辑页</a></p></div></div>')
    if frame == "s_locked":
        return ('<div class="panel"><div class="state" id="stateLocked" data-state="locked">'
                '<div class="etitle">房源已被他人锁定</div>'
                '<div class="scode">E-LISTING-LOCKED</div>'
                '<div class="sub">房源 FANG-DEMO-002 正被其他业务员锁定，2 小时内不可报价。</div>'
                '<p><button class="btn" data-action="换一个房源">换一个房源</button> '
                '<a class="sub" href="f_edit.html">回到编辑页</a></p></div></div>')
    if frame == "s_rule_missing":
        return ('<div class="panel"><div class="state" id="stateRuleMissing" data-state="rule_missing">'
                '<div class="etitle">价格规则缺失无法报价</div>'
                '<div class="scode">E-PRICE-RULE-MISSING</div>'
                '<div class="sub">房源 FANG-DEMO-005 没有配置价格规则，目录价无法带出，不能报价。</div>'
                '<p><button class="btn" data-action="重试">重试</button> '
                '<a class="sub" href="f_edit.html">回到编辑页</a></p></div></div>')
    if frame == "s_save_failed":
        return ('<div class="panel"><div class="state" id="stateSaveFailed" data-state="save_failed">'
                '<div class="etitle">保存失败</div>'
                '<div class="scode">E-QUOTE-SAVE-500</div>'
                '<div class="sub">服务暂时不可用，本次修改未落库，页面里填写的全部内容仍然保留。</div>'
                '<p><button class="btn" data-action="重新保存">重新保存</button> '
                '<a class="sub" href="f_edit.html">回到编辑页</a></p></div></div>')
    # s_error
    return ('<div class="panel"><div class="state" id="stateError" data-state="error">'
            '<div class="etitle">报错</div>'
            '<div class="scode">E-QUOTE-500</div>'
            '<div class="sub">报价单加载失败：服务暂时不可用（虚构错误码 E-QUOTE-500）。'
            '本页未展示任何报价金额，请稍后重试或返回列表。</div>'
            '<p><button class="btn" data-action="重试">重试</button> '
            '<a class="sub" href="index.html">返回列表</a></p></div></div>')


JS_TMPL = r"""
(function(){
  var Q = window.__QUOTE__;
  if(!Q) return;
  var ROWS = Q.rows.map(function(r){
    return {ptype:r.ptype, listing:r.listing, qty:r.qty, unit:r.unit, months:r.months,
            list_price:r.list_price, list_fen:r.list_fen, discount:r.discount};
  });

  function fen(v){ return Math.round(parseFloat(v) * 100); }
  function money(f){
    f = Math.round(f); var neg = f < 0 ? '-' : ''; f = Math.abs(f);
    var c = f % 100;
    return neg + Math.floor(f / 100) + '.' + (c < 10 ? '0' : '') + c;
  }
  function bp(d){ return Math.round(parseFloat(d) * 100); }
  function dealFen(listFen, disc){ return Math.floor((listFen * (10000 - bp(disc)) + 5000) / 10000); }
  function subFen(r){ return dealFen(r.list_fen, r.discount) * r.qty * r.months; }
  function overOf(d){ var o = parseFloat(d) - Q.own; return o > 0 ? Math.round(o * 10) / 10 : 0; }
  function compute(){
    var cat = 0, deal = 0, ms = 0;
    ROWS.forEach(function(r){ cat += r.list_fen * r.qty * r.months; deal += subFen(r); ms += r.months; });
    var prop = Math.floor((cat * Q.fee_bp + 5000) / 10000);
    var monthly = Math.floor(cat / (ms || 1));
    var deposit = monthly * Q.deposit_months;
    return {cat:cat, disc:cat - deal, prop:prop, deposit:deposit, first:deal + prop + deposit};
  }

  function opts(list, cur){
    var out = '';
    list.forEach(function(p){ out += '<option value="' + p + '"' + (p === cur ? ' selected' : '') + '>' + p + '</option>'; });
    return out;
  }
  function listingOpts(cur){
    var out = '';
    Q.listings.forEach(function(L){
      var dis = L.status !== 'unlocked';
      var label = L.id + ' · ' + L.site + ' · ' + L.ptype + (dis ? ('（' + L.status_text + '）') : '');
      out += '<option value="' + L.id + '"' + (L.id === cur ? ' selected' : '') + (dis ? ' disabled' : '') + '>' + label + '</option>';
    });
    return out;
  }
  function rowHtml(r, i){
    var warn = overOf(r.discount) > 0 ? ' class="warn"' : '';
    var did = i === 0 ? ' id="discountInput"' : '';
    return '<tr' + warn + ' data-row="' + i + '" data-listing="' + r.listing + '" data-ptype="' + r.ptype
      + '" data-discount="' + r.discount + '">'
      + '<td><select data-f="ptype">' + opts(Q.product_types, r.ptype) + '</select>'
      + '<button type="button" class="del" data-action="删行" data-del="' + i + '">删除</button></td>'
      + '<td><select data-f="listing">' + listingOpts(r.listing) + '</select></td>'
      + '<td class="num"><input type="number" data-f="qty" min="1" step="1" value="' + r.qty + '"></td>'
      + '<td><select data-f="unit">' + opts(Q.units, r.unit) + '</select></td>'
      + '<td class="num"><input type="number" data-f="months" min="1" step="1" value="' + r.months + '"></td>'
      + '<td class="num"><output data-cell="list_price">' + money(r.list_fen) + '</output></td>'
      + '<td class="num"><input type="number" class="disc" data-f="discount"' + did
      + ' min="0" max="100" step="0.1" value="' + r.discount + '">%</td>'
      + '<td class="num" data-cell="deal_price">' + money(dealFen(r.list_fen, r.discount)) + '</td>'
      + '<td class="num" data-cell="subtotal">' + money(subFen(r)) + '</td>'
      + '</tr>';
  }
  function renderTable(){
    var tb = document.getElementById('tbodyQuote');
    if(!tb) return;
    if(ROWS.length === 0){
      tb.innerHTML = '<tr><td colspan="9" class="sub">尚未选择房源（见未选房源空态画板）</td></tr>';
    } else {
      tb.innerHTML = ROWS.map(rowHtml).join('');
    }
    document.body.setAttribute('data-rows', String(ROWS.length));
  }

  function renderPreview(c){
    var pv = document.getElementById('pdfPreview');
    if(!pv) return;
    var h = '<div class="pdf-page">'
      + '<div class="pdf-hd"><div class="pdf-t">报 价 单</div>'
      + '<div class="pdf-s">QUOTATION · SL-QUOTE-EDIT</div></div>'
      + '<div class="pdf-meta">企业：示例数据服务有限公司　｜　联系人：张三（虚构）　｜　有效期：'
      + (Q.valid_days_value||Q.valid_days) + ' 天</div>'
      + '<table class="pdf-tbl"><thead><tr>';
    Q.cols.forEach(function(col, i){ h += '<th' + (i >= 2 ? ' class="n"' : '') + '>' + col + '</th>'; });
    h += '</tr></thead><tbody>';
    ROWS.forEach(function(r){
      h += '<tr' + (overOf(r.discount) > 0 ? ' class="warn"' : '') + '>'
        + '<td>' + r.ptype + '</td><td>' + r.listing + '</td><td class="n">' + r.qty + '</td>'
        + '<td>' + r.unit + '</td><td class="n">' + r.months + '</td>'
        + '<td class="n">' + money(r.list_fen) + '</td><td class="n">' + (Math.round(r.discount*10)/10).toFixed(1) + '%</td>'
        + '<td class="n">' + money(dealFen(r.list_fen, r.discount)) + '</td>'
        + '<td class="n">' + money(subFen(r)) + '</td></tr>';
    });
    h += '</tbody></table><div class="pdf-sum">';
    var vals = [['目录总价', money(c.cat)], ['折扣总额', money(c.disc)], ['物业费', money(c.prop)],
                ['押金月数', String(Q.deposit_months)], ['首期应付', money(c.first)]];
    vals.forEach(function(kv){
      h += '<div><div class="k">' + kv[0] + '</div><div class="v" data-pdf-sum="' + kv[0] + '">' + kv[1] + '</div></div>';
    });
    h += '</div><div class="pdf-ft">本报价单为虚构原型数据，金额单位为元，保留两位小数；'
      + '物业费按目录总价 6% 计；押金 ' + Q.deposit_months + ' 个月。</div></div>';
    pv.innerHTML = h;
    pv.setAttribute('data-pdf-rows', String(ROWS.length));
    pv.setAttribute('data-pdf-first', money(c.first));
  }

  function recalc(){
    var c = compute();
    var over = 0;
    var trs = document.querySelectorAll('#tblQuote tbody tr[data-row]');
    Array.prototype.forEach.call(trs, function(tr){
      var i = parseInt(tr.getAttribute('data-row'), 10);
      var r = ROWS[i];
      if(!r) return;
      tr.setAttribute('data-discount', String(r.discount));
      tr.setAttribute('data-listing', r.listing);
      tr.setAttribute('data-ptype', r.ptype);
      var o = overOf(r.discount);
      if(o > 0){ tr.classList.add('warn'); if(o > over) over = o; }
      else { tr.classList.remove('warn'); }
      var q = tr.querySelector('[data-cell="deal_price"]');
      var s = tr.querySelector('[data-cell="subtotal"]');
      var lp = tr.querySelector('[data-cell="list_price"]');
      if(q) q.textContent = money(dealFen(r.list_fen, r.discount));
      if(s) s.textContent = money(subFen(r));
      if(lp) lp.textContent = money(r.list_fen);
    });
    var smap = {'目录总价': money(c.cat), '折扣总额': money(c.disc), '物业费': money(c.prop),
                '押金月数': String(Q.deposit_months), '首期应付': money(c.first)};
    Array.prototype.forEach.call(document.querySelectorAll('#sumBox [data-sum]'), function(el){
      var k = el.getAttribute('data-sum'); if(k in smap) el.textContent = smap[k];
    });

    var box = document.getElementById('approvalNotice');
    var btn = document.getElementById('btnSave');
    var area = document.getElementById('noticeArea');
    if(over > 0){
      if(!box && area){
        box = document.createElement('div');
        box.id = 'approvalNotice'; box.className = 'notice'; box.setAttribute('data-approval', '1');
        area.appendChild(box);
      }
      if(box) box.textContent = '需审批：超出权限 ' + over.toFixed(1) + ' 个百分点';
      document.body.setAttribute('data-need-approval', '1');
      document.body.setAttribute('data-over-pct', String(over));
      if(btn){ btn.textContent = '提交审批'; btn.classList.add('warn'); btn.setAttribute('data-save-label', '提交审批'); }
    } else {
      if(box && box.parentNode) box.parentNode.removeChild(box);
      document.body.setAttribute('data-need-approval', '0');
      document.body.setAttribute('data-over-pct', '0');
      if(btn){ btn.textContent = '保存'; btn.classList.remove('warn'); btn.setAttribute('data-save-label', '保存'); }
    }

    var mm = ROWS.length ? Math.min.apply(null, ROWS.map(function(r){ return r.months; })) : 0;
    var sel = document.getElementById('payMode');
    if(sel){
      var dis = (ROWS.length === 0) || mm < Q.annual_min;
      Array.prototype.forEach.call(sel.options, function(o){
        if(o.value === '年付'){
          o.disabled = dis;
          if(dis && sel.value === '年付') sel.value = '月付';
        }
      });
      var note = document.getElementById('annualNote');
      if(dis && !note && sel.parentNode && sel.parentNode.parentNode){
        note = document.createElement('div'); note.id = 'annualNote'; note.className = 'sub';
        note.setAttribute('data-annual-disabled', '1');
        sel.parentNode.parentNode.appendChild(note);
      }
      if(note){
        note.textContent = dis ? ('最短租期 ' + mm + ' 个月 < 12 个月，年付选项已置灰') : '';
        if(!dis) note.removeAttribute('data-annual-disabled');
      }
      document.body.setAttribute('data-months', String(mm));
      document.body.setAttribute('data-annual-disabled', dis ? '1' : '0');
    }
    document.body.setAttribute('data-need-approval', over > 0 ? '1' : '0');
    renderPreview(c);
  }

  var tb = document.getElementById('tbodyQuote');
  if(tb){
    tb.addEventListener('input', function(e){
      var el = e.target; var f = el.getAttribute && el.getAttribute('data-f');
      if(!f || f === 'ptype' || f === 'unit' || f === 'listing') return;
      var tr = el.closest ? el.closest('tr[data-row]') : null;
      if(!tr) return;
      var i = parseInt(tr.getAttribute('data-row'), 10); var r = ROWS[i];
      if(!r) return;
      if(f === 'qty'){ r.qty = Math.max(1, parseInt(el.value || '1', 10) || 1); }
      else if(f === 'months'){ r.months = Math.max(1, parseInt(el.value || '1', 10) || 1); }
      else if(f === 'discount'){ var d = parseFloat(el.value); r.discount = isNaN(d) ? 0 : d; }
      recalc();
    });
    tb.addEventListener('change', function(e){
      var el = e.target; var f = el.getAttribute && el.getAttribute('data-f');
      if(!f) return;
      var tr = el.closest ? el.closest('tr[data-row]') : null;
      if(!tr) return;
      var i = parseInt(tr.getAttribute('data-row'), 10); var r = ROWS[i];
      if(!r) return;
      if(f === 'listing'){
        var L = null;
        Q.listings.forEach(function(x){ if(x.id === el.value) L = x; });
        if(L && L.status === 'unlocked'){
          r.listing = L.id; r.ptype = L.ptype; r.unit = L.unit;
          r.list_price = L.price; r.list_fen = L.list_fen;
          renderTable();
        } else { el.value = r.listing; }
      } else if(f === 'ptype'){ r.ptype = el.value; }
      else if(f === 'unit'){ r.unit = el.value; }
      recalc();
    });
    tb.addEventListener('click', function(e){
      var b = e.target.closest ? e.target.closest('[data-action="删行"]') : null;
      if(!b) return;
      var i = parseInt(b.getAttribute('data-del'), 10);
      if(i >= 0 && i < ROWS.length){ ROWS.splice(i, 1); renderTable(); recalc(); }
    });
  }
  var add = document.getElementById('btnAddRow');
  if(add){ add.addEventListener('click', function(){
    var L = Q.listings.filter(function(x){ return x.status === 'unlocked'; })[0];
    ROWS.push({ptype: L.ptype, listing: L.id, qty: L.qty, unit: L.unit, months: L.months,
               list_price: L.price, list_fen: L.list_fen, discount: 0});
    renderTable(); recalc();
  }); }

  var vd = document.getElementById('validDays');
  if(vd){ vd.addEventListener('input', function(){
    var n = Math.max(1, parseInt(vd.value || '1', 10) || 1);
    Q.valid_days_value = n;
    document.body.setAttribute('data-valid-days', String(n));
    recalc();
  }); }

  var sv = document.getElementById('btnSave');
  if(sv){ sv.addEventListener('click', function(){
    document.body.setAttribute('data-save-clicked', sv.textContent);
  }); }

  var fj = document.getElementById('frameJump');
  if(fj){ fj.addEventListener('change', function(){ goFrame(fj.value); }); }

  if(document.getElementById('tblQuote')){ renderTable(); recalc(); }
})();
"""


def render(frame):
    title = "报价单编辑"
    if frame in E.STATE_BY_FRAME:
        title = E.STATE_BY_FRAME[frame][1]
    elif frame == "approval":
        title = "超权限折扣：该行标黄 + 顶部需审批提示 + 按钮变提交审批"
    elif frame == "annual_disabled":
        title = "租期少于 12 个月：年付选项置灰"

    L = [_head("报价单编辑原型 · %s" % title, frame)]
    L.append("<h1>报价单编辑（SL-QUOTE-EDIT）</h1>")
    L.append('<div class="sub">路径 /sales/quotes/{id}/edit ｜ 全部金额为虚构值 ｜ 示例空间一号站</div>')
    L.append(_nav(frame))
    L.append('<div id="noticeArea" data-notice-area="1"></div>')

    if frame in E.STATE_BY_FRAME:
        L.append(_state_panel(frame))
        L.append("</div>")  # wrap
        L.append(SCRIPT_NAV)
        L.append("</body></html>")
        return "\n".join(L)

    rows = E.rows_for(frame)
    c = E.compute(rows)
    over_rows = [E.over_permission(r["discount"]) for r in rows]
    over = max(over_rows) if over_rows else 0.0
    approval = over > 0
    if approval:
        L.append('<div class="notice" id="approvalNotice" data-approval="1">'
                 '需审批：超出权限 %.1f 个百分点</div>' % over)
    mm = E.min_months(rows)
    annual_disabled = E.pay_disabled(mm)
    btn_label = "提交审批" if approval else "保存"

    L.append('<div class="layout">')
    L.append('<main id="editor">')

    # 客户信息区（3 项从线索带入不可改）
    L.append('<div class="panel"><div class="ph">客户信息（从线索带入，不可修改）</div><div class="cols">'
             '<div><label>关联线索</label><input readonly id="leadNo" value="LEAD-DEMO-0007"></div>'
             '<div><label>企业名称</label><input readonly id="entName" value="示例数据服务有限公司"></div>'
             '<div><label>联系人</label><input readonly id="contact" value="张三（虚构）"></div>'
             '<div><label>负责销售</label><input readonly id="owner" value="李四（虚构）"></div>'
             '</div></div>')

    # 报价明细表（可增删行）
    L.append('<div class="panel"><div class="ph">报价明细（可增删行）</div>')
    L.append(_table_html(rows))
    L.append('<div class="bar"><button type="button" class="btn" id="btnAddRow" data-action="增行">+ 增加一行</button>'
             '<span class="sub">目录价由价格规则按房源自动带出，不可手改；折扣率逐行可输入</span></div>')
    L.append("</div>")

    # 费用汇总
    L.append('<div class="panel"><div class="ph">费用汇总（金额以元显示，保留两位小数）</div>')
    L.append(_sum_html(c))
    L.append("</div>")

    # 付款方式 / 有效期 / 备注
    L.append('<div class="panel"><div class="ph">付款方式、有效期与备注</div><div class="cols">')
    L.append('<div><label>付款方式</label><select id="payMode" data-months="%d">' % mm)
    for p in E.PAY_MODES:
        dis = " disabled" if (p == "年付" and annual_disabled) else ""
        L.append('<option value="%s"%s>%s</option>' % (p, dis, p))
    L.append("</select></div>")
    L.append('<div><label>有效期（天，默认 %d，可修改）</label>'
             '<input type="number" id="validDays" min="1" step="1" value="%d"></div>'
             % (E.VALID_DAYS, E.VALID_DAYS))
    L.append('<div><label>备注</label><input id="remark" value="示例备注（虚构）"></div>')
    L.append("</div>")
    if annual_disabled:
        L.append('<div class="sub" id="annualNote" data-annual-disabled="1">最短租期 %d 个月 < 12 个月，'
                 '年付选项已置灰</div>' % mm)
    L.append("</div>")

    L.append('<div class="bar"><button type="button" class="btn%s" id="btnSave" data-save-label="%s">%s</button>'
             '<span class="sub">保存为原型占位，不发起任何网络请求</span></div>'
             % (" warn" if approval else "", btn_label, btn_label))
    L.append("</main>")

    # 右侧 PDF 版式预览
    L.append('<aside id="pdfSide"><div class="panel"><div class="ph">右侧实时预览：报价单 PDF 版式</div>'
             '<div id="pdfPreview" data-pdf-preview="1" data-pdf-rows="%d" data-pdf-first="%s">%s</div>'
             '</div></aside>' % (len(rows), E.money(c["first_fen"]), _pdf_page(rows, c, E.VALID_DAYS)))

    L.append("</div>")  # layout
    L.append("</div>")  # wrap

    q = {
        "rows": [E.row_dict_for_js(r) for r in rows],
        "own": E.OWN_DISCOUNT_PCT,
        "fee_bp": E.PROPERTY_FEE_BP,
        "deposit_months": E.DEPOSIT_MONTHS,
        "annual_min": E.ANNUAL_MIN_MONTHS,
        "valid_days": E.VALID_DAYS,
        "cols": E.COLS,
        "product_types": E.PRODUCT_TYPES,
        "units": E.UNITS,
        "listings": [{"id": x["id"], "ptype": x["ptype"], "unit": x["unit"], "price": x["price"],
                      "list_fen": E.fen(x["price"]), "status": x["status"],
                      "status_text": E.LISTING_STATUS_TEXT[x["status"]], "site": x["site"],
                      "qty": x["qty"], "months": x["months"]} for x in E.LISTINGS],
    }
    L.append("<script>window.__QUOTE__ = %s;</script>" % json.dumps(q, ensure_ascii=False))
    L.append(SCRIPT_NAV)
    L.append("<script>" + JS_TMPL + "</script>")
    L.append("</body></html>")
    return "\n".join(L)


SCRIPT_NAV = r"""<script>
function fb(){ return /\/frames\//.test(location.pathname) ? '' : 'frames/'; }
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
</script>"""


def write_all(root):
    os.makedirs(os.path.join(root, "docs", "frames"), exist_ok=True)
    n = 0
    for f in E.FRAMES:
        p = os.path.join(root, "docs", "frames", "f_%s.html" % f)
        with open(p, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(render(f))
        n += 1
    with open(os.path.join(root, "docs", "index.html"), "w", encoding="utf-8", newline="\n") as fh:
        fh.write(render("edit"))
    return n + 1
