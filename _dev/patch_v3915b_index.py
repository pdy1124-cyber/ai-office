import io, re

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

# ① meta description — 2차 재분석 문장 추가
sub('v3.9.14 모델 체인 교체:',
    'STEP 2의 [✨ 교체된 영상에 맞춰 자막·훅 다시 따기]는 타임라인에 실제로 들어간 영상(통영상 분할·컷별 MP4)에서 6~8장 장면을 [t=0.0s · 컷 1] 표시와 함께 뽑아 Gemini에 보내고, 1차에 뽑은 제목·훅·반전·기존 자막을 컨텍스트로 함께 넘겨 주제·말투는 유지한 채 실제 장면 전환에 맞춰 훅·자막(start/end)·반전 시점만 다시 맞춥니다(Flow 프롬프트 cuts 는 그대로, 완료 시 "✅ 영상 장면에 맞춰 자막·훅을 다시 맞췄습니다!" 토스트 + 2번 탭 자동 전환). v3.9.14 모델 체인 교체:',
    1, 'meta description 재분석')

# ② og:description
sub('· v3.9.14 쇼츠 모델 체인 교체 — 종료된 gemini-2.0-flash',
    '· [✨ 교체된 영상에 맞춰 자막·훅 다시 따기] — 타임라인 실제 영상에서 6~8프레임([t=0.0s · 컷 1]) 추출 → 1차 훅·반전·자막을 컨텍스트로 함께 보내 주제는 유지하고 장면 전환 타이밍(start/end)·반전 시점만 재정렬(Flow 프롬프트 불변, 완료 토스트 ✅ + 2번 탭) · v3.9.14 쇼츠 모델 체인 교체 — 종료된 gemini-2.0-flash',
    1, 'og:description 재분석')

# ③ 상단 버전 pill
sub('+ v3.9.14 쇼츠 모델 체인 교체(종료된 gemini-2.0-flash',
    '+ STEP 2 [✨ 교체된 영상에 맞춰 자막·훅 다시 따기](실제 영상 6~8프레임 · 1차 훅·자막 컨텍스트 유지 · 장면 전환 타이밍 재정렬) + v3.9.14 쇼츠 모델 체인 교체(종료된 gemini-2.0-flash',
    1, '상단 버전 pill 재분석')

# ④ 바로가기 설명
sub('· v3.9.14 쇼츠 모델 체인 교체(종료된 gemini-2.0-flash · 2026-12-01부터',
    '· STEP 2 ✨ 교체된 영상에 맞춰 자막·훅 다시 따기(타임라인 실제 영상에서 6~8장면을 [t=0.0s · 컷 1] 표시와 함께 추출 → 1차 제목·훅·반전·기존 자막을 컨텍스트로 보내 주제·말투는 유지하고 실제 장면 전환에 맞춰 자막 start/end·반전 시점만 재정렬 · Flow 프롬프트 cuts 불변 · ✅ 토스트 + 2번 탭) · v3.9.14 쇼츠 모델 체인 교체(종료된 gemini-2.0-flash · 2026-12-01부터',
    1, '바로가기 설명 재분석')

# ⑤ 업데이트 내역 v3.9.15 항목 보강
sub('⑧ 1번 컷만 바꾸려면 기존 컷 카드의 🔄 영상으로 교체',
    '⑧ 1번 컷만 바꾸려면 기존 컷 카드의 🔄 영상으로 교체 ⑨ STEP 2에 [✨ 교체된 영상에 맞춰 자막·훅 다시 따기] 추가 — 타임라인에 실제로 들어간 영상(통영상 분할·컷별 MP4)에서 6~8장면을 [t=0.0s · 컷 1] 표시와 함께 뽑아(cutFrame·timelineFrameParts) requestGeminiSmart 로 보내고, 1차에 뽑은 badge·hook1·hook2·반전·speaker·closing·pinned_comment·기존 자막을 컨텍스트로 함께 넘겨(buildRetimePrompt) 주제·말투는 유지한 채 실제 장면 전환에 맞춰 hook/captions(start·end)/twist/pinned_comment 만 덮어쓴다(applyRetime — cuts[].prompt_en 은 절대 건드리지 않음) ⑩ 완료 시 토스트 "✅ 영상 장면에 맞춰 자막·훅을 다시 맞췄습니다!" + 2번 탭(미리보기·저장) 자동 전환, 영상이 들어간 컷이 없으면 안내만(호출 0회) ⑪ 검증: 신규 _dev/test_shorts_v3915.py 14건 + 마크업 21건 PASS, 회귀 8종 PASS',
    1, '업데이트 내역 재분석')

io.open(p, 'w', encoding='utf-8').write(t)
print('changed:', orig != t)
