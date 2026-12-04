# -*- coding: utf-8 -*-
"""附加交付物：10 帧 HTML + 真实浏览器截图 + 交互说明 + 验收判据表。"""
import os

import engine as E
import matrix as MX
import page as P
from kitlib import shot as S_
from kitlib import tables as T

JOBS = [
    ("main",        "01_edit_main.png",        1440, 1500),
    ("over",        "02_over_limit_warn.png",  1440, 1500),
    ("annual6",     "03_annual_disabled.png",  1440, 1500),
    ("annual12",    "04_annual_enabled.png",   1440, 1500),
    ("nolisting",   "05_state_no_listing.png", 1440, 900),
    ("locked",      "06_state_locked.png",     1440, 900),
    ("nopricerule", "07_state_no_rule.png",    1440, 900),
    ("savefail",    "08_state_save_fail.png",  1440, 900),
    ("loading",     "09_state_loading.png",    1440, 700),
    ("error",       "10_state_error.png",      1440, 700),
]


def write_extras(docs):
    out = []
    idx = os.path.join(docs, "index.html")
    with open(idx, "w", encoding="utf-8", newline="\n") as f:
        f.write(P.build("main"))
    out.append(idx)

    shotdir = os.path.join(docs, "shots")
    tmpdir = os.path.join(docs, "_frames")
    os.makedirs(shotdir, exist_ok=True)
    os.makedirs(tmpdir, exist_ok=True)
    jobs = []
    for frame, png, w, h in JOBS:
        fp = os.path.join(tmpdir, "f_%s.html" % frame)
        with open(fp, "w", encoding="utf-8", newline="\n") as f:
            f.write(P.build(frame))
        jobs.append((fp, png, w, h))
    if os.environ.get("AGENT_SKIP_SHOTS") == "1":
        print("SHOTS skipped by AGENT_SKIP_SHOTS=1")
    else:
        res = S_.shoot_many(jobs, shotdir)
        print("SHOTS %d/%d 成功" % (sum(1 for _, ok, _ in res if ok), len(res)))

    out.append(T.write_text(os.path.join(docs, "INTERACTION.md"), _interaction()))
    out.append(T.write_text(os.path.join(docs, "VERIFICATION_MATRIX.md"), _matrix()))
    return out


def _interaction():
    s = E.compute_summary(E.CASES)
    L = ["# 交互说明（报价单编辑原型 SL-QUOTE-EDIT，全部虚构）", "",
         "> 单文件 HTML，零外链，断网双击即可打开。内容由服务端渲染进 HTML，JS 只负责交互。", "",
         "## 一、页面结构", "",
         "| 区块 | 内容 |", "| --- | --- |",
         "| 客户信息区 | 关联线索 / 企业名称 / 联系人 / 负责销售，**从线索带入不可改** |",
         "| 报价明细表 | 9 列：%s；可增删行 |" % " / ".join(E.COLUMN_NAMES),
         "| 费用汇总 | 5 项：%s；金额以元显示并保留两位小数 |" % " / ".join(E.SUMMARY_NAMES),
         "| 付款方式 | %s |" % " / ".join(E.PAY_METHODS),
         "| 有效期 | 默认 %d 天 |" % E.VALID_DAYS,
         "| 备注 | 自由文本 |",
         "| 右侧预览 | 实时预览报价单 PDF 版式，与左侧编辑区同源渲染 |", "",
         "## 二、交互点", "",
         "| 编号 | 触发 | 效果 |", "| --- | --- | --- |",
         "| I1 | 选择房源编号 | 目录价由价格规则自动带出，**不可手改** |",
         "| I2 | 修改数量 / 租期月数 | 小计 = 成交单价 × 数量 × 租期月数；汇总 5 项同步重算；右侧 PDF 预览同步变化 |",
         "| I3 | 修改折扣率且超出本人权限 | 该行标黄 + 顶部出现「需审批：超出权限 N 个百分点」+ 保存按钮变「提交审批」 |",
         "| I4 | 将折扣率改回权限内 | 标黄与提示同时消失，按钮恢复「保存」 |",
         "| I5 | 租期改到少于 %d 个月 | 年付选项置灰（disabled），其余三种付款方式不受影响 |" % E.ANNUAL_MIN_MONTHS,
         "| I6 | 表尾「新增行」/ 行尾「删除」 | 明细行增减，汇总与预览同步重算 |",
         "| I7 | 保存失败 | 顶部出现保存失败提示，本次修改未落库，提供重试入口 |", "",
         "## 三、示例报价单（虚构）", ""]
    L += T.kv_table([("目录总价", E.yuan(s["catalog_total_fen"])),
                     ("折扣总额", E.yuan(s["discount_total_fen"])),
                     ("物业费", E.yuan(s["property_fee_fen"])),
                     ("押金月数", "%d 个月" % s["deposit_months"]),
                     ("首期应付", E.yuan(s["first_payment_fen"])),
                     ("本示例是否需要审批", "是（第 2 行折扣 8% 超出招商顾问 5% 上限）"
                      if s["needs_approval"] else "否")])
    L += ["", "## 四、十帧画板", "", "| 帧 | 截图 | 说明 |", "| --- | --- | --- |"]
    note = {"main": "编辑页主视图（3 行明细 + 汇总 + 付款方式 + 右侧 PDF 预览）",
            "over": "超权限折扣：第 2 行标黄、顶部「需审批」、按钮变「提交审批」",
            "annual6": "租期 6 个月：年付置灰",
            "annual12": "租期 12 个月：年付可用（正向对照）",
            "nolisting": "状态帧：未选房源空态",
            "locked": "状态帧：房源已被他人锁定",
            "nopricerule": "状态帧：价格规则缺失无法报价",
            "savefail": "状态帧：保存失败",
            "loading": "状态帧：加载中骨架屏",
            "error": "状态帧：页面加载失败"}
    for frame, png, _w, _h in JOBS:
        L.append("| %s | `docs/shots/%s` | %s |" % (frame, png, note[frame]))
    L.append("")
    return L


def _matrix():
    L = ["# 验收判据表（VERIFICATION MATRIX）", "",
         "> 本文件回答一个问题：**买家拿到这个包，怎么判定它合格？**",
         "> 只有可执行的判据与阈值，不含「我做了什么」的叙述。", "",
         "## 一、正向判据：每条 AC 对应哪几条断言、阈值是多少", "",
         "| AC | 断言编号 | 判据内容 | 通过阈值 |", "| --- | --- | --- | --- |"]
    for ac, ids, how, thr in MX.RULE:
        L.append("| %s | %s | %s | %s |" % (ac, " / ".join(ids), how, thr))
    L += ["", "## 二、结构判据（工单【本单范围】逐条，不属四条 AC 但仍须通过）", "",
          "| 组 | 断言编号 | 判据内容 | 通过阈值 |", "| --- | --- | --- | --- |"]
    for ac, ids, how, thr in MX.STRUCT_RULE:
        L.append("| %s | %s | %s | %s |" % (ac, " / ".join(ids), how, thr))
    L += ["", "## 三、反向判据：刻意注入了哪些缺陷、每一处都必须被抓", "",
          "> `python tools/mutate.py` 会往**临时副本**里注入下面每一处缺陷，并要求 `tools/verify.py` 必须变红。",
          "> 若某处未被抓到，说明对应判据对该类缺陷没有判别力，属**判据本身的缺陷**，与交付件缺陷同等严重。", "",
          "| 编号 | 注入的缺陷 | 改动文件 |", "| --- | --- | --- |"]
    for name, rel, _o, _n in MX.MUT:
        L.append("| %s | %s | `%s` |" % (name.split(" ", 1)[0], name.split(" ", 1)[1], rel))
    L += ["", "## 四、验收阈值（三项必须同时满足）", "",
          "1. `python tools/verify.py` 输出 `SUMMARY n/n PASS`，**0 FAIL、0 SKIP**；",
          "2. `python tools/mutate.py` 输出 `MUTATION PASS（N/N 被抓到）`，其中**必须先打印 `[OK] 原件必须全绿`**；",
          "3. `python -m pytest tests -v` 全 PASSED，且分项之和等于全量。", "",
          "## 五、不通过时怎么处置", "",
          "| 情形 | 处置 |", "| --- | --- |",
          "| 断言失败（V01~V19 任一 FAIL） | 判交付缺陷，须修正后重跑 verify 至全绿 |",
          "| 变异未被抓到（`[FAIL] Mx ... 未被抓到`） | 判该条判据失效，与交付缺陷同等严重 |",
          "| 变异锚点没命中（`锚点没命中`） | 判变异本身失效，必须修锚点后重跑，不得计入通过 |",
          "| 与工单【本单范围】不一致（列名、汇总项名、状态帧数） | 判交付缺陷，按工单原文修正 |",
          "| 要求新增工单未列出的状态或字段 | 判范围变更，另开工单 |", "",
          "## 六、可独立验收 vs 须集成后验收", "",
          "| 范围 | 内容 |", "| --- | --- |",
          "| 可独立验收 | 9 列与 5 项名称、两位小数、超权限标黄/提示/按钮、年付置灰、四种状态帧、零外链、服务端渲染 |",
          "| 须集成后验收 | 与 S1-RULE 价格规则服务的真实接口联通（本包用接口桩）、真实房态锁、真实报价单落库 |", "",
          "对接点见 `README.md`；按【统一技术约定】允许依赖其他工单时先用接口桩或 mock。", ""]
    return L
