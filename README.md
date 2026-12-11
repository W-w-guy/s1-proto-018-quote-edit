# 报价单编辑原型（S1-PROTO-018）

SL-QUOTE-EDIT 可点击原型：7 帧独立 HTML（断网双击可打开），明细表 9 列 / 费用汇总 5 项 / 超权限折扣标黄与提交审批 / 租期不足 12 月年付置灰 / 4 种状态画板。

## 快速开始

```bash
python tools/gen.py        # 生成 docs/index.html 与 docs/frames/f_*.html
python tools/verify.py     # 35 条断言
python tools/mutate.py     # 12 处口径变异，必须全部变红
python tools/inject.py     # 14 处交付物注入，必须全部变红
python tools/selfcheck.py  # 一条命令跑完全套（买家视角）
```

打开方式：直接双击 `docs/index.html`（断网可用，零外链），或用 `docs/index.html?frame=approval` 直达某一帧，或用页面顶部的「画板索引」下拉。

依赖：Python 3.11+，零第三方依赖（生成与断言仅用标准库）。截图可选，需 Playwright + Chromium，缺失时截图任务报 UNAVAILABLE 并单列，不冒充通过。

## 7 帧一览

| 帧 | 内容 |
|---|---|
| `edit` | 主编辑页：9 列明细 + 5 项汇总 + 付款方式 + PDF 预览 |
| `approval` | 折扣 18% 超权限：该行标黄 + 顶部「需审批：超出权限 8.0 个百分点」+ 按钮变「提交审批」 |
| `annual_disabled` | 租期 6 个月：年付选项置灰，其余三种可选 |
| `s_empty` | 未选房源空态 |
| `s_locked` | 房源已被他人锁定 |
| `s_rule_missing` | 价格规则缺失无法报价 |
| `s_save_failed` | 保存失败（含错误编号 E-QUOTE-SAVE-500） |
