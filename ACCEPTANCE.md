# 验收证据（ACCEPTANCE）

本文件由 `tools/build_docs.py` 从 `python tools/verify.py` 的真实输出生成，每条 AC 的「实际输出原文」逐字摘取。

```
SUMMARY 35/35 PASS
```

## 逐条证据

### AC1 原文：明细表 9 列与费用汇总 5 项名称与本单一致，金额保留两位小数

判定方式：见 `docs/VERIFICATION_MATRIX.md` 与 `pkg/checks.py`；每条 AC 都配了反向对照。

复核命令：

```
cd s1-proto-018-quote-edit && python tools/verify.py 2>&1 | grep "\[AC1\]"
```

实际输出原文：

[PASS] [AC1] 明细表 9 列名称与顺序逐字一致（路径①：渲染出的 DOM） 实测 9 列 ['空间产品类型', '房源编号', '数量', '计价单位', '租期月数', '目录价', '折扣率', '成交单价', '小计']
[PASS] [AC1] 费用汇总 5 项名称与顺序逐字一致（路径①：DOM） 实测 5 项 ['目录总价', '折扣总额', '物业费', '押金月数', '首期应付']
[PASS] [AC1] 金额逐项保留两位小数（4 个金额项逐个断言，押金月数是整数不套用） 逐个取值 [('目录总价', '57600.00'), ('折扣总额', '4608.00'), ('物业费', '3456.00'), ('押金月数', '2'), ('首期应付', '66048.00')] ｜ 不合规 无

### AC2 原文：输入超权限折扣后该行标黄、顶部出现「需审批」提示、按钮变为「提交审批」（附录屏）

判定方式：见 `docs/VERIFICATION_MATRIX.md` 与 `pkg/checks.py`；每条 AC 都配了反向对照。

复核命令：

```
cd s1-proto-018-quote-edit && python tools/verify.py 2>&1 | grep "\[AC2\]"
```

实际输出原文：

[PASS] [AC2] 超权限帧里该行带标黄类（DOM 结构层） 标黄行 ['0']（期望 ['0']）
[PASS] [AC2] 顶部出现「需审批」提示且写明超出权限几个百分点 提示原文='需审批：超出权限 8.0 个百分点'（超权限 18.0-10.0=8.0 个百分点）
[PASS] [AC2] 保存按钮文案变为「提交审批」（DOM + data 锚点双查） data-save-label=提交审批:True ｜ 按钮文本:提交审批:True

### AC3 原文：租期少于 12 个月时年付选项置灰（截图）

判定方式：见 `docs/VERIFICATION_MATRIX.md` 与 `pkg/checks.py`；每条 AC 都配了反向对照。

复核命令：

```
cd s1-proto-018-quote-edit && python tools/verify.py 2>&1 | grep "\[AC3\]"
```

实际输出原文：

[PASS] [AC3] 租期 6 个月的帧里年付选项带 disabled（DOM 层逐个选项查） 年付 option 属性=' disabled'
[PASS] [AC3] 其余三种付款方式不得置灰（反向对照，不是一刀切 disabled） 逐个实测 [('月付', ''), ('季付', ''), ('半年付', '')]

### AC4 原文：未选房源、房源被锁定、价格规则缺失、保存失败 4 种状态各有一帧画板

判定方式：见 `docs/VERIFICATION_MATRIX.md` 与 `pkg/checks.py`；每条 AC 都配了反向对照。

复核命令：

```
cd s1-proto-018-quote-edit && python tools/verify.py 2>&1 | grep "\[AC4\]"
```

实际输出原文：

[PASS] [AC4] 未选房源 帧存在、data-state=empty、标题为「未选房源空态」且正文含状态名 帧 6922 字节 ｜ data-state 命中=True ｜ 标题='报价单编辑原型 · 未选房源空态'（须以「· 未选房源空态」结尾）
[PASS] [AC4] 已被他人锁定 帧存在、data-state=locked、标题为「房源已被他人锁定」且正文含状态名 帧 6946 字节 ｜ data-state 命中=True ｜ 标题='报价单编辑原型 · 房源已被他人锁定'（须以「· 房源已被他人锁定」结尾）
[PASS] [AC4] 无法报价 帧存在、data-state=rule_missing、标题为「价格规则缺失无法报价」且正文含状态名 帧 7004 字节 ｜ data-state 命中=True ｜ 标题='报价单编辑原型 · 价格规则缺失无法报价'（须以「· 价格规则缺失无法报价」结尾）
[PASS] [AC4] 保存失败 帧存在、data-state=save_failed、标题为「保存失败」且正文含状态名 帧 6974 字节 ｜ data-state 命中=True ｜ 标题='报价单编辑原型 · 保存失败'（须以「· 保存失败」结尾）
