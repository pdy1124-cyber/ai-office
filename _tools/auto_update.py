#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ai-office 무인 자동 갱신 — 실측 조회만 한다(가짜 값 0건).

소스
  · 유튜브 6채널 공개 RSS   : https://www.youtube.com/feeds/videos.xml?channel_id=...
  · 블로그 3곳 RSS          : 블로그스팟 · 티스토리 · 네이버
  · GitHub public API       : pdy1124-cyber 주요 public 저장소 최신 커밋 · 워크플로 상태

출력
  data/live-status.json — index.html 의 '자동 갱신 현황' 카드가 페이지 로드 때 읽는다.
  실패한 소스는 직전 값(기존 JSON)을 그대로 두고 ok=false / stale=true 로 표시한다.

수동 보정
  data/manual-overrides.json — 손으로 보강한 필드·섹션(SNS latestPost, 오늘의 확정 업데이트 등).
  자동 갱신이 매번 새로 읽어도 이 파일의 값은 덮어쓰지 않고 병합해 보존한다.

실행
  python3 _tools/auto_update.py
  (GitHub Actions: .github/workflows/auto-update.yml — 매일 06:30·12:30·20:30 KST)
"""
import copy
import json
import os
import re
import sys
import time
import html as html_mod
import urllib.error
import urllib.request
from datetime import datetime, timezone, timedelta

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "data", "live-status.json")
OVERRIDES = os.path.join(ROOT, "data", "manual-overrides.json")
KST = timezone(timedelta(hours=9))
UA = "ai-office-live/1.0 (+https://pdy1124-cyber.github.io/ai-office/)"
# 채널 about·공개 목록 HTML은 브라우저 UA로만 정상 응답한다(2026-12-13 실측).
BROWSER_UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
              "(KHTML, like Gecko) Chrome/126.0 Safari/537.36")
TIMEOUT = 25

# ── 채널·블로그·저장소 정의(공개 정보만) ────────────────────────────────────
YT = [
    {"name": "골프랩", "handle": "@골프랩_GolfLab",
     "cid": "UCqiyKQ2dq3A1pp5wRg6fdhQ",
     "url": "https://www.youtube.com/@골프랩_GolfLab"},
    {"name": "꿀팁랩", "handle": "@꿀팁랩_TipsLab",
     "cid": "UCC9TLbY1o-oGzKlRxUcRKuQ",
     "url": "https://www.youtube.com/@꿀팁랩_TipsLab"},
    {"name": "1분회화", "handle": "@1분사전_1minDict",
     "cid": "UCCp0KdJ5ctszBv4ehth61CQ",
     "url": "https://www.youtube.com/@1분사전_1minDict"},
    {"name": "사운드랩", "handle": "@사운드랩_SoundLab",
     "cid": "UCJ2jrQVaTTwOwbkm47oR6JQ",
     "url": "https://www.youtube.com/@사운드랩_SoundLab"},
    # 5번째 — 아동 영어 채널. 첫 편 공개 전에는 pending 으로 두어 소스 실패로 세지 않는다.
    {"name": "빳찌와 친구들", "handle": "@빠지와친구들_ElliePals",
     "cid": "UCw1QES0qp71Flg7QdFhdqnQ",
     "url": "https://www.youtube.com/@빠지와친구들_ElliePals",
     "pending_note": "EP01 Johny Johny 리메이크 최종 렌더 중 — 공개 전"},
    # 6번째 — 시네마틱 AI 웹드라마 채널(예고편 공개됨 · 2026-12-10 편입).
    # 이 채널의 공개 RSS는 entry 0건으로 응답한다(2026-12-13 실측) → 채널 HTML/oEmbed 폴백 대상.
    {"name": "드라뮤비", "handle": "@dramovie_kr",
     "cid": "UCq7bPTAessrqfoc_80awzSw",
     "url": "https://www.youtube.com/@dramovie_kr",
     "fallback_ids": ["KJ2nh9RzPaE", "TwVLmWOF2cQ"]},
]

BLOGS = [
    {"name": "블로그스팟", "url": "https://pparkdoo.blogspot.com",
     "feed": "https://pparkdoo.blogspot.com/feeds/posts/default?alt=rss&max-results=10"},
    {"name": "티스토리", "url": "https://pdy1124.tistory.com",
     "feed": "https://pdy1124.tistory.com/rss"},
    {"name": "네이버", "url": "https://blog.naver.com/pparkdoo",
     "feed": "https://rss.blog.naver.com/pparkdoo.xml"},
]

REPOS = ["life-radar", "ai-office", "blogspot-images"]   # pdy1124-cyber 의 public 저장소
OWNER = "pdy1124-cyber"

# ── SNS 공개 프로필(계정·페이지 ID는 2026-12-13 실측 확인값) ────────────────
# 로그인이 필요한 플랫폼은 로그인 시도를 하지 않는다 — 공개 응답이 막히면
# status 를 'blocked…' 로 명시해 내려보내고 크래시하지 않는다.
SNS = [
    {"name": "틱톡", "kind": "tiktok", "handle": "@pdy1124",
     "url": "https://www.tiktok.com/@pdy1124"},
    {"name": "인스타그램", "kind": "instagram", "handle": "@pparkdoo",
     "url": "https://www.instagram.com/pparkdoo/"},
    {"name": "페이스북 · 골프", "kind": "facebook", "pageId": "61596027586016",
     "handle": "골프, 기본이 전부다",
     "url": "https://www.facebook.com/profile.php?id=61596027586016"},
    {"name": "페이스북 · 꿀팁", "kind": "facebook", "pageId": "61596107832058",
     "handle": "꿀팁, 일상, 캠핑, 가성비",
     "url": "https://www.facebook.com/profile.php?id=61596107832058"},
]

# ── 팀 구조(공개 가능한 이름·역할·상태만) ───────────────────────────────────
TEAM = [
    {"name": "대표", "role": "최종 승인자 — 공개·비공개·예약 업로드 모두 승인 후", "state": "결재"},
    {"name": "쩡이 @pdy1124", "role": "총괄·대장 — 대표 보고와 지시 전달 단일 창구", "state": "가동"},
    {"name": "쎄컨 @ppppdy1124", "role": "부총괄 — 리텐션·QA, 부캐 크로스 검증 지휘 (표시 이름 '쎄컨'으로 정리)", "state": "가동"},
    {"name": "찌니 @ppdy1124", "role": "부캐 1 — 소재 조사·수치·출처 대조 · 미리캔버스 기여자 수익화", "state": "가동"},
    {"name": "쮸 @pppdy1124", "role": "부캐 2 — 크로스 검증·병렬 제작 보조", "state": "가동"},
    {"name": "써니 @pppppdy1124", "role": "부캐 3 — 실무 총괄 대행·자료 대조·표기 검증 (표시 이름 '써니'로 정리)", "state": "가동"},
    {"name": "길동 @ppppppdy1124", "role": "협업 멤버 — 골프 쇼츠 10편·롱폼 3편 1차 완료, 레슨 30편 1080p 재렌더링", "state": "진행"},
    {"name": "아자 @pppppppdy1124", "role": "개인 비서 — 승인·보고 창구 보좌, 기록·정리·이관 조율", "state": "가동"},
    {"name": "희아 @yh0", "role": "피클 9계정 — 12/25 정식 편입 · 오사카 서버 원격 접근 개통(12/29)", "state": "가동"},
    {"name": "덕이 @dug2", "role": "피클 9계정 — 12/25 정식 편입 · 오사카 서버 원격 접근 개통(12/29)", "state": "가동"},
    {"name": "뮤즈", "role": "제작 파트너 — 사진·목소리", "state": "가동"},
    {"name": "부이 · 키링 · 학크", "role": "협업 파트너 — 훅·대본 초안 / 보조 이미지·모니터링 / 자동화 개발", "state": "진행"},
    {"name": "OCI 오사카 Arm 서버", "role": "OpenClaw·team-hub 호스팅 · 보안 전용망 터널 · 03:40 야간 공개 RSS 수집", "state": "가동"},
    {"name": "오픈클로 @jjungi_pdy_bot", "role": "텔레그램 인프라 봇 — team-hub·팀 우편함(:05·:35) · link-guard · 1차 기계 필터 · 무료 0원 락", "state": "가동"},
]

# ── 프로젝트 현황(정적 설명 + 실측에서 뽑은 최신 시각을 덧붙인다) ──────────
PROJECTS = [
    {"key": "yt", "name": "유튜브 6채널", "state": "가동",
     "note": "구독자 1,000명 올인 · 제미나이 TTS 단일(오사카 41키·일 1,640회) · 10단계 순차 검수 체인 · 인스타/스레드 4컷 카드뉴스 도입 · 12/12 별쿠키 v3 공개·청문회 5편·선물 배달 v1 검수"},
    {"key": "kdp", "name": "Amazon KDP 출판", "state": "가동",
     "note": "1권 AI 워크플로우(전자·종이 Live) · 2권 워드서치(종이 Live) · 3권 『Say It Two Ways』(전자·종이 Live) · 4권 『Say It Two Ways: At the Market』(전자·종이 Live, 12/20) · 5권 『Say It Two Ways: At School』(전자·종이 Live, 12/26) · 매주 일 09:10 자동 출간"},
    {"key": "apps", "name": "Park Lab 앱 · AdMob", "state": "가동",
     "note": "씬샷 AI 카메라 v1.3.4 (vc 18) 오사카 Store 게시 완료(12-24 09:52) · 3-in-1 아케이드 v1.0.2 · 짐체크 v1.0.0 제작 착수(찌니) · Google AdMob(pub-6270704752377155) 12/12 승인 완료"},
    {"key": "slack", "name": "Slack 팀 워크스페이스", "state": "가동",
     "note": "pdy1124.slack.com — 팀 소통 일원화 (#유튜브-작업 / #시스템-알림)"},
    {"key": "blog", "name": "블로그 3곳", "state": "진행",
     "note": "pparkdoo.blogspot.com 애드센스 재심사 요청 중(12-24 05:25) · 블로그스팟 12/29 06:00 공휴일 글 발행 · 티스토리 세션 복구 완료(새 글 작성 활성) · 네이버 제휴 전용(+토스쇼핑) 확정"},
    {"key": "life-radar", "name": "life-radar", "state": "가동",
     "note": "매일 06:20·12:20 KST 오사카 자동 수집(12/12 12:20 최신 live) — 금감원 finlife·한국은행 ecos 실연동(OPINET_KEY만 미등록)"},
    {"key": "egypt", "name": "이집트 통역 웹앱 egypt/", "state": "가동",
     "note": "음성인식 → 이집트 구어체 변환 · 무료 폴백 · 내장 문구 14종"},
    {"key": "golf-ccby", "name": "여자 프로골퍼 CC BY 쇼츠", "state": "진행",
     "note": "안신애·박결·유현주 파일럿 3편 — Wikimedia Commons CC BY 검증 소스 · 25명 풀"},
    {"key": "travel", "name": "여행 테마 롱폼", "state": "진행",
     "note": "세계 랜드마크 야경 10편 + 자연경관·휴양지·이집트 맞춤 노래 롱폼 기획 확정"},
    {"key": "infra", "name": "무료 AI 인프라", "state": "진행",
     "note": "Inferaft (deepseek-v4.1-flash) 무료 키 발급 완료($0.00 · 하루 5M 토큰) — 오사카 bro-gateway 등록 진행 중"},
    {"key": "substack", "name": "Substack 4채널", "state": "가동",
     "note": "parklabautomation · golf · semiconductor · market — 채널 4곳 개설, 1호 4편 전체공개(12/29)"},
    {"key": "monetize", "name": "결제 · 정산 (Gumroad · PayPal)", "state": "진행",
     "note": "Gumroad·PayPal 실계좌 연동 완료 — 소액입금 확인 대기 (계좌 정보는 페이지에 적지 않음)"},
    {"key": "devicefarm", "name": "공기계 QA 팜 · 보안", "state": "가동",
     "note": "희아(@yh0)·덕이(@dug2) 오사카 서버 원격 접근 개통 완료(12/29) · 공기계(S20·A21s) 한국 IP 출구·자동 QA 팜·배터리 보호 가드 가동(추가 승인분 진행 중) · 산타 예인 응답 안전 필터(yein-hardlock) 적용 완료"},
    {"key": "plan", "name": "신규 기획 (웹게임 · 미리캔버스)", "state": "진행",
     "note": "미리캔버스 기여자 수익화 — 찌니 배정 · Park Lab 웹게임 제작 프롬프트 10종 완료"},
    {"key": "auto", "name": "무인 자동 갱신", "state": "가동",
     "note": "_tools/auto_update.py + GitHub Actions — 매일 06:30·12:30·20:30 KST · 수동 보정은 data/manual-overrides.json 에서 병합 보존"},
]


# ── HTTP ───────────────────────────────────────────────────────────────────
def fetch(url, headers=None, tries=2, ua=None, delay=2):
    last = None
    hdr = {"User-Agent": ua or UA, "Accept": "*/*"}
    if headers:
        hdr.update(headers)
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers=hdr)
            with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
                return r.read().decode("utf-8", "replace")
        except Exception as e:                                  # noqa: BLE001
            last = e
            if i + 1 < tries:
                time.sleep(delay)
    raise last


def strip_tags(s):
    s = re.sub(r"<!\[CDATA\[(.*?)\]\]>", r"\1", s, flags=re.S)
    s = re.sub(r"<[^>]+>", "", s)
    s = (s.replace("&amp;", "&").replace("&lt;", "<").replace("&gt;", ">")
          .replace("&quot;", '"').replace("&#39;", "'").replace("&apos;", "'")
          .replace("&mdash;", "—").replace("&nbsp;", " "))
    return s.strip()


def iso(dt):
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def parse_rfc822(s):
    """'Wed, 02 Dec 2026 11:54:38 +0000' / '+0900' → ISO(UTC)."""
    s = s.strip()
    for fmt in ("%a, %d %b %Y %H:%M:%S %z", "%a, %d %b %Y %H:%M:%S %Z",
                "%Y-%m-%dT%H:%M:%S%z", "%Y-%m-%dT%H:%M:%SZ"):
        try:
            dt = datetime.strptime(s, fmt)
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=timezone.utc)
            return iso(dt)
        except ValueError:
            continue
    return s


# ── 소스별 수집 ────────────────────────────────────────────────────────────
def parse_count(text):
    """'구독자 41명' · '1.4천회' · '1,234회' → 정수(못 읽으면 None)."""
    if not text:
        return None
    m = re.search(r"([\d][\d,.]*)\s*(천|만|억)?", str(text))
    if not m:
        return None
    try:
        num = float(m.group(1).replace(",", ""))
    except ValueError:
        return None
    mult = {"천": 1000, "만": 10000, "억": 100000000}.get(m.group(2) or "", 1)
    return int(round(num * mult))


def pull_yt_stats(cid):
    """채널 about 페이지에서 구독자·공개 영상수·총 조회수. 못 읽으면 None."""
    try:
        h = fetch("https://www.youtube.com/channel/%s/about" % cid,
                  headers={"Accept-Language": "ko-KR,ko;q=0.9"}, tries=1, ua=BROWSER_UA)
        st = {}
        m = re.search(r'"subscriberCountText":"([^"]+)"', h)
        if m:
            st["subscribers"] = parse_count(m.group(1))
        m = re.search(r'"videoCountText":"([^"]+)"', h)
        if m:
            st["videos"] = parse_count(m.group(1))
        m = re.search(r'"viewCountText":"([^"]+)"', h)
        if m:
            st["views"] = parse_count(m.group(1))
        return st if any(v is not None for v in st.values()) else None
    except Exception:                                           # noqa: BLE001
        return None


def yt_watch_meta(vid):
    """공개 watch 페이지에서 제목·조회수·공개일. 비공개·삭제·차단이면 None."""
    try:
        h = fetch("https://www.youtube.com/watch?v=" + vid,
                  headers={"Accept-Language": "ko-KR,ko;q=0.9"}, tries=1, ua=BROWSER_UA)
        t = re.search(r'"playerOverlayVideoDetailsRenderer":\{"title":\{"simpleText":"([^"]+)"', h) \
            or re.search(r'"videoPrimaryInfoRenderer":\{"title":\{"runs":\[\{"text":"([^"]+)"', h)
        title = html_mod.unescape(t.group(1)).strip() if t else ""
        m = re.search(r'"viewCount":"(\d+)"', h)
        views = int(m.group(1)) if m else None
        if not title or views is None:
            return None
        published = ""
        m = re.search(r'"dateText":\{"simpleText":"([^"]+)"', h)
        if m:
            d = re.search(r"(\d{4})\.\s*(\d{1,2})\.\s*(\d{1,2})\.", m.group(1))
            if d:
                published = "%s-%02d-%02dT00:00:00Z" % (d.group(1), int(d.group(2)), int(d.group(3)))
        return {"videoId": vid, "title": title, "url": "https://youtu.be/" + vid,
                "views": views, "published": published,
                "dateOnly": bool(published)}   # 날짜만 읽은 값 — 화면에서 시각을 지어내지 않게
    except Exception:                                           # noqa: BLE001
        return None


def pull_yt_fallback(ch):
    """RSS entry 0건 채널 — 채널 공개 목록(/videos·/shorts) + watch/oEmbed 로 보완.

    공개 목록에 있는 영상은 listed=true, 목록에 없지만 oEmbed/watch 로 열리는
    영상(비공개 전환 전 링크 공개 등)은 listed=false 로 남긴다. 지어내는 값은 없다.
    """
    ids = []
    for tab in ("videos", "shorts"):
        try:
            h = fetch("https://www.youtube.com/channel/%s/%s" % (ch["cid"], tab),
                      headers={"Accept-Language": "ko-KR,ko;q=0.9"}, tries=1, ua=BROWSER_UA)
        except Exception:                                       # noqa: BLE001
            continue
        for vid in re.findall(r'"videoId":"([A-Za-z0-9_-]{11})"', h):
            if vid not in ids:
                ids.append(vid)
    listed = list(ids)
    for vid in (ch.get("fallback_ids") or []):
        if vid not in listed:
            listed.append(vid)
    checked = []
    for vid in listed[:6]:
        meta = yt_watch_meta(vid)
        if not meta:
            continue
        meta["listed"] = vid in ids
        checked.append(meta)
    if not checked:
        return None
    pool = [c for c in checked if c.get("listed")] or checked
    pool.sort(key=lambda x: x.get("published") or "", reverse=True)
    latest = dict(pool[0])
    latest.pop("listed", None)
    recent = []
    for c in pool[1:4]:
        r = dict(c)
        r.pop("listed", None)
        recent.append(r)
    return {"ok": True, "source": "channel-html+oembed",
            "note": "RSS entry 0건 — 채널 공개 목록(HTML)+watch/oEmbed 폴백",
            "latest": latest, "recent": recent, "checked": checked}


def pull_sns():
    """틱톡·인스타·페북 2페이지 — 공개 프로필만 읽는다(로그인 시도 없음).

    공개 접근이 막히면 status 를 blocked* 로 명시하고, 예외는 전부 잡아
    한 계정이 죽어도 나머지와 전체 실행이 계속되게 한다.
    """
    out = []
    for acc in SNS:
        item = dict(acc)
        try:
            if acc["kind"] == "tiktok":
                h = fetch(acc["url"], headers={"Accept-Language": "ko-KR,ko;q=0.9"},
                          tries=1, ua=BROWSER_UA)
                m = re.search(r'__UNIVERSAL_DATA_FOR_REHYDRATION__" type="application/json">(.*?)</script>', h, re.S)
                if not m:
                    raise ValueError("프로필 데이터 없음(공개 접근 제한)")
                d = json.loads(m.group(1))["__DEFAULT_SCOPE__"]["webapp.user-detail"]["userInfo"]
                st = d.get("stats") or {}
                item.update(ok=True, status="profile_public",
                            followers=st.get("followerCount"), posts=st.get("videoCount"),
                            hearts=st.get("heart"))
                items = d.get("itemList") or []
                if items:
                    ts = items[0].get("createTime")
                    item["latestPostAt"] = (datetime.fromtimestamp(int(ts), timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
                                            if ts else "")
                else:
                    item["note"] = "공개 프로필만 — 최근 게시 목록은 로그인 필요"
            elif acc["kind"] == "instagram":
                h = fetch(acc["url"], headers={"Accept-Language": "ko-KR,ko;q=0.9"},
                          tries=1, ua=BROWSER_UA)
                m = re.search(r'<meta property="og:description" content="([^"]+)"', h)
                if not m or "팔로워" not in html_mod.unescape(m.group(1)):
                    item.update(ok=False, status="blocked_login",
                                note="공개 접근 시 로그인 벽 — 비밀번호 입력은 시도하지 않음")
                else:
                    desc = html_mod.unescape(m.group(1))
                    f = re.search(r"팔로워\s*([\d,.]+)\s*(천|만)?", desc)
                    item.update(ok=True, status="profile_public",
                                followers=parse_count((f.group(1) + (f.group(2) or "")) if f else None),
                                note="공개 프로필만 — 게시물 목록은 로그인 필요")
            else:  # facebook 페이지
                h = fetch(acc["url"], headers={"Accept-Language": "ko-KR,ko;q=0.9"},
                          tries=1, ua="facebookexternalhit/1.1")
                m = re.search(r'<meta property="og:description" content="([^"]+)"', h)
                t = re.search(r"<title>([^<]*)</title>", h)
                if t:
                    item["pageName"] = html_mod.unescape(t.group(1)).strip()
                if not m:
                    item.update(ok=False, status="blocked",
                                note="공개 메타데이터 없음 — 페이지 ID 확인 필요")
                else:
                    desc = html_mod.unescape(m.group(1))
                    f = re.search(r"팔로워\s*([\d,.]+)\s*(천|만)?", desc)
                    item.update(ok=True, status="profile_public",
                                followers=parse_count((f.group(1) + (f.group(2) or "")) if f else None),
                                note="공개 프로필만 — 게시물 목록은 로그인 필요")
        except Exception as e:                                  # noqa: BLE001
            item.update(ok=False, status="blocked", error=str(e)[:180])
        out.append(item)
    return out


def pull_youtube():
    out = []
    for ch in YT:
        item = dict(ch)
        try:
            # YouTube RSS 는 간헐적 503 을 돌려준다 — 짧게 재시도해 불필요한 폴백을 줄인다.
            xml = fetch("https://www.youtube.com/feeds/videos.xml?channel_id=" + ch["cid"],
                        tries=4, delay=3)
            entries = re.findall(r"<entry>(.*?)</entry>", xml, re.S)
            if not entries:
                raise ValueError("RSS entry 0건")
            e = entries[0]
            vid = re.search(r"<yt:videoId>(.*?)</yt:videoId>", e).group(1)
            title = strip_tags(re.search(r"<title>(.*?)</title>", e, re.S).group(1))
            pub = re.search(r"<published>(.*?)</published>", e).group(1)
            item.update(ok=True, source="rss", latest={
                "title": title,
                "url": "https://youtu.be/" + vid,
                "videoId": vid,
                "published": parse_rfc822(pub),
            })
            item["recent"] = []
            for e2 in entries[1:4]:
                v2 = re.search(r"<yt:videoId>(.*?)</yt:videoId>", e2).group(1)
                t2 = strip_tags(re.search(r"<title>(.*?)</title>", e2, re.S).group(1))
                p2 = re.search(r"<published>(.*?)</published>", e2).group(1)
                item["recent"].append({"title": t2, "url": "https://youtu.be/" + v2,
                                       "published": parse_rfc822(p2)})
        except Exception as e:                                  # noqa: BLE001
            fb = pull_yt_fallback(ch)
            if fb:
                item.update(fb)
            else:
                item.update(ok=False, error=str(e)[:180])
                if ch.get("pending_note"):
                    item["pending"] = True
                    item["note"] = ch["pending_note"]
        st = pull_yt_stats(ch["cid"])
        if st:
            item["stats"] = st
        out.append(item)
    return out


def pull_blogs():
    out = []
    for b in BLOGS:
        item = dict(b)
        try:
            xml = fetch(b["feed"], tries=3, delay=2)
            items = re.findall(r"<item>(.*?)</item>", xml, re.S)
            if not items:
                raise ValueError("RSS item 0건")
            pick = None
            for it in items:
                link = strip_tags(re.search(r"<link>(.*?)</link>", it, re.S).group(1))
                # 티스토리는 '소개'·'개인정보처리방침' 같은 고정 페이지도 RSS에 섮인다 → 글만 본다
                if "/pages/" in link:
                    continue
                pick = (it, link)
                break
            if pick is None:
                raise ValueError("RSS 글 0건")
            it, link = pick
            title = strip_tags(re.search(r"<title>(.*?)</title>", it, re.S).group(1))
            pub = re.search(r"<pubDate>(.*?)</pubDate>", it, re.S)
            item.update(ok=True, latest={
                "title": title, "url": link,
                "published": parse_rfc822(pub.group(1)) if pub else "",
            })
        except Exception as e:                                  # noqa: BLE001
            item.update(ok=False, error=str(e)[:180])
        out.append(item)
    return out


def gh_api(path):
    headers = {"Accept": "application/vnd.github+json",
               "X-GitHub-Api-Version": "2022-11-28"}
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    url = "https://api.github.com" + path
    if token:
        try:
            h = dict(headers)
            h["Authorization"] = "Bearer " + token
            return json.loads(fetch(url, headers=h, tries=1))
        except urllib.error.HTTPError as e:
            # 토큰이 만료·권한 없음(401/403)이면 익명 호출로 넘어간다
            if e.code not in (401, 403):
                raise
    return json.loads(fetch(url, headers=headers))


def pull_github():
    out = []
    for repo in REPOS:
        item = {"repo": repo, "url": "https://github.com/%s/%s" % (OWNER, repo)}
        try:
            info = gh_api("/repos/%s/%s" % (OWNER, repo))
            commits = gh_api("/repos/%s/%s/commits?per_page=1" % (OWNER, repo))
            c = commits[0] if commits else {}
            item["commit"] = {
                "sha": c.get("sha", ""),
                "date": c.get("commit", {}).get("committer", {}).get("date", ""),
                "message": (c.get("commit", {}).get("message", "") or "").split("\n")[0][:140],
            }
            item["pushedAt"] = info.get("pushed_at", "")
            try:
                runs = gh_api("/repos/%s/%s/actions/runs?per_page=1" % (OWNER, repo))
                r = (runs.get("workflow_runs") or [])
                if r:
                    item["workflow"] = {"name": r[0].get("name", ""),
                                        "status": r[0].get("status", ""),
                                        "conclusion": r[0].get("conclusion", ""),
                                        "updatedAt": r[0].get("updated_at", "")}
            except Exception:                                   # noqa: BLE001
                item["workflow"] = {}
            item["ok"] = True
        except Exception as e:                                  # noqa: BLE001
            item.update(ok=False, error=str(e)[:180])
        out.append(item)
    return out


# ── 병합(실패한 소스는 직전 값 유지) ──────────────────────────────────────
def merge(old_list, new_list, key):
    old = {x.get(key): x for x in (old_list or [])}
    merged = []
    for n in new_list:
        k = n.get(key)
        if n.get("ok"):
            merged.append(n)
            continue
        prev = old.get(k)
        if prev and (prev.get("latest") or prev.get("commit")):
            keep = dict(prev)
            keep["ok"] = False
            keep["stale"] = True
            keep["error"] = n.get("error", "")
            merged.append(keep)
        else:
            merged.append(n)
    return merged


# ── 수동 보정 병합(덮어쓰기 방지) ───────────────────────────────────────────
def load_overrides():
    """data/manual-overrides.json — 손으로 보강한 필드·섹션. 없거나 깨지면 빈 값."""
    if not os.path.exists(OVERRIDES):
        return {}
    try:
        with open(OVERRIDES, encoding="utf-8") as f:
            ov = json.load(f)
        return ov if isinstance(ov, dict) else {}
    except Exception as e:                                      # noqa: BLE001
        print("수동 보정 파일을 읽지 못했습니다 — %s (%s)" % (OVERRIDES, e))
        return {}


def deep_merge(dst, src):
    """src 의 값을 dst 에 덮어 병합(중첩 dict 는 키를 합친다)."""
    for k, v in src.items():
        if isinstance(v, dict) and isinstance(dst.get(k), dict):
            deep_merge(dst[k], v)
        else:
            dst[k] = copy.deepcopy(v)
    return dst


def apply_overrides(data, ov):
    """수동 보정(SNS·프로젝트 필드, updates 섹션)을 자동 실측값 위에 병합한다.

    실측이 성공해도, 실패해 직전 값을 붙여도 수동 보정이 항상 이긴다.
    구조: {"sns": {이름: {필드...}}, "projects": {key: {필드...}},
           "updates": {"date": "...", "label": "...", "items": [...]}}
    """
    if not ov:
        return data
    for name, fields in (ov.get("sns") or {}).items():
        for item in data.get("sns") or []:
            if item.get("name") == name and isinstance(fields, dict):
                deep_merge(item, fields)
    for key, fields in (ov.get("projects") or {}).items():
        for item in data.get("projects") or []:
            if item.get("key") == key and isinstance(fields, dict):
                deep_merge(item, fields)
    if isinstance(ov.get("updates"), dict) and ov["updates"].get("items"):
        data["updates"] = copy.deepcopy(ov["updates"])
    if ov.get("updatedAt"):
        data["manualUpdatedAt"] = ov["updatedAt"]
    return data


def keep_rss_on_fallback(old_yt, new_yt):
    """YouTube RSS 가 503 등으로 폴백할 때, 직전 RSS 실측이 있으면 그 값을 유지한다.

    채널 HTML 폴백은 공개일을 날짜만 읽으므로(dateOnly) 정상 RSS 값을 거친 값으로
    덮어쓰지 않는다. 드라뮤비처럼 원래 RSS entry 가 0건이라 늘 폴백인 채널은
    직전 값도 폴백이므로 그대로 새 폴백을 쓴다.
    """
    prev = {x.get("name"): x for x in (old_yt or [])}
    out = []
    for y in new_yt:
        if y.get("ok") and y.get("source") == "channel-html+oembed":
            p = prev.get(y.get("name")) or {}
            if p.get("ok") and p.get("source") == "rss" and p.get("latest"):
                keep = dict(p)
                keep["stale"] = True
                keep["note"] = "YouTube RSS 503/오류 — 직전 RSS 실측 유지"
                out.append(keep)
                continue
        out.append(y)
    return out


def main():
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    old = {}
    if os.path.exists(OUT):
        try:
            with open(OUT, encoding="utf-8") as f:
                old = json.load(f)
        except Exception:                                       # noqa: BLE001
            old = {}

    now = datetime.now(timezone.utc)
    yt = pull_youtube()
    bl = pull_blogs()
    gh = pull_github()
    sns = pull_sns()

    yt = keep_rss_on_fallback(old.get("youtube"), yt)
    yt = merge(old.get("youtube"), yt, "name")
    bl = merge(old.get("blogs"), bl, "name")
    gh = merge(old.get("github"), gh, "repo")

    # SNS는 성공/차단 상태를 그대로 싣고, 차단이면 직전 수치만 stale 로 붙인다.
    prev_sns = {x.get("name"): x for x in (old.get("sns") or [])}
    for s in sns:
        if s.get("ok"):
            continue
        prev = prev_sns.get(s.get("name")) or {}
        if prev.get("followers") is not None:
            s["followers"] = prev.get("followers")
            s["posts"] = prev.get("posts")
            s["stale"] = True

    def src_state(new_list, prev_key):
        live = [x for x in new_list if not x.get("pending")]
        ok = sum(1 for x in live if x.get("ok"))
        return {"ok": ok == len(live), "okCount": ok, "total": len(live),
                "at": iso(now)}

    # 실측에서 프로젝트 노트 보강
    yt_ok = [c for c in yt if c.get("ok") and c.get("latest")]
    bl_ok = [b for b in bl if b.get("ok") and b.get("latest")]
    projects = []
    for p in PROJECTS:
        q = dict(p)
        if p["key"] == "yt" and yt_ok:
            dated = [c for c in yt_ok if c["latest"].get("published")]
            if dated:
                latest = max(dated, key=lambda c: c["latest"].get("published", ""))
                q["note"] = "%s 최신 %s · %s" % (
                    latest["name"],
                    latest["latest"]["published"][:16].replace("T", " "),
                    p["note"])
        if p["key"] == "blog" and bl_ok:
            latest = max(bl_ok, key=lambda b: b["latest"].get("published", ""))
            q["note"] = "%s 최신 %s · %s" % (
                latest["name"],
                latest["latest"]["published"][:16].replace("T", " "),
                p["note"])
        projects.append(q)

    data = {
        "version": "v3.9.30",
        "generatedAt": iso(now),
        "generatedAtKst": now.astimezone(KST).strftime("%Y-%m-%d %H:%M KST"),
        "sources": {
            "youtube": src_state(yt, "youtube"),
            "blog": src_state(bl, "blogs"),
            "github": src_state(gh, "github"),
            "sns": src_state(sns, "sns"),
        },
        "team": TEAM,
        "youtube": yt,
        "blogs": bl,
        "github": gh,
        "sns": sns,
        "projects": projects,
    }
    data = apply_overrides(data, load_overrides())

    text = json.dumps(data, ensure_ascii=False, indent=1) + "\n"
    if os.path.exists(OUT):
        with open(OUT, encoding="utf-8") as f:
            if f.read() == text:
                print("변경 없음 — " + data["generatedAtKst"])
                return 0
    with open(OUT, "w", encoding="utf-8") as f:
        f.write(text)

    bad = [k for k, v in data["sources"].items() if not v["ok"]]
    print("갱신 완료 — %s · 실패 소스: %s" % (data["generatedAtKst"], ", ".join(bad) or "없음"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
