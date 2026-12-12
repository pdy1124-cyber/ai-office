#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v7.2.1 로컬 정적 검증 — 뮤즈 초대코드 HD2ZX4 교체 · 최상단 공지 · 피클 본캐 초대 링크.

이 환경에는 Playwright 브라우저 런타임(libnspr4)이 없어, 로컬은 HTML 구조·문자열로 검사하고
실제 렌더링은 배포 후 라이브 URL(PC 1440 / 모바일 390)에서 확인한다.
"""
import json
import os
import re
import sys
from html.parser import HTMLParser

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OLD = "WV" + "NW2P"
CODE = "HD2ZX4"
PICKLE = "https://pickle.com/i/87LQJ5XWWBVL"

PROMO = """🔥 메타 개인 AI 비서 '뮤즈(Muse)' 한국 정식 출시! (무료 토큰 10억 개)

지금 VPN 없이 한국에서 바로 가입·사용 가능해요!

1. 공식 링크 접속 또는 앱스토어/구글플레이에서 'Meta Muse' 앱 설치
https://muse.ai/join
2. 앱 설치·실행 후 Google 계정 등으로 회원가입 완료
3. 가입 후 48시간 이내 앱 내 [설정] → [초대코드 입력] 메뉴에 아래 코드 입력
👉 초대코드: HD2ZX4
(입력하면 서로 Muse 토큰 10억 개 바로 지급!)"""

VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link",
        "meta", "param", "source", "track", "wbr"}
results = []


def chk(tag, cond, label, extra=""):
    results.append((tag, bool(cond), label, extra))
    print(("PASS" if cond else "FAIL"), "[%s] %s %s" % (tag, label, extra))


def read(f):
    with open(os.path.join(ROOT, f), encoding="utf-8") as fh:
        return fh.read()


class Doc(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.stack, self.unclosed, self.ids, self.hrefs = [], [], [], []
        self.first_body_child = None
        self.pre_text = {}
        self._in_pre = None
        self._buf = []
        self._seen_body = False
        self._first_in_wrap = None
        self._wrap_depth = None

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if a.get("id"):
            self.ids.append(a["id"])
        if a.get("href") is not None:
            self.hrefs.append(a["href"])
        if tag == "body":
            self._seen_body = True
        elif self._seen_body and self.first_body_child is None:
            self.first_body_child = (tag, a.get("class", ""), a.get("id", ""))
        if tag == "div" and "wrap" in (a.get("class") or "").split():
            self._wrap_depth = len(self.stack)
        if self._wrap_depth is not None and len(self.stack) == self._wrap_depth + 1 and self._first_in_wrap is None:
            self._first_in_wrap = (tag, a.get("class", ""), a.get("id", ""))
        if tag == "pre" and a.get("id"):
            self._in_pre = a["id"]
            self._buf = []
        if tag not in VOID:
            self.stack.append(tag)

    def handle_endtag(self, tag):
        if tag in VOID:
            return
        if tag == "pre" and self._in_pre:
            self.pre_text[self._in_pre] = "".join(self._buf)
            self._in_pre = None
        if self.stack and self.stack[-1] == tag:
            self.stack.pop()
        elif tag in self.stack:
            while self.stack and self.stack[-1] != tag:
                self.unclosed.append(self.stack.pop())
            if self.stack:
                self.stack.pop()
        if tag == "div" and self._wrap_depth is not None and len(self.stack) == self._wrap_depth:
            self._wrap_depth = None

    def handle_data(self, data):
        if self._in_pre:
            self._buf.append(data)


def parse(f):
    d = Doc()
    src = read(f)
    d.feed(src)
    d.unclosed += [t for t in d.stack if t not in ("html",)]
    return d, src


# ── 1) 저장소 전체 문자열 ─────────────────────────────────────────
files = []
for base, dirs, fs in os.walk(ROOT):
    dirs[:] = [x for x in dirs if not x.startswith(".")]
    for fn in fs:
        files.append(os.path.relpath(os.path.join(base, fn), ROOT))
hits = [f for f in files if OLD in open(os.path.join(ROOT, f), encoding="utf-8", errors="ignore").read()]
chk("repo", not hits, "저장소 전체 — 옛 초대코드 0건", "검사 %d파일 · 적발 %s" % (len(files), hits))

# ── 2) index.html ────────────────────────────────────────────────
d, src = parse("index.html")
chk("index", d.first_body_child and d.first_body_child[2] == "ntTop",
    "body 첫 요소 = 최상단 공지(#ntTop)", str(d.first_body_child))
chk("index", len(d.unclosed) == 0, "태그 짜임새(닫히지 않은 태그 0)", str(d.unclosed[:5]))
dups = [x for x in set(d.ids) if d.ids.count(x) > 1]
chk("index", not dups, "중복 id 0", str(dups))
chk("index", src.count('class="ntbar muse"') == 1, "뮤즈 공지 1개")
chk("index", src.count('class="ntbar pickle"') == 1, "피클 초대 배너 1개")
chk("index", 'href="https://muse.ai/join"' in src and 'data-copy="HD2ZX4"' in src, "뮤즈 공지 링크·복사 버튼")
chk("index", 'href="%s"' % PICKLE in src, "피클 초대 링크 href")
chk("index", "12/16까지 2배 이벤트" in src, "12/16까지 2배 표기")
chk("index", src.count('class="booth"') == 4, "부스 4 유지", str(src.count('class="booth"')))
chk("index", 'id="stations"' in src and 'id="booths"' in src, "존 칩·부스 컨테이너 유지")
for t in ("cad.html", "shorts.html", "kids-play.html"):
    chk("index", '"./%s"' % t in src or "./%s" % t in src, "도구 링크 " + t)
chk("index", 'id="apprModal"' in src and 'id="apprPill"' in src, "승인 대기 모달 유지")
chk("index", 'fetch("data/live-status.json"' in src, "live-status 자동 갱신 로더 유지")
chk("index", "AI OFFICE v7.2.1" in src and "Park Lab AI Office v7.2.1" in src, "버전 표기 v7.2.1")
chk("index", "v7.2.1 — 뮤즈 초대코드" in src, "변경 이력 항목 추가")
braces = src.count("<style") - src.count("</style>")
chk("index", braces == 0, "style 블록 열고 닫음 균형", str(braces))

# ── 3) links.html ───────────────────────────────────────────────
d, src = parse("links.html")
chk("links", d._first_in_wrap and "ntbar-wrap" in d._first_in_wrap[1],
    ".wrap 첫 요소 = 뮤즈 공지", str(d._first_in_wrap))
chk("links", len(d.unclosed) == 0, "태그 짜임새(닫히지 않은 태그 0)", str(d.unclosed[:5]))
dups = [x for x in set(d.ids) if d.ids.count(x) > 1]
chk("links", not dups, "중복 id 0", str(dups))
chk("links", d.pre_text.get("museBody", "").strip() == PROMO.strip(),
    "홍보 본문 일치(%d자)" % len(d.pre_text.get("museBody", "")))
chk("links", 'class="pkban"' in src and 'href="%s"' % PICKLE in src, "피클 배너·초대 링크")
chk("links", "12/16까지 2배 이벤트" in src and "12/16(수)까지" in src, "12/16까지 2배 강조")
chk("links", src.count('data-copy="HD2ZX4"') == 1, "코드 복사 버튼")
chk("links", src.count('data-copy="#museBody"') == 1, "본문 복사 버튼")
chk("links", "초대코드 HD2ZX4 · 무료 토큰 10억" in src, "뮤즈 섹션 부제")
for h in ("https://www.youtube.com/@dramovie_kr", "https://pparkdoo.blogspot.com/"):
    chk("links", h in src, "기존 링크 유지 " + h.split("/")[-1])
chk("links", src.count("<style") == src.count("</style>"), "style 블록 균형")

# ── 4) deals.html ───────────────────────────────────────────────
d, src = parse("deals.html")
chk("deals", d._first_in_wrap and "ntbar-wrap" in d._first_in_wrap[1],
    ".wrap 첫 요소 = 뮤즈 공지", str(d._first_in_wrap))
chk("deals", len(d.unclosed) == 0, "태그 짜임새(닫히지 않은 태그 0)", str(d.unclosed[:5]))
dups = [x for x in set(d.ids) if d.ids.count(x) > 1]
chk("deals", not dups, "중복 id 0", str(dups))
chk("deals", d.pre_text.get("museBody", "").strip() == PROMO.strip(),
    "홍보 본문 일치(%d자)" % len(d.pre_text.get("museBody", "")))
chk("deals", 'href="https://link.coupang.com/a/i5P7IOoDNk"' in src, "쿠팡 골드박스 CTA 유지")
chk("deals", 'href="https://s.click.aliexpress.com/e/_c3wxouvL"' in src
    and 'href="https://s.click.aliexpress.com/e/_c4Ks6Is1"' in src, "알리 제휴 링크 2건 유지")
chk("deals", 'href="https://click.linkprice.com/click.php' in src, "아고다 링크프라이스 유지")
chk("deals", "쿠팡 파트너스 활동의 일환" in src and "제휴(어필리에이트) 링크" in src, "대가성 문구 유지")
chk("deals", 'class="hero"' in src and "쿠팡 골드박스" in src, "골드박스 히어로 유지")
chk("deals", src.count("<style") == src.count("</style>"), "style 블록 균형")

# ── 5) shorts.html (변경 없음) ────────────────────────────────────
d, src = parse("shorts.html")
chk("shorts", 'id="affBox"' in src, "특가 띠 유지")
chk("shorts", len(d.unclosed) == 0, "태그 짜임새(닫히지 않은 태그 0)", str(d.unclosed[:5]))

# ── 6) data/live-status.json ────────────────────────────────────
js = json.load(open(os.path.join(ROOT, "data/live-status.json"), encoding="utf-8"))
titles = [c["latest"]["title"] for c in js["youtube"] if c.get("latest")]
chk("data", any(CODE in t for t in titles), "꿀팁랩 제목 HD2ZX4 반영",
    [t for t in titles if "뮤즈" in t][0][:60])
chk("data", all(OLD not in t for t in titles), "유튜브 제목에 옛 코드 0건")
chk("data", len(js["youtube"]) == 6, "유튜브 6채널 데이터 유지", str(len(js["youtube"])))

p = sum(1 for _, ok, _, _ in results if ok)
print("\n=== %d PASS / %d FAIL (총 %d) ===" % (p, len(results) - p, len(results)))
sys.exit(0 if p == len(results) else 1)
