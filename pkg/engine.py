# -*- coding: utf-8 -*-
"""报价单编辑原型 —— 单一事实来源（列定义、费用汇总项、折扣权限、租期与付款方式）。"""

# AC1：明细表 9 列，名称与顺序必须与工单【本单范围】逐字一致
COLS = ["空间产品类型", "房源编号", "数量", "计价单位", "租期月数", "目录价", "折扣率", "成交单价", "小计"]

# AC1：费用汇总 5 项，名称与顺序逐字一致
SUMMARY = ["目录总价", "折扣总额", "物业费", "押金月数", "首期应付"]

# 空间产品类型（工单点名的 5 个）
PRODUCT_TYPES = ["开放工位", "固定工位", "独立办公室", "整层", "会议室套餐"]
UNITS = ["工位·月", "平方米·月", "小时"]
PAY_MODES = ["月付", "季付", "半年付", "年付"]

# 折扣权限：本人 10%，超出即需审批（工单：超出权限 N 个百分点）
OWN_DISCOUNT_PCT = 10.0
VALID_DAYS = 15          # 有效期默认 15 天
PROPERTY_FEE_RATE = 0.06  # 物业费 = 目录总价 * 6%
DEPOSIT_MONTHS = 2        # 押金月数
ANNUAL_MIN_MONTHS = 12    # AC3：租期少于 12 个月时年付置灰

# 虚构房源（示例号段）
LISTINGS = [
    ("FANG-DEMO-001", "开放工位", 4, "工位·月", 1200.00, 6, "unlocked", "示例空间一号站 A 区"),
    ("FANG-DEMO-002", "固定工位", 6, "工位·月", 1800.00, 12, "locked", "示例空间一号站 B 区"),
    ("FANG-DEMO-003", "独立办公室", 1, "平方米·月", 95.00, 24, "unlocked", "示例空间二号站 C 区"),
    ("FANG-DEMO-004", "整层", 1, "平方米·月", 88.00, 36, "unlocked", "示例空间三号站整层"),
    ("FANG-DEMO-005", "会议室套餐", 10, "小时", 260.00, 3, "rule_missing", "示例空间二号站 D 区"),
]

# AC4：4 种状态帧
STATES = [
    ("s_empty", "未选房源空态"),
    ("s_locked", "房源已被他人锁定"),
    ("s_rule_missing", "价格规则缺失无法报价"),
    ("s_save_failed", "保存失败"),
]
FRAMES = ["edit", "approval", "annual_disabled"] + [s[0] for s in STATES]


def money(x):
    """金额一律两位小数（AC1）：用整数分做四舍五入，不碰 float round()。"""
    cents = int(round(float(x) * 100))
    sign = "-" if cents < 0 else ""
    cents = abs(cents)
    return "%s%d.%02d" % (sign, cents // 100, cents % 100)


def compute(rows):
    """由行数据算出 5 项费用汇总。全部走整数分，避免二进制浮点误差。"""
    def cents(v):
        return int(round(float(v) * 100))

    # 数量是「件数」，不能乘 100（第一版在这里把数量也当金额换成分，算出 100 倍）
    cat = sum(int(r["qty"]) * cents(r["list_price"]) * int(r["months"]) for r in rows)
    # 目录价按 数量*目录价*租期月数 计；折扣按每行折扣率
    deal = sum(int(int(r["qty"]) * cents(r["list_price"]) * int(r["months"])
                   * (1000 - int(round(r["discount"] * 10))) / 1000) for r in rows)
    disc = cat - deal
    prop = int(cat * PROPERTY_FEE_RATE)
    # 押金 = 月均目录价 × 押金月数（不是把整段租期目录价再乘一遍）
    months_sum = sum(int(r["months"]) for r in rows) or 1
    monthly = cat // months_sum
    deposit = int(monthly * DEPOSIT_MONTHS)
    first = deal + prop + deposit
    return {
        "目录总价": cat / 100.0,
        "折扣总额": disc / 100.0,
        "物业费": prop / 100.0,
        "押金月数": DEPOSIT_MONTHS,
        "首期应付": first / 100.0,
    }


def over_permission(discount):
    """返回超出权限的百分点（0 表示未超）。"""
    over = float(discount) - OWN_DISCOUNT_PCT
    return round(over, 1) if over > 0 else 0.0


def pay_disabled(months):
    """AC3：租期 < 12 个月时年付置灰。"""
    return int(months) < ANNUAL_MIN_MONTHS
