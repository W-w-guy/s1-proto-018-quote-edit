# -*- coding: utf-8 -*-
"""生成 7 帧 HTML + docs/index.html（内容全部服务端渲染进 DOM）。"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "pkg"))
import page  # noqa: E402

if __name__ == "__main__":
    n = page.write_all(ROOT)
    print("WROTE %d html (docs/index.html + docs/frames/f_*.html)" % n)
