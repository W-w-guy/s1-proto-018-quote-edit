# -*- coding: utf-8 -*-
"""用真实浏览器把 7 帧各截一张（1280x900）。缺 Playwright/Chromium 时报 UNAVAILABLE 并 rc=0，
但该次产生不了截图 —— verify 的截图断言会把「缺失」判红，所以交付前必须真跑过。"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SHOTS = os.path.join(ROOT, "docs", "shots")
MAP = [("01_edit_main", "edit"), ("02_over_limit_warn", "approval"),
       ("03_annual_disabled", "annual_disabled"), ("04_state_no_listing", "s_empty"),
       ("05_state_locked", "s_locked"), ("06_state_no_rule", "s_rule_missing"),
       ("07_state_save_fail", "s_save_failed")]


def main():
    os.makedirs(SHOTS, exist_ok=True)
    try:
        from playwright.sync_api import sync_playwright
    except Exception as e:
        print("UNAVAILABLE playwright 未安装：%s（本次未产生截图）" % type(e).__name__)
        return 0
    ok = 0
    try:
        with sync_playwright() as p:
            b = p.chromium.launch()
            pg = b.new_page(viewport={"width": 1280, "height": 900})
            for name, frame in MAP:
                f = os.path.join(ROOT, "docs", "frames", "f_%s.html" % frame)
                pg.goto("file:///" + f.replace("\\", "/"))
                pg.wait_for_timeout(120)
                out = os.path.join(SHOTS, name + ".png")
                pg.screenshot(path=out, full_page=True)
                print("SHOT %-22s %d bytes" % (name, os.path.getsize(out)))
                ok += 1
            b.close()
    except Exception as e:
        print("UNAVAILABLE 浏览器启动失败：%s: %s（本次未产生截图）" % (type(e).__name__, e))
        return 0
    print("SHOTS %d/%d" % (ok, len(MAP)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
