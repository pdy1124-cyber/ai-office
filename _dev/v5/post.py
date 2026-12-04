"""스플라이스 후 텍스트 패치 — 버전 문자열 · 길동(캐디) 상세 · 변경 이력."""
p = 'index.html'
s = open(p, encoding='utf-8').read()

# 1) head — 버전·설명
s = s.replace('<title>Park Lab AI Office v4.0.0 · 12-04 풀스크린 골프장 대시보드 · 무인 자동 갱신</title>',
              '<title>Park Lab AI Office v5.0.0 · 12-04 필드 라운드 대시보드 · 무인 자동 갱신</title>')
s = s.replace('content="Park Lab AI Office v4.0.0 — 풀스크린 야외 골프장 무대에서 캐릭터·부스를 누르면 상세가 열리는 팀 대시보드. 유튜브 4채널·블로그 3곳·GitHub를 매일 3회 자동 갱신하고, 실사 여성 골퍼 라이브 캠·결재라인·승인 대기 현황을 한 화면에 보여줍니다."',
              'content="Park Lab AI Office v5.0.0 — 필드 위 캐릭터가 직접 티샷·카트 이동·아이언·퍼팅·보고까지 5단계 라운드를 도는 팀 대시보드. 유튜브 4채널·블로그 3곳·GitHub를 매일 3회 자동 갱신하고, 결재라인·승인 대기 현황을 한 화면에 보여줍니다."')
s = s.replace('<meta property="og:title" content="Park Lab AI Office v4.0.0 · 12-04 풀스크린 골프장 대시보드">',
              '<meta property="og:title" content="Park Lab AI Office v5.0.0 · 12-04 필드 라운드 대시보드">')
s = s.replace('<meta property="og:image" content="assets/golf_bg_v36.webp">',
              '<meta property="og:image" content="assets/golf_bg_v5.webp">')

# 2) CSS 주석
s = s.replace('   v4.0.0 · 풀스크린 골프장 대시보드 (2026-12-04)',
              '   v5.0.0 · 필드 라운드 대시보드 (2026-12-04)')
s = s.replace('   v4.0.0 — 풀스크린 골프장 무대',
              '   v5.0.0 — 필드 라운드 무대')

# 3) 길동 = 캐디 (상세 드로어)
s = s.replace('''  gildong:{ name:"길동", short:"길동", alt:"Gildong", handle:"@ppppppdy1124", role:"협업 파트너 · 골프 쇼츠·롱폼", color:"#c7f464", kind:"partner", badge:"PARTNER",
    initials:"길",
    rows:[["계정","@ppppppdy1124 · 협업 멤버"],''',
'''  gildong:{ name:"길동", short:"길동", alt:"Gildong", handle:"@ppppppdy1124", role:"캐디 · 협업 파트너 · 골프 쇼츠·롱폼", color:"#c7f464", kind:"partner", badge:"CADDIE",
    initials:"길",
    rows:[["캐디","4번 홀 캐디 — 야디지북·거리 계산·그린 리딩·깃대 보좌"],
          ["동선","티박스 대기 → 카트 뒤따라 이동 → 그린 리딩 → 대표 보고 정리"],
          ["계정","@ppppppdy1124 · 협업 멤버"],''')

# 4) 변경 이력 한 줄 추가
old = '{ t:"12-04 첫 화면 풀스크린 골프장 개편 (v4.0.0)"'
new = ('{ t:"12-04 필드 라운드 전면 개편 (v5.0.0)", d:"index.html 첫 화면 — 별도 LIVE 영상 박스 제거, 필드 위 캐릭터가 직접 치는 5단계 라운드(① 티샷 → ② 카트 이동 → ③ 세컨샷 → ④ 퍼팅 → ⑤ 보고, 자동 루프·단계 스킵·진행 레일) · 4인 + 길동 캐디 + 대표(보고 수신) · 누끼 정리한 전신 캐릭터 6종(assets/full/v5) · SVG 골프카트(탑승·주행·바퀴 회전) · 공 궤적·임팩트 버스트·그린 리딩 라인·홀컵 · 원거리 깃대 제거 후 직접 그린 깃대 · data/live-status.json 로더·승인 모달·상세 드로어·부스 4·존 칩 유지" },\n    ' + old)
s = s.replace(old, new, 1)

open(p, 'w', encoding='utf-8').write(s)
print('post ok', len(s))
