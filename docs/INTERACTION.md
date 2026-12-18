# 交互说明（INTERACTION）

8 帧各自是独立 HTML，断网双击可打开；`docs/index.html?frame=xxx` 或顶部「画板索引」下拉可直达任一帧。
页面左栏是编辑区，右栏（`aside#pdfSide`）是报价单 PDF 版式预览（A4 纸面样式），两者由同一份数据渲染。

## 一、交互点（触发 → 效果）

| 编号 | 触发 | 效果 | 对应帧 |
|---|---|---|---|
| I1 | 在任一行「折扣率」输入框里填数（第 1 行输入框 id=`discountInput`，每行都是 `<input type=number data-f=discount>`） | 折扣率 > 本人权限 10% 时：该行加 `class="warn"`（整行标黄）+ 页面顶部出现「需审批：超出权限 N 个百分点」（`#approvalNotice`，N = 折扣率 − 10，保留一位小数）+ 保存按钮文案变「提交审批」并把 `data-save-label` 同步为「提交审批」，`body[data-need-approval]` 变 1；改回权限内三者同时回退 | `approval` |
| I2 | 改任一行的「数量」「租期月数」 | 该行「小计」= 成交单价 × 数量 × 租期月数；费用汇总 5 项由 JS 实时重算；右侧 `#pdfPreview` PDF 预览同步重绘 | `edit` |
| I3 | 改「房源编号」（每行一个 `<select data-f=listing>`，选项取自房态桩数据 5 条） | 该行的「空间产品类型」「计价单位」「目录价」按房源带出（目录价不可手改），小计/汇总/预览随之重算；被锁定（FANG-DEMO-002）与价格规则缺失（FANG-DEMO-005）的房源在下拉里是 `disabled` 不可选 | `edit` |
| I4 | 改「空间产品类型」或「计价单位」下拉 | 选项分别是工单点名的 5 种产品类型与 3 种计价单位；改后该行所属枚举立即变化，汇总不变 | `edit` |
| I5 | 点增行按钮「+ 增加一行」（`#btnAddRow`，`data-action=增行`） | 表格末尾追加一行（默认取第一条可报价房源 FANG-DEMO-001，折扣 0），汇总与 PDF 预览立即重算 | `edit` |
| I6 | 点某行的「删除」按钮（`data-action="删行"`） | 该行从明细表移除，行号重排，汇总与 PDF 预览立即重算；删到 0 行时表格显示「尚未选择房源」提示、汇总结转 0.00 | `edit` |
| I7 | 改任一行「租期月数」 | 最短租期 < 12 个月时「年付」选项 `disabled`（若当前选中年付则回退月付）并显示置灰说明；全部行 ≥ 12 个月时恢复可选 | `annual_disabled` |
| I8 | 改「有效期（天）」（`#validDays`，默认 15，可修改） | `body[data-valid-days]` 更新，右侧 PDF 预览页眉里的「有效期：N 天」同步变化 | `edit` |
| I9 | 画板切换 | 顶部下拉 `#frameJump` 或 `?frame=xxx` → 跳到 `frames/f_*.html` | 全部 |
| I10 | 状态画板里的按钮（选择房源 / 换一个房源 / 重试 / 重新保存） | 原型占位：只改 `body[data-action-clicked]`（无网络请求），并提供「回到编辑页」链接 | `s_*` |

## 二、规则（与工单【本单范围】一致）

- 明细表 9 列：空间产品类型 / 房源编号 / 数量 / 计价单位 / 租期月数 / 目录价 / 折扣率 / 成交单价 / 小计。
- 费用汇总 5 项：目录总价 / 折扣总额 / 物业费 / 押金月数 / 首期应付（金额以元显示并保留两位小数；押金月数是整数）。
- 空间产品类型：开放工位 / 固定工位 / 独立办公室 / 整层 / 会议室套餐。
- 计价单位：工位·月 / 平方米·月 / 小时。
- 付款方式：月付 / 季付 / 半年付 / 年付；租期少于 12 个月时年付置灰。
- 目录价由价格规则按房源自动带出（`<output data-cell="list_price">`，不可手改）。
- 折扣权限：本人 10%；超出即该行标黄 + 顶部「需审批：超出权限 N 个百分点」+ 按钮变「提交审批」。
- 物业费 = 目录总价 × 6%（half-up）；押金 = 月均目录价 × 2 个月；首期应付 = Σ小计 + 物业费 + 押金。
- 金额一律先换整数「分」再算（页面 JS 与 `pkg/engine.py` 用同一套整数算法），再格式化为两位小数。

## 三、费用汇总由明细行实时算出（示例：默认 2 行明细）

| 项 | 值 |
| --- | --- |
| 目录总价 | 691200.00 |
| 折扣总额 | 36288.00 |
| 物业费 | 41472.00 |
| 押金月数 | 2 个月 |
| 首期应付 | 734784.00 |

## 四、8 帧画板与截图

| 帧 | 文件 | 截图 | 说明 |
| --- | --- | --- | --- |
| edit | `docs/index.html` / `docs/frames/f_edit.html` | `docs/shots/01_edit_main.png` | 主编辑页（2 行明细 + 汇总 + 右侧 PDF 预览） |
| approval | `docs/frames/f_approval.html` | `docs/shots/02_over_limit_warn.png` | 折扣 18% 超权限：第 1 行标黄 + 顶部「需审批：超出权限 8.0 个百分点」+ 按钮「提交审批」 |
| annual_disabled | `docs/frames/f_annual_disabled.html` | `docs/shots/03_annual_disabled.png` | 租期 6 个月：年付置灰 |
| s_empty | `docs/frames/f_s_empty.html` | `docs/shots/04_state_no_listing.png` | 状态画板：未选房源空态 |
| s_locked | `docs/frames/f_s_locked.html` | `docs/shots/05_state_locked.png` | 状态画板：房源已被他人锁定 |
| s_rule_missing | `docs/frames/f_s_rule_missing.html` | `docs/shots/06_state_no_rule.png` | 状态画板：价格规则缺失无法报价 |
| s_save_failed | `docs/frames/f_s_save_failed.html` | `docs/shots/07_state_save_fail.png` | 状态画板：保存失败 |
| s_error | `docs/frames/f_s_error.html` | `docs/shots/08_state_error.png` | 状态画板：报错（E-QUOTE-500） |

录屏 GIF（AC2：输入超权限折扣的真实操作）：`docs/shots/ac2_discount_approval.gif`（无头浏览器真实点击/输入录下，帧序：初始 → 填 18 → 标黄+需审批+提交审批 → 改回 8 → 全部回退）。

