# 验证矩阵

本表由 `tools/build_matrix.py` 从 `python tools/verify.py` 的实跑 stdout 生成；注入与变异条目取自代码清单。

## 一、逐条 AC 的断言


### [交付物]

| 状态 | 断言 |
|---|---|
| PASS | 8 帧独立 HTML 全部在包内（逐帧点名，集合相等） 实测 8 个 ['f_annual_disabled.html', 'f_approval.html', 'f_edit.html', 'f_s_empty.html', 'f_s_e |
| PASS | 每帧都是真画板而非空壳（逐个 ≥4000 字节） 低于阈值的帧 无 ｜ 最小帧 5577 字节 |
| PASS | index.html 真实现 ?frame= 与画板下拉（location.search + frames/f_ + frameJump） index.html 24821 字节 ｜ location.search=True ｜ frame |
| PASS | 画板索引下拉列全 8 帧（逐帧点名，含 s_error） 下拉选项 ['edit', 'approval', 'annual_disabled', 's_empty', 's_locked', 's_rule_missing', 's_sa |

### [AC1]

| 状态 | 断言 |
|---|---|
| PASS | 明细表 9 列名称与顺序逐字一致（路径①：渲染出的 DOM） 实测 9 列 ['空间产品类型', '房源编号', '数量', '计价单位', '租期月数', '目录价', '折扣率', '成交单价', '小计'] |
| PASS | 明细表 9 列与数据层 COLS 相等（路径②：不读 DOM，读引擎定义） 数据层 9 列 ['空间产品类型', '房源编号', '数量', '计价单位', '租期月数', '目录价', '折扣率', '成交单价', '小计'] |
| PASS | 费用汇总 5 项名称与顺序逐字一致（路径①：DOM） 实测 5 项 ['目录总价', '折扣总额', '物业费', '押金月数', '首期应付'] |
| PASS | 费用汇总 5 项与清单常量相等（路径②：独立清单 WANT_SUM） 清单 ['目录总价', '折扣总额', '物业费', '押金月数', '首期应付'] |
| PASS | 金额逐项保留两位小数（4 个金额项逐个断言，押金月数是整数不套用） 逐个取值 [('目录总价', '691200.00'), ('折扣总额', '36288.00'), ('物业费', '41472.00'), ('押金月数', '2'), |
| PASS | 汇总金额与手算期望相等（整数分，默认 2 行明细） 重算 目录总价=691200.00 折扣总额=36288.00 物业费=41472.00 首期应付=734784.00（期望 691200.00/36288.00/41472.00/734 |
| PASS | 页面 DOM 的 5 项汇总与独立重算逐项相等（同源双查） DOM={'目录总价': '691200.00', '折扣总额': '36288.00', '物业费': '41472.00', '押金月数': '2', '首期应付': '734 |
| PASS | 反证-多一列（10 列）必须判不等，不是恒等 9 列基线与 10 列构造不等=True |
| PASS | 反证-金额写成一位小数必须判不合规（正则不是恒真） money(125)=1.25 匹配两位=True ｜ 字面量 '12.5' 匹配两位=False |

### [AC2]

| 状态 | 断言 |
|---|---|
| PASS | 每行折扣率输入框（每行一个 input[data-f=discount]，共 2 个，第 1 行 id=discountInput，type=number 且非 readonly 非 disabled） 输入框个数=2 ｜ 逐框属性=[(T |
| PASS | 折扣输入框在编辑帧里默认 8.0%（不是在 HTML 里写死 18%） edit 帧 discountInput value=8.0 |
| PASS | 超权限帧里该行带标黄类（DOM 结构层） 标黄行 ['0']（期望 ['0']） |
| PASS | 超权限帧里该行折扣输入框的值就是触发超权限的 18.0 approval 帧 discountInput value=18.0:True |
| PASS | 顶部出现「需审批」提示且写明超出权限几个百分点 提示原文='需审批：超出权限 8.0 个百分点'（超权限 18.0-10.0=8.0 个百分点） |
| PASS | 保存按钮文案变为「提交审批」（DOM + data 锚点双查） data-save-label=提交审批:True ｜ 按钮文本:提交审批:True |
| PASS | 未超权限帧（edit，折扣 8%）不得标黄、按钮仍是「保存」（反向对照） edit 里标黄行=0 ｜ 按钮=保存 ｜ 无审批提示 |
| PASS | 边界-折扣恰 10.0% 不触发、10.1% 触发（闭区间两端差一） 10.0→0.0（须 0.0）｜ 10.1→0.1（须 >0） |
| PASS | JS 真联动（折扣输入触发 recalc：加 warn 类 / 写审批提示 / 按钮改提交审批） 含 recalc()=True ｜ input 监听=True ｜ classList.add('warn')=True ｜ 提示文案=Tru |
| PASS | AC2 录屏 ac2_discount_approval.gif 是真 GIF 且至少 4 帧（初始→超权限→需审批→回退） 字节=495852 帧数=5 头=b'GIF89a' |
| PASS | 真浏览器 e2e 日志记录「输入 18 → 标黄/需审批/提交审批」与「改回 8 → 回退」（docs/e2e_report.txt） 命中 4/4 条关键行 ｜ SUMMARY=E2E SUMMARY 21/21 PASS |

### [AC3]

| 状态 | 断言 |
|---|---|
| PASS | 租期 6 个月的帧里年付选项带 disabled（DOM 层逐个选项查） 年付 option 属性=' disabled' |
| PASS | 其余三种付款方式不得置灰（反向对照，不是一刀切 disabled） 逐个实测 [('月付', ''), ('季付', ''), ('半年付', '')] |
| PASS | 数据层判据：<12 置灰、=12 不置灰、>12 不置灰（三点边界） 6→True 11→True 12→False 24→False（须 True/True/False/False） |
| PASS | 主编辑帧（最短租期 12 个月）年付不得置灰（同一条规则的另一侧） edit 帧里年付带 disabled=False |
| PASS | JS 真联动（改租期月数会重新置灰，不是只在某一帧写死） 含按值判定=True ｜ 含按最短租期判定=True |

### [AC4]

| 状态 | 断言 |
|---|---|
| PASS | 未选房源空态 帧存在、data-state=empty、标题为「未选房源空态」且正文含状态名 帧 5577 字节 ｜ data-state 命中=True ｜ 标题结尾=True |
| PASS | 房源已被他人锁定 帧存在、data-state=locked、标题为「房源已被他人锁定」且正文含状态名 帧 5584 字节 ｜ data-state 命中=True ｜ 标题结尾=True |
| PASS | 价格规则缺失无法报价 帧存在、data-state=rule_missing、标题为「价格规则缺失无法报价」且正文含状态名 帧 5609 字节 ｜ data-state 命中=True ｜ 标题结尾=True |
| PASS | 保存失败 帧存在、data-state=save_failed、标题为「保存失败」且正文含状态名 帧 5584 字节 ｜ data-state 命中=True ｜ 标题结尾=True |
| PASS | 报错 帧存在、data-state=error、标题为「报错」且正文含状态名 帧 5591 字节 ｜ data-state 命中=True ｜ 标题结尾=True |
| PASS | 5 帧两两互不相同（不能一帧充当五帧） 5 帧正文去重后 5 份（须为 5） |
| PASS | 报错帧带错误码 E-QUOTE-500 与重试入口，且能从画板索引到达 E-QUOTE-500 出现 2 次（须 2）｜ 含重试按钮=True ｜ 索引可选=True |

### [范围]

| 状态 | 断言 |
|---|---|
| PASS | 客户信息区 3 项（关联线索/企业名称/联系人）是只读输入框，从线索带入不可改 只读输入框数=3 |
| PASS | 明细表可增删行：有「增行」按钮 + 每行一个「删行」按钮（个数 == 行数 2） 增行按钮=True ｜ 删行按钮=2 个 |
| PASS | 增删行与改房源有真处理（JS 里 push/splice + listing 联动） 含 ROWS.push=True ｜ splice=True ｜ 房源带出目录价=True |
| PASS | 空间产品类型 5 个选项与工单逐字一致（含整层、会议室套餐） 逐项命中（每行各 1 个，行数 2）{'开放工位': True, '固定工位': True, '独立办公室': True, '整层': True, '会议室套餐': True} |
| PASS | 计价单位 3 个选项与工单逐字一致（工位·月 / 平方米·月 / 小时） 逐项命中 {'工位·月': True, '平方米·月': True, '小时': True} |
| PASS | 房源编号是从房态选择的 select：5 条桩数据，被锁定与价格规则缺失的两条 disabled 下拉项数=10（2 行 × 5）｜ disabled=4（2 行 × 2） |
| PASS | 目录价由价格规则带出不可手改（列里是 output 而不是 input） 含 list_price output=True ｜ 1200.00=True ｜ 88.00=True |
| PASS | 右侧 PDF 版式预览：布局是两列网格、aside#pdfSide 在 main#editor 之后、预览是纸面样式 两列网格=True ｜ aside 在 main 之后=True ｜ pdf-page=True |
| PASS | PDF 预览首屏就带默认 2 行明细与首期应付 734784.00（不执行 JS 也能 grep 到） data-pdf-rows=2:True ｜ data-pdf-first=734784.00:True |
| PASS | 预览随编辑实时重绘（JS 里 renderPreview 用同一份 ROWS 与 compute() 结果） 含 renderPreview=True ｜ 写回 innerHTML=True ｜ recalc 调用=True |
| PASS | 有效期默认 15 天且可修改（input[type=number] id=validDays，不是 readonly） validDays 命中=True ｜ 含 readonly=False |
| PASS | 付款方式 4 项齐备（月付/季付/半年付/年付） 逐项命中 {'月付': True, '季付': True, '半年付': True, '年付': True} |

### [说明]

| 状态 | 断言 |
|---|---|
| PASS | docs/INTERACTION.md 覆盖原型里真实存在的交互（折扣输入框 id、增删行、PDF 预览、有效期、8 帧） 缺 无（逐项命中 10/10） |
| PASS | docs/quote_edit.md 的物业费口径是 6%（按目录总价），且全文不再出现旧口径「8%」 含 6%=True ｜ 含 8%=False ｜ 含物业费率 6%=True |
| PASS | docs/quote_edit.md 的示例金额与原型逐项相等（691200.00 / 36288.00 / 41472.00 / 734784.00），行数为默认 2 行而不是 3 行 金额命中 {'691200.00': True, ' |

### [交付物]

| 状态 | 断言 |
|---|---|
| PASS | 8 张截图 + 1 段 GIF 逐个点名且无多余旧图（防陈旧截图冒充本次运行） 实测 9 个 ['01_edit_main.png', '02_over_limit_warn.png', '03_annual_disabled.png',  |
| PASS | 每张截图都是真图而非空壳（逐个 ≥8000 字节） 低于阈值 无 ｜ 最小 29916 字节 |

## 二、交付物存在性

7 帧 HTML 逐帧点名 + 每帧 ≥6000 字节（防空壳）+ index.html 的 ?frame= 与下拉 + 无死链。

## 三、缺陷注入（23 处）

| 编号 | 目标文件 | 注入 |
|---|---|---|
| I01 | `docs/frames/f_edit.html` | 删除文件 |
| I02 | `docs/frames/f_approval.html` | 删除文件 |
| I03 | `docs/frames/f_s_error.html` | 删除文件 |
| I04 | `docs/index.html` | 删除文件 |
| I05 | `docs/frames/f_s_save_failed.html` | 截断到 500 字节 |
| I06 | `docs/frames/f_edit.html` | `<th>小计</th>` → `<th>合计</th>` |
| I07 | `docs/frames/f_approval.html` | `data-save-label="提交审批"` → `data-save-label="保存"` |
| I08 | `docs/frames/f_annual_disabled.html` | `<option value="年付" disabled>` → `<option value="年付">` |
| I09 | `docs/frames/f_edit.html` | `<option value="年付">` → `<option value="年付" disabled>` |
| I10 | `docs/frames/f_approval.html` | `<tr class="warn" data-row="0"` → `<tr data-row="0"` |
| I11 | `docs/frames/f_edit.html` | `class="v" data-sum="目录总价">691200.00<` → `class="v" data-sum="目录总价">691200.0<` |
| I12 | `docs/frames/f_s_empty.html` | `data-state="empty"` → `data-state="blank"` |
| I13 | `docs/shots/02_over_limit_warn.png` | 删除文件 |
| I14 | `docs/shots/07_state_save_fail.png` | 截断到 300 字节 |
| I15 | `docs/frames/f_edit.html` | `id="discountInput"` → `id="discountBox"` |
| I16 | `docs/frames/f_edit.html` | `grid-template-columns:minmax(0,1fr) 430p` → `grid-template-columns:1fr` |
| I17 | `docs/frames/f_edit.html` | `data-action="增行"` → `data-action="加行"` |
| I18 | `docs/frames/f_edit.html` | `data-action="删行"` → `data-action="移除"` |
| I19 | `docs/frames/f_edit.html` | `<option value="整层">整层</option>` → `<option value="整层X">整层X</option>` |
| I20 | `docs/frames/f_edit.html` | `id="validDays"` → `id="validDays" readonly` |
| I21 | `docs/index.html` | `<option value="s_error">s_error</option>` → `<option value="s_none">s_none</option>` |
| I22 | `docs/shots/ac2_discount_approval.gif` | 删除文件 |
| I23 | `docs/frames/f_s_error.html` | `E-QUOTE-500` → `E-QUOTE-999` |

## 四、口径变异（21 处）

变异改**口径代码**（改完先重跑 gen 让 7 帧产物跟上）；注入改**已生成的 HTML**（绝不 regen）。

| 编号 | 目标文件 | 改法 |
|---|---|---|
| M01 | `pkg/engine.py` | `"目录价", "折扣率", "成交单价", "小计"]` → `"目录价", "折扣率", "成交价", "小计"]` |
| M02 | `pkg/engine.py` | `SUMMARY = ["目录总价", "折扣总额", "物业费", "押` → `SUMMARY = ["目录总价", "折扣总额", "物业费", "首` |
| M03 | `pkg/engine.py` | `OWN_DISCOUNT_PCT = 10.0` → `OWN_DISCOUNT_PCT = 20.0` |
| M04 | `pkg/engine.py` | `ANNUAL_MIN_MONTHS = 12     # 租期少于 12` → `ANNUAL_MIN_MONTHS = 6     # 租期少于 12 ` |
| M05 | `pkg/engine.py` | `    return int(months) < ANNUAL_MIN_` → `    return int(months) <= ANNUAL_MIN` |
| M06 | `pkg/engine.py` | `    return "%s%d.%02d" % (sign, v //` → `    return "%s%d.%d" % (sign, v // 1` |
| M07 | `pkg/engine.py` | `    over = float(discount) - OWN_DIS` → `    over = float(discount) - 0` |
| M08 | `pkg/engine.py` | `    ("s_error", "报错", "error"),` → `    ("s_error", "错误", "error"),` |
| M09 | `pkg/page.py` | `<tr%s data-row=` → `<tr%s-x data-row=` |
| M10 | `pkg/engine.py` | `DEPOSIT_MONTHS = 2         # 押金月数` → `DEPOSIT_MONTHS = 3         # 押金月数` |
| M11 | `pkg/engine.py` | `VALID_DAYS = 15            # 有效期默认 1` → `VALID_DAYS = 30            # 有效期默认 1` |
| M12 | `pkg/engine.py` | `UNITS = ["工位·月", "平方米·月", "小时"]` → `UNITS = ["工位·月", "平方米·月"]` |
| M13 | `pkg/engine.py` | `PRODUCT_TYPES = ["开放工位", "固定工位", "独立` → `PRODUCT_TYPES = ["开放工位", "固定工位", "独立` |
| M14 | `pkg/engine.py` | `PROPERTY_FEE_BP = 600      # 物业费 = 目` → `PROPERTY_FEE_BP = 800      # 物业费 = 目` |
| M15 | `pkg/page.py` | `.layout{display:grid;grid-template-c` → `.layout{display:grid;grid-template-c` |
| M16 | `pkg/page.py` | `disc_id = ' id="discountInput"' if i` → `disc_id = ""` |
| M17 | `pkg/page.py` | `class="del" data-action="删行" data-de` → `class="del" data-action="移除" data-de` |
| M18 | `pkg/page.py` | `id="btnAddRow" data-action="增行"` → `id="btnAddRow" data-action="加行"` |
| M19 | `pkg/page.py` | `data-pdf-preview="1" data-pdf-rows="` → `data-pdf-preview="1" data-pdf-rows="` |
| M20 | `pkg/engine.py` | `         "months": 24, "list_price":` → `         "months": 24, "list_price":` |
| M21 | `pkg/page.py` | `<input type="number" id="validDays" ` → `<input type="number" id="validDays" ` |

## 五、阈值与处置

- 通过线：verify 100% PASS 且 0 SKIP；mutate 全抓、MISSED 0、INVALID 0；inject 全抓；PII hits=0。
- 任一 MISSED：先问「数据里有没有能走到该分支的输入」，再怀疑断言；补定向用例后重跑。
- 变异与注入全程比对交付树 sha256，差异必须为 0（防变异残留进包）。
- 跨平台：Windows 与 Ubuntu 各跑一遍，日志在 `report/`。
