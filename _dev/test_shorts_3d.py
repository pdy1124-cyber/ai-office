import re, sys
import quickjs

# 3D 공감·유형 프리셋 로컬 검증 (DOM·캔버스 스텁 + quickjs)
html = open(sys.argv[1] if len(sys.argv) > 1 else 'shorts.html', encoding='utf-8').read()
scripts = re.findall(r'<script[^>]*>(.*?)</script>', html, re.S)
assert len(scripts) == 1, len(scripts)
src = scripts[0]

stub = r'''
globalThis.__els = {};
globalThis.__log = [];
globalThis.__draw = [];
globalThis.print = function(x){ __log.push(String(x)); };
globalThis.__print = globalThis.print;

function __ctx() {
  const rec = function(op, a){ __draw.push({ op: op, a: a }); };
  return {
    font:'', fillStyle:'', strokeStyle:'', lineWidth:0, textAlign:'', textBaseline:'',
    globalAlpha:1, lineJoin:'', miterLimit:2,
    measureText(t){ return { width: String(t == null ? '' : t).length * 26 }; },
    save(){}, restore(){}, translate(){}, scale(){}, beginPath(){}, roundRect(){}, fill(){}, stroke(){},
    clip(){}, closePath(){}, arc(){}, moveTo(){}, lineTo(){}, rect(){}, setTransform(){}, clearRect(){},
    roundRect(x,y,w,h,r){ rec('roundRect',[x,y,w,h,this.fillStyle]); },
    createLinearGradient(){ return { addColorStop(){} }; },
    fillRect(x,y,w,h){ rec('fillRect',[x,y,w,h,this.fillStyle,this.globalAlpha]); },
    strokeRect(){},
    drawImage(){ const a = Array.prototype.slice.call(arguments); rec('drawImage', a.slice(1)); },
    fillText(t,x,y,mw){ rec('fillText',[String(t),x,y,mw,this.fillStyle,this.font,this.globalAlpha]); },
    strokeText(t,x,y,mw){ rec('strokeText',[String(t),x,y,mw,this.strokeStyle,this.lineWidth]); }
  };
}
function __mk(id){
  if (globalThis.__els[id]) return globalThis.__els[id];
  const el = {
    id, value:'', textContent:'', innerHTML:'', placeholder:'', disabled:false, style:{},
    _ctx: null,
    classList:{ add(){}, remove(){}, toggle(){}, contains(){ return false; } },
    addEventListener(){}, removeEventListener(){}, appendChild(){}, click(){},
    getContext(){ if (!this._ctx) this._ctx = __ctx(); return this._ctx; },
    toDataURL(){ return 'data:image/jpeg;base64,AAAA'; },
    width:720, height:1280,
    readyState:0, videoWidth:0, videoHeight:0, duration:NaN,
    currentTime:0, src:'', muted:true, loop:false, ended:false, paused:true,
    play(){ this.paused = false; return Promise.resolve(); }, pause(){ this.paused = true; },
    setAttribute(){}, select(){}, setSelectionRange(){},
    captureStream(){ return { getAudioTracks(){ return []; } }; }
  };
  globalThis.__els[id] = el; return el;
}
const __btn = () => ({ classList:{ add(){}, remove(){} } });
globalThis.document = {
  getElementById: __mk,
  querySelectorAll(){ return [__btn(), __btn(), __btn()]; },
  querySelector(){ return globalThis.__fakeQ || (globalThis.__fakeQ = { clientWidth: 640, style:{}, querySelector(){ return { style:{} }; } }); },
  createElement(tag){ return __mk('__tmp_' + tag + '_' + (__log.length++)); }
};
globalThis.window = globalThis;
globalThis.localStorage = { _d:{}, getItem(k){ return this._d[k] || null; }, setItem(k,v){ this._d[k]=String(v); }, removeItem(k){ delete this._d[k]; } };
globalThis.location = { protocol:'https:', href:'https://pdy1124-cyber.github.io/ai-office/shorts.html' };
globalThis.navigator = { clipboard:{ writeText(){ return Promise.resolve(); } } };
globalThis.alert = function(m){ __log.push('[alert] ' + m); };
globalThis.URL = { createObjectURL(){ return 'blob:test'; }, revokeObjectURL(){} };
globalThis.window.open = function(){ return null; };
document.execCommand = function(){ return true; };
globalThis.setTimeout = function(){ return 1; };
globalThis.clearTimeout = function(){};
globalThis.requestAnimationFrame = function(){ return 0; };
globalThis.cancelAnimationFrame = function(){};
globalThis.AbortController = function(){ this.signal = {}; this.abort = function(){}; };
globalThis.performance = { now(){ return 0; } };
globalThis.addEventListener = function(){};
globalThis.removeEventListener = function(){};
'''

tests = r'''
function T(name, fn){ try { fn(); print('PASS ' + name); } catch(e){ print('FAIL ' + name + ' :: ' + (e && e.message || e)); } }
function eq(a, b, msg){ if (a !== b) throw new Error((msg || '') + ' expected ' + b + ' got ' + a); }
function has(s, k, msg){ if (String(s).indexOf(k) < 0) throw new Error((msg || '누락') + ': ' + k); }
function no(s, k, msg){ if (String(s).indexOf(k) >= 0) throw new Error((msg || '있으면 안 됨') + ': ' + k); }
function photo(seed){
  photos.push({ img:{ naturalWidth:900, naturalHeight:1200 }, dir: seed%2?-1:1, dir2: seed%3===2?1:-1,
                url:'blob:p'+seed, promptEn: defaultCutPrompt(0), video:null });
}
function texts(){ return (__draw || []).filter(d => d.op === 'fillText').map(d => d.a); }
function strokes(){ return (__draw || []).filter(d => d.op === 'strokeText').map(d => d.a); }
function rects(){ return (__draw || []).filter(d => d.op === 'fillRect').map(d => d.a); }
function rrects(){ return (__draw || []).filter(d => d.op === 'roundRect').map(d => d.a); }
function imgs(){ return (__draw || []).filter(d => d.op === 'drawImage').map(d => d.a); }
function findText(sub){ return texts().filter(t => String(t[0]).indexOf(sub) >= 0); }

T('boot 무예외 · 기본은 기본 스타일', function(){
  eq(is3D(), false, 'boot is3D');
  eq(capStyleVal(), 'std', 'boot capStyle');
});

T('3D 프리셋 적용 — 채널·스타일·길이·기본 문구', function(){
  apply3DPreset();
  eq(document.getElementById('channel').value, '3D유형', 'channel');
  eq(document.getElementById('capStyle').value, '3d', 'capStyle');
  eq(is3D(), true, 'is3D');
  eq(mode, 'photo', 'mode');
  eq(document.getElementById('clipStart').value, 0, 'clipStart');
  eq(document.getElementById('clipEnd').value, '25.0', 'clipEnd');
  eq(document.getElementById('hook1').value, '골프카트 탈 때', 'hook1');
  eq(document.getElementById('hook2').value, '꼭 있는 유형 4가지 🚩', 'hook2');
  eq(document.getElementById('pinnedComment').value, '여러분 동반자는 몇 번? 댓글로 알려주세요!', 'pinned');
  const caps = JSON.parse(document.getElementById('captionsJson').value);
  eq(caps.length, 5, 'captions 수 = 제목 1 + 유형 4');
  eq(caps[0].lines.length, 2, '1컷 2줄');
  eq(caps[0].start, 0, '1컷 시작');
  eq(caps[4].end, 25, '5컷(마지막) 끝');
  has(caps[1].lines[0], '①', '2컷 ①');
  has(caps[2].lines[0], '②', '3컷 ②');
  has(caps[3].lines[0], '③', '4컷 ③');
  has(caps[4].lines[0], '④', '5컷 ④');
});

T('3D 비트시트 — 제목 훅 + ①②③ 유형', function(){
  photos = []; for (let i = 0; i < 4; i++) photo(i);
  renderBeats();
  const h = document.getElementById('beatSheet').innerHTML;
  has(h, '제목 훅', '비트시트');
  has(h, '① 유형', '비트시트');
  has(h, '③ 유형', '비트시트');
  has(h, '반전·단정 비트 없음', '비트시트 안내');
  no(h, '반전 2', '3D에는 반전 칩 없음');
});

T('3D 사진 4장 · 제목 1 + 유형 4 = 25초', function(){
  eq(mode, 'photo', 'mode');
  document.getElementById('clipEnd').value = '25';
  renderPhotos(); renderBeats();
  const b = beatTimes();
  eq(b.len, 25, 'len');
  const h = document.getElementById('photoCuts').innerHTML;
  has(h, '컷 4', '컷 카드');
});

T('3D 렌더 — 1컷 상단 흰 줄 + 노랑 줄 + 굵은 검정 테두리', function(){
  __draw.length = 0;
  drawFrame(1.0);
  const t1 = findText('골프카트 탈 때');
  const t2 = findText('꼭 있는 유형 4가지');
  if (!t1.length) throw new Error('흰 줄 없음');
  if (!t2.length) throw new Error('노랑 줄 없음');
  eq(t1[0][4], '#ffffff', '1줄 색');
  eq(t2[0][4], '#FFE135', '2줄 색');
  eq(t1[0][1], 360, '가운데 정렬 x');
  // v3.9.19: 얼굴(눈·코)을 가리지 않게 26% → 13%(≈166px)로 올렸다 (12~14% = 154~180px)
  if (!(t1[0][2] >= 0.12 * 1280 && t1[0][2] <= 0.14 * 1280)) throw new Error('1줄 y(12~14%) 아님: ' + t1[0][2]);
  if (!(t2[0][2] > t1[0][2] + 0.05 * 1280 && t2[0][2] < t1[0][2] + 0.075 * 1280)) throw new Error('2줄 y(1줄 + 6.2%) 아님: ' + t2[0][2]);
  const st = strokes().filter(s => s[0] === '골프카트 탈 때');
  if (!st.length) throw new Error('테두리 없음');
  eq(st[0][4], '#000000', '테두리 색');
  if (!(st[0][5] >= 8)) throw new Error('테두리 두께: ' + st[0][5]);
  if (t2[0][0].indexOf('🚩') < 0) throw new Error('2줄 이모지 없음');
});

T('3D 렌더 — 사진 1은 제목(0~5s)·①(5~10s) 두 컷, 사진 2부터 ② ③ ④', function(){
  __draw.length = 0; drawFrame(2.0);
  if (!findText('골프카트 탈 때').length) throw new Error('1컷 제목 없음');
  __draw.length = 0; drawFrame(6.0);
  if (!findText('① ').length) throw new Error('2컷 ① 없음');
  if (findText('② ').length) throw new Error('2컷에 ②가 먼저 나옴');
  __draw.length = 0; drawFrame(11.0);
  if (!findText('② ').length) throw new Error('3컷 ② 없음');
  __draw.length = 0; drawFrame(16.0);
  if (!findText('③ ').length) throw new Error('4컷 ③ 없음');
  if (!findText('🎒').length && !findText('😶').length) throw new Error('이모지 없음');
  __draw.length = 0; drawFrame(21.0);
  if (!findText('④ ').length) throw new Error('5컷 ④ 없음');
  if (findText('⑤ ').length) throw new Error('5컷에 ⑤가 나옴 — 유형은 사진 수(4)까지');
});

T('3D 렌더 — 화면 꽉 채움(720x1280 cover) · 하단 검은 박스 없음', function(){
  __draw.length = 0; drawFrame(2.0);
  const big = imgs().filter(a => a && a[2] >= 719 && a[3] >= 1279);
  if (!big.length) throw new Error('풀블리드 drawImage 없음: ' + JSON.stringify(imgs()));
  no(JSON.stringify(rects().filter(r => r[1] === 892)), '892', '기본 자막 박스가 3D에 남음');
});

T('3D 렌더 — 마지막 컷 하단 댓글 바(반투명 검은 바 + 흰 작은 글씨)', function(){
  __draw.length = 0; drawFrame(24.0);
  const bar = rects().filter(r => r[1] === 1074 && r[2] === 640 && r[3] === 56);
  if (!bar.length) throw new Error('댓글 바 없음: ' + JSON.stringify(rects()));
  if (String(bar[0][4]).indexOf('rgba(0,0,0,0.55)') < 0) throw new Error('바 색: ' + bar[0][4]);
  const bt = findText('댓글로 알려주세요');
  if (!bt.length) throw new Error('바 글씨 없음');
  eq(bt[bt.length-1][4], '#ffffff', '바 글씨 색');
  if (!(bt[bt.length-1][2] > 1074 && bt[bt.length-1][2] < 1130)) throw new Error('바 y: ' + bt[bt.length-1][2]);
});

T('3D 렌더 — 컷4 초반(16초)에는 댓글 바 없음', function(){
  __draw.length = 0; drawFrame(16.0);
  const bar = rects().filter(r => r[1] === 1074);
  if (bar.length) throw new Error('너무 이르게 바가 나옴');
});

T('3D 렌더 — 전 구간 무예외 (0~25초)', function(){
  for (let t = 0; t <= 25; t += 0.25) drawFrame(t);
  drawFrame(4.99); drawFrame(5.0); drawFrame(9.99); drawFrame(24.99);
});

T('3D AI 프롬프트 — 픽사 일관 캐릭터 + 4컷 자막 구조', function(){
  const p = buildPrompt(20, 4);
  ['[채널] 3D 공감·유형', 'Pixar 3D animation style, consistent character in green cap and polo shirt',
   '"cuts"', 'prompt_en', 'captions', '① 출발만 하려 하면', 'pinned_comment',
   '\"clip_end\": 20.0'].forEach(k => has(p, k, '프롬프트'));
  const pv = buildPrompt(20, 0);         // 영상 모드에서도 같은 구조
  has(pv, '[채널] 3D 공감·유형', '영상 모드');
});

T('자막 스타일 토글 · 채널 이동 시 자동 복귀', function(){
  document.getElementById('channel').value = '골프랩';
  applyChannel();
  eq(document.getElementById('capStyle').value, 'auto', 'capStyle 복귀');
  eq(is3D(), false, 'is3D 꺼짐');
  document.getElementById('channel').value = '3D유형';
  applyChannel();
  eq(document.getElementById('capStyle').value, '3d', '3D 채널 → 3d');
  eq(document.getElementById('clipEnd').value, '25.0', '3D 채널 길이 25초');
});

T('기본 스타일 유지 — 반전 비트·하단 검은 박스 자막', function(){
  document.getElementById('channel').value = '공통'; applyChannel();
  document.getElementById('capStyle').value = 'std'; onCapStyleChange();
  eq(is3D(), false, 'is3D');
  eq(document.getElementById('clipEnd').value, '25.0', '길이');
  renderBeats();
  has(document.getElementById('beatSheet').innerHTML, '반전 13.8s', '25초 반전 55%');
  document.getElementById('captionsJson').value = JSON.stringify([{start:0,end:3,lines:['첫째 줄','둘째 줄']}]);
  __draw.length = 0; drawFrame(1.0);
  const box = rrects().filter(r => r[1] === 892 && r[2] === 628 && r[3] === 158);
  if (!box.length) throw new Error('하단 자막 박스 없음: ' + JSON.stringify(rrects()));
  if (!findText('첫째 줄').length) throw new Error('하단 자막 없음');
  for (let t = 0; t <= 20; t += 0.5) drawFrame(t);
});

T('3D 8장 → 45초 (제목 1 + 유형 8)', function(){
  photos = [];
  document.getElementById('channel').value = '3D유형';
  document.getElementById('capStyle').value = '3d';
  for (let i = 0; i < 8; i++) photo(i);
  const n = photos.length;
  const len = (n + 1) * 5;
  document.getElementById('clipEnd').value = len.toFixed(1);
  renderBeats();
  eq(beatTimes().len, 45, 'len');
  has(document.getElementById('beatSheet').innerHTML, '⑧ 유형', '9칩');
  drawFrame(44.5);
});

T('사진 없는 3D에서도 렌더 무예외', function(){
  photos = [];
  __draw.length = 0;
  drawFrame(0); drawFrame(19);
});

T('기존 기능 상수 유지', function(){
  eq(typeof apply3DPreset, 'function', 'apply3DPreset');
  eq(typeof exportPhotos, 'function', 'exportPhotos');
  eq(typeof copyCutPrompt, 'function', 'copyCutPrompt');
  eq(typeof replaceCutVideo, 'function', 'replaceCutVideo');
});
T('Flow 일괄 — 전체 프롬프트 한 번에 복사 (번호 붙임)', function(){
  document.getElementById('channel').value = '3D유형';
  document.getElementById('capStyle').value = '3d';
  photos = []; for (let i = 0; i < 4; i++) photo(i);
  photos.forEach((p, i) => { p.promptEn = 'PROMPT-' + (i + 1); });
  aiAnalyzed = true;                  // v3.9.12: AI 분석 완료 후에만 Flow 복사가 열린다
  renderPhotos();
  const t = allCutPromptsText();
  has(t, '[컷 1] PROMPT-1', '컷1');
  has(t, '[컷 4] PROMPT-4', '컷4');
  eq(t.split('[컷 ').length - 1, 4, '번호 개수');
  // 복사 인자를 가로채 확인 (then 콜백은 microtask라 이 시점에 실행되지 않음)
  const __origCopy = copyText;
  let __copied = null;
  copyText = function(t){ __copied = t; return Promise.resolve(true); };
  copyAllCutPrompts();
  eq(__copied, t, '복사된 문자열');
  photos = [];
  copyAllCutPrompts();     // 사진 없으면 alert만
  has(__log.join('\n'), '먼저 사진을 선택해 주세요', '빈 목록 안내');
  copyText = __origCopy;
});

T('Flow 일괄 — 영상 여러 개 파일명 자연 정렬로 1컷부터', function(){
  photos = [];
  for (let i = 0; i < 4; i++) photo(i);
  photos.forEach((p, i) => { p.promptEn = 'P' + i; });
  renderPhotos();
  const files = [
    { type:'video/mp4', name:'cut10.mp4' },
    { type:'video/mp4', name:'cut2.mp4'  },
    { type:'video/mp4', name:'cut1.mp4'  },
    { type:'video/mp4', name:'cut4.mp4'  }
  ];
  batchReplaceVideos(files, 0);
  eq(photos.length, 4, '컷 수');
  eq(photos[0].video.name, 'cut1.mp4', '컷1');
  eq(photos[1].video.name, 'cut2.mp4', '컷2');
  eq(photos[2].video.name, 'cut4.mp4', '컷3');
  eq(photos[3].video.name, 'cut10.mp4', '컷4 (10은 1 뒤)');
  const h = document.getElementById('photoCuts').innerHTML;
  has(h, 'MP4', 'MP4 배지');
  has(h, '사진으로', '되돌리기 버튼');
  has(document.getElementById('aiStatus').textContent, '영상 4개를 컷 1~4', '안내');
  const img = imgs().filter(a => a && a[2] >= 719);
  if (!img.length) throw new Error('영상 컷 렌더 없음');
});

T('Flow 일괄 — 파일이 컷보다 많으면 앞 N개만 · 적으면 나머지 사진 유지', function(){
  photos = []; for (let i = 0; i < 3; i++) photo(i);
  renderPhotos();
  const many = [1,2,3,4,5].map(n => ({ type:'video/mp4', name:'v' + n + '.mp4' }));
  batchReplaceVideos(many, 0);
  eq(photos.length, 3, '컷 수 유지');
  eq(photos[0].video.name, 'v1.mp4', 'v1');
  eq(photos[2].video.name, 'v3.mp4', 'v3');
  has(document.getElementById('aiStatus').textContent, '파일이 2개 많아', '초과 안내');

  photos = []; for (let i = 0; i < 4; i++) photo(i);
  renderPhotos();
  batchReplaceVideos([{ type:'video/mp4', name:'a.mp4' }, { type:'video/mp4', name:'b.mp4' }], 1);
  if (photos[0].video) throw new Error('컷1은 사진이어야 함');
  eq(photos[1].video.name, 'a.mp4', '컷2');
  eq(photos[2].video.name, 'b.mp4', '컷3');
  if (photos[3].video) throw new Error('컷4는 사진이어야 함');
  has(document.getElementById('aiStatus').textContent, '남은 1컷은 사진 그대로', '잔여 안내');
});

T('Flow 일괄 — 영상 아닌 파일은 걸러냄 · MP4 배지 안 붙음', function(){
  photos = []; for (let i = 0; i < 2; i++) photo(i);
  renderPhotos();
  batchReplaceVideos([{ type:'image/png', name:'x.png' }], 0);
  if (photos[0].video) throw new Error('이미지가 영상으로 들어감');
  const h = document.getElementById('photoCuts').innerHTML;
  no(h, 'MP4', '영상 없는 컷에 MP4 배지');
});

T('Flow 일괄 — 컷 카드에 여러 개 드롭 시 그 컷부터', function(){
  photos = []; for (let i = 0; i < 4; i++) photo(i);
  renderPhotos();
  const ev = { preventDefault(){}, dataTransfer:{ files:[{ type:'video/mp4', name:'b.mp4' }, { type:'video/mp4', name:'a.mp4' }] } };
  dropCut(ev, 2);
  eq(photos[2].video.name, 'a.mp4', '컷3');
  eq(photos[3].video.name, 'b.mp4', '컷4');
  if (photos[0].video || photos[1].video) throw new Error('앞 컷은 그대로여야 함');
});

T('기존 단일 컷 교체 동작 유지', function(){
  photos = []; for (let i = 0; i < 2; i++) photo(i);
  renderPhotos();
  replaceCutVideo(0, { type:'video/mp4', name:'one.mp4' });
  eq(photos[0].video.name, 'one.mp4', '단일 교체');
  has(document.getElementById('aiStatus').textContent, '컷 1을(를) 영상으로', '단일 안내');
  revertCutVideo(0);
  if (photos[0].video) throw new Error('되돌리기 실패');
});
print('=== TEST END ===');
'''

full = stub + '\n' + src + '\n' + tests
ctx = quickjs.Context()
try:
    ctx.eval(full)
except Exception as e:
    print('EVAL ERROR:', type(e).__name__, e)
    try:
        print('\n'.join(ctx.get('__log')))
    except Exception:
        pass
    sys.exit(1)
try:
    n = ctx.eval('globalThis.__log.length')
    for i in range(n):
        print(ctx.eval(f'globalThis.__log[{i}]'))
except Exception as e:
    print('log read fail', e)
