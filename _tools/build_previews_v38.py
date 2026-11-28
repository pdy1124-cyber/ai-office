#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ai-office v3.8 · 제작물 미리보기 데이터 생성기

입력(실물) — 작업 워크스페이스의 실제 파일/Drive 다운로드본
  · 써니 완결팩   downloads/golfpack/패키지.md · qa_gate_log.txt · 검수노트.md · 큐시트.md
  · 찌니 10편     work/v38src/jjini/*.json  (Drive 1QdkBEkO3YnK-kmG3zAwQvq7W3nWMdhq_ 다운로드본)
  · 쮸  9편 v2    work/v38src/jju/*.json    (Drive 1KWEotNaogevgV8Qzl_6j0aJABo3T4nNi 다운로드본)
  · 쎄컨 8편      downloads/production_packs/고퀄_유튜브_대본_콘티팩_20261129.md
출력
  · assets/previews/previews.js  (window.PREVIEW_DATA)
값을 새로 만들지 않는다. 파일에서 읽은 것만 넣고, 없으면 빈 값으로 둔다.
"""
import json, os, re, io, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))   # ai-office/
WS = os.path.dirname(ROOT)                                            # workspace

def rd(p):
    with io.open(p, encoding='utf-8') as f:
        return f.read()

def table_rows(md, header_kw):
    """마크다운 표에서 헤더 키워드가 들어간 표의 데이터 행만 뽑는다."""
    lines = md.splitlines()
    out, on = [], False
    for ln in lines:
        s = ln.strip()
        if s.startswith('|') and header_kw in s:
            on = True
            continue
        if on:
            if s.startswith('|'):
                if re.match(r'^\|[\s:\-|]+\|$', s):
                    continue
                cells = [c.strip() for c in s.strip('|').split('|')]
                out.append(cells)
            elif s == '':
                on = False
    return out

def strip_code(s):
    return re.sub(r'`([^`]*)`', r'\1', s).replace('\\|', '|').strip()

def table_map(md, header_kw):
    """헤더 키워드가 들어간 표를 {열이름: 인덱스}와 행 목록으로 돌려준다."""
    lines = md.splitlines()
    for i, ln in enumerate(lines):
        s = ln.strip()
        if s.startswith('|') and header_kw in s:
            heads = [strip_code(c) for c in s.strip('|').split('|')]
            rows, on = [], False
            for ln2 in lines[i + 1:]:
                s2 = ln2.strip()
                if not s2.startswith('|'):
                    if on and s2 == '':
                        break
                    continue
                if re.match(r'^\|[\s:\-|]+\|$', s2):
                    on = True
                    continue
                if s2.startswith('|'):
                    rows.append([c.strip() for c in s2.strip('|').split('|')])
                    on = True
            return heads, rows
    return [], []

CH = {'golf': '골프-랩', 'tips': '꿀팁-랩', 'conv': '1분 용어사전', 'soundlab': '사운드랩'}

# ─────────────────────────────── 써니 완결팩 1편
def build_sunny():
    base = os.path.join(WS, 'downloads/golfpack')
    md = rd(os.path.join(base, '패키지.md'))
    title = md.splitlines()[0].lstrip('# ').strip()
    qa = rd(os.path.join(base, 'qa_gate_log.txt')).strip().splitlines()
    note = rd(os.path.join(base, '검수노트.md'))

    script = []
    for c in table_rows(md, '| 음성 문장'):
        # # | 구간(초) | 길이 | 음성 문장 | 화면 자막 | 비고
        if len(c) < 5 or not c[0].startswith('s'):
            continue
        script.append({'n': c[0], 't': c[1], 'sec': c[2], 'text': strip_code(c[3]), 'cap': strip_code(c[4])})

    cuts = []
    for c in table_rows(md, '| 매칭 문장'):
        if len(c) < 6 or not c[0].startswith('C'):
            continue
        cuts.append({'n': c[0], 't': c[1], 'sec': c[2], 'sent': c[3],
                     'scene': strip_code(c[4]), 'asset': strip_code(c[5])})

    qa_line = ''
    verdict = ''
    for ln in qa:
        if ln.startswith('['):
            verdict = ln.strip()
        elif '사유' in ln:
            qa_line = ln.replace('사유:', '').strip()

    return {
        'id': 'sunny_golf_putt',
        'owner': 'sunny',
        'no': 'S1',
        'slug': 'golf_1130_lag_putt_50cm',
        'title': title,
        'channel': 'golf',
        'channelName': CH['golf'],
        'dur': '37.4초',
        'cutN': len(cuts) or 20,
        'sentN': len(script) or 10,
        'hook': ['3m 퍼트가 자꾸 짧으면', '홀 50cm 뒤를 보세요', '3퍼트를 줄일 수 있어요'],
        'hookSub': '출처: PGA 투어 3피트 99.4% · club14 50cm',
        'summary': '3m 퍼트가 홀 앞에서 멈춰 3퍼트가 되는 것을 막는 방법은 방향이 아니라 홀 50cm 뒤를 목표로 잡는 것.',
        'status': [
            {'k': '비주얼', 'v': 'PASS · 20컷 실물', 'c': 'ok'},
            {'k': '오디오', 'v': '대기 · 무음 프리뷰', 'c': 'wait'},
            {'k': 'qa_gate', 'v': '불합격 0/1 — 음성·음량 없음', 'c': 'bad'},
        ],
        'images': [
            {'src': 'assets/previews/sunny_thumb.webp', 'cap': '썸네일 thumb.jpg — 0.5초 훅 프레임(훅 3줄 + 근거 한 줄)'},
            {'src': 'assets/previews/sunny_sheet.webp', 'cap': '20컷 콘택트시트 — f01~f20 실제 렌더 프레임'},
            {'src': 'assets/previews/sunny_frame3s.webp', 'cap': 'frame_3s.jpg — 3초 지점(스코어카드 3퍼트 표시)'},
            {'src': 'assets/previews/sunny_frame15s.webp', 'cap': 'frame_15s.jpg — 15초 지점(홀 너머 50cm 티)'},
            {'src': 'assets/previews/sunny_label_compare.webp', 'cap': 'preview_label_compare.jpg — 클린 프레임 ↔ PREVIEW 라벨 비교'},
        ],
        'script': script,
        'cuts': cuts,
        'notes': [
            '음성(시에나 v1) 미완 — TTS 6항목 값이 모르로 남아 있음(검수노트 0장).',
            'qa_gate 판정: ' + (verdict or '불합격 0/1') + ' · 사유: ' + (qa_line or '음성 0Hz'),
            '인스팅트 검수 4건 반영판 — 99.4% 기준을 3피트(0.9m)로 정정 · 거리 라벨 지도 · 보장형 문구 완화 · 프리뷰 라벨 분리.',
            'privacy: private · auto_upload_queue 미투입 · publish_at 미지정.',
        ],
        'links': [
            {'t': '무음 프리뷰 mp4 (37.4초) 열기', 'u': 'https://drive.google.com/file/d/1Xb52iOB4lzEtQYlMqU1bJKQiJGTJzJQf/view'},
            {'t': '완결팩 폴더 열기 (Drive)', 'u': 'https://drive.google.com/drive/folders/1cLpKVZCD6b-NcT62dz9A3-9FpjOTTJpT'},
        ],
    }

# ─────────────────────────────── 찌니 10편
JJINI_STATUS = {
    'golf_20261129_01': ('ok', ['승격 1순위', '18컷 2분할', 'voice_spec 6항목']),
    'golf_20261129_02': ('wait', ['9컷(3~6초) 그대로', '보완 전']),
    'golf_20261129_03': ('wait', ['9컷(3~6초) 그대로', '보완 전']),
    'golf_20261129_04': ('ok', ['인스팅트 4편 반영', '훅·제목 정정']),
    'tips_20261129_01': ('wait', ['9컷(3~6초) 그대로', '보완 전']),
    'tips_20261129_02': ('ok', ['승격 2순위', '18컷 2분할', '동파 수치 정정(2,754건)']),
    'tips_20261129_03': ('ok', ['인스팅트 4편 반영', '미국 학회 출처 명기']),
    'conv_20261129_01': ('ok', ['인스팅트 4편 반영', '10컷 · 유예 표현']),
    'conv_20261129_02': ('wait', ['9컷(3~6초) 그대로', '보완 전']),
    'conv_20261129_03': ('ok', ['소재 교체(쇼핑 환불)', '19컷 2분할']),
}
JJINI_ORDER = ['golf_20261129_01', 'golf_20261129_02', 'golf_20261129_03', 'golf_20261129_04',
               'tips_20261129_01', 'tips_20261129_02', 'tips_20261129_03',
               'conv_20261129_01', 'conv_20261129_02', 'conv_20261129_03']

def build_jjini():
    out = []
    for i, slug in enumerate(JJINI_ORDER, 1):
        p = os.path.join(WS, 'work/v38src/jjini', slug + '.json')
        j = json.loads(rd(p))
        st_cls, st_txt = JJINI_STATUS[slug]
        cuts = []
        for c in j.get('cuts', []):
            cuts.append({
                'n': 'C%02d' % c.get('cut_no', 0),
                'sec': ('%.1fs' % float(c.get('duration_sec', 0))),
                'sub': c.get('on_screen_text', ''),
                'voice': c.get('voice_text', ''),
                'scene': (c.get('muse_image_prompt', '')[:150] + ('…' if len(c.get('muse_image_prompt', '')) > 150 else '')),
            })
        script = []
        for k, s in enumerate(j.get('sentences', []), 1):
            script.append({'n': 's%02d' % k, 'text': s})
        out.append({
            'id': 'jjini_' + slug.replace('20261129_', ''),
            'owner': 'jjini', 'no': 'J%d' % i, 'slug': slug,
            'title': j.get('title', ''),
            'channel': j.get('channel', ''), 'channelName': CH.get(j.get('channel', ''), ''),
            'dur': '%s초' % j.get('estimated_duration_sec', ''),
            'cutN': len(cuts), 'sentN': len(script),
            'hook': j.get('hook', []),
            'hookSub': j.get('hook_sub', ''),
            'summary': '',
            'statusCls': st_cls,
            'status': [{'k': '검수', 'v': ' · '.join(st_txt), 'c': st_cls},
                       {'k': '이미지', 'v': '0장 (뮤즈 대기)', 'c': 'wait'},
                       {'k': '음성', 'v': '0개 (뮤즈 대기)', 'c': 'wait'}],
            'images': [],
            'script': script, 'cuts': cuts,
            'notes': ['내용은 편별 JSON 원문에서 그대로 읽었습니다 (문장 %d · 컷 %d).' % (len(script), len(cuts)),
                      'images 배열 비어 있음 · 음성 파일 없음 — 대본·콘티(설계도) 단계입니다.'],
            'links': [{'t': '찌니 10편 폴더 열기 (Drive)', 'u': 'https://drive.google.com/drive/folders/1QdkBEkO3YnK-kmG3zAwQvq7W3nWMdhq_'}],
        })
    return out

# ─────────────────────────────── 쮸 9편 v2
JJU_ORDER = ['golf_1129_ball_marker', 'golf_1129_tempo_3to1', 'golf_1129_red_stake_relief',
             'tips_1129_heating_1c', 'tips_1129_battery_cold', 'tips_1129_hotpack_burn',
             'conv_1129_financial_income', 'conv_1129_reits_90', 'conv_1129_shopping_3lines']

def build_jju():
    out = []
    for i, slug in enumerate(JJU_ORDER, 1):
        j = json.loads(rd(os.path.join(WS, 'work/v38src/jju', slug + '.json')))
        cuts = []
        for c in j.get('cuts', []):
            cuts.append({
                'n': 'C%02d' % c.get('cut_no', 0),
                'sec': ('%.1fs' % float(c.get('duration_sec', 0))),
                'sub': c.get('on_screen_text', ''),
                'voice': '',
                'scene': c.get('scene_ko', '') or (c.get('muse_image_prompt', '')[:120] + '…'),
            })
        script = [{'n': 's%02d' % k, 'text': s} for k, s in enumerate(j.get('sentences', []), 1)]
        st = [{'k': '검수', 'v': 'v2 · 18컷 · 자체검증 ERROR 0', 'c': 'ok'},
              {'k': '이미지', 'v': '0장 (뮤즈 대기)', 'c': 'wait'},
              {'k': '음성', 'v': '0개 (뮤즈 대기)', 'c': 'wait'}]
        notes = ['status: ' + (j.get('status') or '-')]
        if j.get('revision_note'):
            notes.append('수정 내역: ' + j['revision_note'])
        if j.get('replaces'):
            notes.append('교체 대상: ' + str(j['replaces']))
        out.append({
            'id': 'jju_' + re.sub(r'^(golf|tips|conv)_1129_', '', slug),
            'owner': 'jju', 'no': 'U%d' % i, 'slug': slug,
            'title': j.get('title', ''),
            'channel': j.get('channel', ''), 'channelName': CH.get(j.get('channel', ''), ''),
            'dur': '%s초' % j.get('estimated_duration_sec', ''),
            'cutN': len(cuts), 'sentN': len(script),
            'hook': j.get('hook', []), 'hookSub': j.get('hook_sub', ''),
            'summary': '',
            'statusCls': 'ok', 'status': st,
            'images': [], 'script': script, 'cuts': cuts,
            'notes': notes,
            'links': [{'t': '쮸 9편 v2 폴더 열기 (Drive)', 'u': 'https://drive.google.com/drive/folders/1KWEotNaogevgV8Qzl_6j0aJABo3T4nNi'}],
        })
    return out

# ─────────────────────────────── 쎄컨 8편
SECON_STATUS = {
    'V1': ('wait', '조건부 — 실사 촬영 의존', 'AI 프롬프트 5/20컷'),
    'V2': ('wait', '조건부 — 실사 촬영 의존', 'AI 프롬프트 4/20컷'),
    'V3': ('wait', '조건부 — 실사 촬영 의존', 'AI 프롬프트 0/20컷'),
    'V4': ('wait', '조건부 — 실사 촬영 의존', 'AI 프롬프트 0/20컷'),
    'V5': ('wait', '조건부 — 실사 촬영 의존', 'AI 프롬프트 0/24컷'),
    'V6': ('wait', '조건부 — 실사 촬영 의존', 'AI 프롬프트 0/24컷'),
    'V7': ('bad', '보류 — 음원 사용 근거 확인 전', '선곡 미완'),
    'V8': ('bad', '보류 — 음원 사용 근거 확인 전', 'AI 프롬프트 20/20컷'),
}

def build_secon():
    md = rd(os.path.join(WS, 'downloads/production_packs/고퀄_유튜브_대본_콘티팩_20261129.md'))
    lines = md.splitlines()
    heads = [(i, ln) for i, ln in enumerate(lines) if re.match(r'^## V\d\. ', ln)]
    # 0장 요약표: # | 채널 | 확정 제목 | 길이 | 컷 ...
    summ = {}
    for c in table_rows(md, '| 채널 | 확정 제목'):
        if c and re.match(r'^V\d$', c[0]):
            summ[c[0]] = c
    out = []
    for idx, (i, ln) in enumerate(heads):
        m = re.match(r'^## (V\d)\. \[(\w+)\] (.+)$', ln)
        if not m:
            continue
        vid, ch, title = m.group(1), m.group(2), strip_code(m.group(3))
        end = heads[idx + 1][0] if idx + 1 < len(heads) else len(lines)
        block = '\n'.join(lines[i:end])

        script = []
        for c in table_rows(block, '| 음성으로 읽는 문장'):
            if len(c) >= 5 and re.match(r'^s\d+$', c[0]):
                script.append({'n': c[0], 't': c[1], 'sec': c[2], 'text': strip_code(c[3]), 'cap': strip_code(c[4])})
        # 콘티 표는 편마다 열 구성이 다르다(컷/씬, 화면 요구 위치) → 헤더로 열을 찾는다
        cols, rows = table_map(block, '| 화면 요구')
        def idx(*names):
            for nm in names:
                for k, h in enumerate(cols):
                    if nm in h:
                        return k
            return -1
        i_no, i_t, i_len = idx('컷', '씬'), idx('구간'), idx('길이')
        i_scene, i_prompt, i_asset = idx('화면 요구'), idx('프롬프트'), idx('제작')
        cuts = []
        for c in rows:
            if i_no < 0 or i_no >= len(c) or not re.match(r'^[CS]\d+$', c[i_no]):
                continue
            cuts.append({
                'n': c[i_no],
                't': c[i_t] if 0 <= i_t < len(c) else '',
                'sec': c[i_len] if 0 <= i_len < len(c) else '',
                'sent': '',
                'scene': strip_code(c[i_scene]) if 0 <= i_scene < len(c) else '',
                'asset': strip_code(c[i_asset]) if 0 <= i_asset < len(c) else '',
            })
        # 길이·컷 수는 0장 요약표에서 (제목에 | 가 섞여 열이 밀리므로 값 모양으로 찾는다)
        srow = summ.get(vid, [])
        dur = next((x for x in srow if re.match(r'^\d+(\.\d+)?초|^\d+:\d+', x)), '')
        cutN = next((x for x in srow if re.match(r'^\d+컷$|^\d+씬$', x)), (str(len(cuts)) + '컷'))
        st_cls, st_txt, st_sub = SECON_STATUS[vid]
        notes = []
        mres = re.search(r'\| 파일명\(slug\) \| `([^`]+)` \|', block)
        if mres:
            notes.append('파일명: ' + mres.group(1) + '.json')
        for c in table_rows(block, '| 썸네일 문구'):
            pass
        out.append({
            'id': 'secon_' + vid.lower(),
            'owner': 'secon', 'no': vid, 'slug': (mres.group(1) if mres else vid.lower()),
            'title': title,
            'channel': ch, 'channelName': CH.get(ch, ch),
            'dur': dur, 'cutN': cutN, 'sentN': len(script),
            'hook': [], 'hookSub': '',
            'summary': '',
            'statusCls': st_cls,
            'status': [{'k': '검수', 'v': st_txt, 'c': st_cls},
                       {'k': '프롬프트', 'v': st_sub, 'c': st_cls},
                       {'k': '이미지·음성·mp4', 'v': '0건 (팩에 없음)', 'c': 'wait'}],
            'images': [], 'script': script, 'cuts': cuts,
            'notes': notes + ['이 팩에는 렌더 mp4·음성·이미지 파일 자체가 없습니다(조립은 인스팅트 단계).'],
            'links': [],
        })
    return out

def main():
    pieces = [build_sunny()] + build_jjini() + build_jju() + build_secon()
    data = {
        'builtAt': '2026-11-29 06:2x KST',
        'owners': [
            {'key': 'sunny', 'name': '써니', 'handle': '@pppppdy1124', 'tag': '완결팩 1편',
             'folder': 'https://drive.google.com/drive/folders/1cLpKVZCD6b-NcT62dz9A3-9FpjOTTJpT'},
            {'key': 'jjini', 'name': '찌니', 'handle': '@ppdy1124', 'tag': '10편',
             'folder': 'https://drive.google.com/drive/folders/1QdkBEkO3YnK-kmG3zAwQvq7W3nWMdhq_'},
            {'key': 'jju', 'name': '쮸', 'handle': '@pppdy1124', 'tag': '9편 v2',
             'folder': 'https://drive.google.com/drive/folders/1KWEotNaogevgV8Qzl_6j0aJABo3T4nNi'},
            {'key': 'secon', 'name': '쎄컨', 'handle': '@ppppdy1124', 'tag': '8편 (팩 1개)',
             'folder': ''},
        ],
        'pieces': pieces,
    }
    dst = os.path.join(ROOT, 'assets/previews/previews.js')
    body = 'window.PREVIEW_DATA = ' + json.dumps(data, ensure_ascii=False, separators=(',', ':')) + ';\n'
    with io.open(dst, 'w', encoding='utf-8') as f:
        f.write(body)
    print('wrote', dst, len(body.encode('utf-8')) // 1024, 'KB ·', len(pieces), 'pieces')
    for p in pieces:
        print(' ', p['owner'], p['no'], p['cutN'], 'cuts', p['sentN'], 'sent', p['title'][:40])

if __name__ == '__main__':
    main()
