# -*- coding: utf-8 -*-
"""独立于 verify 的回归用例：从磁盘读产物、自己算期望。"""
import os
import re
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "pkg"))
import engine as E  # noqa: E402

FR = os.path.join(ROOT, "docs", "frames")


def read(n):
    return open(os.path.join(FR, n), encoding="utf-8").read()


def test_nine_columns_exact():
    h = read("f_edit.html")
    ths = re.findall(r"<th>(.*?)</th>", re.search(r"<thead>(.*?)</thead>", h, re.S).group(1))
    assert ths == ["空间产品类型", "房源编号", "数量", "计价单位", "租期月数", "目录价", "折扣率", "成交单价", "小计"]


def test_five_summary_items_exact():
    h = read("f_edit.html")
    ks = re.findall(r'data-sum="([^"]+)"', h)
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
    st = E.compute([{"qty": 4, "list_price": 1200.00, "months": 12, "discount": 8.0}])
    assert E.money(st["目录总价"]) == "57600.00"
    assert E.money(st["折扣总额"]) == "4608.00"
    assert E.money(st["物业费"]) == "3456.00"
    assert E.money(st["首期应付"]) == "66048.00"


@pytest.mark.parametrize("d,expect", [(10.0, 0.0), (10.1, 0.1), (18.0, 8.0), (8.0, 0.0)])
def test_over_permission_boundary(d, expect):
    assert E.over_permission(d) == pytest.approx(expect, abs=0.05)


@pytest.mark.parametrize("m,disabled", [(6, True), (11, True), (12, False), (24, False)])
def test_annual_boundary(m, disabled):
    assert E.pay_disabled(m) is disabled


def test_approval_frame_structure():
    h = read("f_approval.html")
    assert '<tr class="warn" data-row="0"' in h
    assert "需审批：超出权限 8.0 个百分点" in h
    assert 'data-save-label="提交审批"' in h


def test_annual_frame_only_year_disabled():
    h = read("f_annual_disabled.html")
    assert '<option value="年付" disabled>' in h
    for v in ("月付", "季付", "半年付"):
        assert ('<option value="%s">' % v) in h


@pytest.mark.parametrize("f,code", [("f_s_empty.html", "empty"), ("f_s_locked.html", "locked"),
                                   ("f_s_rule_missing.html", "rule_missing"),
                                   ("f_s_save_failed.html", "save_failed")])
def test_state_frames(f, code):
    h = read(f)
    assert ('data-state="%s"' % code) in h
    assert "data-action=" in h


def test_state_frames_all_distinct():
    bodies = {read(f).split("<body")[1] for f in ("f_s_empty.html", "f_s_locked.html",
                                                  "f_s_rule_missing.html", "f_s_save_failed.html")}
    assert len(bodies) == 4


def test_index_has_frame_switch():
    h = open(os.path.join(ROOT, "docs", "index.html"), encoding="utf-8").read()
    assert "location.search" in h and 'id="frameJump"' in h
