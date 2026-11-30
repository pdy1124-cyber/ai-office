import io, re, sys

p = 'index.html'
t = io.open(p, encoding='utf-8').read()
orig = t

def sub(old, new, cnt=1, label=''):
    global t
    n = t.count(old)
    if n < 1:
        print('MISS', label or old[:60]); return 0
    t = t.replace(old, new, cnt)
    print('OK  ', label or old[:60], '(%d)' % min(n, cnt))
    return 1

# ① title / og:title
sub('Park Lab AI Office v3.9.14 · AI 자동 쇼츠(종료 모델 정리 — 살아 있는 Gemini Flash 체인만 · 네트워크 끊김 자동 재시도·모델 폴백 · 사진 모드 STEP 2 · 분석 전 Flow 복사 잠금)',
    'Park Lab AI Office v3.9.15 · AI 자동 쇼츠(통영상 1개로 전 컷 자동 분할 · 종료 모델 정리 · 네트워크 재시도·모델 폴백 · 사진 모드 STEP 2 · 분석 전 Flow 복사 잠금)',
    2, 'title·og:title')

# ② meta description
sub('Park Lab AI Office v3.9.14 — AI 자동 쇼츠 제작기(shorts.html) 모델 체인 교체:',
    'Park Lab AI Office v3.9.15 — AI 자동 쇼츠 제작기(shorts.html) 통영상 1개로 전 컷 자동 분할: 🎬 전체 복사 & Flow 열기로 만든 15초 통영상 MP4 1개를 STEP 2의 [🎬 통영상 1개로 전 컷 채우기](또는 [📥 영상 여러 개 한 번에 넣기]에 1개만)로 넣으면 영상 길이를 컷 수로 나눠 컷 1~N에 서로 다른 구간(videoOffset = i × 길이÷N)을 배정합니다 — 15.0초 → 6컷에 2.5초씩, 컷 길이에 맞춰 0.5~3배속으로 늘려 재생하고 미리보기·저장 모두 그 구간만 나옵니다(상태줄·토스트 "🎬 통영상 1개(15.0초)를 6컷에 2.5초씩 나눠 적용했습니다"). 1번 컷만 바꾸려면 컷 카드의 🔄 영상으로 교체. v3.9.14 모델 체인 교체:',
    1, 'meta description')

# ③ og:description
sub('v3.9.14 쇼츠 모델 체인 교체 — 종료된 gemini-2.0-flash',
    'v3.9.15 쇼츠 통영상 1개로 전 컷 자동 분할 — [🎬 통영상 1개로 전 컷 채우기]/[📥 영상 여러 개 한 번에]에 영상 1개만 넣으면 길이를 컷 수로 나눠 컷 1~N에 서로 다른 구간(videoOffset = i×길이÷N)을 배정(15.0초 통영상 → 6컷에 2.5초씩 · 컷이 길면 0.5~3배속으로 늘려 재생 · 전 컷 MP4 배지 + ✂ 구간 표시 · 미리보기/저장도 그 구간만) · v3.9.14 쇼츠 모델 체인 교체 — 종료된 gemini-2.0-flash',
    1, 'og:description')

# ④ 상단 버전 pill
sub('<b style="color:var(--teal)">v3.9.14 · 쇼츠 모델 체인 교체(종료된 gemini-2.0-flash·자동 라우팅되는 gemini-2.5-flash 제외 → gemini-3.8-flash → 3.6-flash → 3.5-flash-lite)',
    '<b style="color:var(--teal)">v3.9.15 · 쇼츠 통영상 1개로 전 컷 자동 분할(15초 MP4 1개 → 6컷에 2.5초씩 · videoOffset = i×길이÷N · 컷 길이에 맞춰 배속 · 전 컷 MP4 배지) + v3.9.14 쇼츠 모델 체인 교체(종료된 gemini-2.0-flash·자동 라우팅되는 gemini-2.5-flash 제외 → gemini-3.8-flash → 3.6-flash → 3.5-flash-lite)',
    1, '상단 버전 pill')

# ⑤ 바로가기 설명
sub('· v3.9.14 쇼츠 모델 체인 교체(종료된 gemini-2.0-flash · 2026-12-01부터 자동 라우팅되는 gemini-2.5-flash 를 빼고',
    '· v3.9.15 쇼츠 통영상 1개로 전 컷 자동 분할(🎬 전체 복사 & Flow 열기로 받은 15초 통영상 MP4 1개를 STEP 2의 🎬 통영상 1개로 전 컷 채우기 또는 📥 영상 여러 개 한 번에 넣기에 1개만 넣으면 길이를 컷 수로 나눠 컷 1~N에 서로 다른 구간 배정 · 15.0초 → 6컷에 2.5초씩 · 컷 길이에 맞춰 0.5~3배속 재생 · 전 컷 MP4 배지 + ✂ 구간 · 1컷만 바꿀 땐 컷 카드 🔄 영상으로 교체) · v3.9.14 쇼츠 모델 체인 교체(종료된 gemini-2.0-flash · 2026-12-01부터 자동 라우팅되는 gemini-2.5-flash 를 빼고',
    1, '바로가기 설명')

# ⑥ 업데이트 내역 (최신이 위)
entry = ('    { t:"ai-office v3.9.15 쇼츠 통영상 1개로 전 컷 자동 분할", d:"shorts.html — 사진 6장으로 [🎬 전체 복사 & Flow 열기]를 눌러 6컷 프롬프트를 한 번에 Flow에 넣어 15초짜리 통영상 MP4 1개를 받았는데, [📥 영상 여러 개 한 번에 넣기]로 넣으면 1번 컷에만 들어가고 2~6번 컷은 사진 그대로 남던 문제. ① 파일이 딱 1개 + 컷이 2장 이상이면(또는 새 버튼 [🎬 통영상 1개로 전 컷 채우기]·점선 영역에 1개 드롭) 그 영상의 duration 을 N컷으로 균등 분할해 컷 1~N 전부에 같은 영상의 서로 다른 시작 구간을 배정(item.video.offset = i × dur ÷ N · seg = dur ÷ N) — 15.04초 → 6컷에 2.507초씩(0 / 2.51 / 5.01 / 7.52 / 10.03 / 12.53초) ② syncCutVideos() 가 v.currentTime = offset + local(× 재생배속) 로 시킹·재생(videoTarget 헬퍼) → 하나의 통영상이 컷 1→2→…→N 으로 자연스럽게 이어지고 구간 끝에서는 마지막 프레임 유지 ③ 컷 길이(프로젝트 초)가 구간보다 길면 playbackRate = 컷길이 ÷ 구간(0.5~3배속)으로 늘려 재생, 저장(exportPhotos) 전 primeCutVideos() 로 각 컷을 자기 offset 으로 미리 이동 ④ 기존 개별 컷 영상은 offset 0·seg 0·rate 1 로 종전과 동일 ⑤ 6컷이 한 blob URL 을 공유하므로 freeVideoUrl() 로 마지막 참조가 사라질 때만 해제(컷 삭제·되돌림·교체 안전) ⑥ 컷 카드에 MP4 배지 + ✂ 0.0~2.5s 구간 표시, 상태줄·토스트 \\"🎬 통영상 1개(15.0초)를 6컷에 2.5초씩 나눠 적용했습니다\\" ⑦ 1번 컷만 바꾸려면 기존 컷 카드의 🔄 영상으로 교체 ⑧ index.html·README.md v3.9.15 · _dev/test_shorts_v3915.py 신규 PASS + 회귀 8종 PASS" },\n')
sub('    { t:"ai-office v3.9.14 쇼츠 모델 체인 교체(종료·deprecated Gemini 모델 정리)"',
    entry + '    { t:"ai-office v3.9.14 쇼츠 모델 체인 교체(종료·deprecated Gemini 모델 정리)"',
    1, '업데이트 내역')

io.open(p, 'w', encoding='utf-8').write(t)
print('changed:', orig != t)
print('remaining v3.9.14 mentions:', len(re.findall(r'v3\.9\.14', t)))
