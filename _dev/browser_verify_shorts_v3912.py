"""v3.9.12 실브라우저 검증 (Playwright / Android Chrome 에뮬레이션) — 사진 모드 동선 재배치
① 사진 목록은 썸네일·순서·빼기만, ✨ AI 분석 버튼 → 그 아래 STEP 2(Flow 일괄 바·컷 카드) 순서인지
② AI 분석 전 클릭하면 복사·Flow 새 탭이 모두 막히고 안내만 뜨는지(코인 보호)
③ 컷 프롬프트를 직접 고치면 그 컷만 바로 복사되는지
④ AI 분석 완료(실제 Gemini 응답은 route 스텁) 시 2번 탭으로 안 튕기고 STEP 2 로 스크롤 + 완료 토스트
⑤ 분석 후 복사·Flow 새 탭 정상 · 콘솔 에러 0건
사용: python3 _dev/browser_verify_shorts_v3912.py https://pdy1124-cyber.github.io/ai-office/shorts.html
"""
import json
import os
import sys
from PIL import Image, ImageDraw
from playwright.sync_api import sync_playwright

BASE = sys.argv[1] if len(sys.argv) > 1 else 'https://pdy1124-cyber.github.io/ai-office/shorts.html'
SHOTS = '_dev/_verify_photos'
OUT = '_dev/_verify_v3912'
os.makedirs(SHOTS, exist_ok=True)
os.makedirs(OUT, exist_ok=True)

paths = []
for i in range(1, 7):
    p = os.path.join(SHOTS, f'photo{i}.jpg')
    if not os.path.exists(p):
        img = Image.new('RGB', (540, 960), (20 * i, 60 + 7 * i, 120 - 5 * i))
        d = ImageDraw.Draw(img)
        d.rectangle([40, 40, 500, 920], outline=(255, 225, 53), width=6)
        d.text((60, 80), f'CUT {i}', fill=(255, 255, 255))
        img.save(p, quality=88)
    paths.append(os.path.abspath(p))

results = []


def log(name, ok, detail=''):
    results.append((name, ok, detail))
    print(('PASS ' if ok else 'FAIL ') + name + ((' :: ' + str(detail)) if detail else ''))


def norm(s):
    return (s or '').replace('\r\n', '\n').strip()


AI_PAYLOAD = {
    "clip_start": 0, "clip_end": 16, "badge": "GOLF SWING", "hook_type": "질문형",
    "hook1": "그립, 그렇게 [잡으면]", "hook2": "공이 [오른쪽]으로 갑니다",
    "twist_at": 9, "twist": "그런데", "twist_line": "두 손 V자를 같은 방향으로 맞춥니다",
    "speaker": "골프 스윙 포인트", "source": "출처 · 테스트", "closing": "오른쪽 미스는 그립입니다",
    "pinned_comment": "지금 그립, V자는 어디를 보고 있나요?",
    "cuts": [
        {"prompt_en": "Handheld photorealistic 4-second shot of a golfer gripping a club, slow push-in, morning light, 9:16, no text"},
        {"prompt_en": "Handheld photorealistic 4-second shot of hands adjusting grip V, gentle pan right, natural motion, 9:16, no text"},
        {"prompt_en": "Handheld photorealistic 4-second shot of a golf ball on the tee, slow tilt down, soft parallax, 9:16, no text"},
        {"prompt_en": "Handheld photorealistic 4-second shot of a swing follow-through, subtle pull-back, 9:16, no text"},
        {"prompt_en": "Handheld photorealistic 4-second shot of a golf glove detail, slow push-in, 9:16, no text"},
        {"prompt_en": "Handheld photorealistic 4-second shot of a bag on the grass, gentle pan left, 9:16, no text"},
    ],
    "captions": [
        {"start": 0, "end": 4, "lines": ["그립, 그렇게 잡으면", "공이 오른쪽으로 갑니다"]},
        {"start": 4, "end": 8, "lines": ["다들 V자를", "반대로 맞춥니다"]},
        {"start": 8, "end": 12, "lines": ["그런데", "프로는 달라요"]},
        {"start": 12, "end": 16, "lines": ["V자를 같은 방향으로", "맞추면 됩니다"]},
    ],
}

with sync_playwright() as pw:
    browser = pw.chromium.launch()
    ctx = browser.new_context(
        viewport={'width': 412, 'height': 915},
        device_scale_factor=2.0,
        is_mobile=True,
        has_touch=True,
        user_agent=('Mozilla/5.0 (Linux; Android 14; SM-S918N) AppleWebKit/537.36 (KHTML, like Gecko) '
                    'Chrome/126.0.0.0 Mobile Safari/537.36'),
    )
    origin = BASE.split('/shorts.html')[0]
    try:
        ctx.grant_permissions(['clipboard-read', 'clipboard-write'], origin=origin)
    except Exception as e:
        print('grant_permissions warning:', e)

    page = ctx.new_page()
    console_errors, page_errors = [], []
    page.on('console', lambda m: console_errors.append(m.text) if m.type == 'error' else None)
    page.on('pageerror', lambda e: page_errors.append(str(e)))

    # Gemini 호출은 route 스텁 (실제 키 없이 완료 동선만 검증)
    def fake_gemini(route):
        body = json.dumps({"candidates": [{"content": {"parts": [{"text": json.dumps(AI_PAYLOAD, ensure_ascii=False)}]}}]})
        route.fulfill(status=200, content_type='application/json', body=body)

    page.route('**generativelanguage.googleapis.com/**', fake_gemini)
    page.add_init_script("localStorage.setItem('pickle_gemini_api_key','TEST-KEY-v3912');")

    page.goto(BASE, wait_until='load')
    page.wait_for_timeout(700)
    log('페이지 로드 · 콘솔/페이지 에러 0', not console_errors and not page_errors,
        json.dumps({'console': console_errors[:3], 'pageerror': page_errors[:3]}, ensure_ascii=False))

    # ── 사진 모드 + 6장 ──
    page.click('button:has-text("🖼️ 사진 여러 장")')
    page.wait_for_timeout(200)
    log('AI 버튼 라벨 — 사진 모드용', page.text_content('#aiBtn').strip() == '✨ AI로 Flow 프롬프트 · 훅 자동 생성',
        page.text_content('#aiBtn').strip())
    page.set_input_files('#photoInput', paths)
    page.wait_for_selector('#photoCuts .cut', timeout=15000)
    page.wait_for_timeout(800)

    n_thumb = page.eval_on_selector_all('#photoThumbs .pt', 'els => els.length')
    n_cut = page.eval_on_selector_all('#photoCuts .cut', 'els => els.length')
    n_ta = page.eval_on_selector_all('#photoCuts textarea.prompt', 'els => els.length')
    n_thumb_ta = page.eval_on_selector_all('#photoThumbs textarea, #photoBlock .flowbar', 'els => els.length')
    log('썸네일 바 6개 (프롬프트 칸·Flow 바 없음)', n_thumb == 6 and n_thumb_ta == 0, f'thumbs={n_thumb} extra={n_thumb_ta}')
    log('컷 카드 6개 · 프롬프트 칸 6개', n_cut == 6 and n_ta == 6, f'cuts={n_cut} ta={n_ta}')

    # ── ① DOM 순서: AI 버튼 → STEP 2 ──
    geo = page.evaluate('''() => {
        const r = id => { const e = document.getElementById(id); if (!e) return null; const b = e.getBoundingClientRect(); return [Math.round(b.top + window.scrollY), Math.round(b.height)]; };
        return { ai: r('aiBtn'), status: r('aiStatus'), area: r('photoFlowArea'), bar: r('copyAllFlowBtn'), cuts: r('photoCuts'), thumbs: r('photoThumbs') };
    }''')
    log('① 썸네일(AI 버튼 위) → AI 버튼 → STEP 2(아래) 순서',
        geo['thumbs'][0] < geo['ai'][0] < geo['area'][0] < geo['bar'][0] < geo['cuts'][0], json.dumps(geo))
    inside = page.evaluate('''() => { const a = document.getElementById('photoFlowArea');
        return { bar: a.contains(document.getElementById('copyAllFlowBtn')), cuts: a.contains(document.getElementById('photoCuts')),
                 reveal: a.contains(document.getElementById('promptRevealBtn')), drop: a.contains(document.getElementById('batchDrop')) }; }''')
    log('① Flow 일괄 바·컷 카드·펼치기·드롭존이 모두 STEP 2 안', all(inside.values()), json.dumps(inside))

    page.screenshot(path=os.path.join(OUT, '01_photo_uploaded_top.png'))
    page.eval_on_selector('#photoFlowArea', 'el => el.scrollIntoView({block:"start"})')
    page.wait_for_timeout(400)
    page.screenshot(path=os.path.join(OUT, '02_step2_locked.png'))
    log('① STEP 2 잠금 안내문', '님' not in (page.text_content('#flowGateHint') or '') and
        '🔒' in (page.text_content('#flowGateHint') or ''), (page.text_content('#flowGateHint') or '')[:40])
    locked_attr = page.get_attribute('#copyAllFlowBtn', 'aria-disabled')
    log('① 잠금 표시(aria-disabled=true · locked 클래스)',
        locked_attr == 'true' and 'locked' in (page.get_attribute('#copyAllFlowBtn', 'class') or ''), locked_attr)

    # ── ② 분석 전 차단 ──
    page.evaluate('navigator.clipboard.writeText("__before__")')
    before_pages = len(ctx.pages)
    page.click('#copyAllBtn')
    page.wait_for_timeout(500)
    clip = norm(page.evaluate('navigator.clipboard.readText()'))
    log('② 분석 전 [📋 전체 복사] — 클립보드 그대로', clip == '__before__', clip[:60])
    toast = page.text_content('#toast') or ''
    status = page.text_content('#aiStatus') or ''
    log('② 안내 토스트·상태줄', '먼저 위에서' in toast and 'Flow는 열리지 않았습니다' in status,
        toast.strip()[:60] + ' | ' + status.strip()[:60])
    page.screenshot(path=os.path.join(OUT, '03_blocked_toast.png'))

    opened = True
    try:
        with ctx.expect_page(timeout=3500) as pi:
            page.click('#copyAllFlowBtn')
        pi.value.close()
    except Exception:
        opened = False
    page.wait_for_timeout(300)
    clip2 = norm(page.evaluate('navigator.clipboard.readText()'))
    log('② 분석 전 [🎬 전체 복사 & Flow 열기] — 새 탭 0개 · 클립보드 그대로',
        (not opened) and len(ctx.pages) == before_pages and clip2 == '__before__',
        f'opened={opened} pages={len(ctx.pages)}')

    opened2 = True
    try:
        with ctx.expect_page(timeout=3000) as p2:
            page.click('#photoCuts .cut:nth-child(3) a:has-text("🎬 복사 & Flow 열기")')
        p2.value.close()
    except Exception:
        opened2 = False
    page.wait_for_timeout(300)
    clip3 = norm(page.evaluate('navigator.clipboard.readText()'))
    log('② 분석 전 컷별 [🎬 복사 & Flow 열기] — 새 탭 0개 · 클립보드 그대로',
        (not opened2) and clip3 == '__before__', f'opened={opened2}')

    # ── ③ 직접 수정한 컷만 복사 허용 ──
    page.fill('#photoCuts .cut:nth-child(2) textarea.prompt', 'my own hand written flow prompt')
    page.wait_for_timeout(200)
    page.evaluate('navigator.clipboard.writeText("__before__")')
    opened3 = True
    try:
        with ctx.expect_page(timeout=6000) as p3:
            page.click('#photoCuts .cut:nth-child(2) a:has-text("🎬 복사 & Flow 열기")')
        p3.value.close()
    except Exception:
        opened3 = False
    page.wait_for_timeout(400)
    clip4 = norm(page.evaluate('navigator.clipboard.readText()'))
    log('③ 직접 고친 2컷은 복사·Flow 열림', opened3 and clip4 == 'my own hand written flow prompt',
        f'opened={opened3} clip={clip4[:50]}')
    # 잠금 상태로 되돌리기 (직접 수정 흔적 제거 → 다시 분석 전 상태로)
    page.evaluate('''() => { photos.forEach(p => p.edited = false); renderPhotos(); }''')
    page.wait_for_timeout(200)
    log('③ 수정 흔적 제거 후 다시 잠금', page.get_attribute('#copyAllBtn', 'aria-disabled') == 'true')

    # ── ④ 실제 AI 분석 (Gemini route 스텁) ──
    y_before = page.evaluate('window.scrollY')
    page.click('#aiBtn')
    page.wait_for_function('''() => (document.getElementById('toast').textContent || '').indexOf('프롬프트·훅 생성 완료') >= 0''', timeout=40000)
    page.wait_for_timeout(1200)
    toast2 = page.text_content('#toast') or ''
    tabs = page.eval_on_selector_all('.tab', 'els => els.map(e => e.className)')
    log('④ 분석 완료 토스트', '✅ 프롬프트·훅 생성 완료!' in toast2 and '[2. 미리보기·저장]' in toast2, toast2.strip()[:100])
    log('④ 2번 탭으로 튕기지 않음 (1번 탭 유지)', 'on' in tabs[0] and 'on' not in tabs[1], json.dumps(tabs))
    pos = page.evaluate('''() => { const a = document.getElementById('photoFlowArea').getBoundingClientRect();
        return { areaTop: Math.round(a.top), scrollY: Math.round(window.scrollY) }; }''')
    log('④ STEP 2 로 스크롤됨 (STEP 2 가 화면 위쪽)', abs(pos['areaTop']) < 220, json.dumps(pos) + f' before={y_before}')
    page.screenshot(path=os.path.join(OUT, '04_after_analysis_step2.png'))
    prompts = page.eval_on_selector_all('#photoCuts textarea.prompt', 'els => els.map(e => e.value)')
    log('④ AI가 채운 컷별 프롬프트 6개', len(prompts) == 6 and prompts[0].startswith('Handheld photorealistic'), prompts[0][:60])
    log('④ 잠금 해제 표시', page.get_attribute('#copyAllBtn', 'aria-disabled') == 'false' and
        '✅ AI 분석 완료' in (page.text_content('#flowGateHint') or ''))
    info = page.text_content('#photoInfo') or ''
    log('④ 사진 정보줄에 AI 분석 완료 표시', 'AI 분석 완료' in info, info.strip()[:80])

    # ── ⑤ 분석 후 복사·Flow 새 탭 ──
    expected = page.evaluate('allCutPromptsText()')
    page.evaluate('navigator.clipboard.writeText("__before__")')
    page.click('#copyAllBtn')
    page.wait_for_timeout(600)
    clip5 = norm(page.evaluate('navigator.clipboard.readText()'))
    log('⑤ 분석 후 [📋 전체 복사] — 클립보드 1~6컷', clip5 == norm(expected) and all(f'[컷 {i}]' in clip5 for i in range(1, 7)),
        f'len={len(clip5)}/{len(norm(expected))}')
    popup_url = ''
    try:
        with ctx.expect_page(timeout=8000) as p5:
            page.click('#copyAllFlowBtn')
        pg = p5.value
        pg.wait_for_load_state('domcontentloaded', timeout=15000)
        popup_url = pg.url
        pg.close()
        op = True
    except Exception as e:
        op = False
        popup_url = 'popup 실패: ' + str(e)[:100]
    page.bring_to_front()
    page.wait_for_timeout(400)
    clip6 = norm(page.evaluate('navigator.clipboard.readText()'))
    log('⑤ 분석 후 [🎬 전체 복사 & Flow 열기] — Flow 새 탭 + 클립보드 유지',
        op and 'flow.google.com' in (popup_url or '') and clip6 == norm(expected), popup_url)

    # ── 썸네일 클릭 → 그 컷으로 이동 ──
    page.evaluate('window.scrollTo(0,0)')
    page.wait_for_timeout(200)
    page.click('#photoThumbs .pt:nth-child(3)')
    page.wait_for_timeout(700)
    cut_top = page.evaluate('''() => { const b = document.querySelectorAll('#photoCuts .cut')[2].getBoundingClientRect(); return Math.round(b.top); }''')
    log('썸네일 3번 클릭 → 3컷 카드가 화면에', -40 <= cut_top <= 400, f'cut3.top={cut_top}')
    page.screenshot(path=os.path.join(OUT, '05_thumb_jump.png'))

    log('전체 콘솔·페이지 에러 0', not console_errors and not page_errors,
        json.dumps({'console': console_errors[:3], 'pageerror': page_errors[:3]}, ensure_ascii=False))

    # ── index.html 도 확인 ──
    ip = ctx.new_page()
    ic, ie = [], []
    ip.on('console', lambda m: ic.append(m.text) if m.type == 'error' else None)
    ip.on('pageerror', lambda e: ie.append(str(e)))
    ip.goto(origin + '/index.html', wait_until='load')
    ip.wait_for_timeout(900)
    log('index.html v3.9.12 로드 · 에러 0', 'v3.9.12' in ip.title() and not ic and not ie,
        ip.title()[:70] + ' ' + json.dumps({'console': ic[:2], 'pageerror': ie[:2]}, ensure_ascii=False))
    ip.screenshot(path=os.path.join(OUT, '06_index_v3912.png'))
    ip.close()

    browser.close()

fail = [r for r in results if not r[1]]
print()
print(f'-- {len(results) - len(fail)} PASS / {len(fail)} FAIL')
sys.exit(0 if not fail else 1)
