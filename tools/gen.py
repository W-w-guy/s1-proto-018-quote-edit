# -*- coding: utf-8 -*-
"""生成交付物：8 帧 HTML + docs/index.html + docs/INTERACTION.md + docs/quote_edit.md。"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "pkg"))
import page  # noqa: E402
import render as R  # noqa: E402


def w(path, text):
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    print("WROTE %s %d bytes" % (os.path.relpath(path, ROOT).replace(os.sep, "/"),
                                 os.path.getsize(path)))


def main():
    n = page.write_all(ROOT)
    print("WROTE %d html (docs/index.html + docs/frames/f_*.html)" % n)
    w(os.path.join(ROOT, "docs", "INTERACTION.md"), R.interaction_md())
    w(os.path.join(ROOT, "docs", "quote_edit.md"), R.quote_edit_md())
    return 0


if __name__ == "__main__":
    sys.exit(main())
