#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v3.9.28 — 2026-12-04 실측 스냅샷 반영 패치 (index.html 단일 파일)."""
import io
import re
import sys

PATH = "index.html"

with io.open(PATH, encoding="utf-8") as f:
    src = f.read()
orig = src

# ---------------------------------------------------------------- 1. stamp / guideVer
src = src.replace('stamp: "2026-12-02 07:00",', 'stamp: "2026-12-04 10:40",', 1)
src = src.replace('guideVer: "v1.6.38",', 'guideVer: "v1.6.45",', 1)

# ---------------------------------------------------------------- 2. videos
VIDEOS = '''  videos: [
    { ch:"꿀팁랩 · 12-04 공개", color:"#ffd166", title:"12월 31일 넘기면 최대 148만 원 못 받습니다 — 연금저축·IRP 세액공제", len:"쇼츠",
      meta:"12-04 06:50 공개(IVEi_Zrz_gc · RSS 실측) · 오늘 06:50 슬롯에 실제 공개된 편 · 꿀팁랩 최신 공개분", st:"공개 완료", state:"done", pubN:1,
      links:[{ t:"연금저축·IRP 편 바로보기", u:"https://youtu.be/IVEi_Zrz_gc" }] },
    { ch:"꿀팁랩 · 12-03 공개", color:"#ffd166", title:"SK그룹 미래 사업 조직개편 단행", len:"쇼츠",
      meta:"12-03 18:20 공개(SiC5NI8ZLik · RSS 실측) · 같은 날 13:53 AI 에이전트 편(4cGqE3qg7c0)도 공개", st:"공개 완료", state:"done", pubN:1,
      links:[{ t:"SK그룹 편 바로보기", u:"https://youtu.be/SiC5NI8ZLik" }] },
    { ch:"골프랩 · 12-02 공개", color:"#4ade80", title:"칩샷 거리감 잡는 3가지 기본", len:"쇼츠",
      meta:"12-02 06:50 공개(EjS6dEPiZQ8 · RSS 실측) · 골프랩 최신 공개분 · 12-03·12-04 신규 0편", st:"공개 완료", state:"done", pubN:1,
      links:[{ t:"칩샷 편 바로보기", u:"https://youtu.be/EjS6dEPiZQ8" }] },
    { ch:"1분 용어사전 · 12-02 공개", color:"#7fb0ff", title:"해외 쇼핑 환불·교환 영어 3문장", len:"쇼츠",
      meta:"12-02 08:07 공개(V_-gnmb6OTw · RSS 실측) · 11-25 공백 뒤 첫 공개분 · 12-03·12-04 신규 0편", st:"공개 완료", state:"done", pubN:1,
      links:[{ t:"환불·교환 편 바로보기", u:"https://youtu.be/V_-gnmb6OTw" }] },
    { ch:"사운드랩 · 12-02 공개", color:"#b18cff", title:"겨울 창가에서 듣는 재즈 & 클래식 6곡 17분", len:"17분",
      meta:"12-02 08:30 공개(_UJcp5GgV84 · RSS 실측) · 11-25 공백 뒤 첫 공개분 · 12-03·12-04 신규 0편", st:"공개 완료", state:"done", pubN:1,
      links:[{ t:"겨울 창가 재즈 바로보기", u:"https://youtu.be/_UJcp5GgV84" }] },
    { ch:"4채널 현황 · 12-04 10:40", color:"#37e0c6", title:"골프랩·1분사전·사운드랩 신규 0편 · 꿀팁랩은 오늘 공개", len:"RSS",
      meta:"4채널 RSS 실측 — 꿀팁랩 12-04 06:50 / 골프랩 12-02 06:50 / 1분사전 12-02 08:07 / 사운드랩 12-02 08:30 · 12-03·12-04 새 편은 꿀팁랩 2편이 전부", st:"RSS 확인", state:"done", pubN:0 },
    { ch:"쇼츠 · 여자 프로골퍼 CC BY", color:"#ff8ac2", title:"안신애·박결·유현주 파일럿 3편 제작 착수", len:"25초 표준",
      meta:"Wikimedia Commons에서 확인한 CC BY / CC BY-SA 소스만 사용 · 0.5x 슬로우모션·사진 줌패닝 + 스윙·루틴 해설 · 설명란·고정댓글에 저작자·출처·라이선스 표기 · 한국 16명 + 해외 9명 = 25명 검증 풀 확보", st:"제작 중", state:"wait" },
    { ch:"사운드랩 · 여행 테마 롱폼", color:"#b18cff", title:"여행 테마 롱폼 시리즈 기획 확정", len:"롱폼",
      meta:"세계 랜드마크 야경 10편 + 자연경관·휴양지·이집트를 나라·지역별로 세분화해 분위기에 맞는 신규 음원을 매칭 · 기존 17분 재즈·클래식 롱폼 포맷을 확장해 상시 트랙으로 운영", st:"기획 확정", state:"wait" },
    { ch:"길동 협업 · 골프", color:"#ffb454", title:"골프 쇼츠 10편 · 유튜브 롱폼 3편 1차 제작 완료", len:"13편",
      meta:"길동(@ppppppdy1124) 협업 1차분 — 골프 쇼츠 10편·롱폼 3편 제작 완료 · 이어서 골프 레슨 쇼츠 30편 1080p 재렌더링 진행 중 · 납품 전 qa_gate와 크로스 검수를 거친다", st:"재렌더링 중", state:"wait" },
    { ch:"1분사전·사운드랩 · 길이", color:"#7fb0ff", title:"쇼츠 25초 표준 전환", len:"25초",
      meta:"정본 v1.6.41 — 표준 25초·권장 20~28초·30.0초 이상 반려 · 기존 40~45초 기준은 폐기 · 소급 재편집 5편", st:"적용 완료", state:"done", pubN:0 },
    { ch:"KDP · 첫 책", color:"#ffc36b", title:"The 15-Minute AI Workflow — 전자책·종이책 출간", len:"출간",
      meta:"12-03 22:48 Kindle판 판매 시작 · 23:55 페이퍼백 출간 완료(KDP 심사 통과) · 두 판 모두 판매 중", st:"출간 완료", state:"done", pubN:0 },
    { ch:"life-radar · 실데이터", color:"#4ade80", title:"9개 데이터셋 전량 실데이터 전환", len:"live",
      meta:"12-04 08:24 ECOS 거시지표(기준금리 3.25%·물가 2.7%·원/달러 1,326.10원) · 금감원 finlife·한국은행 ecos 실연동 · 9개 데이터셋 전량 live · Pages deploy success", st:"가동", state:"done", pubN:0 },
    { ch:"검수 완료 · 승인 대기", color:"#ff7a7a", title:"쇼츠 4편 검수 PASS · 대표 최종 승인 대기", len:"4편",
      meta:"김건희 선고 v4 · 구룡마을 판결 v2 · 에너지바우처 v2 · 상습 무인단속 v2 — 크로스 검수까지 PASS · 공개는 대표 승인 뒤 인스팅트만", st:"승인 대기", state:"wait", pubN:0 }
  ],

  blogs: ['''

pat_v = re.compile(r"  videos: \[.*?\n  \],\n\n  blogs: \[", re.S)
if not pat_v.search(src):
    print("videos block not found", file=sys.stderr)
    sys.exit(1)
src = pat_v.sub(lambda m: VIDEOS, src, count=1)

# ---------------------------------------------------------------- 3. blogs
BLOGS = '''  blogs: [
    { no:"B", state:"done", st:"12-02 최신", url:"https://pparkdoo.blogspot.com/2026/12/blog-post_568.html",
      title:"후티, 사우디 내 예멘군 기지 타격 — 사망자 숫자가 왜 둘로 갈리나", meta:"12-02 20:54 공개 · 12-04 10:40 RSS 실측 · 같은 날 오후 4편 연속 공개 · 12-03·12-04 신규 0편" },
    { no:"T", state:"done", st:"12-02 최신", url:"https://pdy1124.tistory.com/108",
      title:"후티 미사일에 사우디 내 예멘군 기지 피격, 사망 최소 31명~최대 60명 보도", meta:"12-02 20:52 공개(#108) · RSS 실측 · 애드센스 재심사 결과 대기 · 12-03·12-04 신규 0편" },
    { no:"N", state:"done", st:"12-02 최신", url:"https://blog.naver.com/pparkdoo/224501735408",
      title:"후티 미사일 사우디 내 예멘군 기지 타격, 숫자로 보는 핵심 정리", meta:"12-02 21:03 공개 · RSS 실측 · 12-03·12-04 신규 0편" },
    { no:"G", state:"wait", st:"심사 대기",
      title:"애드센스 재심사 — 반려 사유 보완", meta:"블로그스팟·티스토리 둘 다 심사 결과 대기 · 심사 중에는 스킨·제휴 링크 변경 없이 보류" },
    { no:"R", state:"done", st:"RSS 확인",
      title:"3곳 모두 최신글은 12-02 저녁", meta:"12-04 10:40 RSS 실측 — 블로그스팟 20:54 · 티스토리 20:52 · 네이버 21:03 · 세 곳이 같은 소재로 본문을 다르게 쓴 편" }
  ],

  /* 실제 채널·블로그 주소'''

pat_b = re.compile(r"  blogs: \[.*?\n  \],\n\n  /\* 실제 채널", re.S)
if not pat_b.search(src):
    print("blogs block not found", file=sys.stderr)
    sys.exit(1)
src = pat_b.sub(lambda m: BLOGS, src, count=1)

# ---------------------------------------------------------------- 4. 사내 프로젝트 결정 항목 제거(공개 페이지 보안)
pat_d = re.compile(r"\n    \{ id:\"mz07lf\".*?\},\n", re.S)
if not pat_d.search(src):
    print("mz07lf decision not found", file=sys.stderr)
    sys.exit(1)
src = pat_d.sub("\n", src, count=1)
# 번호 ⑥ → ⑤로 정리(제거된 ⑤ 자리)
src = src.replace('{ id:"pancreas_v2", no:"⑥"', '{ id:"pancreas_v2", no:"⑤"', 1)

# ---------------------------------------------------------------- 5. system
SYSTEM = '''  system: [
    { k:"제작 체제", v:"5계정 + 제작 2 · 협업 4 + 봇", n:false, d:"대표 승인 · 총괄 쩡이 · 부총괄 쎄컨 · 인스팅트 조립·업로드 · 뮤즈 소재·음성 · 협업 파트너 부이·키링·학크·길동 · 인프라 봇 오픈클로" },
    { k:"협업 파트너", v:"부이 · 키링 · 학크 · 길동", n:false, d:"11-29 연결 · 11-30 학크 통합 · 12-04 길동 협업 본격화 — Drive·GitHub로 주고받고 Gmail 초안을 Apps Script가 5분마다 자동 발송([Vooy]·[뿌이 회신]·[키링]·[Hark]) · 외부 발송은 대표·쮸 승인 전" },
    { k:"길동 협업", v:"1차 13편 완료", n:false, d:"길동(@ppppppdy1124)과 함께 골프 쇼츠 10편·유튜브 롱폼 3편 1차 제작 완료 · 골프 레슨 쇼츠 30편 1080p 재렌더링 진행 중 · 납품은 qa_gate → 크로스 검수 → 대표 승인 순서" },
    { k:"인프라 서버", v:"OCI 오사카 Arm", n:false, d:"OpenClaw·team-hub를 돌리는 OCI 오사카 Arm 서버 · Tailscale 보안 터널로 붙이고 공인 IP는 페이지에 적지 않음 · 야간·새벽 공개 RSS 수집 03:40 · 무료 0원 락" },
    { k:"텔레그램 봇", v:"@jjungi_pdy_bot", n:false, d:"오사카 OpenClaw에 붙인 텔레그램 1:1 DM 창구 · team-hub 전용 네임스페이스 · 팀 우편함 매시 :05·:35 경량 자동 조회 · sessions_spawn 없이 단일 실행 · 토큰은 서버 안에만 두고 공개 페이지에는 적지 않음" },
    { k:"자동 점검", v:"link-guard 가동", n:false, d:"매일 05:30·18:20 KST 334건 URL 전수 HTTP 200 점검 · 404는 자동 수정 오더로 발주 · 4채널 제휴 링크 404 정리 진행 · 크로스 검증 1차 기계 필터(정본 v1.6.45 필수 항목) 가동" },
    { k:"피클 5계정", v:"총괄 쩡이 · 부총괄 쎄컨", n:false, d:"@pdy1124 쩡이 총괄 · @ppppdy1124 쎄컨 부총괄 · 부캐 3계정 검증" },
    { k:"QA 게이트", v:"0/9 적발 → 도입", n:true, d:"실제 납품 9편 전수 검수 후 qa_gate.py PASS 필수 규칙 못박음" },
    { k:"리텐션 기준", v:"137편 반영", n:false, d:"4대 기준을 지침 1-13에 적용 · 표준 25초로 길이 재정의(v1.6.41)" },
    { k:"유튜브 업로드", v:"4채널 공개 확인", n:false, d:"12-04 10:40 RSS — 꿀팁랩 12-04 06:50 · 골프랩 12-02 06:50 · 1분사전 12-02 08:07 · 사운드랩 12-02 08:30 · 12-03·12-04 새 편은 꿀팁랩 2편" },
    { k:"애드센스", v:"재심사 대기", n:true, d:"블로그스팟·티스토리 심사 결과 대기 · 심사 중에는 스킨·제휴 링크 변경 없이 보류 · 수익 0 USD" },
    { k:"무인 감시", v:"가동 + 자동 갱신", n:false, d:"ai-office 회신 감시 15분 · 새벽 메일 정리 · 이 페이지 GitHub Actions 자동 갱신(매일 3회)" }
  ],'''

pat_s = re.compile(r"  system: \[.*?\n  \],", re.S)
if not pat_s.search(src):
    print("system block not found", file=sys.stderr)
    sys.exit(1)
src = pat_s.sub(lambda m: SYSTEM, src, count=1)

# ---------------------------------------------------------------- 6. today
TODAY = '''  today: [
    { t:"12-04 정본 v1.6.45 — 영상 비주얼·첫 화면 기준", d:"유튜브 쇼츠·사운드랩·카드뉴스·블로그 대표 이미지: 연출 컷 주인공·첫 프레임(0.0~0.2초)·썸네일은 여성 중심, 과감·섹시 톤(노출·성적 암시 금지) · 1-48 슬림 컨텍스트 · 1-50 6대 원칙·실사 영상 포맷 고정 · 외부 생성 API 배제·즉시 실행 · URL HTTP 200 실측 강제 · 5계정 위임형 구조 전환(Drive version 333)" },
    { t:"12-04 link-guard URL 전수 점검 구축", d:"매일 05:30·18:20 KST 334건 전수 HTTP 200 점검 · 404 자동 수정 오더 발주 · 4채널 제휴 링크 404 정리 진행 중" },
    { t:"12-04 쇼츠 4편 검수 PASS · 승인 대기", d:"김건희 선고 v4 · 구룡마을 판결 v2 · 에너지바우처 v2 · 상습 무인단속 v2 — 크로스 검수까지 통과 · 대표 최종 승인만 남음" },
    { t:"12-04 오사카 OpenClaw 팀 합류", d:"텔레그램 @jjungi_pdy_bot — team-hub 전용 네임스페이스·팀 우편함 매시 :05·:35 자동 조회 · 무료 0원 락 · 03:40 공개 RSS 수집 · whisper-svc 가동 · sessions_spawn 없이 단일 실행 · 쇼츠 기계적 1차 필터" },
    { t:"12-04 길동 협업 1차 13편", d:"길동(@ppppppdy1124)과 골프 쇼츠 10편·유튜브 롱폼 3편 1차 제작 완료 · 골프 레슨 쇼츠 30편 1080p 재렌더링 진행 중 · 납품은 qa_gate → 크로스 검수 → 대표 승인" },
    { t:"12-04 여자 프로골퍼 CC BY 쇼츠 파일럿 착수", d:"안신애·박결·유현주 3편 — Wikimedia Commons CC BY / CC BY-SA 검증 소스만 사용 · 0.5x 슬로우모션·사진 줌패닝 + 스윙·루틴 해설 · 출처 표기 필수 · 한국 16명 + 해외 9명 25명 풀" },
    { t:"12-04 사운드랩 여행 테마 롱폼 확정", d:"세계 랜드마크 야경 10편 + 자연경관·휴양지·이집트를 나라·지역별로 세분화해 분위기에 맞는 신규 음원을 매칭 · 기존 17분 재즈·클래식 롱폼 포맷을 확장해 상시 트랙으로 운영" },
    { t:"12-04 KDP 첫 책 출간 완료", d:"The 15-Minute AI Workflow — 12-03 22:48 Kindle판 판매 시작 · 23:55 페이퍼백 출간(KDP 심사 통과) · 로열티·세금(W-8BEN)·AI 활용 규정 정리까지 완료" },
    { t:"12-04 life-radar 실데이터 커밋", d:"12-04 08:24 ECOS 거시지표(기준금리 3.25%·물가 2.7%·원/달러 1,326.10원) · 금감원 finlife·한국은행 ecos 실연동 · 9개 데이터셋 전량 live 전환 · 수집기 필터 수정 · Pages deploy success" },
    { t:"12-02 이집트 1화면 통역 웹앱 라이브", d:"egypt/ — 음성인식·Gemini 이집트 구어체·무료 폴백·내장 문구 14종 · 폰 실기 마이크·ar-EG TTS 확인 항목" },
    { t:"12-04 페이지 자동 갱신 구축", d:"이 페이지 — 유튜브 4채널 RSS·블로그 3곳 RSS·GitHub public API를 매일 06:30·12:30·20:30 KST에 실측해 data/live-status.json 자동 커밋 · 실패한 소스는 직전 값 유지" },
    { t:"12-02 이집트 1화면 통역 웹앱 개발", d:"음성인식 → Gemini 이집트 구어체 변환·발음 표기·무료 모드 폴백 · 아랍어 크게 보기 화면 밝은 색으로 정리 · 모델 체인 폴백 보강" },
'''

pat_t = re.compile(r"  today: \[.*?\n  \],", re.S)
if not pat_t.search(src):
    print("today block not found", file=sys.stderr)
    sys.exit(1)
src = pat_t.sub(lambda m: TODAY, src, count=1)

# 기존 today 배열의 사내 프로젝트 항목 제거
src = re.sub(r"\n    \{ t:\"MZ07LF [^\n]*\n", "\n", src, count=1)

# ---------------------------------------------------------------- 7. guides ① · ④
old_g1 = '· 숏폼 32~52초 · 사운드랩 클릭형 패키징'
if old_g1 not in src:
    print("guide1 not found", file=sys.stderr)
    sys.exit(1)
src = src.replace(old_g1, '· 숏폼 25초 표준(20~28초) · 사운드랩 클릭형 패키징', 1)

old_g4 = '''    { n:"④", t:"수익성 채널별 역할 — 지침 v1.6.7",
      d:"쇼츠 = 조회·구독 / 스레드 = 제휴 수익 1순위 / 네이버 블로그 = 무인 발행 대비",
      e:"11-29 07:48 대표 확정 → 공용 정본·통합지침 v1.6.7 반영 · 인스팅트·뮤즈 전파(07:55)" }'''
new_g4 = '''    { n:"④", t:"수익성 채널별 역할 — 지침 v1.6.45",
      d:"쇼츠 = 조회·구독(25초) / 스레드 = 제휴 수익 1순위 / 네이버 블로그 = 무인 발행 대비 · 1-50 6대 원칙(실사 영상 포맷 고정·여성 주인공·첫 프레임 기준·슬림 컨텍스트·외부 생성 API 배제·즉시 실행)",
      e:"12-04 07:17 정본 v1.6.45 보완 2 — 1-48 슬림 컨텍스트 · 1-50 R⑨ 실사 영상 포맷 · 1-51 영상 비주얼·첫 화면 기준" }'''
if old_g4 not in src:
    print("guide4 not found", file=sys.stderr)
    sys.exit(1)
src = src.replace(old_g4, new_g4, 1)

# ---------------------------------------------------------------- 8. stack — 인프라 봇 그룹
STACK_ADD = '''    { g:"인프라 · 봇", c:"#ffb454", d:"OCI 오사카 Arm 서버에서 도는 무료 0원 봇 — 팀 우편함·공개 RSS를 담당", tools:[
      { n:"OpenClaw 봇", s:"@jjungi_pdy_bot · 텔레그램 1:1 DM" },
      { n:"OCI 오사카 Arm", s:"OpenClaw·team-hub 호스팅 · Tailscale 터널" },
      { n:"team-hub", s:"파트너 분리 토큰 · 03:40 RSS 수집" },
      { n:"찌니 우편함", s:"30분 간격 조회·보고" }
    ] },
'''
anchor = '    { g:"제작 파트너",'
if anchor not in src:
    print("stack anchor not found", file=sys.stderr)
    sys.exit(1)
src = src.replace(anchor, STACK_ADD + anchor, 1)

# ---------------------------------------------------------------- 9. links.yt — channel id
CID = [
    ('@골프랩_GolfLab', 'UCqiyKQ2dq3A1pp5wRg6fdhQ'),
    ('@꿀팁랩_TipsLab', 'UCC9TLbY1o-oGzKlRxUcRKuQ'),
    ('@1분사전_1minDict', 'UCCp0KdJ5ctszBv4ehth61CQ'),
    ('@사운드랩_SoundLab', 'UCJ2jrQVaTTwOwbkm47oR6JQ'),
]
for handle, cid in CID:
    old = 'handle:"%s",' % handle
    if old not in src:
        print("handle not found: " + handle, file=sys.stderr)
        sys.exit(1)
    src = src.replace(old, 'handle:"%s", cid:"%s",' % (handle, cid), 1)

src = src.replace(
    '  /* 실제 채널·블로그 주소 — 핸들은 youtube-auto-uploader/config/channels.json 기준,',
    '  /* 실제 채널·블로그 주소 — 핸들은 youtube-auto-uploader/config/channels.json 기준,\n     cid(채널 ID)는 2026-12-04 핸들 페이지에서 직접 확인 — _tools/auto_update.py 가 이 ID로 RSS를 읽는다.', 1)

if src == orig:
    print("no change", file=sys.stderr)
    sys.exit(1)

with io.open(PATH, "w", encoding="utf-8") as f:
    f.write(src)
print("patched index.html: %d -> %d bytes" % (len(orig), len(src)))
