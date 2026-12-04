# 报价单编辑原型：选房源、目录价带出与超权限折扣提示（全部虚构）

本包为「报价单编辑原型」交付物：单文件 HTML（零外链、断网可开、内容服务端渲染）+ 10 帧真实浏览器截图（编辑页主视图、超权限标黄、年付置灰与可用正反对照、未选房源/房源锁定/价格规则缺失/保存失败四种状态、加载中、报错）+ 交互说明 Markdown + 验收判据表。金额一律以「分」存整数，展示统一转「元」保留两位小数（Decimal half-up，不碰 float）。全部数据为**虚构**。

## 一条命令复跑

```
python tools/gen.py             # 重新生成 docs/ 下全部交付物
python tools/verify.py          # 逐条断言 AC（21 条），任何一条失败即非零退出
python -m pytest tests -q       # 用例逐条比对 CSV 期望值
python tools/mutate.py          # 变异测试：改坏引擎 12 处，每处都必须让 verify 变红
python tools/build_docs.py      # 由实跑结果重生成 README / DATA_PROVENANCE / ACCEPTANCE
python tools/make_zip.py        # 打包 + SHA256SUMS
```

## 目录

| 路径 | 内容 |
| --- | --- |
| `pkg/engine.py` | 业务规则引擎 + 示例定义 + 情形编号 |
| `pkg/render.py` | 逐例 Markdown 渲染 |
| `docs/index.html` | 单文件原型（零外链，断网双击可开，内容服务端渲染） |
| `docs/shots/` | 10 帧真实浏览器截图（1440 宽），含 4 种状态帧与超权限标黄 |
| `docs/INTERACTION.md` | 交互说明：区块 / 7 个交互点 / 示例报价单 / 10 帧画板清单 |
| `docs/VERIFICATION_MATRIX.md` | 验收判据表：正向判据 / 结构判据 / 12 处缺陷注入 / 阈值 / 处置 / 分体与集成边界 |
| `docs/line_expected.csv` | 明细与金额期望值（3 行 12 列） |
| `docs/quote_edit.md` | 逐行明细说明（含公式还原） |
| `tools/verify.py` | AC 断言器（21 条，失败即非零退出） |
| `tools/mutate.py` | 变异测试（12 处，每处必须先重跑 gen 再断言） |
| `tools/verify.py` | AC 断言器（21 条，非零退出可接 CI） |
| `tools/mutate.py` | 变异测试（12 处） |
| `tools/pii_scan.py` | PII 扫描（手机 / 邮箱 / 身份证 / 银行卡） |
| `report/` | 本次双平台实跑日志（打包时快照，不参与校验和） |

## 口径说明

- 目录价由价格规则自动带出，不可手改
- 成交单价 = 目录价 × (1 − 折扣率)，整数分 half-up 四舍五入（不用 round()）
- 小计 = 成交单价 × 数量 × 租期月数
- 折扣上限按角色：招商顾问 5% / 招商主管 10% / 总经理 20%；超出则该行标黄 + 顶部「需审批：超出权限 N 个百分点」+ 按钮变「提交审批」
- 租期少于 12 个月时年付选项置灰
- 有效期默认 15 天；物业费率 8%；押金月数默认 2 个月
- 全部金额以分存整数，展示转元保留两位小数
