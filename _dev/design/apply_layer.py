#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""index.html </style> 앞에 디자인 레이어를 삽입한다(중복 삽입 방지).

사용: python3 _dev/design/apply_layer.py
"""
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SRC = os.path.join(ROOT, "index.html")
LAYER = os.path.join(ROOT, "_dev/design/design_layer.css")

BEGIN = "/* >>> DESIGN SYSTEM LAYER (Linear · VoltAgent/awesome-design-md) >>> */"
END = "/* <<< DESIGN SYSTEM LAYER <<< */"

html = open(SRC, encoding="utf-8").read()
css = open(LAYER, encoding="utf-8").read()

# 기존 레이어 제거 후 재삽입(반복 실행 안전)
html = re.sub(re.escape(BEGIN) + r".*?" + re.escape(END), "", html, flags=re.S)

block = "\n" + BEGIN + "\n" + css + "\n" + END + "\n"
idx = html.rfind("</style>")
assert idx > 0, "</style> not found"
html = html[:idx] + block + html[idx:]
open(SRC, "w", encoding="utf-8").write(html)
print("inserted", len(block), "chars; file now", len(html), "chars")
