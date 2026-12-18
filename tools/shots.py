# -*- coding: utf-8 -*-
"""截图与录屏：docs/shots/*.png（8 张）+ docs/shots/ac2_discount_approval.gif（AC2 录屏）。

需要 playwright + Edge/Chromium（Windows 用 msedge，Linux 用自带 chromium）；缺则打印 UNAVAILABLE 并 rc=0。
截图不进 SHA256SUMS（见 kitlib/pack.py 的 SUMS_SKIP_PREFIX），买家重出截图不影响校验和。
"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FRAMES = os.path.join(ROOT, "docs", "frames")
SHOTS = os.path.join(ROOT, "docs", "shots")

MAP = [("01_edit_main.png", "f_edit.html"),
       ("02_over_limit_warn.png", "f_approval.html"),
       ("03_annual_disabled.png", "f_annual_disabled.html"),
       ("04_state_no_listing.png", "f_s_empty.html"),
       ("05_state_locked.png", "f_s_locked.html"),
       ("06_state_no_rule.png", "f_s_rule_missing.html"),
       ("07_state_save_fail.png", "f_s_save_failed.html"),
       ("08_state_error.png", "f_s_error.html")]


def _launch(pw):
    for kw in ({"channel": "msedge"}, {}):
        try:
            return pw.chromium.launch(headless=True, **kw)
        except Exception:
            continue
    return None


def record_gif(pw, out_png_dir):
    """AC2 录屏：初始 → 在折扣输入框填 18（标黄 + 需审批 + 提交审批）→ 改回 8（回退）。"""
    from PIL import Image
    b = _launch(pw)
    if b is None:
        return None
    tmp = []
    try:
        pg = b.new_page(viewport={"width": 1280, "height": 860})
        pg.goto("file:///" + os.path.join(FRAMES, "f_edit.html").replace("\\", "/"))
        pg.wait_for_timeout(200)
        def snap():
            p = os.path.join(out_png_dir, "_gif_tmp_%d.png" % len(tmp))
            pg.screenshot(path=p, full_page=False)
            tmp.append(p)
        snap()
        pg.click("#discountInput")
        pg.fill("#discountInput", "18")
        pg.wait_for_timeout(350)
        snap()
        pg.click("#btnSave")   # 让按钮的“提交审批”状态稳定呈现（占位，不发请求）
        pg.wait_for_timeout(250)
        snap()
        pg.fill("#discountInput", "19.5")
        pg.wait_for_timeout(300)
        snap()
        pg.fill("#discountInput", "8")
        pg.wait_for_timeout(350)
        snap()
        b.close()
    except Exception:
        try:
            b.close()
        except Exception:
            pass
        return None
    ims = []
    for p in tmp:
        im = Image.open(p).convert("RGB")
        im = im.resize((1024, int(im.height * 1024 / im.width)), Image.LANCZOS)
        ims.append(im.convert("P", palette=Image.ADAPTIVE))
    out = os.path.join(SHOTS, "ac2_discount_approval.gif")
    ims[0].save(out, save_all=True, append_images=ims[1:],
                duration=[1500, 1800, 1200, 1500, 1800], loop=0)
    for p in tmp:
        os.remove(p)
    return out


def main():
    os.makedirs(SHOTS, exist_ok=True)
    try:
        from playwright.sync_api import sync_playwright
    except Exception as e:
        print("UNAVAILABLE playwright 未安装：%s（本次未产生截图）" % type(e).__name__)
        return 0
    ok = 0
    with sync_playwright() as pw:
        b = _launch(pw)
        if b is None:
            print("UNAVAILABLE 本机起不了 Chromium/Edge 无头浏览器（本次未产生截图）")
            return 0
        pg = b.new_page(viewport={"width": 1280, "height": 900})
        for name, frame in MAP:
            pg.goto("file:///" + os.path.join(FRAMES, frame).replace("\\", "/"))
            pg.wait_for_timeout(150)
            out = os.path.join(SHOTS, name)
            pg.screenshot(path=out, full_page=True)
            print("SHOT %-26s %d bytes" % (name, os.path.getsize(out)))
            ok += 1
        b.close()
        gif = record_gif(pw, SHOTS)
        if gif:
            print("REC  %-26s %d bytes" % (os.path.basename(gif), os.path.getsize(gif)))
    print("SHOTS %d/%d" % (ok, len(MAP)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
