"""v3.9.19 실브라우저 검증 (Playwright/Chromium)

① 실제 MP4 2·3·4개를 #videoInput 에 업로드 → 멀티 클립 자동 진입 · 클립 카드(순서·길이·구간·타임라인)·총 길이
② 하이라이트 타임라인 연속성 — multiAt(t) 가 0 → 총 길이에서 클립 1→N 으로만 넘어간다
③ 미리보기 프레임 전환 — 같은 t 에서 각 클립 엘리먼트가 그 클립 원본 시각으로 시킹되고 캔버스 그림이 바뀐다
④ 자막 1:1 — 3D 프리셋에서 사진 4장을 넣고, 상단 자막이 상단 13%(≈166px)에 있고 26%(≈333px)에는 없다
⑤ 가짜 AI 응답(요청 함수만 대체 · 실제 Gemini 호출 없음)으로 clips[{index,start,end,cues}] 배분 → 타임라인 자막 변환 확인
⑥ 멀티 클립 저장(MediaRecorder) 이 예외 없이 끝나고 파일이 떨어진다
⑦ 화면 캡처 저장

사용: python3 _dev/browser_verify_shorts_v3919.py [url|file]
"""
import json
import os
import sys
from playwright.sync_api import sync_playwright

TARGET = sys.argv[1] if len(sys.argv) > 1 else os.path.abspath('shorts.html')
URL = TARGET if TARGET.startswith('http') else 'file://' + TARGET
OUT = '_dev/_verify_v3919'
os.makedirs(OUT, exist_ok=True)

VIDEOS = [
    os.path.abspath('../attachments/2026-11-19/vids_test_01.mp4'),
    os.path.abspath('../attachments/2026-11-19/gemini_voice_test_01.mp4'),
    os.path.abspath('../attachments/2026-11-19/vidogrid_test_01.mp4'),
    os.path.abspath('../attachments/2026-11-28/pension_v3_review.mp4'),
]
VIDEOS = [v for v in VIDEOS if os.path.exists(v)]
if len(VIDEOS) < 2:
    print('검증용 MP4 를 찾지 못했습니다:', VIDEOS)
    sys.exit(2)

report = []


def log(name, ok, detail=''):
    report.append((name, ok, detail))
    print(('PASS ' if ok else 'FAIL ') + name + ((' :: ' + str(detail)) if detail else ''))


STATE = """() => ({
  clips: videoClips.length,
  names: videoClips.map(c => c.name),
  durs: videoClips.map(c => +(c.dur || 0).toFixed(2)),
  starts: videoClips.map(c => c.start),
  ends: videoClips.map(c => c.end),
  total: multiTotal(),
  multi: isMultiVideo(),
  clipEnd: document.getElementById('clipEnd').value,
  readOnly: document.getElementById('clipEnd').readOnly,
  label: document.getElementById('clipEndLabel').textContent,
  box: document.getElementById('videoMultiBox').style.display,
  cards: (document.getElementById('videoClips').innerText || '').replace(/\\n+/g, ' | '),
  info: (document.getElementById('videoMultiInfo').innerText || ''),
  status: document.getElementById('aiStatus').textContent,
  beat: beatTimes().len
})"""

with sync_playwright() as pw:
    browser = pw.chromium.launch(args=['--autoplay-policy=no-user-gesture-required',
                                       '--mute-audio'])
    page = browser.new_page(viewport={'width': 430, 'height': 900})
    errors = []
    page.on('pageerror', lambda e: errors.append(str(e)))
    page.on('console', lambda m: errors.append('console:' + m.text) if m.type == 'error' else None)
    page.goto(URL)
    page.wait_for_timeout(600)

    # ── ① 실제 MP4 2개 업로드 ──
    page.set_input_files('#videoInput', VIDEOS[:2])
    page.wait_for_function('videoClips.length >= 2 && videoClips.every(c => c.dur > 0)', timeout=30000)
    page.wait_for_timeout(500)
    st = page.evaluate(STATE)
    log('MP4 2개 업로드 → 멀티 클립 자동 진입', st['clips'] == 2 and st['multi'] and st['box'] == '',
        json.dumps({k: st[k] for k in ('clips', 'durs', 'total', 'clipEnd', 'label')}, ensure_ascii=False))
    log('클립 카드에 순서·길이·구간·타임라인', ('타임라인' in st['cards']) and ('하이라이트' in st['cards']) and ('✕' in st['cards']),
        st['cards'][:160])
    log('총 길이 = 클립 구간 합계', abs(float(st['clipEnd']) - float(st['total'])) < 0.01 and st['readOnly'],
        'clipEnd=%s total=%s' % (st['clipEnd'], st['total']))
    log('비트시트 길이도 총 길이', abs(st['beat'] - st['total']) < 0.01, st['beat'])

    # ── ② 타임라인 연속성 ──
    cont = page.evaluate("""() => {
      const total = multiTotal();
      let prev = -1, bad = 0, steps = 0;
      for (let t = 0; t <= total; t += 0.05) {
        const r = multiAt(t); steps++;
        if (r.idx < prev) bad++;
        prev = r.idx;
      }
      const bounds = multiTimeline().map(x => x.at);
      const atEdge = bounds.map(at => multiAt(at + 0.001).idx);
      return { total, steps, bad, bounds, atEdge };
    }""")
    log('타임라인 연속(0.05초 간격 역행 없음)', cont['bad'] == 0, json.dumps(cont, ensure_ascii=False))
    log('경계 시각이 다음 클립을 가리킨다', cont['atEdge'] == list(range(len(cont['atEdge']))), str(cont['atEdge']))

    # ── ③ 미리보기 프레임 전환 ──
    page.click('#modeSeg button:nth-child(1)')
    page.evaluate("() => swtichTabSafe()" if False else "() => { document.querySelectorAll('.tab')[1].click(); }")
    page.wait_for_timeout(400)
    frames = page.evaluate("""() => {
      const tl = multiTimeline();
      const out = [];
      tl.forEach((seg, i) => {
        const t = seg.at + Math.min(1.0, seg.seg / 2);
        drawFrame(t);
        out.push({ i, t: +t.toFixed(2),
                   seeks: videoClips.map(c => +(c.el.currentTime || 0).toFixed(2)),
                   shot: document.getElementById('cv').toDataURL('image/png').slice(-220) });
      });
      return out;
    }""")
    ok_seek = all(abs(f['seeks'][i] - (page.evaluate('(i) => videoClips[i].start', i) + min(1.0, page.evaluate('(i) => multiSeg(videoClips[i])', i) / 2))) < 0.35
                  for i, f in enumerate(frames))
    log('클립별로 그 클립 원본 시각으로 시킹', ok_seek, json.dumps([f['seeks'] for f in frames]))
    shots = [f['shot'] for f in frames]
    log('클립이 바뀌면 캔버스 그림도 바뀐다', len(set(shots)) == len(shots), 'distinct=%d/%d' % (len(set(shots)), len(shots)))
    page.screenshot(path=OUT + '/01_multi_clips_panel.png', full_page=False)
    page.evaluate("() => document.getElementById('multiVideos') && 0")
    page.locator('#cv').screenshot(path=OUT + '/02_preview_frame.png')

    # ── ④ 가짜 AI 응답으로 구간·자막 배분 배선 확인 (실제 Gemini 호출 없음) ──
    page.evaluate("""() => {
      window.__origSmart = requestGeminiSmart;
      const fake = {
        badge: '', hook_type: '질문형',
        hook1: '클립 3개로 만든다면', hook2: '이 순서가 맞습니다',
        twist_at: 5.0, twist: '그런데', twist_line: '두 번째 클립이 반전입니다',
        closing: '순서만 바꿔도 달라집니다', speaker: '하이라이트 3클립', source: '',
        pinned_comment: '여러분은 몇 번째가 제일 좋나요?',
        clips: [
          { index: 1, start: 0.5, end: 4.5, why: '첫 장면', cues: [{ at: 0.2, dur: 2.0, lines: ['첫 클립 시작', '시선 끄는 장면 👀'] }] },
          { index: 2, start: 1.0, end: 5.5, why: '반전', cues: [{ at: 0.5, dur: 2.0, lines: ['두 번째 클립', '여기서 반전 🔄'] }] },
          { index: 3, start: 2.0, end: 6.0, why: '마무리', cues: [{ at: 0.3, dur: 2.2, lines: ['마지막 클립', '이걸로 끝 ✂'] }] }
        ]
      };
      requestGeminiSmart = async function(){ return { data: { candidates: [{ content: { parts: [{ text: JSON.stringify(fake) }] } }] }, model: 'stub-3.8-flash' }; };
      localStorage.setItem('pickle_gemini_api_key', 'stub-key-for-ui-test');
    }""")
    # 3번째 클립 추가
    page.set_input_files('#videoInput', VIDEOS[2:3])
    page.wait_for_function('videoClips.length >= 3 && videoClips.every(c => c.dur > 0)', timeout=30000)
    page.wait_for_timeout(300)
    page.click('#aiBtn')
    page.wait_for_function("document.getElementById('aiStatus').textContent.indexOf('완료') >= 0", timeout=120000)
    page.wait_for_timeout(500)
    ai = page.evaluate("""() => ({
      status: document.getElementById('aiStatus').textContent,
      starts: videoClips.map(c => c.start), ends: videoClips.map(c => c.end),
      total: multiTotal(), clipEnd: document.getElementById('clipEnd').value,
      caps: JSON.parse(document.getElementById('captionsJson').value || '[]'),
      hook1: document.getElementById('hook1').value,
      timeline: multiTimeline()
    })""")
    log('AI 구간 배분 — 3클립 start/end 반영', [round(x, 2) for x in ai['starts']] == [0.5, 1.0, 2.0] and
        [round(x, 2) for x in ai['ends']] == [4.5, 5.5, 6.0], json.dumps(ai['starts']) + ' / ' + json.dumps(ai['ends']))
    log('AI 총 길이 재계산(4+4.5+4=12.5초)', abs(ai['total'] - 12.5) < 0.01 and ai['clipEnd'] == '12.5', ai['clipEnd'])
    caps = ai['caps']
    ok_caps = (len(caps) >= 3 and abs(caps[0]['start'] - 0.2) < 0.01 and
               abs(caps[1]['start'] - (4 + 0.5)) < 0.01 and abs(caps[2]['start'] - (8.5 + 0.3)) < 0.01)
    log('cues → 타임라인 절대 초 자막 변환', ok_caps, json.dumps([(c['start'], c['end'], c['lines']) for c in caps], ensure_ascii=False))
    log('AI 완료 안내·2번 탭 이동', '완료' in ai['status'], ai['status'][:120])
    page.locator('#cv').screenshot(path=OUT + '/03_ai_timeline_frame.png')

    # ── ⑤ 3D 자막 얼굴 회피(상단 13%) — 사진 4장 ──
    page.evaluate("""async () => {
      const mk = (i) => {
        const c = document.createElement('canvas'); c.width = 720; c.height = 1280;
        const g = c.getContext('2d');
        g.fillStyle = '#1f2937'; g.fillRect(0, 0, 720, 1280);
        g.fillStyle = '#60a5fa'; g.beginPath(); g.arc(360, 330, 210, 0, Math.PI * 2); g.fill();  // 얼굴 자리(가짜)
        g.fillStyle = '#0f172a'; g.fillRect(0, 620, 720, 660);
        return c;
      };
      const files = [];
      for (let i = 0; i < 4; i++) {
        const blob = await new Promise(r => mk(i).toBlob(r, 'image/png'));
        files.push(new File([blob], 'face' + (i + 1) + '.png', { type: 'image/png' }));
      }
      await loadPhotos(files);
      apply3DPreset();
      document.getElementById('hook1').value = '헬스장 갈 때';
      document.getElementById('hook2').value = '꼭 있는 유형 3가지 🚩';
      document.getElementById('pinnedComment').value = '';
      document.getElementById('captionsJson').value = '[]';
      document.getElementById('badge').value = '';
      fitMode = 'cover';
      drawFrame(1.0);
    }""")
    page.wait_for_timeout(300)
    ys = page.evaluate("""() => {
      drawFrame(1.0);
      const g = document.getElementById('cv').getContext('2d');
      const d = g.getImageData(0, 0, 720, 700).data;
      let minY = 9999, maxY = -1;
      for (let y = 0; y < 700; y++) {
        for (let x = 0; x < 720; x += 2) {
          const i = (y * 720 + x) * 4;
          const r = d[i], gg = d[i + 1], b = d[i + 2];
          if (r > 225 && gg > 195 && b < 130) {          // 노랑 자막(#FFE135)
            if (y < minY) minY = y;
            if (y > maxY) maxY = y;
          }
        }
      }
      return { minY, maxY };
    }""")
    log('3D 노랑 자막이 상단 150~320px 안(얼굴 아래 아님)', ys['minY'] >= 140 and ys['minY'] <= 260 and ys['maxY'] <= 330,
        json.dumps(ys))
    log('3D 자막이 예전 26%(333px) 아래로 내려가지 않는다', ys['maxY'] < 333, json.dumps(ys))
    page.locator('#cv').screenshot(path=OUT + '/04_3d_caption_top.png')
    page.screenshot(path=OUT + '/05_3d_caption_page.png')

    # ── ⑥ 멀티 클립 저장 ──
    page.evaluate("""() => {
      document.getElementById('channel').value = '공통';
      document.getElementById('capStyle').value = 'auto';
      applyChannel();
      setMode('video', document.querySelectorAll('#modeSeg button')[0]);
      videoClips.forEach(c => { c.end = Math.min(c.start + 1.5, c.dur); });   // 짧게(약 4.5초) 녹화
      updateMultiUI();
    }""")
    page.wait_for_timeout(300)
    before = page.evaluate("() => ({ total: multiTotal(), n: videoClips.length })")
    try:
        with page.expect_download(timeout=90000) as dl:
            page.click('#recBtn')
        d = dl.value
        path = d.path()
        size = os.path.getsize(path) if path else 0
        log('멀티 클립 저장 — 파일 생성', size > 10000,
            '%s · %.1f초 · %d클립 · %d bytes' % (d.suggested_filename, before['total'], before['n'], size))
        os.replace(path, os.path.join(OUT, '06_export_' + d.suggested_filename)) if path else None
    except Exception as e:
        log('멀티 클립 저장 — 파일 생성', False, 'export 실패: %s' % e)

    rec = page.evaluate("() => document.getElementById('recStatus').textContent")
    log('저장 상태줄 안내', '저장 완료' in rec, rec)
    page.screenshot(path=OUT + '/07_after_export.png')

    # ── 콘솔 오류 ──
    real_errs = [e for e in errors if 'favicon' not in e and 'Generative' not in e]
    log('콘솔/페이지 오류 없음', len(real_errs) == 0, real_errs[:4])

    browser.close()

fails = [r for r in report if not r[1]]
print('\n=== 요약: %d/%d PASS ===' % (len(report) - len(fails), len(report)))
for n, ok, det in fails:
    print('FAIL', n, det)
sys.exit(0 if not fails else 1)
