# -*- coding: utf-8 -*-
"""报价单编辑原型 —— 单一事实来源（列定义、费用汇总、折扣权限、房态桩数据、口径常量）。

★ 全部金额先换整数「分」再算，任何地方不用 float 参与金额运算（除折扣百分点换算成 bp）。
"""
from decimal import Decimal, ROUND_HALF_UP

# AC1：明细表 9 列，名称与顺序必须与工单【本单范围】逐字一致
COLS = ["空间产品类型", "房源编号", "数量", "计价单位", "租期月数", "目录价", "折扣率", "成交单价", "小计"]
# AC1：费用汇总 5 项，名称与顺序逐字一致
SUMMARY = ["目录总价", "折扣总额", "物业费", "押金月数", "首期应付"]

# 工单点名的枚举（【本单范围】逐字）
PRODUCT_TYPES = ["开放工位", "固定工位", "独立办公室", "整层", "会议室套餐"]
UNITS = ["工位·月", "平方米·月", "小时"]
PAY_MODES = ["月付", "季付", "半年付", "年付"]

# 折扣权限：本人 10%，超出即需审批
OWN_DISCOUNT_PCT = 10.0
VALID_DAYS = 15            # 有效期默认 15 天（可修改）
PROPERTY_FEE_BP = 600      # 物业费 = 目录总价 × 6%
DEPOSIT_MONTHS = 2         # 押金月数
ANNUAL_MIN_MONTHS = 12     # 租期少于 12 个月时年付置灰

# 房态（桩数据）：房源编号 → 产品类型 / 计价单位 / 目录价 / 状态
LISTINGS = [
    {"id": "FANG-DEMO-001", "ptype": "开放工位", "unit": "工位·月", "price": "1200.00",
     "status": "unlocked", "site": "示例空间一号站 A 区", "qty": 4, "months": 12},
    {"id": "FANG-DEMO-002", "ptype": "固定工位", "unit": "工位·月", "price": "1800.00",
     "status": "locked", "site": "示例空间一号站 B 区", "qty": 6, "months": 12},
    {"id": "FANG-DEMO-003", "ptype": "独立办公室", "unit": "平方米·月", "price": "95.00",
     "status": "unlocked", "site": "示例空间二号站 C 区", "qty": 60, "months": 24},
    {"id": "FANG-DEMO-004", "ptype": "整层", "unit": "平方米·月", "price": "88.00",
     "status": "unlocked", "site": "示例空间三号站整层", "qty": 300, "months": 24},
    {"id": "FANG-DEMO-005", "ptype": "会议室套餐", "unit": "小时", "price": "260.00",
     "status": "rule_missing", "site": "示例空间二号站 D 区", "qty": 10, "months": 3},
]
LISTING_BY_ID = {x["id"]: x for x in LISTINGS}
LISTING_STATUS_TEXT = {"unlocked": "可报价", "locked": "已被他人锁定", "rule_missing": "价格规则缺失"}

# 状态帧： (帧名, 中文标题, data-state 值)
STATES = [
    ("s_empty", "未选房源空态", "empty"),
    ("s_locked", "房源已被他人锁定", "locked"),
    ("s_rule_missing", "价格规则缺失无法报价", "rule_missing"),
    ("s_save_failed", "保存失败", "save_failed"),
    ("s_error", "报错", "error"),
]
STATE_BY_FRAME = {s[0]: s for s in STATES}
FRAMES = ["edit", "approval", "annual_disabled"] + [s[0] for s in STATES]


def fen(text):
    """金额字符串（元，可带两位小数）→ 整数分。"""
    d = Decimal(str(text)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    return int((d * 100).to_integral_value(rounding=ROUND_HALF_UP))


def money(fen_value):
    """整数分 → 两位小数字符串（AC1：金额一律两位小数）。"""
    v = int(fen_value)
    sign = "-" if v < 0 else ""
    v = abs(v)
    return "%s%d.%02d" % (sign, v // 100, v % 100)


def discount_bp(pct):
    """折扣百分点 → 基点（1% = 100bp），保留 1 位小数精度。"""
    return int((Decimal(str(pct)) * 100).quantize(Decimal("1"), rounding=ROUND_HALF_UP))


def deal_unit_fen(list_fen, discount_pct):
    """成交单价（分）= 目录价 × (1 − 折扣率)，整数分 half-up。"""
    bp = discount_bp(discount_pct)
    return (int(list_fen) * (10000 - bp) + 5000) // 10000


def subtotal_fen(row):
    """小计（分）= 成交单价 × 数量 × 租期月数。"""
    return deal_unit_fen(fen(row["list_price"]), row["discount"]) * int(row["qty"]) * int(row["months"])


def compute(rows):
    """由明细行算出 5 项费用汇总（全部整数分）。

    目录总价 = Σ 目录价 × 数量 × 租期月数
    折扣总额 = 目录总价 − Σ 小计
    物业费   = 目录总价 × 6%（half-up）
    押金月数 = 2（整数，不是金额）
    首期应付 = Σ 小计 + 物业费 + 押金（押金 = 月均目录价 × 押金月数）
    """
    cat = sum(fen(r["list_price"]) * int(r["qty"]) * int(r["months"]) for r in rows)
    deal = sum(subtotal_fen(r) for r in rows)
    disc = cat - deal
    prop = (cat * PROPERTY_FEE_BP + 5000) // 10000
    months_sum = sum(int(r["months"]) for r in rows) or 1
    monthly = cat // months_sum
    deposit = monthly * DEPOSIT_MONTHS
    first = deal + prop + deposit
    return {
        "catalog_fen": cat, "discount_fen": disc, "property_fen": prop,
        "deposit_months": DEPOSIT_MONTHS, "deposit_fen": deposit, "first_fen": first,
        "deal_fen": deal,
    }


def over_permission(discount):
    """返回超出权限的百分点（0 表示未超）。"""
    over = float(discount) - OWN_DISCOUNT_PCT
    return round(over, 1) if over > 0 else 0.0


def pay_disabled(months):
    """AC3：租期 < 12 个月时年付置灰（任意一行 < 12 → 年付不可选）。"""
    return int(months) < ANNUAL_MIN_MONTHS


def min_months(rows):
    return min(int(r["months"]) for r in rows) if rows else 0


def default_rows():
    """主编辑页的示例明细（2 行，覆盖 开放工位/工位·月 与 整层/平方米·月）。"""
    return [
        {"ptype": "开放工位", "listing": "FANG-DEMO-001", "qty": 4, "unit": "工位·月",
         "months": 12, "list_price": "1200.00", "discount": 8.0},
        {"ptype": "整层", "listing": "FANG-DEMO-004", "qty": 300, "unit": "平方米·月",
         "months": 24, "list_price": "88.00", "discount": 5.0},
    ]


def rows_for(frame):
    rows = default_rows()
    if frame == "approval":
        rows[0]["discount"] = 18.0
    elif frame == "annual_disabled":
        for r in rows:
            r["months"] = 6
    return rows


def row_dict_for_js(r):
    f = fen(r["list_price"])
    return {"ptype": r["ptype"], "listing": r["listing"], "qty": int(r["qty"]), "unit": r["unit"],
            "months": int(r["months"]), "list_price": r["list_price"],
            "list_fen": f, "discount": float(r["discount"]),
            "deal_fen": deal_unit_fen(f, r["discount"]),
            "sub_fen": subtotal_fen(r),
            "over": over_permission(r["discount"])}
