import re, sys, json
import quickjs

html = open(sys.argv[1] if len(sys.argv) > 1 else 'shorts.html', encoding='utf-8').read()
scripts = re.findall(r'<script[^>]*>(.*?)</script>', html, re.S)
assert len(scripts) == 1, len(scripts)
src = scripts[0]

stub = r'''
globalThis.__els = {};
globalThis.__log = [];
globalThis.__print = function(x){ globalThis.__log.push(String(x)); };
const __ctx = new Proxy({
  measureText(t){ return { width: String(t == null ? '' : t).length * 20 }; },
  save(){}, restore(){}, translate(){}, scale(){}, fillText(){}, fillRect(){}, strokeRect(){},
  beginPath(){}, roundRect(){}, fill(){}, stroke(){}, drawImage(){}, clearRect(){}, closePath(){},
  arc(){}, moveTo(){}, lineTo(){}, setTransform(){}, clip(){}, createLinearGradient(){ return {addColorStop(){}}; }
}, { get(t,p){ if (p in t) return t[p]; return function(){}; }, set(t,p,v){ t[p]=v; return true; } });
function __mk(id){
  if (globalThis.__els[id]) return globalThis.__els[id];
  const el = {
    id, value:'', textContent:'', innerHTML:'', placeholder:'', disabled:false, style:{},
    classList:{ add(){}, remove(){}, toggle(){}, contains(){ return false; } },
    addEventListener(){}, removeEventListener(){}, appendChild(){}, click(){},
    getContext(){ return __ctx; }, toDataURL(){ return 'data:image/jpeg;base64,AAAA'; },
    width:720, height:1280, readyState:0, videoWidth:0, videoHeight:0, duration:NaN,
    currentTime:0, src:'', muted:true, loop:false, ended:false,
    play(){ this.paused = false; return Promise.resolve(); }, pause(){ this.paused = true; },
    setAttribute(){}, select(){}, setSelectionRange(){},
    paused:true, duration:4, videoWidth:1280, videoHeight:720, currentTime:0,
    captureStream(){ return { getAudioTracks(){ return []; } }; }
  };
  globalThis.__els[id] = el; return el;
}
globalThis.document = {
  getElementById: __mk,
  querySelectorAll(){ return []; },
  querySelector(){ return { clientWidth:0, style:{}, querySelector(){ return { style:{} }; } }; },
  createElement(tag){ return __mk('__tmp_' + tag + '_' + (__log.length++)); }
};
globalThis.window = globalThis;
globalThis.print = function(x){ __log.push(String(x)); };
globalThis.localStorage = { _d:{}, getItem(k){ return this._d[k] || null; }, setItem(k,v){ this._d[k]=String(v); }, removeItem(k){ delete this._d[k]; } };
globalThis.location = { protocol:'https:', href:'https://pdy1124-cyber.github.io/ai-office/shorts.html' };
globalThis.navigator = { clipboard:{ writeText(){ return Promise.resolve(); } } };
globalThis.alert = function(m){ __print('[alert] ' + m); };
globalThis.URL = { createObjectURL(){ return 'blob:test'; }, revokeObjectURL(){} };
globalThis.window.open = function(){ return null; };
globalThis.addEventListener = function(){};
globalThis.removeEventListener = function(){};
document.execCommand = function(){ return true; };
globalThis.setTimeout = function(f,ms){ return 1; };
globalThis.clearTimeout = function(){};
globalThis.requestAnimationFrame = function(){ return 0; };
globalThis.cancelAnimationFrame = function(){};
globalThis.AbortController = function(){ this.signal = {}; this.abort = function(){}; };
'''

tests = r'''
/* ── 로컬 검증 (quickjs) ── */
function T(name, fn){ try { fn(); print('PASS ' + name); } catch(e){ print('FAIL ' + name + ' :: ' + (e && e.message || e)); } }

T('boot 상태', function(){
  document.getElementById('channel').value = '공통'; applyChannel(); renderBeats();
  if (document.getElementById('beatSheet').innerHTML.indexOf('반전') < 0) throw new Error('비트시트 비어 있음: ' + document.getElementById('beatSheet').innerHTML);
});
T('채널 샘플 채우기', function(){
  document.getElementById('channel').value = '골프랩'; applyChannel();
  const s = document.getElementById('hookSample');
  if (s.innerHTML.indexOf('그립') < 0) throw new Error('골프랩 샘플 없음');
  applySample('0');
  if (document.getElementById('hook1').value !== '그립, 그렇게 잡으면') throw new Error('샘플 미입력: ' + document.getElementById('hook1').value);
  document.getElementById('channel').value = '1분용어사전'; applyChannel(); applySample('0');
  if (!document.getElementById('hook2').value) throw new Error('1분용어사전 샘플 없음');
});
T('40초 비트 계산', function(){
  videoFile = { name:'t.mp4' }; vid.duration = 40; vid.readyState = 2; vid.videoWidth = 1280; vid.videoHeight = 720;
  document.getElementById('clipStart').value = '0'; document.getElementById('clipEnd').value = '40';
  document.getElementById('twistAt').value = '22'; renderBeats();
  const b = beatTimes();
  if (b.twist !== 22) throw new Error('twist=' + b.twist);
  if (Math.abs(b.close - 36) > 0.001) throw new Error('close=' + b.close);
  if (Math.abs(b.question - 39) > 0.001) throw new Error('question=' + b.question);
  const h = document.getElementById('beatSheet').innerHTML;
  if (h.indexOf('반전 22.0s') < 0) throw new Error('비트시트 값: ' + h);
  if (h.indexOf('총 40.0초') < 0) throw new Error('길이 표기: ' + h);
});
T('12초 클립은 비율 압축', function(){
  vid.duration = 12; document.getElementById('clipStart').value = '0'; document.getElementById('clipEnd').value = '12';
  document.getElementById('twistAt').value = '22'; renderBeats();
  const b = beatTimes();
  if (!(b.twist <= 11.5 && b.twist >= 1)) throw new Error('압축 twist=' + b.twist);
  if (!(b.question > b.close && b.question <= 12)) throw new Error('압축 마무리=' + b.close + '/' + b.question);
});
T('렌더 전 구간 무예외 (40초)', function(){
  vid.duration = 40; document.getElementById('clipEnd').value = '40';
  document.getElementById('hook1').value = '[그립], 그렇게 잡으면 공이 오른쪽으로 갑니다';
  document.getElementById('hook2').value = '공이 [오른쪽]으로 갑니다';
  document.getElementById('twist').value = '그런데';
  document.getElementById('twistLine').value = '프로들은 두 손 V자를 같은 방향으로 맞춥니다';
  document.getElementById('closing').value = '오른쪽 미스는 스윙이 아니라 그립입니다';
  document.getElementById('pinnedComment').value = '지금 그립, V자는 어디를 보고 있나요?';
  document.getElementById('captionsJson').value = JSON.stringify([{start:0,end:3,lines:['첫째 줄','둘째 줄']}]);
  for (let t = 0; t <= 41; t += 0.5) drawFrame(t);
});
T('렌더 전 구간 무예외 (10초)', function(){
  vid.duration = 10; document.getElementById('clipStart').value = '0'; document.getElementById('clipEnd').value = '10';
  for (let t = 0; t <= 10; t += 0.25) drawFrame(t);
});
T('8초 미만 클립은 비트 생략', function(){
  vid.duration = 3; document.getElementById('clipStart').value = '0'; document.getElementById('clipEnd').value = '3';
  renderBeats();
  const h = document.getElementById('beatSheet').innerHTML;
  if (h.indexOf('8초 미만') < 0) throw new Error(h);
  drawFrame(2.5);   // 반전·질문 오버레이 없이 무예외
});
T('훅 문형 상수 4종', function(){
  const keys = Object.keys(HOOK_FORMS).filter(k => k !== '자동');
  if (keys.length !== 4) throw new Error(keys.join(','));
  for (const k of ['질문형','단정형','수치형','금지형']) if (!(k in HOOK_FORMS)) throw new Error('없음 ' + k);
});
T('프롬프트에 규칙 반영', function(){
  document.getElementById('channel').value = '골프랩'; applyChannel();
  document.getElementById('hookForm').value = '금지형';
  const p = buildPrompt(40);
  ['[채널] 골프랩','m/s','[훅 문형] 금지형','하지 마세요','[비트]','22초 \"그런데\" 반전','번역투 금지','twist_line','pinned_comment','최대 42초'].forEach(function(k){
    if (p.indexOf(k) < 0) throw new Error('프롬프트 누락: ' + k);
  });
  const p2 = buildPrompt(120);
  if (p2.indexOf('38~42초 구간') < 0) throw new Error('긴 영상 규칙 누락');
  document.getElementById('channel').value = '1분용어사전'; applyChannel();
  const p3 = buildPrompt(40);
  if (p3.indexOf('3문장') < 0) throw new Error('1분용어사전 가이드 누락');
  if (p3.indexOf('훅 톤 예시') < 0) throw new Error('훅 예시 누락');
});

T('사진 모드 전환', function(){
  setMode('photo', null);
  if (document.getElementById('videoBlock').style.display !== 'none') throw new Error('영상 블록 안 숨김');
  if (document.getElementById('photoBlock').style.display !== '') throw new Error('사진 블록 안 보임');
  if (document.getElementById('clipStartWrap').style.display !== 'none') throw new Error('시작 칸 안 숨김');
  if (document.getElementById('clipEndLabel').textContent.indexOf('총 길이') < 0) throw new Error('라벨: ' + document.getElementById('clipEndLabel').textContent);
});
T('사진 10장 · 40초 배분', function(){
  document.getElementById('clipStart').value = '0';
  document.getElementById('clipEnd').value = '40';
  document.getElementById('twistAt').value = '22';
  photos = [];
  for (let i = 0; i < 10; i++) photos.push({ img:{ naturalWidth:1000, naturalHeight:600 }, dir: i%2?-1:1, dir2: i%3===2?1:-1, url:'blob:x'+i });
  renderPhotos(); renderBeats();
  const h = document.getElementById('photoCuts').innerHTML;
  if ((h.match(/class=\"cut\"/g) || []).length !== 10) throw new Error('컷 카드 10개 아님: ' + h.length);
  if (h.indexOf('복사 &amp; Flow 열기') < 0) throw new Error('Flow 버튼 없음');
  if (h.indexOf('영상으로 교체') < 0) throw new Error('교체 버튼 없음');
  if ((h.match(/class=\"prompt\"/g) || []).length !== 10) throw new Error('프롬프트 칸 10개 아님');
  const info = document.getElementById('photoInfo').textContent;
  if (info.indexOf('10장') < 0 || info.indexOf('4.0초') < 0) throw new Error('정보 문구: ' + info);
  const b = beatTimes();
  if (b.len !== 40 || b.twist !== 22) throw new Error('비트: ' + b.len + '/' + b.twist);
});
T('사진 프레임 전 구간 무예외', function(){
  for (let t = 0; t <= 40; t += 0.4) drawFrame(t);
  // 첫 컷 크로스페이드 구간 · 컷 경계
  drawFrame(3.95); drawFrame(4.0); drawFrame(4.1); drawFrame(39.9);
});
T('사진 1장·20장 경계', function(){
  document.getElementById('clipEnd').value = '20';
  photos = [{ img:{naturalWidth:720,naturalHeight:1280}, dir:1, dir2:-1, url:'blob:a' }];
  renderPhotos(); renderBeats(); drawFrame(10);
  const b1 = beatTimes();
  if (b1.len !== 20) throw new Error('1장 len=' + b1.len);
  photos = [];
  for (let i = 0; i < 20; i++) photos.push({ img:{naturalWidth:720,naturalHeight:720}, dir:1, dir2:-1, url:'blob:y'+i });
  renderPhotos(); drawFrame(39);
  if ((document.getElementById('photoCuts').innerHTML.match(/class=\"cut\"/g) || []).length !== 20) throw new Error('20장 렌더 실패');
});
T('사진 삭제', function(){
  const before = photos.length;
  removePhoto(0);
  if (photos.length !== before - 1) throw new Error('삭제 안 됨');
  if (photos[0].dir !== 1) throw new Error('방향 재계산 안 됨');
});
T('Flow 프롬프트 기본값 · 복사', function(){
  document.getElementById('clipEnd').value = '40';
  photos = [{ img:{naturalWidth:1000,naturalHeight:600}, dir:1, dir2:-1, url:'blob:a', promptEn: defaultCutPrompt(0), video:null }];
  renderPhotos();
  if (document.getElementById('photoCuts').innerHTML.indexOf('Photorealistic 4-second') < 0) throw new Error('기본 프롬프트 없음');
  if (typeof copyText !== 'function' || typeof copyCutPrompt !== 'function') throw new Error('복사 함수 없음');
  const pr = copyText('x');
  if (!pr || typeof pr.then !== 'function') throw new Error('copyText가 Promise 아님');
  toast('복사됨! Flow에 Ctrl+V 하세요');
  const t = document.getElementById('toast');
  if (!t || t.textContent.indexOf('복사됨! Flow에 Ctrl+V 하세요') < 0) throw new Error('토스트 문구: ' + (t && t.textContent));
  setPrompt(0, 'slow push-in on the golfer');
  if (photos[0].promptEn !== 'slow push-in on the golfer') throw new Error('프롬프트 수정 안 됨');
});
T('컷 MP4 교체 · 되돌리기', function(){
  if (typeof replaceCutVideo !== 'function' || typeof revertCutVideo !== 'function') throw new Error('함수 없음');
  replaceCutVideo(0, { type:'video/mp4', name:'flow.mp4' });
  if (!photos[0].video) throw new Error('교체 안 됨');
  if (document.getElementById('photoCuts').innerHTML.indexOf('MP4') < 0) throw new Error('MP4 배지 없음');
  if (document.getElementById('photoCuts').innerHTML.indexOf('사진으로') < 0) throw new Error('되돌리기 버튼 없음');
  drawFrame(5); drawFrame(9.9); drawFrame(10.1);   // 영상 컷 + 크로스페이드 경계
  syncCutVideos(0, 2.0);
  revertCutVideo(0);
  if (photos[0].video) throw new Error('되돌리기 안 됨');
  drawFrame(5);
});
T('사진 프롬프트', function(){
  document.getElementById('channel').value = '꿀팁랩'; applyChannel();
  const p = buildPrompt(40, 12);
  ['사진 12장','3.3초','화면 설명은 사진에 실제로 보이는 것만','clip_start는 0','twist_line','"cuts"','prompt_en'].forEach(function(k){
    if (p.indexOf(k) < 0) throw new Error('누락: ' + k);
  });
  const pv = buildPrompt(40, 0);
  if (pv.indexOf('사진 12장') >= 0) throw new Error('영상 모드에 사진 문구 들어감');
});
T('영상 모드 복귀', function(){
  setMode('video', null);
  if (document.getElementById('videoBlock').style.display !== '') throw new Error('영상 블록 안 보임');
  if (document.getElementById('clipStartWrap').style.display !== '') throw new Error('시작 칸 안 보임');
  vid.duration = 40; videoFile = { name:'t.mp4' };
  document.getElementById('clipStart').value='0'; document.getElementById('clipEnd').value='40';
  drawFrame(20);
  if (beatTimes().len !== 40) throw new Error('영상 len 오류');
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
print('done')
