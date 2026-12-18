# 验收证据（ACCEPTANCE）

本文件由 `tools/build_docs.py` 从 `python tools/verify.py` 的真实输出生成，每条 AC 的「实际输出原文」逐字摘取。

```
SUMMARY 53/53 PASS
```

## 逐条证据

### AC1 原文：明细表 9 列与费用汇总 5 项名称与本单一致，金额保留两位小数

判定方式：明细表 9 列与费用汇总 5 项名称与本单一致，金额保留两位小数 —— 两条独立验证路径：路径一从 docs/frames/f_edit.html 的 thead 与 data-sum 节点取；路径二读 pkg/engine.py 的 COLS/SUMMARY 常量与手写清单 WANT_COLS/WANT_SUM 比对，并用整数分独立重算 5 项汇总。逐对象：9 列逐列、5 项逐项比较；4 个金额项逐个匹配 ^-?\d+\.\d{2}$（押金月数是整数不套用）。边界：默认 2 行明细的目录总价 691200.00、折扣总额 36288.00、物业费 41472.00、首期应付 734784.00 全部写死为字面量。反证：多一列表头必须判不等、金额 '12.5' 必须判不合规；变异 M01 改列名、M02 删汇总项、M06 去掉两位小数、M10/M14 改押金月数或物业费率，均实测变红。

复核命令：

```
cd s1-proto-018-quote-edit && python tools/verify.py 2>&1 | grep "\[AC1\]"
```

实际输出原文：

[PASS] [AC1] 明细表 9 列名称与顺序逐字一致（路径①：渲染出的 DOM） 实测 9 列 ['空间产品类型', '房源编号', '数量', '计价单位', '租期月数', '目录价', '折扣率', '成交单价', '小计']
[PASS] [AC1] 费用汇总 5 项名称与顺序逐字一致（路径①：DOM） 实测 5 项 ['目录总价', '折扣总额', '物业费', '押金月数', '首期应付']
[PASS] [AC1] 金额逐项保留两位小数（4 个金额项逐个断言，押金月数是整数不套用） 逐个取值 [('目录总价', '691200.00'), ('折扣总额', '36288.00'), ('物业费', '41472.00'), ('押金月数', '2'), ('首期应付', '734784.00')] ｜ 不合规 无

### AC2 原文：输入超权限折扣后该行标黄、顶部出现「需审批」提示、按钮变为「提交审批」（附录屏）

判定方式：输入超权限折扣后该行标黄、顶部出现「需审批」提示、按钮变为「提交审批」（附录屏） —— 两条独立验证路径：路径一读 docs/frames/f_approval.html 的 tr.warn、#approvalNotice、data-save-label；路径二看真浏览器 e2e（docs/e2e_report.txt，E03/E04/E05/E06）在 f_edit.html 里把 #discountInput 填成 18、10.0、10.1、8 之后读到的实际 DOM 状态。逐对象：2 行折扣率输入框逐个断言 type=number 且非 readonly 非 disabled。边界：恰好 10.0% 不触发、10.1% 触发（提示「超出权限 0.1 个百分点」）。反证：改回 8% 必须三者全部回退；变异 M03 把权限改 20%、M16 删掉 #discountInput，注入 I10 去掉标黄类、I15 改输入框 id，均实测变红。录屏 docs/shots/ac2_discount_approval.gif（5 帧，GIF89a）。

复核命令：

```
cd s1-proto-018-quote-edit && python tools/verify.py 2>&1 | grep "\[AC2\]"
```

实际输出原文：

[PASS] [AC2] 每行折扣率输入框（每行一个 input[data-f=discount]，共 2 个，第 1 行 id=discountInput，type=number 且非 readonly 非 disabled） 输入框个数=2 ｜ 逐框属性=[(True, True), (False, True)]
[PASS] [AC2] 超权限帧里该行带标黄类（DOM 结构层） 标黄行 ['0']（期望 ['0']）
[PASS] [AC2] 顶部出现「需审批」提示且写明超出权限几个百分点 提示原文='需审批：超出权限 8.0 个百分点'（超权限 18.0-10.0=8.0 个百分点）
[PASS] [AC2] 保存按钮文案变为「提交审批」（DOM + data 锚点双查） data-save-label=提交审批:True ｜ 按钮文本:提交审批:True
[PASS] [AC2] AC2 录屏 ac2_discount_approval.gif 是真 GIF 且至少 4 帧（初始→超权限→需审批→回退） 字节=495852 帧数=5 头=b'GIF89a'

### AC3 原文：租期少于 12 个月时年付选项置灰（截图）

判定方式：租期少于 12 个月时年付选项置灰（截图） —— 两条独立验证路径：路径一读 docs/frames/f_annual_disabled.html 的 option[value=年付] 属性；路径二用真浏览器 e2e E13/E14 在 f_edit.html 里把租期改成 6 与 12 后读 option.disabled。逐对象：4 个付款方式选项逐个断言（其余三种不得置灰）。边界：<12 置灰、=12 不置灰、>12 不置灰三点都测。反证：主编辑帧（最短租期 12 个月）年付不得置灰；变异 M04 阈值改 6、M05 < 改 <=，注入 I08/I09 改两侧选择，均实测变红。截图 docs/shots/03_annual_disabled.png。

复核命令：

```
cd s1-proto-018-quote-edit && python tools/verify.py 2>&1 | grep "\[AC3\]"
```

实际输出原文：

[PASS] [AC3] 租期 6 个月的帧里年付选项带 disabled（DOM 层逐个选项查） 年付 option 属性=' disabled'
[PASS] [AC3] 其余三种付款方式不得置灰（反向对照，不是一刀切 disabled） 逐个实测 [('月付', ''), ('季付', ''), ('半年付', '')]

### AC4 原文：未选房源、房源被锁定、价格规则缺失、保存失败 4 种状态各有一帧画板

判定方式：未选房源、房源被锁定、价格规则缺失、保存失败 4 种状态各有一帧画板（本轮补第 5 帧「报错」） —— 两条独立验证路径：路径一逐帧读 docs/frames/f_s_*.html 的 data-state 与 <title>；路径二核对 docs/index.html 的 #frameJump 下拉选项与列表（8 帧全在索引里，含 s_error）。逐对象：5 帧逐帧断言 data-state 与标题，5 帧正文去重后必须恰为 5 份。边界：报错帧必须带错误码 E-QUOTE-500（出现 2 次）与重试入口。反证：变异 M08 改报错帧标题、注入 I03 删掉 f_s_error.html、I12 改 data-state、I21 从索引下拉里拿掉 s_error，均实测变红。

复核命令：

```
cd s1-proto-018-quote-edit && python tools/verify.py 2>&1 | grep "\[AC4\]"
```

实际输出原文：

[PASS] [AC4] 未选房源空态 帧存在、data-state=empty、标题为「未选房源空态」且正文含状态名 帧 5577 字节 ｜ data-state 命中=True ｜ 标题结尾=True
[PASS] [AC4] 房源已被他人锁定 帧存在、data-state=locked、标题为「房源已被他人锁定」且正文含状态名 帧 5584 字节 ｜ data-state 命中=True ｜ 标题结尾=True
[PASS] [AC4] 价格规则缺失无法报价 帧存在、data-state=rule_missing、标题为「价格规则缺失无法报价」且正文含状态名 帧 5609 字节 ｜ data-state 命中=True ｜ 标题结尾=True
[PASS] [AC4] 保存失败 帧存在、data-state=save_failed、标题为「保存失败」且正文含状态名 帧 5584 字节 ｜ data-state 命中=True ｜ 标题结尾=True
[PASS] [AC4] 报错 帧存在、data-state=error、标题为「报错」且正文含状态名 帧 5591 字节 ｜ data-state 命中=True ｜ 标题结尾=True
[PASS] [AC4] 报错帧带错误码 E-QUOTE-500 与重试入口，且能从画板索引到达 E-QUOTE-500 出现 2 次（须 2）｜ 含重试按钮=True ｜ 索引可选=True
