# -*- coding: utf-8 -*-
"""验收判据表的内容源 + 变异清单（唯一真源，spec.json 里的 mutations 必须与之逐条相同）。"""

RULE = [
    ("AC1", ["V01", "V02", "V03"], "明细表 9 列与费用汇总 5 项名称逐字等于工单原文",
     "两个名称集合完全相等，多一个少一个都判失败"),
    ("AC1", ["V04", "V05"], "所有金额一律两位小数（元）",
     "每个金额匹配 ^\\d+\\.\\d{2}$，且与整数分反算一致"),
    ("AC2", ["V06", "V07", "V08"], "超权限折扣：该行标黄 + 顶部「需审批」+ 按钮变「提交审批」",
     "三条必须同时成立，任缺一条即判失败"),
    ("AC2", ["V09"], "未超权限时三条都不得出现（防一刀切）",
     "data-warn=1 行数为 0、无 banner、按钮为「保存」"),
    ("AC3", ["V10", "V11"], "租期少于 12 个月年付置灰",
     "6 个月时年付含 disabled；12 个月时不含"),
    ("AC4", ["V12", "V13"], "四种状态各一帧（未选房源 / 房源锁定 / 价格规则缺失 / 保存失败）",
     "四帧均存在，且各含唯一 data-state 标记与专属文案"),
]

STRUCT_RULE = [
    ("结构", ["V14"], "明细表 9 列、汇总 5 项", "列数 = 9、项数 = 5"),
    ("结构", ["V15"], "右侧 PDF 预览与编辑区同源", "预览内小计逐条等于编辑区同位置数值"),
    ("结构", ["V16"], "有效期默认 15 天", "页面出现「15 天」"),
    ("结构", ["V17"], "付款方式 4 项", "月付 / 季付 / 半年付 / 年付四项均在"),
    ("结构", ["V18"], "零外链（单文件离线可用）", "src|href=http 命中数 = 0"),
    ("结构", ["V19"], "内容服务端渲染（不执行 JS 也能 grep 到表头与金额）", "表头 9 列与首期应付金额均在原始 HTML"),
]

# (名称, 改动文件, 原串, 新串) —— 每条都必须真的改变行为
MUT = [
    ("M1 成交单价列名改成「成交价」", "pkg/engine.py",
     '"目录价", "折扣率", "成交单价", "小计"]', '"目录价", "折扣率", "成交价", "小计"]'),
    ("M2 汇总项名「首期应付」改成「首期合计」", "pkg/engine.py",
     'SUMMARY_NAMES = ["目录总价", "折扣总额", "物业费", "押金月数", "首期应付"]',
     'SUMMARY_NAMES = ["目录总价", "折扣总额", "物业费", "押金月数", "首期合计"]'),
    ("M3 金额不再保留两位小数（整数元）", "pkg/engine.py",
     'd = (Decimal(int(fen)) / Decimal(100)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)',
     'd = (Decimal(int(fen)) / Decimal(100)).quantize(Decimal("1"), rounding=ROUND_HALF_UP)'),
    ("M4 超权限行不再标黄", "pkg/page.py",
     '        cls = \' class="warn"\' if is_warn else ""', '        cls = ""'),
    ("M5 超权限时顶部不出现「需审批」提示", "pkg/page.py",
     '    if not over_bp_by_line:\n        return ""', '    if True:\n        return ""'),
    ("M6 needs_approval 恒为 False（按钮不变提交审批）", "pkg/engine.py",
     'needs_approval=over_any)', 'needs_approval=False)'),
    ("M7 折扣上限全部放宽到 100%", "pkg/engine.py",
     'ROLE_DISCOUNT_LIMIT_BP = {"招商顾问": 500, "招商主管": 1000, "总经理": 2000}',
     'ROLE_DISCOUNT_LIMIT_BP = {"招商顾问": 10000, "招商主管": 10000, "总经理": 10000}'),
    ("M8 年付置灰阈值 12 改成 24 个月", "pkg/engine.py",
     'ANNUAL_MIN_MONTHS = 12', 'ANNUAL_MIN_MONTHS = 24'),
    ("M9 年付选项永不置灰", "pkg/engine.py",
     '    return int(term_months) < ANNUAL_MIN_MONTHS', '    return False'),
    ("M10 保存失败帧的文案改成页面加载失败", "pkg/page.py",
     '"savefail": ("保存失败", "网络异常：请求超时（虚构）。本次修改未落库，请重试。",',
     '"savefail": ("页面加载失败", "网络异常：请求超时（虚构）。本次修改未落库，请重试。",'),
    ("M11 有效期默认 15 天改成 30 天", "pkg/engine.py", 'VALID_DAYS = 15', 'VALID_DAYS = 30'),
    ("M12 PDF 预览改用固定客户名（与编辑区不同源）", "pkg/page.py",
     '% (H.esc(E.QUOTE_HEAD["enterprise"]), H.esc(E.QUOTE_HEAD["contact"]),',
     '% ("固定客户名", H.esc(E.QUOTE_HEAD["contact"]),'),
]
