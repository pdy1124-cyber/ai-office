#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v3.7.1b — '최종 승인 대기' 결정 패널 (대표가 눌러서 보고 결정)

- 상단 pill · 씬 아래 승인 대기 strip · 대표 패널 버튼에서 열림
- 5개 실제 안건 + 자료/영상 링크 + ✅ 승인 / 🔁 수정 요청 / ⏸️ 보류
- 결정은 localStorage 에 기록되고, 쎄컨 채팅방에 붙여넣을 문구가 클립보드로 복사됨
"""
import io
import sys

P = "index.html"
src = io.open(P, encoding="utf-8").read()
orig = src


def rep(old, new, count=1):
    global src
    n = src.count(old)
    if n != count:
        sys.exit("anchor count mismatch (%d != %d): %r" % (n, count, old[:90]))
    src = src.replace(old, new, count)


# ─────────────────────────────────────────────── 1) CSS
CSS = u"""/* ══════ 최종 승인 대기 · 결정 패널 (v3.7.1) ══════ */
.appr{
  margin-top:12px;border-radius:var(--r2);padding:13px 15px 14px;
  background:linear-gradient(180deg,rgba(46,35,12,.55),rgba(15,13,8,.62));
  border:1px solid rgba(255,209,102,.26);box-shadow:0 18px 40px -30px rgba(0,0,0,.9);
}
.appr-h{display:flex;align-items:center;justify-content:space-between;gap:10px;flex-wrap:wrap}
.appr-h h2{margin:0;font-size:13px;font-weight:750;display:flex;align-items:center;gap:7px;flex-wrap:wrap}
.appr-h p{margin:0;font-size:10.5px;color:var(--mute)}
.appr-rows{display:grid;grid-template-columns:repeat(5,minmax(0,1fr));gap:8px;margin-top:11px}
.arow{
  display:block;text-align:left;font-family:inherit;color:inherit;cursor:pointer;min-width:0;
  padding:9px 10px;border-radius:10px;background:rgba(255,255,255,.035);border:1px solid rgba(255,255,255,.08);
  transition:.16s ease;
}
.arow:hover{background:rgba(255,255,255,.08);border-color:rgba(255,209,102,.45);transform:translateY(-1px)}
.arow b{display:flex;align-items:center;gap:5px;font-size:11.5px;font-weight:750;color:#f0f6ff;line-height:1.3}
.arow b i{font-style:normal;font-size:10px;font-weight:800;color:#241a02;background:var(--yellow);border-radius:5px;padding:1px 4px;flex:0 0 auto}
.arow em{display:block;font-style:normal;font-size:9.5px;color:var(--mute);margin-top:4px;line-height:1.4;
  overflow:hidden;text-overflow:ellipsis;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical}
.arow .dchip{display:inline-block;margin-top:6px;font-size:9px;font-weight:750;padding:2px 6px;border-radius:5px;
  background:rgba(74,222,128,.14);border:1px solid rgba(74,222,128,.3);color:#a8f3c9}
.arow .dchip.revise{background:rgba(255,209,102,.14);border-color:rgba(255,209,102,.32);color:#ffe1a3}
.arow .dchip.hold{background:rgba(255,255,255,.06);border-color:var(--line2);color:var(--mute)}
.pill.appr-pill{
  cursor:pointer;font-family:inherit;color:#ffe6b0;border-color:rgba(255,209,102,.42);background:rgba(58,44,14,.6);
  transition:.16s ease;
}
.pill.appr-pill:hover{background:rgba(78,60,18,.85);border-color:rgba(255,209,102,.7);color:#fff6dd}
.pill.appr-pill b{color:#ffe6b0;font-weight:750}
.panel-appr{margin-top:11px;width:100%;justify-content:center;display:inline-flex}

/* modal */
.modal{position:fixed;inset:0;z-index:80;display:flex;align-items:center;justify-content:center;padding:22px;
  background:rgba(4,7,12,.74);-webkit-backdrop-filter:blur(7px);backdrop-filter:blur(7px)}
.modal[hidden]{display:none}
.modal-card{
  width:min(780px,100%);max-height:86vh;display:flex;flex-direction:column;border-radius:18px;overflow:hidden;
  background:linear-gradient(180deg,#131b2a,#0a1018);border:1px solid var(--line2);box-shadow:0 44px 100px -44px #000;
}
.modal-h{display:flex;gap:12px;align-items:flex-start;justify-content:space-between;padding:16px 18px 12px;border-bottom:1px solid rgba(255,255,255,.07)}
.modal-h h2{margin:0;font-size:15px;font-weight:750;display:flex;align-items:center;gap:8px;flex-wrap:wrap}
.modal-h p{margin:5px 0 0;font-size:11px;color:var(--mute);line-height:1.55}
.modal-x{
  flex:0 0 auto;width:32px;height:32px;border-radius:9px;cursor:pointer;font-family:inherit;font-size:13px;font-weight:700;
  color:var(--ink2);background:rgba(255,255,255,.05);border:1px solid var(--line);transition:.16s ease;
}
.modal-x:hover{background:rgba(255,255,255,.12);color:#fff}
.modal-body{padding:14px 18px;overflow:auto;display:grid;gap:11px;overscroll-behavior:contain}
.ditem{border-radius:12px;padding:12px 13px;background:rgba(255,255,255,.028);border:1px solid rgba(255,255,255,.08);transition:.16s ease}
.ditem.approve{border-color:rgba(74,222,128,.36);background:rgba(14,38,27,.42)}
.ditem.revise{border-color:rgba(255,209,102,.34);background:rgba(44,34,12,.42)}
.ditem.hold{border-color:rgba(255,255,255,.14);background:rgba(255,255,255,.02)}
.dit-h{display:flex;gap:7px;align-items:baseline;flex-wrap:wrap}
.dit-h .no{font-size:10px;font-weight:800;color:#241a02;background:var(--yellow);border-radius:5px;padding:1px 5px}
.dit-h b{font-size:13px;font-weight:750;color:#f2f7ff}
.dit-h .who{font-size:9.5px;font-weight:700;color:#a9c8ee;padding:2px 6px;border-radius:5px;background:rgba(90,162,255,.12);border:1px solid rgba(90,162,255,.24)}
.dit-meta{margin:6px 0 0;font-size:10.5px;color:var(--mute);line-height:1.55}
.dit-pkg{margin:6px 0 0;font-family:ui-monospace,SFMono-Regular,Menlo,monospace;font-size:9.5px;color:#9fb6d6;
  background:rgba(255,255,255,.04);border:1px solid rgba(255,255,255,.07);border-radius:5px;padding:2px 6px;display:inline-block}
.dit-links{display:flex;flex-wrap:wrap;gap:6px;margin-top:9px}
.dit-links a{font-size:10px;font-weight:650;text-decoration:none;color:#cfe2ff;padding:5px 9px;border-radius:7px;
  background:rgba(90,162,255,.12);border:1px solid rgba(90,162,255,.26);transition:.16s ease}
.dit-links a:hover{background:rgba(90,162,255,.24);border-color:rgba(90,162,255,.55);color:#fff}
.dit-links span.na{font-size:10px;font-weight:600;color:var(--mute2);padding:5px 2px}
.dit-dec{display:flex;gap:6px;flex-wrap:wrap;margin-top:10px;align-items:center}
.dbtn{
  font-family:inherit;font-size:11px;font-weight:700;cursor:pointer;color:#dbe6f7;padding:7px 11px;border-radius:8px;
  background:rgba(255,255,255,.05);border:1px solid var(--line2);transition:.16s ease;
}
.dbtn:hover{background:rgba(255,255,255,.12);color:#fff}
.dbtn.approve:hover,.dbtn.approve.on{background:rgba(74,222,128,.2);border-color:rgba(74,222,128,.6);color:#c8ffdd}
.dbtn.revise:hover,.dbtn.revise.on{background:rgba(255,209,102,.2);border-color:rgba(255,209,102,.6);color:#ffe6b0}
.dbtn.hold:hover,.dbtn.hold.on{background:rgba(255,255,255,.14);border-color:rgba(255,255,255,.3);color:#fff}
.dit-state{margin-left:auto;font-size:9.5px;font-weight:700;color:var(--mute2)}
.dit-state.on{color:#a8f3c9}
.modal-f{padding:12px 18px 14px;border-top:1px solid rgba(255,255,255,.07);display:flex;gap:10px;align-items:center;justify-content:space-between;flex-wrap:wrap}
.modal-note{margin:0;font-size:10px;color:var(--mute2);line-height:1.55;flex:1 1 300px}
.modal-fb{display:flex;gap:6px;flex-wrap:wrap}
.toast{
  position:fixed;left:50%;bottom:26px;z-index:90;opacity:0;pointer-events:none;transform:translateX(-50%) translateY(14px);
  padding:11px 16px;border-radius:12px;font-size:12px;font-weight:700;color:#08111f;text-align:center;
  background:linear-gradient(120deg,#b9f7d2,#8ff0c6);box-shadow:0 18px 40px -18px rgba(0,0,0,.9);
  transition:opacity .2s ease,transform .2s ease;max-width:min(92vw,470px);line-height:1.45;
}
.toast.show{opacity:1;transform:translateX(-50%) translateY(0)}
body.modal-open{overflow:hidden}
@media (max-width:1180px){ .appr-rows{grid-template-columns:repeat(3,minmax(0,1fr))} }
@media (max-width:760px){
  .appr-rows{grid-template-columns:repeat(2,minmax(0,1fr))}
  .appr-h p{display:none}
}
@media (max-width:560px){
  .modal{padding:0;align-items:stretch}
  .modal-card{max-height:100%;border-radius:0;border-left:0;border-right:0}
  .modal-h{padding:14px 14px 10px}
  .modal-body{padding:12px 14px}
  .modal-f{padding:10px 14px 14px}
  .modal-note{font-size:9.5px}
}
@media (max-width:430px){
  .appr-rows{grid-template-columns:1fr}
  .dit-h b{font-size:12px}
}

"""
rep(u"/* ══════ 결재라인 ══════ */", CSS + u"/* ══════ 결재라인 ══════ */")

# ─────────────────────────────────────────────── 2) 상단 pill 버튼
rep(
    u'      <div class="pill live"><i></i>LIVE</div>',
    u'      <button class="pill appr-pill" id="apprPill" type="button" aria-haspopup="dialog" aria-controls="apprModal">✅ 승인 대기 <b id="apprPillN">5</b></button>\n'
    u'      <div class="pill live"><i></i>LIVE</div>',
)

# ─────────────────────────────────────────────── 3) 승인 대기 strip (씬·바로가기 아래)
HTML = u"""  </section>

  <section class="appr" id="appr" aria-label="최종 승인 대기 — 대표 결정">
    <div class="appr-h">
      <h2>최종 승인 대기 <span class="tag warn">대표 결정 <b id="apprLeft">5</b>건</span></h2>
      <p>누르면 안건과 자료가 열리고, 결정을 고르면 쎄컨에게 보낼 문구가 복사됩니다</p>
      <button class="btn ok" id="apprOpen" type="button" aria-haspopup="dialog">결정하러 열기 →</button>
    </div>
    <div class="appr-rows" id="apprRows"></div>
  </section>

  <section class="kpis" id="kpiStrip" aria-label="핵심 지표"></section>
"""
rep(
    u"""  </section>

  <section class="kpis" id="kpiStrip" aria-label="핵심 지표"></section>
""",
    HTML,
)

# ─────────────────────────────────────────────── 4) 모달 + 토스트
MODAL = u"""
  <div class="modal" id="apprModal" hidden>
    <div class="modal-card" role="dialog" aria-modal="true" aria-labelledby="apprTitle">
      <div class="modal-h">
        <div>
          <h2 id="apprTitle">최종 승인 대기 <span class="tag warn" id="apprTitleN">5</span></h2>
          <p>안건을 확인하고 <b>승인 · 수정 요청 · 보류</b> 중 하나를 고르세요. 고른 즉시 이 브라우저에 기록되고,
            쎄컨 채팅방에 그대로 붙여넣을 결정 문구가 클립보드에 복사됩니다.</p>
        </div>
        <button class="modal-x" id="apprClose" type="button" aria-label="닫기">✕</button>
      </div>
      <div class="modal-body" id="apprItems"></div>
      <div class="modal-f">
        <p class="modal-note">이 화면의 결정은 <b>기록·전달용</b>입니다. 실제 업로드·발행·주문은 대표님 결정이 쎄컨에게 전달된 뒤에만 진행됩니다.</p>
        <div class="modal-fb">
          <button class="btn ghost" id="apprCopyAll" type="button">결정 전체 복사</button>
          <button class="btn ghost" id="apprReset" type="button">기록 지우기</button>
          <button class="btn ok" id="apprDone" type="button">닫기</button>
        </div>
      </div>
    </div>
  </div>
  <div class="toast" id="toast" role="status" aria-live="polite"></div>
"""
rep(u"<script>\n\"use strict\";", MODAL + u"\n<script>\n\"use strict\";")

# ─────────────────────────────────────────────── 5) DATA — 승인 대기 5건
rep(
    u"""  schedules: [""",
    u"""  /* 최종 승인 대기 — 2026-11-29 05:5x 기준 실제 대기 안건 (가짜 항목 없음) */
  decisions: [
    { id:"sunny_putt", no:"①", who:"써니", title:"골프 퍼트 완결팩 (50cm 러그 퍼트)",
      meta:"무음 프리뷰 상태 · 음성·자막 입히기 전 · 통과 시 골프랩 11-30 편으로 업로드 대기",
      pkg:"2026-11-30_golf_1130_lag_putt_50cm_완결팩",
      links:[{ t:"무음 프리뷰 영상(mp4) 보기", u:"https://drive.google.com/file/d/1Xb52iOB4lzEtQYlMqU1bJKQiJGTJzJQf/view" },
             { t:"완결팩 폴더 열기", u:"https://drive.google.com/drive/folders/1cLpKVZCD6b-NcT62dz9A3-9FpjOTTJpT" }] },
    { id:"jjini_top2", no:"②", who:"찌니", title:"Top 2 승격 + 4편 수정본",
      meta:"golf_20261129_01 · tips_20261129_02 승격 / conv_03 교체본 포함 수정본 확인",
      links:[{ t:"찌니 수정본 폴더 열기", u:"https://drive.google.com/drive/folders/1QdkBEkO3YnK-kmG3zAwQvq7W3nWMdhq_" }] },
    { id:"jju_v2", no:"③", who:"쮸", title:"9편 v2 수정본",
      meta:"오류 3건 정정 · 중복 3건 교체 · 18컷 2분할 반영본 확인",
      links:[{ t:"쮸 v2 수정본 폴더 열기", u:"https://drive.google.com/drive/folders/1KWEotNaogevgV8Qzl_6j0aJABo3T4nNi" }] },
    { id:"eraser", no:"④", who:"빡이", title:"쿠팡 대체 지우개 3종 선택",
      meta:"다이소 1078068(평택·안성) 재고 없음 → 쿠팡 대체 3종 중 1종 선택 · 사진·단가 비교는 쎄컨이 보냅니다",
      links:[] },
    { id:"mz07lf", no:"⑤", who:"코미코", title:"MZ07LF 소형 외경(0~35mm) 재설계",
      meta:"영점·천장 반전 동작범위 문의(11-26) 후속 — 회사 회신에 대한 대표 판단",
      links:[] }
  ],

  schedules: [""",
)

# ─────────────────────────────────────────────── 6) JS — 결정 패널
JS = u"""/* =========================================================
   9. 최종 승인 대기 — 대표 결정 패널 (v3.7.1)
   ========================================================= */
var DEC_KEY = "ai-office-decisions-v1";
var DEC = {};
try { DEC = JSON.parse(localStorage.getItem(DEC_KEY) || "{}") || {}; } catch (e) { DEC = {}; }
var DEC_LABEL = { approve: "✅ 승인", revise: "🔁 수정 요청", hold: "⏸️ 보류" };
var DEC_CLS = { approve: "approve", revise: "revise", hold: "hold" };

function decSave(){
  try { localStorage.setItem(DEC_KEY, JSON.stringify(DEC)); } catch (e) {}
}
function decLine(it, d){
  return "[대시보드 결정] " + it.who + " " + it.title + " → " + DEC_LABEL[d];
}
function decCount(){
  var n = 0;
  for (var i=0;i<DATA.decisions.length;i++) if (DEC[DATA.decisions[i].id]) n++;
  return n;
}
function toast(msg){
  var t = document.getElementById("toast");
  if (!t) return;
  t.textContent = msg;
  t.classList.add("show");
  clearTimeout(toast._tm);
  toast._tm = setTimeout(function(){ t.classList.remove("show"); }, 2800);
}
function copyText(txt){
  function fallback(){
    try {
      var ta = document.createElement("textarea");
      ta.value = txt; ta.setAttribute("readonly", "");
      ta.style.position = "fixed"; ta.style.top = "-1000px"; ta.style.opacity = "0";
      document.body.appendChild(ta); ta.select(); ta.setSelectionRange(0, ta.value.length);
      var ok = document.execCommand && document.execCommand("copy");
      document.body.removeChild(ta);
      return ok;
    } catch (e) { return false; }
  }
  try {
    if (navigator.clipboard && navigator.clipboard.writeText){
      navigator.clipboard.writeText(txt).then(function(){
        toast("결정 기록됨 · 문구 복사됨 — 쎄컨 채팅방에 붙여넣으세요");
      }, function(){
        toast(fallback() ? "결정 기록됨 · 문구 복사됨 — 쎄컨 채팅방에 붙여넣으세요"
                         : "결정은 기록됐어요. 복사가 막혀 있으니 아래 문구를 직접 복사하세요: " + txt);
      });
      return;
    }
  } catch (e) {}
  toast(fallback() ? "결정 기록됨 · 문구 복사됨 — 쎄컨 채팅방에 붙여넣으세요"
                   : "결정은 기록됐어요. 복사가 막혀 있으니 문구를 직접 복사하세요: " + txt);
}

function renderDecisionStrip(){
  var host = document.getElementById("apprRows");
  if (!host) return;
  var html = "";
  for (var i=0;i<DATA.decisions.length;i++){
    var it = DATA.decisions[i], d = DEC[it.id];
    html += '<button class="arow" type="button" data-open="'+it.id+'">'+
      '<b><i>'+it.no+'</i>'+it.title+'</b>'+
      '<em>'+it.who+' · '+it.meta+'</em>'+
      (d ? '<span class="dchip '+(DEC_CLS[d.d]||"")+'">'+DEC_LABEL[d.d]+'</span>'
         : '<span class="dchip" style="background:rgba(255,209,102,.12);border-color:rgba(255,209,102,.3);color:#ffe1a3">결정 대기</span>')+
      '</button>';
  }
  host.innerHTML = html;
  var left = DATA.decisions.length - decCount();
  var l1 = document.getElementById("apprLeft");
  var l2 = document.getElementById("apprPillN");
  var l3 = document.getElementById("apprTitleN");
  if (l1) l1.textContent = left;
  if (l2) l2.textContent = DATA.decisions.length;
  if (l3) l3.textContent = left + " / " + DATA.decisions.length + " 대기";
}

function renderDecisionItems(){
  var host = document.getElementById("apprItems");
  if (!host) return;
  var html = "";
  for (var i=0;i<DATA.decisions.length;i++){
    var it = DATA.decisions[i], rec = DEC[it.id], d = rec ? rec.d : "";
    var links = "";
    if (it.links && it.links.length){
      for (var k=0;k<it.links.length;k++)
        links += '<a href="'+it.links[k].u+'" target="_blank" rel="noopener">'+it.links[k].t+' ↗</a>';
    } else {
      links = '<span class="na">자료 링크 없음 — 사진·단가·도면은 쎄컨 채팅방에서 확인</span>';
    }
    html += '<div class="ditem '+(DEC_CLS[d]||"")+'" data-item="'+it.id+'">'+
      '<div class="dit-h"><span class="no">'+it.no+'</span><b>'+it.title+'</b><span class="who">'+it.who+'</span></div>'+
      '<p class="dit-meta">'+it.meta+'</p>'+
      (it.pkg ? '<span class="dit-pkg">'+it.pkg+'</span>' : '')+
      '<div class="dit-links">'+links+'</div>'+
      '<div class="dit-dec">'+
        '<button class="dbtn approve'+(d==="approve"?" on":"")+'" type="button" data-dec="approve" data-id="'+it.id+'">✅ 승인</button>'+
        '<button class="dbtn revise'+(d==="revise"?" on":"")+'" type="button" data-dec="revise" data-id="'+it.id+'">🔁 수정 요청</button>'+
        '<button class="dbtn hold'+(d==="hold"?" on":"")+'" type="button" data-dec="hold" data-id="'+it.id+'">⏸️ 보류</button>'+
        '<span class="dit-state'+(d?" on":"")+'">'+(d ? DEC_LABEL[d]+" · "+new Date(rec.at).toLocaleString("ko-KR",{month:"2-digit",day:"2-digit",hour:"2-digit",minute:"2-digit"}) : "아직 결정 없음")+'</span>'+
      '</div></div>';
  }
  host.innerHTML = html;
}

var lastFocus = null;
function openDecisions(id){
  var m = document.getElementById("apprModal");
  if (!m) return;
  lastFocus = document.activeElement;
  renderDecisionItems();
  m.hidden = false;
  document.body.classList.add("modal-open");
  var closeBtn = document.getElementById("apprClose");
  if (closeBtn) closeBtn.focus();
  if (id){
    setTimeout(function(){
      var el = m.querySelector('[data-item="'+id+'"]');
      if (el && el.scrollIntoView) el.scrollIntoView({ block: "nearest" });
    }, 30);
  }
}
function closeDecisions(){
  var m = document.getElementById("apprModal");
  if (!m) return;
  m.hidden = true;
  document.body.classList.remove("modal-open");
  if (lastFocus && lastFocus.focus) { try { lastFocus.focus(); } catch (e) {} }
}

function pickDecision(id, d){
  var it = null;
  for (var i=0;i<DATA.decisions.length;i++) if (DATA.decisions[i].id === id) it = DATA.decisions[i];
  if (!it) return;
  if (DEC[id] && DEC[id].d === d){ delete DEC[id]; decSave(); }        // 같은 버튼 다시 누르면 취소
  else { DEC[id] = { d: d, at: new Date().toISOString() }; decSave(); }
  renderDecisionItems();
  renderDecisionStrip();
  if (DEC[id]) copyText(decLine(it, d));
  else toast("결정 취소됨 · " + it.title);
}

(function initDecisions(){
  renderDecisionStrip();
  var openers = ["apprPill", "apprOpen"];
  for (var i=0;i<openers.length;i++){
    var b = document.getElementById(openers[i]);
    if (b) b.addEventListener("click", function(){ openDecisions(); });
  }
  var rows = document.getElementById("apprRows");
  if (rows) rows.addEventListener("click", function(ev){
    var t = ev.target;
    while (t && t !== rows && !(t.getAttribute && t.getAttribute("data-open"))) t = t.parentNode;
    if (t && t !== rows) openDecisions(t.getAttribute("data-open"));
  });
  var items = document.getElementById("apprItems");
  if (items) items.addEventListener("click", function(ev){
    var t = ev.target;
    while (t && t !== items && !(t.getAttribute && (t.getAttribute("data-dec")))) t = t.parentNode;
    if (t && t !== items) pickDecision(t.getAttribute("data-id"), t.getAttribute("data-dec"));
  });
  var x = document.getElementById("apprClose");
  var dn = document.getElementById("apprDone");
  if (x) x.addEventListener("click", closeDecisions);
  if (dn) dn.addEventListener("click", closeDecisions);
  var m = document.getElementById("apprModal");
  if (m) m.addEventListener("click", function(ev){ if (ev.target === m) closeDecisions(); });
  document.addEventListener("keydown", function(ev){
    if (ev.key === "Escape" && m && !m.hidden) closeDecisions();
  });
  var all = document.getElementById("apprCopyAll");
  if (all) all.addEventListener("click", function(){
    var out = [];
    for (var k=0;k<DATA.decisions.length;k++){
      var it = DATA.decisions[k];
      out.push((DEC[it.id] ? decLine(it, DEC[it.id].d) : "[대시보드 결정] " + it.who + " " + it.title + " → 아직 결정 없음"));
    }
    copyText(out.join("\\n"));
  });
  var rs = document.getElementById("apprReset");
  if (rs) rs.addEventListener("click", function(){
    DEC = {}; decSave(); renderDecisionItems(); renderDecisionStrip(); toast("결정 기록을 지웠습니다");
  });
  /* 대표 캐릭터 패널에서도 열기 */
  var panel = document.getElementById("panel");
  if (panel) panel.addEventListener("click", function(ev){
    if (ev.target && ev.target.id === "panelAppr") openDecisions();
  });
})();

renderQuick();"""

rep(u"renderQuick();", JS, 1)

# ─────────────────────────────────────────────── 7) 대표 패널에 결정 버튼
rep(
    u"""    '<dl class="kv">'+rows+'</dl>'+
    (links ? '<div class="lnks">'+links+'</div>' : '');""",
    u"""    '<dl class="kv">'+rows+'</dl>'+
    (links ? '<div class="lnks">'+links+'</div>' : '')+
    (id === "ceo" ? '<button class="btn ok panel-appr" id="panelAppr" type="button" aria-haspopup="dialog">✅ 최종 승인 대기 '+DATA.decisions.length+'건 결정하기</button>' : '');""",
)

# ─────────────────────────────────────────────── 8) 대표 rows 에 실제 대기 건수 반영
rep(
    u"""          ["규칙","유튜브는 공개·비공개·예약 모두 승인 후 업로드"],""",
    u"""          ["규칙","유튜브는 공개·비공개·예약 모두 승인 후 업로드"],
          ["대기","최종 승인 대기 5건 — 카드의 승인 버튼에서 확인·결정"],""",
)

io.open(P, "w", encoding="utf-8").write(src)
print("patched ok: %d -> %d bytes" % (len(orig.encode("utf-8")), len(src.encode("utf-8"))))
