# 验证矩阵

本表由 `tools/build_matrix.py` 从 `python tools/verify.py` 的实跑 stdout 生成；注入与变异条目取自代码清单。

## 一、逐条 AC 的断言


### [交付物]

| 状态 | 断言 |
|---|---|
| PASS | 7 帧独立 HTML 全部在包内（逐帧点名，集合相等） 实测 7 个 ['f_annual_disabled.html', 'f_approval.html', 'f_edit.html', 'f_s_empty.html', 'f_s_l |
| PASS | 每帧都是真画板而非空壳（逐个 ≥6000 字节） 低于阈值的帧 无 |
| PASS | index.html 真实现 ?frame= 与画板下拉（location.search + frames/f_） index.html 8465 字节 ｜ location.search=True ｜ frames/=True ｜ 下拉= |
| PASS | 下拉/跳转目标逐段核对无死链 目标 [] ｜ 死链 无 |

### [AC1]

| 状态 | 断言 |
|---|---|
| PASS | 明细表 9 列名称与顺序逐字一致（路径①：渲染出的 DOM） 实测 9 列 ['空间产品类型', '房源编号', '数量', '计价单位', '租期月数', '目录价', '折扣率', '成交单价', '小计'] |
| PASS | 明细表 9 列与数据层 COLS 相等（路径②：不读 DOM，读引擎定义） 数据层 9 列 ['空间产品类型', '房源编号', '数量', '计价单位', '租期月数', '目录价', '折扣率', '成交单价', '小计'] |
| PASS | 费用汇总 5 项名称与顺序逐字一致（路径①：DOM） 实测 5 项 ['目录总价', '折扣总额', '物业费', '押金月数', '首期应付'] |
| PASS | 费用汇总 5 项与清单常量相等（路径②：独立清单，不读 engine） 清单 ['目录总价', '折扣总额', '物业费', '押金月数', '首期应付'] |
| PASS | 金额逐项保留两位小数（4 个金额项逐个断言，押金月数是整数不套用） 逐个取值 [('目录总价', '57600.00'), ('折扣总额', '4608.00'), ('物业费', '3456.00'), ('押金月数', '2'), (' |
| PASS | 汇总金额与独立重算相等（整数分算法，不碰 float round） 重算 目录总价=57600.00 折扣总额=4608.00 物业费=3456.00 首期应付=66048.00（期望 57600.00/4608.00/3456.00/66 |

### [范围]

| 状态 | 断言 |
|---|---|
| PASS | 有效期默认 15 天（工单【本单范围】点名；逐值断言不读常量） 页面实测 value=15（须 15） |
| PASS | 计价单位恰为工单点名的 3 种（工位·月 / 平方米·月 / 小时） 实测 ['工位·月', '平方米·月', '小时'] |

### [AC1]

| 状态 | 断言 |
|---|---|
| PASS | 反证-多一列（10 列）必须判不等，不是恒等 9 列基线与 10 列构造不等=True |
| PASS | 反证-金额写成一 位小数必须判不合规（正则不是恒真） money(12.5)=12.50 匹配两位=True ｜ 字面量 '12.5' 匹配两位=False |

### [AC2]

| 状态 | 断言 |
|---|---|
| PASS | 超权限帧里该行带标黄类（DOM 结构层） 标黄行 ['0']（期望 ['0']） |
| PASS | 标黄行同时带 data-discount（JS 联动读的就是它，不是只看 class） 含 discountInput=True |
| PASS | 顶部出现「需审批」提示且写明超出权限几个百分点 提示原文='需审批：超出权限 8.0 个百分点'（超权限 18.0-10.0=8.0 个百分点） |
| PASS | 保存按钮文案变为「提交审批」（DOM + data 锚点双查） data-save-label=提交审批:True ｜ 按钮文本:提交审批:True |
| PASS | 未超权限帧（edit，折扣 8%）不得标黄、按钮仍是「保存」（反向对照） edit 里标黄行=0 ｜ 按钮=保存 ｜ 无审批提示 |
| PASS | 边界-折扣恰 10.0% 不触发、10.1% 触发（闭区间两端差一） 10.0→0.0（须 0.0）｜ 10.1→0.1（须 >0） |
| PASS | JS 真做联动（改折扣会重算标黄/提示/按钮，不是静态写死） 含 relink()=True ｜ 含 input 事件=True ｜ 含 data-need-approval=True |

### [AC3]

| 状态 | 断言 |
|---|---|
| PASS | 租期 6 个月的帧里年付选项带 disabled（DOM 层逐个选项查） 年付 option 属性=' disabled' |
| PASS | 其余三种付款方式不得置灰（反向对照，不是一刀切 disabled） 逐个实测 [('月付', ''), ('季付', ''), ('半年付', '')] |
| PASS | 数据层判据：<12 置灰、=12 不置灰、>12 不置灰（三点边界） 6→True 11→True 12→False 24→False（须 True/True/False/False） |
| PASS | 主编辑帧（租期 12 个月）年付不得置灰（同一条规则的另一侧） edit 帧里年付带 disabled=False |
| PASS | JS 真联动（改租期月数会重新置灰，不是只在某一帧写死） 含按值判定=True ｜ 含 o.disabled 赋值=True |

### [AC4]

| 状态 | 断言 |
|---|---|
| PASS | 未选房源 帧存在、data-state=empty、标题为「未选房源空态」且正文含状态名 帧 6922 字节 ｜ data-state 命中=True ｜ 标题='报价单编辑原型 · 未选房源空态'（须以「· 未选房源空态」结尾） |
| PASS | 已被他人锁定 帧存在、data-state=locked、标题为「房源已被他人锁定」且正文含状态名 帧 6946 字节 ｜ data-state 命中=True ｜ 标题='报价单编辑原型 · 房源已被他人锁定'（须以「· 房源已被他人锁定 |
| PASS | 无法报价 帧存在、data-state=rule_missing、标题为「价格规则缺失无法报价」且正文含状态名 帧 7004 字节 ｜ data-state 命中=True ｜ 标题='报价单编辑原型 · 价格规则缺失无法报价'（须以「·  |
| PASS | 保存失败 帧存在、data-state=save_failed、标题为「保存失败」且正文含状态名 帧 6974 字节 ｜ data-state 命中=True ｜ 标题='报价单编辑原型 · 保存失败'（须以「· 保存失败」结尾） |
| PASS | 4 帧两两互不相同（不能一帧充当四帧） 4 帧正文去重后 4 份（须为 4） |
| PASS | 4 帧各自带可操作按钮（返回/重试/换房源/重新保存，逐帧查 data-action） 逐帧实测 {'s_empty': True, 's_locked': True, 's_rule_missing': True, 's_save_fai |
| PASS | 4 帧张数恰为 4（不多不少，逐个点名） 点名 ['s_empty', 's_locked', 's_rule_missing', 's_save_failed'] |

### [交付物]

| 状态 | 断言 |
|---|---|
| PASS | 7 张截图逐个点名且无多余旧图（防陈旧截图冒充本次运行） 实测 7 张 ['01_edit_main.png', '02_over_limit_warn.png', '03_annual_disabled.png', '04_state_n |
| PASS | 每张截图都是真图而非空壳（逐个 ≥8000 字节） 低于阈值 无 |

## 二、交付物存在性

7 帧 HTML 逐帧点名 + 每帧 ≥6000 字节（防空壳）+ index.html 的 ?frame= 与下拉 + 无死链。

## 三、缺陷注入（14 处）

| 编号 | 目标文件 | 注入 |
|---|---|---|
| I01 | `docs/frames/f_edit.html` | 删除文件 |
| I02 | `docs/frames/f_approval.html` | 删除文件 |
| I03 | `docs/frames/f_s_locked.html` | 删除文件 |
| I04 | `docs/index.html` | 删除文件 |
| I05 | `docs/frames/f_s_save_failed.html` | 截断到 500 字节 |
| I06 | `docs/frames/f_edit.html` | `<th>小计</th>` → `<th>合计</th>` |
| I07 | `docs/frames/f_approval.html` | `data-save-label="提交审批"` → `data-save-label="保存"` |
| I08 | `docs/frames/f_annual_disabled.html` | `<option value="年付" disabled>` → `<option value="年付">` |
| I09 | `docs/frames/f_edit.html` | `<option value="年付">` → `<option value="年付" disabled>` |
| I10 | `docs/frames/f_approval.html` | `<tr class="warn" data-row="0"` → `<tr data-row="0"` |
| I11 | `docs/frames/f_edit.html` | `data-sum="目录总价">57600.00<` → `data-sum="目录总价">57600.0<` |
| I12 | `docs/frames/f_s_empty.html` | `data-state="empty"` → `data-state="blank"` |
| I13 | `docs/shots/02_over_limit_warn.png` | 删除文件 |
| I14 | `docs/shots/07_state_save_fail.png` | 截断到 300 字节 |

## 四、口径变异（12 处）

变异改**口径代码**（改完先重跑 gen 让 7 帧产物跟上）；注入改**已生成的 HTML**（绝不 regen）。

| 编号 | 目标文件 | 改法 |
|---|---|---|
| M01 | `pkg/engine.py` | `COLS = ["空间产品类型", "房源编号", "数量", "计价单` → `COLS = ["空间产品类型", "房源编号", "数量", "计价单` |
| M02 | `pkg/engine.py` | `SUMMARY = ["目录总价", "折扣总额", "物业费", "押` → `SUMMARY = ["目录总价", "折扣总额", "物业费", "首` |
| M03 | `pkg/engine.py` | `OWN_DISCOUNT_PCT = 10.0` → `OWN_DISCOUNT_PCT = 20.0` |
| M04 | `pkg/engine.py` | `ANNUAL_MIN_MONTHS = 12` → `ANNUAL_MIN_MONTHS = 6` |
| M05 | `pkg/engine.py` | `    return int(months) < ANNUAL_MIN_` → `    return int(months) <= ANNUAL_MIN` |
| M06 | `pkg/engine.py` | `    return "%s%d.%02d" % (sign, cent` → `    return "%s%d.%d" % (sign, cents ` |
| M07 | `pkg/engine.py` | `    over = float(discount) - OWN_DIS` → `    over = float(discount) - 0` |
| M08 | `pkg/engine.py` | `    ("s_rule_missing", "价格规则缺失无法报价")` → `    ("s_rule_missing", "价格规则缺失"),` |
| M09 | `pkg/page.py` | `<tr%s data-row=` → `<tr%s-x data-row=` |
| M10 | `pkg/engine.py` | `DEPOSIT_MONTHS = 2` → `DEPOSIT_MONTHS = 3` |
| M11 | `pkg/engine.py` | `VALID_DAYS = 15          # 有效期默认 15 ` → `VALID_DAYS = 30          # 有效期默认 30 ` |
| M12 | `pkg/engine.py` | `UNITS = ["工位·月", "平方米·月", "小时"]` → `UNITS = ["工位·月", "平方米·月"]` |

## 五、阈值与处置

- 通过线：verify 100% PASS 且 0 SKIP；mutate 全抓、MISSED 0、INVALID 0；inject 全抓；PII hits=0。
- 任一 MISSED：先问「数据里有没有能走到该分支的输入」，再怀疑断言；补定向用例后重跑。
- 变异与注入全程比对交付树 sha256，差异必须为 0（防变异残留进包）。
- 跨平台：Windows 与 Ubuntu 各跑一遍，日志在 `report/`。
