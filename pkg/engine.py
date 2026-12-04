# -*- coding: utf-8 -*-
"""报价单编辑原型引擎（全部虚构数据，仅用于本单交付）。

口径（虚构）：
  · 页面 SL-QUOTE-EDIT，路径 /sales/quotes/{id}/edit
  · 金额一律以「分」存整数，展示时统一转成「元」并保留两位小数
  · 目录价由价格规则自动带出，**不可手改**
  · 折扣率按角色有上限：招商顾问 5%、招商主管 10%、总经理 20%
    超出本人上限 → 该行标黄 + 顶部提示「需审批：超出权限 N 个百分点」+ 按钮变「提交审批」
  · 租期少于 12 个月时年付选项置灰
  · 有效期默认 15 天
  · 物业费率 8%（按成交总额计）；押金月数默认 2 个月
"""
from decimal import Decimal, ROUND_HALF_UP

# ---- 费用汇总 5 项（名称须与工单原文逐字一致） ----
SUMMARY_NAMES = ["目录总价", "折扣总额", "物业费", "押金月数", "首期应付"]

# ---- 报价明细表 9 列（名称须与工单原文逐字一致） ----
COLUMN_NAMES = ["空间产品类型", "房源编号", "数量", "计价单位",
                "租期月数", "目录价", "折扣率", "成交单价", "小计"]

PRODUCTS = ["开放工位", "固定工位", "独立办公室", "整层", "会议室套餐"]
UNITS = ["工位·月", "平方米·月", "小时"]
PAY_METHODS = ["月付", "季付", "半年付", "年付"]
VALID_DAYS = 15
PROPERTY_FEE_BP = 800          # 物业费率 8%（基准点）
DEPOSIT_MONTHS = 2             # 押金月数默认
ANNUAL_MIN_MONTHS = 12         # 租期少于 12 个月年付置灰

# 角色 → 折扣上限（基准点，1% = 100bp）
ROLE_DISCOUNT_LIMIT_BP = {"招商顾问": 500, "招商主管": 1000, "总经理": 2000}
ROLES = ["招商顾问", "招商主管", "总经理"]

# 虚构房源与价格规则（目录价以「分」/计价单位）
LISTINGS = {
    "A-1203": {"product": "开放工位", "unit": "工位·月", "catalog_fen": 180000},
    "B-0806": {"product": "固定工位", "unit": "工位·月", "catalog_fen": 260000},
    "C-1502": {"product": "独立办公室", "unit": "平方米·月", "catalog_fen": 32000},
    "D-2001": {"product": "整层", "unit": "平方米·月", "catalog_fen": 48000},
    "E-0301": {"product": "会议室套餐", "unit": "小时", "catalog_fen": 15000},
}
# 价格规则缺失的房源（演示「价格规则缺失无法报价」）
NO_RULE_LISTINGS = ["F-0999"]


def yuan(fen):
    """分 → 元字符串，**保留两位小数**（整数运算 + Decimal，不碰 float）。"""
    d = (Decimal(int(fen)) / Decimal(100)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    return str(d)


def deal_unit_fen(catalog_fen, discount_bp):
    """成交单价 = 目录价 × (1 − 折扣率)。整数分四舍五入（half-up，不用 round()）。"""
    keep = 10000 - int(discount_bp)
    n = int(catalog_fen) * keep
    return (n + 5000) // 10000


def subtotal_fen(catalog_fen, discount_bp, qty, term_months):
    """小计 = 成交单价 × 数量 × 租期月数。"""
    return deal_unit_fen(catalog_fen, discount_bp) * int(qty) * int(term_months)


def over_limit(discount_bp, role):
    """折扣率是否超出该角色上限。返回 (bool, 超出百分点)。"""
    limit = ROLE_DISCOUNT_LIMIT_BP.get(role, 0)
    d = int(discount_bp) - limit
    return (d > 0), (d / 100.0 if d > 0 else 0.0)


def annual_disabled(term_months):
    """租期少于 12 个月时年付选项置灰。"""
    return int(term_months) < ANNUAL_MIN_MONTHS


def compute_summary(lines, role="招商顾问"):
    """按明细行计算费用汇总 5 项（全部整数分）。"""
    cat_total = 0
    deal_total = 0
    for ln in lines:
        c = int(ln.get("catalog_fen") or LISTINGS[ln["listing"]]["catalog_fen"])
        q, t = int(ln["qty"]), int(ln["term_months"])
        cat_total += c * q * t
        deal_total += subtotal_fen(c, ln["discount_bp"], q, t)
    prop = (deal_total * PROPERTY_FEE_BP + 5000) // 10000
    deposit = (deal_total // max(1, int(lines[0]["term_months"])) * DEPOSIT_MONTHS
               if lines else 0)
    first = deal_total + prop + deposit
    over_any = any(over_limit(ln["discount_bp"], role)[0] for ln in lines)
    return dict(catalog_total_fen=cat_total, discount_total_fen=cat_total - deal_total,
                property_fee_fen=prop, deposit_fen=deposit, deposit_months=DEPOSIT_MONTHS,
                first_payment_fen=first, deal_total_fen=deal_total,
                needs_approval=over_any)

# ---- 报价单示例（虚构）：3 行明细，覆盖「正常行 / 超权限行 / 会议室按小时计」 ----
QUOTE_HEAD = {"quote_no": "Q-2026-0611", "lead": "L-2026-0233",
              "enterprise": "虚构示例科技有限公司（甲方）",
              "contact": "李示例", "owner": "招商主管甲", "role": "招商主管"}

LINES = [
    dict(line_id="L1", listing="A-1203", qty=6, term_months=12, discount_bp=300),
    dict(line_id="L2", listing="C-1502", qty=80, term_months=24, discount_bp=800),
    dict(line_id="L3", listing="E-0301", qty=40, term_months=1, discount_bp=0),
]

COLS = ["line_id", "product", "listing", "qty", "unit", "term_months",
        "catalog_yuan", "discount_pct", "expected_deal_yuan", "expected_subtotal_yuan",
        "over_permission", "second_decimal_ok"]

CASES = []
for ln in LINES:
    meta = LISTINGS[ln["listing"]]
    ov, _gap = over_limit(ln["discount_bp"], QUOTE_HEAD["role"])
    dm = deal_unit_fen(meta["catalog_fen"], ln["discount_bp"])
    st = subtotal_fen(meta["catalog_fen"], ln["discount_bp"], ln["qty"], ln["term_months"])
    CASES.append(dict(ln, product=meta["product"], unit=meta["unit"],
                      catalog_fen=meta["catalog_fen"], over=ov,
                      deal_fen=dm, subtotal=st))


def case_id(c):
    return c["line_id"]


CATS = [("K1", "正常折扣行"), ("K2", "超出本人权限的折扣行"), ("K3", "按小时计价的会议室行")]


def cats_of(c):
    if c["over"]:
        return ["K2"]
    return ["K3"] if c["unit"] == "小时" else ["K1"]


def row_of(c):
    return dict(line_id=c["line_id"], product=c["product"], listing=c["listing"],
                qty=c["qty"], unit=c["unit"], term_months=c["term_months"],
                catalog_yuan=yuan(c["catalog_fen"]),
                discount_pct="%.2f%%" % (c["discount_bp"] / 100.0),
                expected_deal_yuan=yuan(c["deal_fen"]),
                expected_subtotal_yuan=yuan(c["subtotal"]),
                over_permission="是" if c["over"] else "否",
                second_decimal_ok="是" if all(
                    len(x.split(".")[-1]) == 2 for x in
                    (yuan(c["catalog_fen"]), yuan(c["deal_fen"]), yuan(c["subtotal"]))) else "否")
