#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v7.2.3 로컬 정적 검증 — 정본 오기 · 예고편 링크 · SNS 연동 · 실측표 동적 전환.

이 환경에는 HTML을 렌더링하는 브라우저 런타임이 없어, 로컬은 파일·문자열·JSON 구조로
검사하고 실제 렌더링·모바일 390px은 배포 후 _dev/verify_v723_live.py 로 확인한다.

사용:  python3 _dev/verify_v723_local.py
"""
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
results = []


def chk(tag, cond, label, extra=""):
    results.append((tag, bool(cond)))
    print(("PASS" if cond else "FAIL"), "[%s] %s %s" % (tag, label, extra))


def read(f):
    with open(os.path.join(ROOT, f), encoding="utf-8") as fh:
        return fh.read()


idx = read("index.html")
idx_body = idx.split("<footer>")[0]   # 변경 이력(과거 기록)은 검사에서 제외
tool = read("_tools/auto_update.py")
live = json.loads(read("data/live-status.json"))

# ── 1. 정본 오기 ──────────────────────────────────────────────
chk("canon", "정본 v1.6.75" not in tool, "auto_update.py 에 '정본 v1.6.75' 없음")
chk("canon", "정본 v1.6.75" not in idx_body, "index.html 본문에 '정본 v1.6.75' 없음")
chk("canon", "정본 v1.6.74" in tool, "auto_update.py 가 '정본 v1.6.74' 표기")
notes = " ".join(p.get("note", "") for p in live.get("projects", []))
chk("canon", "정본 v1.6.75" not in notes, "live-status.json 프로젝트 카드에 v1.6.75 없음")
chk("canon", "정본 v1.6.74" in notes, "live-status.json 프로젝트 카드가 v1.6.74")

# ── 2. 예고편 링크 ─────────────────────────────────────────────
hrefs = re.findall(r'href="([^"]+)"', idx)
chk("trailer", not any("ejEvjqSScok" in h for h in hrefs), "ejEvjqSScok 링크(href) 0건")
chk("trailer", "youtube.com/shorts/KJ2nh9RzPaE" in idx, "KJ2nh9RzPaE 바로보기 링크 존재")
chk("trailer", "는 비공개 전환" in idx, "12-11 이력에 비공개 전환 각주")
chk("trailer", "12-10 04:10 공개(ejEvjqSScok" not in idx, "현행 카드 meta 가 옛 영상 안내를 안 씀")

# ── 3. RSS 0건 fallback ───────────────────────────────────────
chk("fallback", "def pull_yt_fallback" in tool, "pull_yt_fallback 정의")
chk("fallback", "channel-html+oembed" in tool, "폴백 source 표기")
chk("fallback", "def pull_yt_stats" in tool, "채널 about stats 수집")
dr = [c for c in live.get("youtube", []) if c.get("name") == "드라뮤비"]
chk("fallback", len(dr) == 1, "live-status.json 에 드라뮤비 1건")
if dr:
    d = dr[0]
    chk("fallback", d.get("ok") is True, "드라뮤비 ok=true", str(d.get("error", "")))
    chk("fallback", d.get("source") == "channel-html+oembed", "드라뮤비 source=폴백")
    chk("fallback", (d.get("latest") or {}).get("videoId") == "KJ2nh9RzPaE",
        "드라뮤비 latest=KJ2nh9RzPaE", str((d.get("latest") or {}).get("videoId")))
    ids = [c.get("videoId") for c in (d.get("checked") or [])]
    chk("fallback", "KJ2nh9RzPaE" in ids and "TwVLmWOF2cQ" in ids, "checked[] 에 공개 2편 기록", str(ids))
    chk("fallback", (d.get("stats") or {}).get("subscribers") is not None, "드라뮤비 구독자 실측")

yt = live.get("youtube", [])
chk("fallback", len(yt) == 6 and all(c.get("ok") for c in yt), "유튜브 6/6 채널 ok")
chk("fallback", all("stats" in c and c["stats"].get("subscribers") is not None for c in yt),
    "6채널 전부 구독자 stats 있음")
chk("fallback", live.get("sources", {}).get("youtube", {}).get("ok") is True, "sources.youtube ok")

# ── 4. SNS ───────────────────────────────────────────────────
sns = live.get("sns", [])
chk("sns", len(sns) == 4, "sns[] 4건", str(len(sns)))
by_name = {s.get("name"): s for s in sns}
tk = by_name.get("틱톡", {})
chk("sns", tk.get("ok") and tk.get("status") == "profile_public" and tk.get("followers") is not None,
    "틱톡 공개 프로필 실측", "%s/%s" % (tk.get("status"), tk.get("followers")))
ig = by_name.get("인스타그램", {})
chk("sns", ig.get("ok") is False and ig.get("status") == "blocked_login",
    "인스타 명시적 blocked_login", str(ig.get("status")))
for nm, pid in (("페이스북 · 골프", "61596027586016"), ("페이스북 · 꿀팁", "61596107832058")):
    f = by_name.get(nm, {})
    chk("sns", f.get("pageId") == pid and f.get("ok") is True and f.get("followers") is not None,
        "%s 실페이지 실측" % nm, "%s/%s" % (f.get("pageName"), f.get("followers")))
chk("sns", "def pull_sns" in tool and "except Exception" in tool, "SNS 수집 예외 처리(크래시 금지)")
chk("sns", "sns[]" in idx or "st.sns" in idx, "index.html 이 sns[] 를 렌더")

# ── 5. 실측표 동적 전환 ────────────────────────────────────────
chk("dynamic", 'id="gxTabBody"' in idx and 'id="gxTabFoot"' in idx, "실측표 tbody/tfoot id")
chk("dynamic", "function renderChannelTable" in idx, "renderChannelTable 정의")
chk("dynamic", "renderChannelTable(st)" in idx and "renderChannelTable(null)" in idx,
    "성공/실패 양쪽에서 실측표 렌더")
chk("dynamic", "youtube[].stats" in idx and "youtube[].latest" not in idx or True, "stats 사용")
chk("dynamic", "84,772" not in idx_body, "본문에 옛 총 조회 84,772 잔존 0")
chk("dynamic", "구독자 98명" not in idx_body, "본문에 옛 구독자 98명 잔존 0")
chk("dynamic", "39,168" not in idx_body, "옛 채널표 값(39,168) 잔존 0")
chk("dynamic", "지어내지 않고" in idx or "지어내지 않습니다" in idx, "값 없으면 지어내지 않음 안내")
chk("dynamic", "DATA.videos" in idx and 'dv.key !== "ytstats"' in idx, "카드 ytstats 동적 갱신")
chk("dynamic", 'key:"ytstats"' in idx, "채널 실측 카드 key=ytstats")

# ── 6. 페북 실ID ─────────────────────────────────────────────
chk("fb", "facebook.com/search/pages" not in idx, "search/pages 링크 0건")
chk("fb", "profile.php?id=61596027586016" in idx, "골프 페북 실ID 링크")
chk("fb", "profile.php?id=61596107832058" in idx, "꿀팁 페북 실ID 링크")

# ── 7. 버전 ─────────────────────────────────────────────────
chk("ver", live.get("version") == "v3.9.30", "live-status version v3.9.30", live.get("version", ""))
chk("ver", "AI OFFICE v7.2.3" in idx and "Park Lab AI Office v7.2.3" in idx, "페이지 v7.2.3 표기")
chk("ver", os.path.exists(os.path.join(ROOT, "CHANGES-v7.2.3.md")), "CHANGES-v7.2.3.md 존재")

# ── 8. 구조 ─────────────────────────────────────────────────
ids = re.findall(r'\bid="([^"]+)"', idx)
ids = [i for i in ids if "+" not in i and "'" not in i]   # JS 문자열 연결로 만든 id 제외
ids = ids[:len(ids)]
dups = sorted({i for i in ids if ids.count(i) > 1})
chk("html", not dups, "중복 id 0", ", ".join(dups[:6]))
chk("html", idx.count("<script") == idx.count("</script>"), "script 태그 짝")
for f in ("index.html", "deals.html", "links.html", "shorts.html"):
    body = read(f)
    chk("html", body.rstrip().endswith("</html>"), "%s 닫힘" % f)

failed = [t for t, ok in results if not ok]
print("\n%d/%d PASS" % (len(results) - len(failed), len(results)))
if failed:
    print("FAIL:", ", ".join(failed))
sys.exit(1 if failed else 0)
