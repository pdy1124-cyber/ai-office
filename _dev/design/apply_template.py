#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""links.html · deals.html </style> 앞에 템플릿 디자인 레이어를 삽입한다(중복 방지).

사용: python3 _dev/design/apply_template.py
"""
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
LAYER = os.path.join(ROOT, "_dev/design/template_layer.css")
BEGIN = "/* >>> TEMPLATE DESIGN LAYER (Linear · VoltAgent/awesome-design-md) >>> */"
END = "/* <<< TEMPLATE DESIGN LAYER <<< */"

css = open(LAYER, encoding="utf-8").read()
block = "\n" + BEGIN + "\n" + css + "\n" + END + "\n"

for name in ("links.html", "deals.html"):
    src = os.path.join(ROOT, name)
    html = open(src, encoding="utf-8").read()
    html = re.sub(re.escape(BEGIN) + r".*?" + re.escape(END), "", html, flags=re.S)
    i = html.rfind("</style>")
    assert i > 0, "%s: </style> not found" % name
    html = html[:i] + block + html[i:]
    open(src, "w", encoding="utf-8").write(html)
    print(name, "inserted", len(block), "chars; file", len(html))
