# -*- coding: utf-8 -*-
"""逐行 Markdown 渲染：每个报价明细行一小节（产品/房源/数量/单位/租期/目录价/折扣/成交/小计）。"""
import engine as E
from kitlib import tables as T


def md_head():
    s = E.compute_summary(E.CASES)
    L = ["# 报价单编辑原型 · 明细与金额期望表（全部虚构）", "",
         "> 页面 SL-QUOTE-EDIT，路径 `/sales/quotes/{id}/edit`。金额以「分」存整数，展示统一转「元」保留两位小数。",
         "> 右侧 PDF 预览与左侧编辑区同源渲染，改任一行两侧同时变化。", "",
         "## 口径", "",
         "- 明细表 9 列：%s" % " / ".join(E.COLUMN_NAMES),
         "- 费用汇总 5 项：%s" % " / ".join(E.SUMMARY_NAMES),
         "- 折扣上限（本人权限）：%s" % " / ".join(
             "%s %.0f%%" % (r, E.ROLE_DISCOUNT_LIMIT_BP[r] / 100.0) for r in E.ROLES),
         "- 物业费率 %.0f%%（按成交总额）；押金 %d 个月；有效期 %d 天"
         % (E.PROPERTY_FEE_BP / 100.0, E.DEPOSIT_MONTHS, E.VALID_DAYS),
         "- 租期少于 %d 个月时年付选项置灰" % E.ANNUAL_MIN_MONTHS, "",
         "## 汇总（按本示例 3 行明细）", ""]
    L += T.kv_table([("目录总价", E.yuan(s["catalog_total_fen"])),
                     ("折扣总额", E.yuan(s["discount_total_fen"])),
                     ("物业费", E.yuan(s["property_fee_fen"])),
                     ("押金月数", "%d 个月" % s["deposit_months"]),
                     ("首期应付", E.yuan(s["first_payment_fen"])),
                     ("是否需要审批", "是" if s["needs_approval"] else "否")])
    L += [""]
    return L


def md_section(c):
    meta = E.LISTINGS[c["listing"]]
    ov, gap = E.over_limit(c["discount_bp"], E.QUOTE_HEAD["role"])
    return ["## %s %s（%s）" % (c["line_id"], meta["product"], c["listing"]), "",
            "- 数量：**%d**　计价单位：**%s**　租期：**%d 个月**"
            % (c["qty"], meta["unit"], c["term_months"]),
            "- 目录价：**%s 元**（价格规则带出，不可手改）" % E.yuan(meta["catalog_fen"]),
            "- 折扣率：**%.2f%%**%s" % (c["discount_bp"] / 100.0,
                                      "（超出本人权限 %.0f 个百分点 → 该行标黄、按钮变「提交审批」）"
                                      % gap if ov else "（在本人权限内）"),
            "- 成交单价：**%s 元** = 目录价 × (1 − 折扣率)，整数分 half-up"
            % E.yuan(E.deal_unit_fen(meta["catalog_fen"], c["discount_bp"])),
            "- 小计：**%s 元** = 成交单价 × 数量 × 租期月数" % E.yuan(c["subtotal"]), ""]
