#!/usr/bin/env python3
"""kids-play.html 정적 검사 + 게임 로직 검사 (v1.0)

- HTML/JS 구조: 4개 탭, 그림판·색 8종·굵기 3단, 과일 10단계, Gemini 모델 체인,
  localStorage 키 공유, 외부 CDN 미사용
- 로직(quickjs 있으면): 과일 물리(중력·벽·합체·점수·게임오버), 모험 로컬 스크립트,
  퀴즈 보기 4개/정답 번호, 스무고개 태그 응답, JSON 파서
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HTML = ROOT / "kids-play.html"
fails, passes = [], []


def ok(name, cond, detail=""):
    (passes if cond else fails).append(name + ("" if cond else f" — {detail}"))


def main():
    if not HTML.exists():
        print("FAIL: kids-play.html 없음")
        return 1
    src = HTML.read_text(encoding="utf-8")

    # ── 1. 구조 ──
    for tid in ["tab-draw", "tab-adv", "tab-quiz", "tab-fruit",
                "drawCanvas", "fruitCanvas", "swatches", "widths",
                "aiModal", "gemKey", "oaiKey", "sfxBtn", "ttsBtn",
                "q20Log", "q20Input", "showChoices", "advChoices", "themes"]:
        ok(f"id #{tid}", f'id="{tid}"' in src, "없음")
    ok("탭 4개", len(re.findall(r'role="tab"', src)) >= 5, "role=tab 부족")
    ok("난이도 3종", all(x in src for x in ['data-lvl="e2"', 'data-lvl="e5"', 'data-lvl="both"']))
    ok("Gemini 키 공유", "pickle_gemini_api_key" in src)
    ok("OpenAI 키", "pickle_openai_api_key" in src and "gpt-4o-mini" in src)
    ok("모델 체인", "['gemini-3.8-flash', 'gemini-3.5-flash-lite', 'gemini-3.6-flash']" in src)
    ok("generateContent URL", ":generateContent?key=" in src)
    ok("터치 드로잉", "touch-action:none" in src and "pointerdown" in src)
    ok("Web Speech", "SpeechSynthesisUtterance" in src)
    ok("과일 10단계", src.count("e: '🍒'") == 1 and "'🍉'" in src)
    ok("최고 기록 저장", "pickle_kids_fruit_best" in src)
    ok("외부 CDN 없음", not re.search(r'(src|href)="https?://(?!pdy1124-cyber)', src), "외부 리소스 발견")
    ok("viewport", 'name="viewport"' in src)

    # ── 2. JS 문법 (node 있으면) ──
    m = re.search(r"<script>(.*)</script>", src, re.S)
    ok("script 1개", bool(m))
    js = m.group(1) if m else ""

    # ── 3. quickjs 로직 검사 ──
    try:
        import quickjs
    except Exception:
        print("quickjs 없음 — 로직 검사 건너뜀")
        return report()

    stubs = r"""
var __log = { errors: [] };
var __els = {};
function fakeEl(){ return {
  style:{}, dataset:{}, classList:{add:function(){},remove:function(){}}, children:[],
  setAttribute:function(){}, getAttribute:function(){return null;}, addEventListener:function(){},
  appendChild:function(){}, focus:function(){}, getContext:function(){ return null; },
  getBoundingClientRect:function(){ return {left:0,top:0,width:360,height:480}; },
  querySelectorAll:function(){ return []; }
}; }
var document = {
  readyState: 'loading',
  addEventListener: function(){},
  getElementById: function(id){ if(!__els[id]) __els[id] = fakeEl(); return __els[id]; },
  querySelectorAll: function(){ return []; },
  createElement: function(){ return fakeEl(); }
};
var window = { addEventListener:function(){}, devicePixelRatio:1, speechSynthesis:null };
var localStorage = { _d:{}, getItem:function(k){ return this._d[k] || null; }, setItem:function(k,v){ this._d[k]=String(v); }, removeItem:function(k){ delete this._d[k]; } };
var navigator = { language:'ko-KR' };
function AbortController(){ this.signal = {}; this.abort = function(){}; }
function setTimeout(){ return 0; }
function clearTimeout(){}
function setInterval(){ return 0; }
function clearInterval(){}
function requestAnimationFrame(){ return 0; }
function fetch(){ return { then: function(){ return this; } }; }
"""
    ctx = quickjs.Context()
    ctx.eval(stubs)
    try:
        ctx.eval(js)
    except Exception as e:
        print("FAIL: JS 실행 오류 —", e)
        return 1
    ok("스크립트 로드", True)

    def js_eval(expr):
        return ctx.eval(expr)

    # 3-1 과일 물리
    r = js_eval("""
    (function(){
      var w = KP.fruit.makeWorld(360, 480);
      var a = KP.fruit.addFruit(w, 0, 180);
      var before = w.fruits.length;
      var x0 = a.x;
      for (var i=0;i<200;i++) KP.fruit.stepWorld(w, 1/60);
      var fell = w.fruits[0].y > x0;
      var restY = w.H - w.fruits[0].r;
      var onFloor = Math.abs(w.fruits[0].y - restY) < 3;
      return JSON.stringify({n:before, fell:fell, onFloor:onFloor, y:w.fruits[0].y, r:w.fruits[0].r});
    })()
    """)
    d = json.loads(r)
    ok("과일 낙하", d["fell"])
    ok("바닥에 안착", d["onFloor"], f"y={d['y']} r={d['r']}")

    r = js_eval("""
    (function(){
      var w = KP.fruit.makeWorld(360, 480);
      var a = KP.fruit.addFruit(w, 0, 180);
      a.x = 2; a.y = 200; a.vx = -300;
      for (var i=0;i<30;i++) KP.fruit.stepWorld(w, 1/60);
      return JSON.stringify({x:w.fruits[0].x, r:w.fruits[0].r, inside:w.fruits[0].x >= w.fruits[0].r - 0.01});
    })()
    """)
    d = json.loads(r)
    ok("벽 통과 없음", d["inside"], f"x={d['x']}")

    r = js_eval("""
    (function(){
      var w = KP.fruit.makeWorld(360, 480);
      var a = KP.fruit.addFruit(w, 1, 170);
      var b = KP.fruit.addFruit(w, 1, 190);
      a.y = 400; b.y = 404;
      var ev = [];
      for (var i=0;i<10;i++) { ev = ev.concat(KP.fruit.stepWorld(w, 1/120)); }
      var lvs = w.fruits.map(function(f){return f.lv;});
      return JSON.stringify({lvs:lvs, score:w.score, merges:ev.filter(function(e){return e.type==='merge';}).length});
    })()
    """)
    d = json.loads(r)
    ok("같은 과일 합체", d["merges"] >= 1 and 2 in d["lvs"], f"levels={d['lvs']}")
    ok("합체 점수", d["score"] > 0, f"score={d['score']}")

    r = js_eval("""
    (function(){
      var w = KP.fruit.makeWorld(360, 150);
      var f = KP.fruit.addFruit(w, 9, 180);
      for (var i=0;i<180;i++) KP.fruit.stepWorld(w, 1/60);
      return JSON.stringify({overT:w.overT, y: w.fruits[0].y});
    })()
    """)
    d = json.loads(r)
    ok("위험선 감지", d["overT"] > 1.0, f"overT={d['overT']}")

    # 3-2 모험 로컬 스크립트
    r = js_eval("""
    (function(){
      var out = {};
      Object.keys(KP.ADV).forEach(function(k){
        var t = KP.ADV[k].turns;
        out[k] = { turns: t.length, minChoices: Math.min.apply(null, t.map(function(x){return x.c.length;})),
                   hasEnd: !!KP.ADV[k].end.great };
      });
      return JSON.stringify(out);
    })()
    """)
    d = json.loads(r)
    ok("모험 4테마", len(d) == 4, str(list(d.keys())))
    for k, v in d.items():
        ok(f"모험 {k} 6턴·3선택", v["turns"] == 6 and v["minChoices"] == 3, json.dumps(v))
        ok(f"모험 {k} 엔딩", v["hasEnd"])

    # 3-3 퀴즈 은행
    r = js_eval("""
    (function(){
      var out = {};
      ['e2','e5'].forEach(function(lv){
        var bad = [];
        KP.QUIZ[lv].forEach(function(q, i){
          var uniq = {}; q.ch.forEach(function(c){ uniq[c]=1; });
          if (q.ch.length !== 4) bad.push(i + ':len');
          else if (Object.keys(uniq).length !== 4) bad.push(i + ':dup');
          else if (!(q.a >= 0 && q.a < 4)) bad.push(i + ':idx');
          else if (!q.q || !q.why) bad.push(i + ':text');
        });
        out[lv] = { n: KP.QUIZ[lv].length, bad: bad };
      });
      return JSON.stringify(out);
    })()
    """)
    d = json.loads(r)
    for lv in ("e2", "e5"):
        ok(f"퀴즈 {lv} 12문항 이상", d[lv]["n"] >= 12, str(d[lv]["n"]))
        ok(f"퀴즈 {lv} 보기 정합", d[lv]["bad"] == [], str(d[lv]["bad"]))

    # 3-4 스무고개
    r = js_eval("""
    (function(){
      var out = { disjoint: [], unknown: [], guessOk: false };
      KP.SECRETS.forEach(function(s, i){
        var both = s.yes.filter(function(t){ return s.no.indexOf(t) >= 0; });
        if (both.length) out.disjoint.push(i + ':' + both.join(','));
      });
      var lion = KP.SECRETS.filter(function(s){ return s.w === '사자'; })[0];
      out.yesAns = KP.answer20Local('살아있나요?', lion).a;
      out.noAns = KP.answer20Local('집 안에 있나요?', lion).a;
      out.unkAns = KP.answer20Local('우주에 있나요?', lion).a;
      out.guessOk = KP.isSecretGuess('사자!', lion);
      out.guessNo = KP.isSecretGuess('호랑이', lion);
      out.n = KP.SECRETS.length;
      return JSON.stringify(out);
    })()
    """)
    d = json.loads(r)
    ok("비밀 태그 정합", d["disjoint"] == [], str(d["disjoint"]))
    ok("비밀 18개 이상", d["n"] >= 18, str(d["n"]))
    ok("스무고개 예/아니요/모름", d["yesAns"] == "yes" and d["noAns"] == "no" and d["unkAns"] == "unknown",
       json.dumps(d))
    ok("정답 판정", d["guessOk"] is True and d["guessNo"] is False)

    # 3-5 JSON 파서
    ok("JSON 코드펜스", js_eval("JSON.stringify(KP.parseJsonLoose('```json\\n{\"a\":1}\\n```'))") == '{"a":1}')
    ok("JSON 잡음", js_eval("JSON.stringify(KP.parseJsonLoose('설명 {\"a\":2} 끝'))") == '{"a":2}')

    # 3-6 제시어 풀
    ok("제시어 초2·초5", js_eval("KP.WORDS.e2.length") >= 10 and js_eval("KP.WORDS.e5.length") >= 10)

    return report()


def report():
    print(f"\n{len(passes)} PASS / {len(fails)} FAIL")
    for f in fails:
        print("  FAIL:", f)
    return 0 if not fails else 1


if __name__ == "__main__":
    sys.exit(main())
