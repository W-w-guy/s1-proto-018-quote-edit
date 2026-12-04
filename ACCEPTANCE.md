# ACCEPTANCE — 逐条 AC 判定（原文 / 判定方式 / 复核命令 / 实际输出原文）

以下输出为 `python tools/verify.py` 在交付包内的真实 stdout，未经修改。

## AC1

**原文**：明细表 9 列与费用汇总 5 项名称与本单一致，金额保留两位小数

**判定方式**：从生成出来的 docs/_frames/f_main.html 用正则切出表头 th 与 data-sums 属性，断言两个名称集合逐字等于工单原文的 9 列与 5 项（多一个少一个都失败）；再取页面全部金额单元格，断言每个匹配 ^\d+\.\d{2}$，并用整数分反算（half-up）与页面值逐条比对，证明两位小数不是补零凑出来的

**复核命令**：`python tools/verify.py   # 看 V01~V05`

**实际输出原文**：

```
[PASS] [AC1] V01 明细表列名逐字等于工单 9 列（实测 9 列） 实测 ['空间产品类型', '房源编号', '数量', '计价单位', '租期月数', '目录价', '折扣率', '成交单价', '小计']
[PASS] [AC1] V02 费用汇总 5 项名称逐字等于工单（实测 5 项） 实测 ['目录总价', '折扣总额', '物业费', '押金月数', '首期应付']
[PASS] [AC1] V03 汇总区实际渲染出的项名与工单字面量完全一致（不读引擎常量，防自洽） 实测 ['目录总价', '折扣总额', '物业费', '押金月数', '首期应付']
[PASS] [AC1] V04 页面所有金额单元格均为两位小数（实测 13 个金额） 不合规 无 / 抽样 ['1800.00', '320.00', '150.00', '1746.00', '294.40', '150.00', '125712.00', '565248.00']
[PASS] [AC1] V05 整数分反算与页面金额逐条相等（half-up，不碰 float） 期望 ['1800.00', '1746.00', '125712.00', '320.00', '294.40', '565248.00', '150.00', '150.00', '6000.00']
```

## AC2

**原文**：输入超权限折扣后该行标黄、顶部出现「需审批」提示、按钮变为「提交审批」（附录屏）

**判定方式**：把第 2 行折扣率改成 15%（超出招商主管 10% 上限 5 个百分点）渲染 over 帧，断言三条同时成立：① 该行 tr 带 class=warn 且 data-warn=1，且标黄行恰为 L2 一行；② 顶部 banner 文本含「需审批」「超出权限」「个百分点」；③ data-save-label 为「提交审批」。反向对照：main 帧里 data-warn=1 的行数为 0、无 banner、按钮为「保存」，防一刀切

**复核命令**：`python tools/verify.py   # 看 V06~V09 + V20 截图`

**实际输出原文**：

```
[PASS] [AC2] V06 超权限折扣行标黄（实测标黄行 ['L2']） 实测 ['L2']
[PASS] [AC2] V07 顶部出现「需审批：超出权限 N 个百分点」提示 实测 '需审批：超出权限 5 个百分点（招商主管 折扣上限 10%，本单最低折扣对应超出 500 bp）'
[PASS] [AC2] V08 保存按钮变为「提交审批」 实测按钮文案 ['提交审批', '保存']
[PASS] [AC2] V09 反向对照：未超权限时三条都不得出现（防一刀切） 标黄行 0 / 有审批提示 False / 按钮 ['保存', '取消']
[PASS] [AC2] V20 超权限标黄状态已截图为画板（02_over_limit_warn.png） 截图目录现有 10 张：['01_edit_main.png', '02_over_limit_warn.png', '03_annual_disabled.png', '04_annual_enabled.png', '05_state_no_listing.png', '06_state_locked.png', '07_state_no_rule.png', '08_state_save_fail.png', '09_state_loading.png', '10_state_error.png']
```

## AC3

**原文**：租期少于 12 个月时年付选项置灰（截图）

**判定方式**：annual6 帧（租期 6 个月）断言年付 span 的 class 含 dis 且带 disabled="disabled"；annual12 帧（租期 12 个月）断言年付 class 不含 dis 且无 disabled —— 一正一反，防止「永远置灰」也能过。截图 03_annual_disabled.png 与 04_annual_enabled.png 同时存在

**复核命令**：`python tools/verify.py   # 看 V10~V11 + V21 截图`

**实际输出原文**：

```
[PASS] [AC3] V10 租期 6 个月（<12）时年付选项置灰 实测 class='opt dis' attrs='disabled="disabled" aria-disabled="true"'
[PASS] [AC3] V11 反向对照：租期 12 个月时年付可用（不置灰） 实测 class='opt' attrs='aria-disabled="false"'
[PASS] [AC3] V21 年付置灰状态已截图为画板（03_annual_disabled.png） 截图目录现有 10 张
```

## AC4

**原文**：未选房源、房源被锁定、价格规则缺失、保存失败 4 种状态各有一帧画板

**判定方式**：断言 docs/_frames 下 f_nolisting / f_locked / f_nopricerule / f_savefail 四个文件均存在；再逐帧断言各含专属文案（未选房源 / 房源已被他人锁定 / 价格规则缺失，无法报价 / 保存失败）。四类缺一即失败，不接受「有几帧算几帧」

**复核命令**：`python tools/verify.py   # 看 V12~V13；也可直接 ls docs/shots`

**实际输出原文**：

```
[PASS] [AC4] V12 未选房源 / 房源锁定 / 价格规则缺失 / 保存失败 四帧文件均存在 缺帧 无
[PASS] [AC4] V13 四帧各含专属标记与专属文案（实测 4/4） 不合规 无
```

## 汇总

```
SUMMARY 21/21 PASS
```
