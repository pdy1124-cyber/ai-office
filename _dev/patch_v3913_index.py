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
sub('Park Lab AI Office v3.9.12 · AI 자동 쇼츠(사진 모드 동선 재배치 · AI 분석 아래 STEP 2 · 분석 전 Flow 복사 잠금)',
    'Park Lab AI Office v3.9.13 · AI 자동 쇼츠(네트워크 끊김 자동 재시도·모델 폴백 · 사진 모드 STEP 2 · 분석 전 Flow 복사 잠금)',
    2, 'title·og:title')

# ② meta description
sub('Park Lab AI Office v3.9.12 — AI 자동 쇼츠 제작기(shorts.html) 사진 모드 동선 재배치:',
    'Park Lab AI Office v3.9.13 — AI 자동 쇼츠 제작기(shorts.html) 네트워크(Failed to fetch) 자동 재시도·모델 폴백: 1.5초 후 같은 모델에서 한 번 더 시도하고, 그래도 끊기면 다음 모델(gemini-3.8-flash → 2.5-flash → 2.5-flash-lite → 2.0-flash)로 넘어가 다시 시도해 모바일에서 AI 분석이 중간에 끊기지 않습니다(네 모델이 모두 끊겼을 때만 원인 안내). 사진 모드 동선 재배치:',
    1, 'meta description')

# ③ og:description
sub('v3.9.12 쇼츠 사진 모드 동선 재배치 — 사진 올리기',
    'v3.9.13 쇼츠 네트워크 끊김 자동 재시도·모델 폴백 — AI 분석 중 Failed to fetch(e.kind=network)가 나도 바로 멈추지 않고 1.5초 후 같은 모델 재시도 → 다음 모델(2.5-flash → 2.5-flash-lite → 2.0-flash)로 자동 전환, 상태줄에 ⏳ 네트워크 불안정 / 🔁 다음 모델로 재시도 표시(모두 끊겼을 때만 Wi-Fi·데이터 안내) · v3.9.12 쇼츠 사진 모드 동선 재배치 — 사진 올리기',
    1, 'og:description')

# ④ 상단 버전 pill
sub('v3.9.12 · 쇼츠 사진 모드 동선 재배치(사진 → AI 분석 → STEP 2 Flow 복사·영상 교체) + AI 분석 전 Flow 복사 잠금(코인 보호) + 사진 모드 완료 시 STEP 2 스크롤',
    'v3.9.13 · 쇼츠 네트워크 끊김 자동 재시도·모델 폴백(Failed to fetch → 1.5초 후 재시도 → 다음 모델) + 사진 모드 동선 재배치(사진 → AI 분석 → STEP 2 Flow 복사·영상 교체) · 분석 전 Flow 복사 잠금 · STEP 2 스크롤',
    1, '상단 버전 pill')

# ⑤ 바로가기 설명
sub('· v3.9.12 쇼츠 사진 모드 동선 재배치(사진 올리기',
    '· v3.9.13 쇼츠 네트워크 끊김 자동 재시도(모바일에서 AI 분석 중 Failed to fetch 가 나도 1.5초 후 같은 모델 재시도 → 다음 모델 2.5-flash → 2.5-flash-lite → 2.0-flash 로 넘어가 끝까지 시도 · 상태줄 ⏳ 네트워크 불안정 · 🔁 다음 모델로 재시도) · v3.9.12 쇼츠 사진 모드 동선 재배치(사진 올리기',
    1, '바로가기 설명')

# ⑥ 업데이트 내역 (최신이 위)
entry = ('    { t:"ai-office v3.9.13 쇼츠 네트워크 끊김 자동 재시도·모델 폴백", d:"shorts.html — 모바일(삼성 인터넷)에서 사진 6장 넣고 [✨ AI로 Flow 프롬프트 · 훅 자동 생성]을 누르면 ❌ 🌐 네트워크 요청이 막혔습니다 (Failed to fetch) 로 바로 중단되던 문제: requestGeminiSmart() 가 503·429·타임아웃은 재시도·폴백했지만 e.kind === \'network\' 는 즉시 throw 했기 때문. ① network 에러면 1.5초 후 같은 모델에서 1회 재시도(상태줄 ⏳ 네트워크 불안정 — 1.5초 후 재시도) ② 그래도 network 면 다음 폴백 모델(gemini-3.8-flash → 2.5-flash → 2.5-flash-lite → 2.0-flash)로 넘어가 재시도(🔁 다음 모델로 재시도) ③ 네 모델이 전부 네트워크 실패일 때만 마지막 에러를 원인(Wi-Fi·데이터 껐다 켜기 · 페이지 https 재접속)과 함께 표시하고, 넣어 둔 사진은 그대로 보존 ④ 503·429 재시도(1.5s·3s)·404 모델 폴백·401 즉시 안내는 그대로 ⑤ MODEL_CHAIN 4개 모델의 요청 URL(v1beta/models/{모델}:generateContent) 형식 점검" },\n')
sub('    { t:"ai-office v3.9.12 쇼츠 사진 모드 동선 재배치 · 분석 전 Flow 복사 잠금"',
    entry + '    { t:"ai-office v3.9.12 쇼츠 사진 모드 동선 재배치 · 분석 전 Flow 복사 잠금"',
    1, '업데이트 내역')

io.open(p, 'w', encoding='utf-8').write(t)
print('changed:', orig != t)
print('remaining v3.9.12 mentions:', len(re.findall('v3\\.9\\.12', t)))
