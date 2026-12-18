# -*- coding: utf-8 -*-
"""从 engine 生成两份说明文档：docs/INTERACTION.md（交互说明）与 docs/quote_edit.md（明细与金额期望表）。

★ 所有数字都调 E.compute / E.money 现算，与原型页面同一份实现，不手写数字。
"""
import engine as E


def interaction_md():
    rows = E.default_rows()
    c = E.compute(rows)
    L = ["# 交互说明（INTERACTION）", "",
         "8 帧各自是独立 HTML，断网双击可打开；`docs/index.html?frame=xxx` 或顶部「画板索引」下拉可直达任一帧。",
         "页面左栏是编辑区，右栏（`aside#pdfSide`）是报价单 PDF 版式预览（A4 纸面样式），两者由同一份数据渲染。", "",
         "## 一、交互点（触发 → 效果）", "",
         "| 编号 | 触发 | 效果 | 对应帧 |", "|---|---|---|---|",
         "| I1 | 在任一行「折扣率」输入框里填数（第 1 行输入框 id=`discountInput`，每行都是 `<input type=number data-f=discount>`） | "
         "折扣率 > 本人权限 %s%% 时：该行加 `class=\"warn\"`（整行标黄）+ 页面顶部出现「需审批：超出权限 N 个百分点」"
         "（`#approvalNotice`，N = 折扣率 − %s，保留一位小数）+ 保存按钮文案变「提交审批」并把 `data-save-label` 同步为「提交审批」，"
         "`body[data-need-approval]` 变 1；改回权限内三者同时回退 | `approval` |"
         % ("%.0f" % E.OWN_DISCOUNT_PCT, "%.0f" % E.OWN_DISCOUNT_PCT),
         "| I2 | 改任一行的「数量」「租期月数」 | 该行「小计」= 成交单价 × 数量 × 租期月数；费用汇总 5 项由 JS 实时重算；"
         "右侧 `#pdfPreview` PDF 预览同步重绘 | `edit` |",
         "| I3 | 改「房源编号」（每行一个 `<select data-f=listing>`，选项取自房态桩数据 5 条） | "
         "该行的「空间产品类型」「计价单位」「目录价」按房源带出（目录价不可手改），小计/汇总/预览随之重算；"
         "被锁定（FANG-DEMO-002）与价格规则缺失（FANG-DEMO-005）的房源在下拉里是 `disabled` 不可选 | `edit` |",
         "| I4 | 改「空间产品类型」或「计价单位」下拉 | 选项分别是工单点名的 5 种产品类型与 3 种计价单位；改后该行所属枚举立即变化，汇总不变 | `edit` |",
         "| I5 | 点增行按钮「+ 增加一行」（`#btnAddRow`，`data-action=增行`） | 表格末尾追加一行（默认取第一条可报价房源 FANG-DEMO-001，折扣 0），汇总与 PDF 预览立即重算 | `edit` |",
         "| I6 | 点某行的「删除」按钮（`data-action=\"删行\"`） | 该行从明细表移除，行号重排，汇总与 PDF 预览立即重算；删到 0 行时表格显示「尚未选择房源」提示、汇总结转 0.00 | `edit` |",
         "| I7 | 改任一行「租期月数」 | 最短租期 < %d 个月时「年付」选项 `disabled`（若当前选中年付则回退月付）并显示置灰说明；全部行 ≥ %d 个月时恢复可选 | `annual_disabled` |"
         % (E.ANNUAL_MIN_MONTHS, E.ANNUAL_MIN_MONTHS),
         "| I8 | 改「有效期（天）」（`#validDays`，默认 %d，可修改） | `body[data-valid-days]` 更新，右侧 PDF 预览页眉里的「有效期：N 天」同步变化 | `edit` |" % E.VALID_DAYS,
         "| I9 | 画板切换 | 顶部下拉 `#frameJump` 或 `?frame=xxx` → 跳到 `frames/f_*.html` | 全部 |",
         "| I10 | 状态画板里的按钮（选择房源 / 换一个房源 / 重试 / 重新保存） | 原型占位：只改 `body[data-action-clicked]`（无网络请求），并提供「回到编辑页」链接 | `s_*` |", "",
         "## 二、规则（与工单【本单范围】一致）", "",
         "- 明细表 9 列：%s。" % " / ".join(E.COLS),
         "- 费用汇总 5 项：%s（金额以元显示并保留两位小数；押金月数是整数）。" % " / ".join(E.SUMMARY),
         "- 空间产品类型：%s。" % " / ".join(E.PRODUCT_TYPES),
         "- 计价单位：%s。" % " / ".join(E.UNITS),
         "- 付款方式：%s；租期少于 %d 个月时年付置灰。" % (" / ".join(E.PAY_MODES), E.ANNUAL_MIN_MONTHS),
         "- 目录价由价格规则按房源自动带出（`<output data-cell=\"list_price\">`，不可手改）。",
         "- 折扣权限：本人 %.0f%%；超出即该行标黄 + 顶部「需审批：超出权限 N 个百分点」+ 按钮变「提交审批」。" % E.OWN_DISCOUNT_PCT,
         "- 物业费 = 目录总价 × %.0f%%（half-up）；押金 = 月均目录价 × %d 个月；首期应付 = Σ小计 + 物业费 + 押金。"
         % (E.PROPERTY_FEE_BP / 100.0, E.DEPOSIT_MONTHS),
         "- 金额一律先换整数「分」再算（页面 JS 与 `pkg/engine.py` 用同一套整数算法），再格式化为两位小数。", "",
         "## 三、费用汇总由明细行实时算出（示例：默认 2 行明细）", "",
         "| 项 | 值 |", "| --- | --- |",
         "| 目录总价 | %s |" % E.money(c["catalog_fen"]),
         "| 折扣总额 | %s |" % E.money(c["discount_fen"]),
         "| 物业费 | %s |" % E.money(c["property_fen"]),
         "| 押金月数 | %d 个月 |" % c["deposit_months"],
         "| 首期应付 | %s |" % E.money(c["first_fen"]), "",
         "## 四、8 帧画板与截图", "",
         "| 帧 | 文件 | 截图 | 说明 |", "| --- | --- | --- | --- |",
         "| edit | `docs/index.html` / `docs/frames/f_edit.html` | `docs/shots/01_edit_main.png` | 主编辑页（2 行明细 + 汇总 + 右侧 PDF 预览） |",
         "| approval | `docs/frames/f_approval.html` | `docs/shots/02_over_limit_warn.png` | 折扣 18% 超权限：第 1 行标黄 + 顶部「需审批：超出权限 8.0 个百分点」+ 按钮「提交审批」 |",
         "| annual_disabled | `docs/frames/f_annual_disabled.html` | `docs/shots/03_annual_disabled.png` | 租期 6 个月：年付置灰 |",
         "| s_empty | `docs/frames/f_s_empty.html` | `docs/shots/04_state_no_listing.png` | 状态画板：未选房源空态 |",
         "| s_locked | `docs/frames/f_s_locked.html` | `docs/shots/05_state_locked.png` | 状态画板：房源已被他人锁定 |",
         "| s_rule_missing | `docs/frames/f_s_rule_missing.html` | `docs/shots/06_state_no_rule.png` | 状态画板：价格规则缺失无法报价 |",
         "| s_save_failed | `docs/frames/f_s_save_failed.html` | `docs/shots/07_state_save_fail.png` | 状态画板：保存失败 |",
         "| s_error | `docs/frames/f_s_error.html` | `docs/shots/08_state_error.png` | 状态画板：报错（E-QUOTE-500） |", "",
         "录屏 GIF（AC2：输入超权限折扣的真实操作）：`docs/shots/ac2_discount_approval.gif`（无头浏览器真实点击/输入录下，帧序：初始 → 填 18 → 标黄+需审批+提交审批 → 改回 8 → 全部回退）。", ""]
    return "\n".join(L) + "\n"


def quote_edit_md():
    rows = E.default_rows()
    c = E.compute(rows)
    L = ["# 报价单编辑原型 · 明细与金额期望表（全部虚构）", "",
         "> 页面 SL-QUOTE-EDIT，路径 `/sales/quotes/{id}/edit`。金额以「分」存整数，展示统一转「元」保留两位小数。",
         "> 本文件的所有数字由 `pkg/engine.py` 现算（`tools/gen.py` 写出），与原型页面同一份实现。", "",
         "## 口径", "",
         "- 明细表 9 列：%s" % " / ".join(E.COLS),
         "- 费用汇总 5 项：%s" % " / ".join(E.SUMMARY),
         "- 空间产品类型：%s" % " / ".join(E.PRODUCT_TYPES),
         "- 计价单位：%s" % " / ".join(E.UNITS),
         "- 折扣上限（本人权限）：%.0f%%；超出即该行标黄 + 顶部「需审批：超出权限 N 个百分点」+ 按钮变「提交审批」" % E.OWN_DISCOUNT_PCT,
         "- 物业费率 %.0f%%（按目录总价，half-up）；押金 %d 个月；有效期默认 %d 天（可修改）"
         % (E.PROPERTY_FEE_BP / 100.0, E.DEPOSIT_MONTHS, E.VALID_DAYS),
         "- 租期少于 %d 个月时年付选项置灰" % E.ANNUAL_MIN_MONTHS, "",
         "## 汇总（按默认 %d 行明细）" % len(rows), "",
         "| 项 | 值 |", "| --- | --- |",
         "| 目录总价 | %s |" % E.money(c["catalog_fen"]),
         "| 折扣总额 | %s |" % E.money(c["discount_fen"]),
         "| 物业费 | %s |" % E.money(c["property_fen"]),
         "| 押金月数 | %d 个月 |" % c["deposit_months"],
         "| 首期应付 | %s |" % E.money(c["first_fen"]), ""]
    for i, r in enumerate(rows):
        lf = E.fen(r["list_price"])
        deal = E.deal_unit_fen(lf, r["discount"])
        L += ["## 第 %d 行 %s（%s）" % (i + 1, r["ptype"], r["listing"]), "",
              "- 数量：**%d**　计价单位：**%s**　租期：**%d 个月**" % (r["qty"], r["unit"], r["months"]),
              "- 目录价：**%s 元**（价格规则带出，不可手改）" % E.money(lf),
              "- 折扣率：**%.1f%%**（本人权限 %.0f%%，%s）"
              % (r["discount"], E.OWN_DISCOUNT_PCT,
                 "超权限 %.1f 个百分点 → 该行标黄、按钮变「提交审批」" % E.over_permission(r["discount"])
                 if E.over_permission(r["discount"]) > 0 else "在权限内"),
              "- 成交单价：**%s 元** = 目录价 × (1 − 折扣率)，整数分 half-up" % E.money(deal),
              "- 小计：**%s 元** = 成交单价 × 数量 × 租期月数" % E.money(E.subtotal_fen(r)), ""]
    L += ["## 房态桩数据（5 条，全部虚构）", "",
          "| 房源编号 | 空间产品类型 | 计价单位 | 目录价 | 状态 |", "| --- | --- | --- | --- | --- |"]
    for x in E.LISTINGS:
        L.append("| %s | %s | %s | %s | %s |" % (x["id"], x["ptype"], x["unit"], x["price"],
                                                E.LISTING_STATUS_TEXT[x["status"]]))
    L.append("")
    return "\n".join(L) + "\n"
