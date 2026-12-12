#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v7.2.3 라이브 검증 — GitHub Pages HTTP 200 · 정본/예고편/폴백/SNS/동적표 반영 확인.

사용:  python3 _dev/verify_v723_live.py
"""
import json
import sys
import urllib.request

BASE = "https://pdy1124-cyber.github.io/ai-office/"
UA = "ai-office-verify/1.0"
results = []


def chk(tag, cond, label, extra=""):
    results.append((tag, bool(cond)))
    print(("PASS" if cond else "FAIL"), "[%s] %s %s" % (tag, label, extra))


def get(path, timeout=30):
    req = urllib.request.Request(BASE + path, headers={"User-Agent": UA, "Cache-Control": "no-cache"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.status, r.read().decode("utf-8", "replace")


PAGES = ["", "deals.html", "shorts.html", "links.html", "cad.html", "kids-play.html",
         "sitemap.xml", "robots.txt"]
for p in PAGES:
    try:
        code, _ = get(p)
        chk("http", code == 200, "/%s 200" % p, str(code))
    except Exception as e:                                      # noqa: BLE001
        chk("http", False, "/%s 200" % p, str(e))

html = get("")[1]
chk("page", "Park Lab AI Office v7.2.3" in html, "라이브 <title> v7.2.3")
chk("page", "AI OFFICE v7.2.3" in html, "푸터 v7.2.3")
chk("page", "정본 v1.6.75" not in html.split("<footer>")[0], "본문에 정본 v1.6.75 없음")
chk("page", "youtube.com/shorts/KJ2nh9RzPaE" in html, "예고편 KJ2nh9RzPaE 링크")
chk("page", "facebook.com/search/pages" not in html, "페북 검색 링크 0건")
chk("page", "profile.php?id=61596027586016" in html, "골프 페북 실ID")
chk("page", "profile.php?id=61596107832058" in html, "꿀팁 페북 실ID")
chk("page", 'id="gxTabBody"' in html and "function renderChannelTable" in html, "동적 실측표 코드")
chk("page", "SNS 4계정" in html, "SNS 그룹 렌더 코드")

code, js = get("data/live-status.json")
data = json.loads(js)
chk("json", code == 200, "live-status.json 200")
chk("json", data.get("version") == "v3.9.30", "version v3.9.30", data.get("version", ""))
chk("json", data.get("sources", {}).get("youtube", {}).get("ok") is True, "youtube 6/6 ok")
yt = data.get("youtube", [])
chk("json", len(yt) == 6, "youtube 6채널", str(len(yt)))
chk("json", all((c.get("stats") or {}).get("subscribers") is not None for c in yt), "6채널 구독자 stats")
dr = [c for c in yt if c.get("name") == "드라뮤비"]
if dr:
    d = dr[0]
    chk("json", d.get("ok") and d.get("source") == "channel-html+oembed", "드라뮤비 폴백 소스")
    chk("json", (d.get("latest") or {}).get("videoId") == "KJ2nh9RzPaE", "드라뮤비 latest")
sns = {s.get("name"): s for s in (data.get("sns") or [])}
chk("json", len(sns) == 4, "sns 4건", str(len(sns)))
chk("json", (sns.get("틱톡") or {}).get("status") == "profile_public", "틱톡 profile_public")
chk("json", (sns.get("인스타그램") or {}).get("status") == "blocked_login", "인스타 blocked_login 명시")
chk("json", (sns.get("페이스북 · 골프") or {}).get("followers") is not None, "페북 골프 팔로워")
chk("json", (sns.get("페이스북 · 꿀팁") or {}).get("followers") is not None, "페북 꿀팁 팔로워")
chk("json", "v1.6.75" not in js, "live-status.json 에 v1.6.75 없음")

failed = [t for t, ok in results if not ok]
print("\n%d/%d PASS" % (len(results) - len(failed), len(results)))
if failed:
    print("FAIL:", ", ".join(failed))
sys.exit(1 if failed else 0)
