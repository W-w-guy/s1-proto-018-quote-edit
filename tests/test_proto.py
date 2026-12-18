# -*- coding: utf-8 -*-
"""独立于 verify 的回归用例：从磁盘读产物、自己算期望（期望写成字面量）。"""
import os
import re
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "pkg"))
import engine as E  # noqa: E402

FR = os.path.join(ROOT, "docs", "frames")
SHOTS = os.path.join(ROOT, "docs", "shots")


def read(n):
    return open(os.path.join(FR, n), encoding="utf-8").read()


def body_of(h):
    return h.split("<script")[0]


def test_nine_columns_exact():
    h = read("f_edit.html")
    ths = re.findall(r"<th>(.*?)</th>", re.search(r"<thead>(.*?)</thead>", h, re.S).group(1))
    assert ths == ["空间产品类型", "房源编号", "数量", "计价单位", "租期月数", "目录价", "折扣率", "成交单价", "小计"]


def test_five_summary_items_exact():
    h = read("f_edit.html")
    ks = re.findall(r'class="v" data-sum="([^"]+)"', h)
    assert ks == ["目录总价", "折扣总额", "物业费", "押金月数", "首期应付"]


def test_amounts_two_decimals():
    h = read("f_edit.html")
    vals = re.findall(r'class="v" data-sum="([^"]+)">([^<]*)<', h)
    for k, v in vals:
        if k == "押金月数":
            assert re.fullmatch(r"\d+", v)
        else:
            assert re.fullmatch(r"-?\d+\.\d{2}", v), (k, v)


def test_compute_matches_hand_calc():
    st = E.compute(E.default_rows())
    assert E.money(st["catalog_fen"]) == "691200.00"
    assert E.money(st["discount_fen"]) == "36288.00"
    assert E.money(st["property_fen"]) == "41472.00"
    assert E.money(st["first_fen"]) == "734784.00"


def test_deal_unit_half_up():
    assert E.money(E.deal_unit_fen(E.fen("1200.00"), 8.0)) == "1104.00"
    assert E.money(E.deal_unit_fen(E.fen("88.00"), 5.0)) == "83.60"
    # 半进位：9500 分 × 5% = 475 分 → 9025 分
    assert E.deal_unit_fen(9500, 5.0) == 9025


@pytest.mark.parametrize("d,expect", [(10.0, 0.0), (10.1, 0.1), (18.0, 8.0), (8.0, 0.0)])
def test_over_permission_boundary(d, expect):
    assert E.over_permission(d) == pytest.approx(expect, abs=0.05)


@pytest.mark.parametrize("m,disabled", [(6, True), (11, True), (12, False), (24, False)])
def test_annual_boundary(m, disabled):
    assert E.pay_disabled(m) is disabled


def test_every_row_has_discount_input():
    h = body_of(read("f_edit.html"))
    ins = re.findall(r'<input[^>]*data-f="discount"[^>]*>', h)
    assert len(ins) == 2, ins
    assert sum(1 for x in ins if 'id="discountInput"' in x) == 1
    assert all(('type="number"' in x and "readonly" not in x and "disabled" not in x) for x in ins)


def test_approval_frame_structure():
    h = read("f_approval.html")
    assert '<tr class="warn" data-row="0"' in h
    assert "需审批：超出权限 8.0 个百分点" in h
    assert 'data-save-label="提交审批"' in h
    assert 'value="18.0"' in h


def test_edit_frame_not_in_approval():
    h = read("f_edit.html")
    assert '<tr class="warn"' not in h
    assert 'id="approvalNotice"' not in h
    assert 'data-save-label="保存"' in h


def test_add_and_delete_row_controls():
    h = body_of(read("f_edit.html"))
    assert 'data-action="增行"' in h
    assert len(re.findall(r'data-action="删行"', h)) == 2


def test_listing_selector_from_room_state():
    h = body_of(read("f_edit.html"))
    opts = re.findall(r'<option value="(FANG-DEMO-\d+)"([^>]*)>', h)
    assert len(opts) == 10  # 2 行 × 5 条房态桩数据
    assert sum(1 for _, a in opts if "disabled" in a) == 4  # 每行 2 条不可选


def test_product_type_and_unit_options():
    h = body_of(read("f_edit.html"))
    for p in ["开放工位", "固定工位", "独立办公室", "整层", "会议室套餐"]:
        assert 'value="%s"' % p in h, p
    for u in ["工位·月", "平方米·月", "小时"]:
        assert 'value="%s"' % u in h, u


def test_list_price_is_readonly_output():
    h = body_of(read("f_edit.html"))
    assert '<output data-cell="list_price">1200.00</output>' in h
    assert '<output data-cell="list_price">88.00</output>' in h


def test_right_side_pdf_preview_layout():
    h = read("f_edit.html")
    assert "grid-template-columns:minmax(0,1fr) 430px" in h
    assert h.find('<main id="editor">') < h.find('<aside id="pdfSide">')
    assert 'class="pdf-page"' in h and "报 价 单" in h
    assert 'data-pdf-first="734784.00"' in h


def test_valid_days_editable_default_15():
    h = read("f_edit.html")
    m = re.search(r'<input[^>]*id="validDays"[^>]*>', h)
    assert m and 'value="15"' in m.group(0) and "readonly" not in m.group(0)


def test_annual_frame_only_year_disabled():
    h = read("f_annual_disabled.html")
    assert '<option value="年付" disabled>' in h
    for v in ("月付", "季付", "半年付"):
        assert ('<option value="%s">' % v) in h


@pytest.mark.parametrize("f,code", [("f_s_empty.html", "empty"), ("f_s_locked.html", "locked"),
                                    ("f_s_rule_missing.html", "rule_missing"),
                                    ("f_s_save_failed.html", "save_failed"),
                                    ("f_s_error.html", "error")])
def test_state_frames(f, code):
    h = read(f)
    assert ('data-state="%s"' % code) in h
    assert "data-action=" in h


def test_state_frames_all_distinct():
    names = ("f_s_empty.html", "f_s_locked.html", "f_s_rule_missing.html",
             "f_s_save_failed.html", "f_s_error.html")
    assert len({read(f).split("<body")[1] for f in names}) == 5


def test_error_frame_in_index_dropdown():
    h = open(os.path.join(ROOT, "docs", "index.html"), encoding="utf-8").read()
    assert '<option value="s_error"' in h
    assert "location.search" in h and 'id="frameJump"' in h


def test_gif_recording_exists():
    p = os.path.join(SHOTS, "ac2_discount_approval.gif")
    raw = open(p, "rb").read()
    assert raw[:6] in (b"GIF89a", b"GIF87a")
    assert raw.count(b"\x21\xf9\x04") >= 4


def test_docs_match_prototype():
    it = open(os.path.join(ROOT, "docs", "INTERACTION.md"), encoding="utf-8").read()
    for k in ["discountInput", "增行", "删行", "pdfPreview", "validDays", "s_error", "GIF"]:
        assert k in it, k
    qe = open(os.path.join(ROOT, "docs", "quote_edit.md"), encoding="utf-8").read()
    assert "6%" in qe and "8%" not in qe
    for v in ["691200.00", "36288.00", "41472.00", "734784.00", "默认 2 行明细"]:
        assert v in qe, v
