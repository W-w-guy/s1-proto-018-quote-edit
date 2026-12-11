# 数据来源与可复核性

- 全部房源、企业、联系人均为虚构：房源编号 `FANG-DEMO-00x`、站点「示例空间一/二/三号站」、企业「示例…有限公司」、联系人「张三（虚构）」。
- 数据由 `pkg/engine.py` 手写常量定义，`tools/gen.py` 生成 HTML；无随机数、无时间戳、不联网。
- 复现：`python tools/gen.py && sha256sum -c SHA256SUMS.txt`（重跑必须全 OK）。
- 金额一律以整数「分」计算再格式化为两位小数，不使用 `float` 的 `round()`。
- PII 扫描：`python tools/pii_scan.py` → `scanned=48 hits=0`（判据 hits=0；文件数随产物增减，不作契约）。
