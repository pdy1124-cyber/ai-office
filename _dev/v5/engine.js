/* =========================================================
   6. 라운드 엔진 (v5) — 필드 위 5단계 라운드
   ① 티샷 → ② 카트 이동 → ③ 세컨샷 → ④ 퍼팅 → ⑤ 보고 → 루프
   ========================================================= */
var TLINE = [
  { t:"오더 접수", who:"쩡이(총괄) → 쎄컨(부총괄)", drv:"muse_staging/" },
  { t:"오더 하달", who:"쎄컨(부총괄) → 뮤즈·인스팅트", drv:"muse_staging/" },
  { t:"제작", who:"뮤즈(컷·음성) · 인스팅트(조립)", drv:"muse_staging/" },
  { t:"QA 게이트", who:"쎄컨 · qa_gate.py", drv:"검수대기_패키지/" },
  { t:"크로스 검증", who:"찌니·쮸·써니", drv:"작업요약_인수인계/" },
  { t:"최종 승인", who:"쩡이 → 대표", drv:"작업요약_인수인계/" },
  { t:"업로드", who:"인스팅트", drv:"auto_upload_queue/" }
];

function renderFlow(activeTl, finished){
  var host = document.getElementById("flowList");
  if (!host) return;
  var html = "";
  for (var i=0;i<TLINE.length;i++){
    var cls = "fstep", state = "대기";
    if (finished || i < activeTl){ cls += " done"; state = "완료"; }
    else if (i === activeTl){ cls += " run"; state = "진행"; }
    html += '<li class="'+cls+'"><span class="state">'+state+'</span>'+
      '<span class="n">'+(i+1)+'</span>'+
      '<b>'+TLINE[i].t+'</b>'+
      '<span class="who">'+TLINE[i].who+'</span>'+
      '<span class="drv">'+TLINE[i].drv+'</span></li>';
  }
  host.innerHTML = html;
}

function setHud(k, path){
  var a = document.getElementById("hudK"), b = document.getElementById("hudPath");
  if (a) a.textContent = k;
  if (b) b.textContent = path;
  lastHud = { k:k, path:path };
}
var lastHud = { k:"⛳ 1/5", path:"티샷 · 쩡이 드라이버" };

/* ── 배우 정의 ── */
var TOUR = ["bro","secon","instinct","muse","gildong"];
var WALKER_IDS = TOUR;
var CAST = {
  bro:      { name:"쩡이",   role:"총괄 · 대장", sub:"보고 · 지시 창구", color:"#5aa2ff" },
  secon:    { name:"쎄컨",   role:"부총괄",      sub:"리텐션 · QA",     color:"#37e0c6" },
  instinct: { name:"인스팅트", role:"감사 · 검수", sub:"조립 · 업로드",   color:"#8b8cff" },
  muse:     { name:"뮤즈",   role:"제작 파트너", sub:"사진 · 목소리",   color:"#ff8ac2" },
  gildong:  { name:"길동",   role:"캐디",        sub:"야디지 · 깃대",   color:"#c7f464", caddy:true }
};
var IMG = {
  bro:"assets/full/v5/bro.webp", secon:"assets/full/v5/secon.webp",
  instinct:"assets/full/v5/instinct.webp", muse:"assets/full/v5/muse.webp",
  gildong:"assets/full/v5/c2.webp"
};

var stage = document.getElementById("scene");
var world = document.getElementById("world");
var walkersHost = document.getElementById("walkers");
var fxHost = document.getElementById("fx");
var cartEl = document.getElementById("cart");
var CG = {};
var walkerEls = CG;   /* v3.9 say()/showTalk() 호환 */
var REDUCE = !!(window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches);
var roundOn = true, curPh = -1, phTimer = null, phTimers = [];

function later(fn, ms){ var t = setTimeout(fn, REDUCE ? Math.min(ms, 60) : ms); phTimers.push(t); return t; }
function clearPhaseTimers(){ for (var i=0;i<phTimers.length;i++) clearTimeout(phTimers[i]); phTimers = []; clearTimeout(phTimer); }
function syncGolf(){ /* v5 — 상시 아이돌 골프 모션 없음 */ }

/* ── 캐디 소품 ── */
function caddyProps(){
  return '<span class="gd-bag" aria-hidden="true">'+
    '<svg viewBox="0 0 64 116" xmlns="http://www.w3.org/2000/svg">'+
      '<ellipse cx="30" cy="113" rx="20" ry="3.4" fill="rgba(0,0,0,.35)"/>'+
      '<path d="M8 108 L18 74" stroke="#c9d3dd" stroke-width="3.4" stroke-linecap="round"/>'+
      '<path d="M50 108 L42 74" stroke="#c9d3dd" stroke-width="3.4" stroke-linecap="round"/>'+
      '<path d="M14 72c0-6 5-10 11-10h14c6 0 11 4 11 10l3 30c1 7-4 12-11 12H22c-7 0-12-5-11-12z" fill="#13202e" stroke="#0a1017" stroke-width="1.4"/>'+
      '<path d="M15 40h34v26c0 5-4 9-9 9H24c-5 0-9-4-9-9z" fill="#1b2b3c" stroke="#0a1017" stroke-width="1.2"/>'+
      '<rect x="19" y="62" width="26" height="14" rx="4" fill="#0e1a26"/>'+
      '<rect x="22" y="42" width="4" height="16" rx="1.6" fill="#7ff0d4" opacity=".85"/>'+
      '<path d="M21 40V12M27 40V8M33 40V14M39 40V10" stroke="#cfd9e2" stroke-width="3" stroke-linecap="round"/>'+
      '<path d="M40 44c4-10 12-16 18-18" stroke="#9fb0c0" stroke-width="3" fill="none" stroke-linecap="round" opacity=".55"/>'+
    '</svg></span>';
}

function buildActors(){
  if (!walkersHost) return;
  TOUR.forEach(function(id){
    var c = CAST[id];
    var w = document.createElement("button");
    w.type = "button";
    w.className = "walker" + (c.caddy ? " caddy" : "") + (id === "gildong" ? " mirror" : "");
    w.setAttribute("data-id", id);
    w.setAttribute("aria-label", c.name + " — " + c.role);
    w.innerHTML =
      '<span class="w-fig">'+
        '<span class="w-shadow"></span>'+
        '<img class="w-full" src="'+IMG[id]+'" alt="'+c.name+' 골프 전신" decoding="async">'+
        '<svg class="trail" viewBox="0 0 200 160" preserveAspectRatio="none" aria-hidden="true">'+
          '<path d="M108 158C58 152 20 116 26 66c4-32 28-50 62-50"/></svg>'+
      '</span>'+
      '<span class="w-st">대기</span>'+
      '<span class="w-plate"><span class="w-role">'+c.role+'</span><b class="w-name">'+c.name+'</b><span class="w-sub">'+c.sub+'</span></span>'+
      '<span class="w-bubble"></span>'+
      (c.caddy ? caddyProps() : '');
    walkersHost.appendChild(w);
    CG[id] = w;
    w.addEventListener("click", function(){ select(id); });
    w.style.setProperty("--x", "50%");
    w.style.setProperty("--y", "90%");
    w.style.setProperty("--fh", "calc(20vh * var(--fhm,1))");
    w.classList.add("hidden");
  });
  cartEl.innerHTML = cartSVG([]);
}

/* ── 상태 칩 · 명패 ── */
function chip(id, text, kind){
  var w = CG[id]; if (!w) return;
  var s = w.querySelector(".w-st"); if (!s) return;
  s.textContent = text;
  s.className = "w-st " + (kind || (CAST[id].caddy ? "caddy" : "busy"));
}
function chipAll(text, kind){ TOUR.forEach(function(id){ chip(id, text, kind); }); }
function focusPlate(id){
  TOUR.forEach(function(k){
    var w = CG[k]; if (!w) return;
    var p = w.querySelector(".w-plate");
    if (p) p.classList.toggle("mini", k !== id);
  });
}

/* ── 자리 이동 ── */
function place(id, spot, ms){
  var w = CG[id]; if (!w) return;
  var d = (ms == null ? 900 : ms);
  w.style.setProperty("--wd", (REDUCE ? 0 : d) + "ms");
  w.style.setProperty("--x", spot.x + "%");
  w.style.setProperty("--y", spot.y + "%");
  if (spot.h) w.style.setProperty("--fh", "calc(" + spot.h + "vh * var(--fhm,1))");
  w.style.zIndex = Math.round(spot.y);
  w.classList.remove("hidden");
  w.classList.add("walking");
  clearTimeout(w._wt);
  w._wt = setTimeout(function(){ w.classList.remove("walking"); }, (REDUCE ? 0 : d) + 90);
}
function resetCast(){
  TOUR.forEach(function(id){
    var w = CG[id]; if (!w) return;
    w.classList.add("hidden");
    w.classList.remove("show-flag");
    clearPose(id);
    var p = w.querySelector(".w-plate"); if (p) p.classList.add("mini");
  });
  mark("tee", false); mark("peg", false); mark("pin", false);
  puttLine(null, null, false);
}
function hide(id, delay){
  var w = CG[id]; if (!w) return;
  if (delay) { setTimeout(function(){ w.classList.add("hidden"); }, delay); return; }
  w.classList.add("hidden");
}

function pose(id, p){
  var w = CG[id]; if (!w) return;
  w.classList.remove("pose-address","pose-back","pose-impact","pose-finish");
  if (p) w.classList.add("pose-" + p);
}
function clearPose(id){ pose(id, null); }

function swingTrail(id){
  var w = CG[id]; if (!w || REDUCE) return;
  var t = w.querySelector(".trail"); if (!t) return;
  var p = t.querySelector("path");
  t.classList.remove("sweep");
  void t.offsetWidth;
  t.classList.add("sweep");
  setTimeout(function(){ t.classList.remove("sweep"); }, 430);
}

function swing(id, onImpact){
  var w = CG[id]; if (!w) return;
  if (REDUCE){ if (onImpact) onImpact(); return; }
  pose(id, "address");
  later(function(){ pose(id, "back"); }, 520);
  later(function(){ pose(id, "impact"); swingTrail(id); if (onImpact) onImpact(); }, 1060);
  later(function(){ pose(id, "finish"); }, 1240);
  later(function(){ clearPose(id); }, 2350);
}

/* ── 카트 ── */
var RIDER_SLOT = [
  { x:94,  y:97,  w:86, h:206 },   /* 뒷줄 · 가까운 쪽 */
  { x:124, y:106, w:74, h:178 },   /* 뒷줄 · 먼 쪽 */
  { x:212, y:97,  w:86, h:206 },   /* 앞줄 · 가까운 쪽 */
  { x:242, y:106, w:74, h:178 }    /* 앞줄 · 먼 쪽 */
];
function cartSVG(riders){
  riders = riders || [];
  var imgs = "";
  for (var i=0;i<riders.length && i<RIDER_SLOT.length;i++){
    var s = RIDER_SLOT[i];
    imgs += '<image href="'+IMG[riders[i]]+'" x="'+s.x+'" y="'+s.y+'" width="'+s.w+'" height="'+s.h+'"'+(i%2?' opacity=".86"':'')+'/>';
  }
  return '<svg viewBox="0 0 380 320" xmlns="http://www.w3.org/2000/svg">'+
  '<defs>'+
    '<linearGradient id="cbody" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#ffffff"/><stop offset=".42" stop-color="#eff3f0"/><stop offset=".84" stop-color="#ccd5cf"/><stop offset="1" stop-color="#a3afa8"/></linearGradient>'+
    '<linearGradient id="croof" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#ffffff"/><stop offset=".66" stop-color="#e5eae6"/><stop offset="1" stop-color="#bdc7c0"/></linearGradient>'+
    '<linearGradient id="cseat" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#f8faf8"/><stop offset="1" stop-color="#bec8c2"/></linearGradient>'+
    '<linearGradient id="cglass" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="rgba(220,244,255,.5)"/><stop offset="1" stop-color="rgba(150,200,232,.3)"/></linearGradient>'+
    '<radialGradient id="csh"><stop offset="0" stop-color="rgba(0,0,0,.5)"/><stop offset="1" stop-color="rgba(0,0,0,0)"/></radialGradient>'+
    '<clipPath id="ccab"><rect x="60" y="60" width="286" height="136"/></clipPath>'+
  '</defs>'+
  '<ellipse cx="200" cy="308" rx="180" ry="11" fill="url(#csh)"/>'+
  '<g class="wheel"><circle cx="112" cy="272" r="34" fill="#171b20"/><circle cx="112" cy="272" r="34" fill="none" stroke="#31383f" stroke-width="5"/><circle cx="112" cy="272" r="16" fill="#d3dbe1"/><path d="M112 256v32M96 272h32M100 260l24 24M124 260l-24 24" stroke="#9fadb8" stroke-width="2"/><circle cx="112" cy="272" r="4.5" fill="#77838d"/></g>'+
  '<path d="M62 214h250c9 0 16 6 19 14l4 11c3 8-3 14-11 14H78c-9 0-15-6-13-15l3-13c1-7 0-11-6-11z" fill="url(#cbody)" stroke="#9eaaa3" stroke-width="1.2"/>'+
  '<path d="M74 234h236" stroke="#37e0c6" stroke-width="2.6" opacity=".8"/>'+
  '<path d="M76 241h230" stroke="#7e8b84" stroke-width="1" opacity=".45"/>'+
  '<g class="wheel"><circle cx="292" cy="272" r="34" fill="#171b20"/><circle cx="292" cy="272" r="34" fill="none" stroke="#31383f" stroke-width="5"/><circle cx="292" cy="272" r="16" fill="#d3dbe1"/><path d="M292 256v32M276 272h32M280 260l24 24M304 260l-24 24" stroke="#9fadb8" stroke-width="2"/><circle cx="292" cy="272" r="4.5" fill="#77838d"/></g>'+
  '<rect x="76" y="150" width="12" height="52" rx="6" fill="url(#cseat)" stroke="#a6b1aa" stroke-width="1"/>'+
  '<g class="riders" clip-path="url(#ccab)">'+imgs+'</g>'+
  '<rect x="79" y="185" width="99" height="15" rx="6" fill="url(#cseat)" stroke="#a6b1aa" stroke-width="1"/>'+
  '<rect x="197" y="185" width="99" height="15" rx="6" fill="url(#cseat)" stroke="#a6b1aa" stroke-width="1"/>'+
  '<rect x="82" y="199" width="92" height="14" rx="5" fill="url(#cseat)" stroke="#a6b1aa" stroke-width="1"/>'+
  '<rect x="200" y="199" width="92" height="14" rx="5" fill="url(#cseat)" stroke="#a6b1aa" stroke-width="1"/>'+
  '<rect x="292" y="196" width="30" height="10" rx="4" fill="#dfe5e1" stroke="#a6b1aa" stroke-width="1"/>'+
  '<rect x="58" y="62" width="6" height="154" fill="#eef2ee" stroke="#9eaaa3" stroke-width=".8"/>'+
  '<rect x="330" y="62" width="6" height="152" fill="#eef2ee" stroke="#9eaaa3" stroke-width=".8"/>'+
  '<path d="M44 62c0-9 5-14 14-14h264c9 0 14 5 14 14v8c0 4-3 7-7 7H51c-4 0-7-3-7-7z" fill="url(#croof)" stroke="#9eaaa3" stroke-width="1.2"/>'+
  '<path d="M50 60h280" stroke="#fff" stroke-width="2" opacity=".9"/>'+
  '<path d="M330 68h8l8 96h-10z" fill="url(#cglass)" stroke="rgba(255,255,255,.75)" stroke-width="1"/>'+
  '<rect x="326" y="216" width="12" height="8" rx="3.5" fill="#fff7d6" stroke="#c8bd8c"/>'+
  '<g class="dust"><ellipse cx="96" cy="300" rx="14" ry="6" fill="rgba(226,236,214,.5)"/><ellipse cx="76" cy="302" rx="9" ry="4" fill="rgba(226,236,214,.35)"/></g>'+
  '</svg>';
}
function cartTo(x, y, w, ms){
  if (!cartEl) return;
  cartEl.style.transitionDuration = (REDUCE ? 0 : (ms || 900)) + "ms";
  cartEl.style.left = x + "%";
  cartEl.style.top = y + "%";
  cartEl.style.setProperty("--cw", w + "%");
  cartEl.style.zIndex = Math.max(1, Math.round(y) - 3);
}
function cartRiders(list){ if (cartEl) cartEl.innerHTML = cartSVG(list); }
function cartRoll(on){ if (cartEl) cartEl.classList.toggle("rolling", !!on); }

/* ── 표식 ── */
function mark(name, on){
  var map = { tee:"teeMat", peg:"teePeg", pin:"pinRing" };
  var el2 = document.getElementById(map[name] || name);
  if (el2) el2.classList.toggle("on", !!on);
}
function puttLine(from, to, on){
  var svg = document.getElementById("puttSvg"), p = document.getElementById("puttPath");
  if (!svg || !p) return;
  if (from && to){
    var mx = (from.x + to.x)/2 + 0.6, my = (from.y + to.y)/2 + 1.2;
    p.setAttribute("d", "M"+from.x+" "+from.y+" Q"+mx+" "+my+" "+to.x+" "+to.y);
  }
  svg.classList.toggle("on", !!on);
}

/* ── 이펙트 ── */
function dotAt(x, y){
  var d = document.createElement("span");
  d.className = "bdot"; d.style.left = x + "%"; d.style.top = y + "%";
  fxHost.appendChild(d);
  setTimeout(function(){ d.remove(); }, 640);
}
function burstAt(x, y){
  var p = document.createElement("span");
  p.className = "burst"; p.style.left = x + "%"; p.style.top = y + "%";
  fxHost.appendChild(p);
  setTimeout(function(){ p.remove(); }, 560);
}
function puffAt(x, y){
  var p = document.createElement("span");
  p.className = "puff"; p.style.left = x + "%"; p.style.top = y + "%";
  fxHost.appendChild(p);
  setTimeout(function(){ p.remove(); }, 960);
}
function labelAt(x, y, text){
  var d = document.createElement("span");
  d.className = "dist"; d.style.left = x + "%"; d.style.top = y + "%"; d.textContent = text;
  fxHost.appendChild(d);
  setTimeout(function(){ d.remove(); }, 2300);
}
function flyBall(from, to, o){
  o = o || {};
  var b = document.createElement("span");
  b.className = "ball";
  b.style.left = from.x + "%"; b.style.top = from.y + "%";
  fxHost.appendChild(b);
  var dur = REDUCE ? 1 : (o.dur || 1450), apex = o.apex == null ? 14 : o.apex;
  var t0 = performance.now(), n = 0;
  function frame(t){
    var p = Math.min(1, (t - t0) / dur);
    var x = from.x + (to.x - from.x) * p;
    var yb = from.y + (to.y - from.y) * p;
    var lift = Math.sin(Math.PI * p) * apex * (1 - 0.28 * p);
    var y = yb - lift;
    b.style.left = x + "%"; b.style.top = y + "%";
    var sc = 1 - 0.4 * Math.sin(Math.PI * p);
    b.style.transform = "translate(-50%,-50%) scale(" + sc.toFixed(2) + ")";
    if (n++ % 3 === 0 && p < .95 && !REDUCE) dotAt(x, y);
    if (p < 1) requestAnimationFrame(frame);
    else { b.remove(); if (o.done) o.done(); }
  }
  requestAnimationFrame(frame);
}
function rollBall(from, to, o){
  o = o || {};
  var b = document.createElement("span");
  b.className = "ball";
  fxHost.appendChild(b);
  var dur = REDUCE ? 1 : (o.dur || 1500), curve = o.curve || 0;
  var t0 = performance.now(), n = 0;
  function frame(t){
    var p = Math.min(1, (t - t0) / dur);
    var e = 1 - Math.pow(1 - p, 2.4);
    var x = from.x + (to.x - from.x) * e + Math.sin(Math.PI * p) * curve;
    var y = from.y + (to.y - from.y) * e + Math.sin(Math.PI * p) * curve * 0.25;
    b.style.left = x + "%"; b.style.top = y + "%";
    b.style.transform = "translate(-50%,-50%) scale(" + (1 - 0.18 * p).toFixed(2) + ")";
    if (n++ % 4 === 0 && p < .9 && !REDUCE) dotAt(x, y);
    if (p < 1) requestAnimationFrame(frame);
    else {
      b.style.transition = "opacity .22s, transform .22s";
      b.style.opacity = "0";
      setTimeout(function(){ b.remove(); }, 260);
      if (o.done) o.done();
    }
  }
  requestAnimationFrame(frame);
}
function confettiAt(x, y){
  if (REDUCE) return;
  var cols = ["#7ff0d4","#ffd166","#ff8ac2","#8ff0b0","#ffffff"];
  for (var i=0;i<16;i++){
    var c = document.createElement("span");
    c.className = "confetti";
    c.style.left = x + "%"; c.style.top = y + "%";
    c.style.background = cols[i % cols.length];
    c.style.setProperty("--dx", (Math.random()*130-65).toFixed(0) + "px");
    c.style.setProperty("--dy", (-40 - Math.random()*80).toFixed(0) + "px");
    c.style.setProperty("--rot", (Math.random()*720-360).toFixed(0) + "deg");
    fxHost.appendChild(c);
    (function(el2){ setTimeout(function(){ el2.remove(); }, 1600); })(c);
  }
}

/* ── 카메라 ── */
var curCam = null;
function setCam(pt, ms){
  var W = world.clientWidth, H = world.clientHeight;
  if (!W || !H) return;
  var s = pt.s || 1.2;
  if (window.innerWidth <= 860) s = 1 + (s - 1) * 0.62;
  var tx = W * (0.5 - s * (pt.cx || 50) / 100);
  var ty = H * (0.60 - s * (pt.cy || 70) / 100);
  tx = Math.max(W * (1 - s), Math.min(0, tx));
  ty = Math.max(H * (1 - s), Math.min(0, ty));
  world.style.transitionDuration = (REDUCE ? 0 : (ms || 1700)) + "ms";
  world.style.transform = "translate3d(" + tx.toFixed(1) + "px," + ty.toFixed(1) + "px,0) scale(" + s.toFixed(3) + ")";
  curCam = pt;
}

/* ── 단계 정의 ── */
var PHASES = [
  { id:"tee",    n:"티샷",   sub:"쩡이 · 드라이버",     tl:0, dur:7600, cam:{s:1.22,cx:40,cy:85} },
  { id:"cart",   n:"카트",   sub:"탑승 · 180m 이동",    tl:1, dur:5800, cam:{s:1.16,cx:44,cy:82} },
  { id:"iron",   n:"아이언", sub:"쎄컨 · 7번 168m",     tl:2, dur:7400, cam:{s:1.26,cx:56,cy:77} },
  { id:"putt",   n:"퍼팅",   sub:"뮤즈 · 4.2m",         tl:3, dur:7600, cam:{s:1.45,cx:79,cy:69} },
  { id:"report", n:"보고",   sub:"대표 승인 대기 5건",   tl:5, dur:6000, cam:{s:1.22,cx:72,cy:88} }
];

var SPOT = {
  teeHit:   { x:33.8, y:86.0, h:22.6 },
  teeCaddy: { x:27.6, y:85.4, h:21.4 },
  fairHit:  { x:55.2, y:75.4, h:17.2 },
  fairCaddy:{ x:60.8, y:76.0, h:16.4 },
  greenPut: { x:76.0, y:69.9, h:12.4 },
  greenCaddy:{ x:81.6, y:68.6, h:12.0 },
  rep1:{ x:76.6, y:85.2, h:21.0 },
  rep2:{ x:72.2, y:85.7, h:20.6 },
  rep3:{ x:67.8, y:86.2, h:20.2 },
  rep4:{ x:63.4, y:86.7, h:19.8 },
  repCaddy:{ x:81.4, y:85.4, h:20.2 }
};
var HOLE = { x:79.6, y:68.9 };
var TEE_CART = { x:15.8, y:83.8, w:20.0 };

/* ── 단계 ① 티샷 ── */
function phTee(){
  resetCast();
  setCam(PHASES[0].cam, 1700);
  mark("tee", true); mark("peg", true); mark("pin", false); puttLine(null, null, false);
  cartRoll(false); cartTo(TEE_CART.x, TEE_CART.y, TEE_CART.w, 900); cartRiders(["secon","instinct","muse"]);
  place("bro", SPOT.teeHit, 800); chip("bro", "① 티샷 · 드라이버", "busy");
  place("gildong", SPOT.teeCaddy, 900); chip("gildong", "야디지 확인", "caddy");
  focusPlate("bro");
  setHud("⛳ 1/5", "티샷 · 쩡이 드라이버");
  later(function(){ say("gildong", "바람 없습니다. 왼쪽 러프는 피하세요.", 2400); }, 700);
  later(function(){ say("secon", "티샷 올려주세요 — 카트에서 대기합니다.", 2000); }, 1500);
  later(function(){
    swing("bro", function(){
      chip("bro", "임팩트!", "ok");
      burstAt(35.2, 85.0); puffAt(35.0, 85.4);
      flyBall({ x:35.6, y:85.2 }, { x:51.0, y:79.2 }, { dur:1500, apex:12, done:function(){
        puffAt(51.0, 79.4);
        labelAt(51.0, 77.4, "235m · 페어웨이");
        say("bro", "235m — 한가운데입니다.", 2400);
        chip("bro", "235m · 페어웨이", "ok");
      }});
    });
  }, 2000);
  later(function(){ mark("tee", false); mark("peg", false); }, 3300);
}

/* ── 단계 ② 카트 이동 ── */
function phCart(){
  resetCast();
  setCam({ s:1.2, cx:33, cy:84 }, 1400);
  mark("tee", false); mark("peg", false); mark("pin", false); puttLine(null, null, false);
  chip("bro", "카트 탑승", "busy"); chip("gildong", "카트 안내", "caddy");
  focusPlate("gildong");
  later(function(){ place("bro", { x:TEE_CART.x, y:TEE_CART.y + 1, h:20 }, 700); }, 60);
  later(function(){ hide("bro"); cartRiders(["bro","secon","instinct","muse"]); }, 780);
  later(function(){ setCam({ s:1.14, cx:46, cy:81 }, 3400); cartRoll(true); cartTo(57.6, 78.0, 17.0, 3400); }, 820);
  later(function(){
    place("gildong", { x:46.4, y:79.4, h:18.2 }, 3400);
    chip("gildong", "카트 뒤따라 이동", "caddy");
  }, 900);
  setHud("⛳ 2/5", "카트 이동 · 페어웨이 180m");
  later(function(){ say("muse", "다음 지점까지 180m — 3분이면 도착합니다.", 2400); }, 1700);
  later(function(){ cartRoll(false); }, 4400);
}

/* ── 단계 ③ 세컨샷 ── */
function phIron(){
  resetCast();
  setCam(PHASES[2].cam, 1900);
  cartRoll(false); cartTo(69.0, 77.2, 15.2, 1200); cartRiders(["bro","instinct","muse"]);
  place("secon", SPOT.fairHit, 900); chip("secon", "③ 세컨샷 · 7번 아이언", "busy");
  place("gildong", SPOT.fairCaddy, 950); chip("gildong", "거리 168m · 맞바람", "caddy");
  focusPlate("secon");
  setHud("⛳ 3/5", "세컨샷 · 쎄컨 7번 아이언 168m");
  later(function(){ say("gildong", "핀까지 168m, 바람 맞바람 — 한 클럽 더 잡으세요.", 2600); }, 700);
  later(function(){
    swing("secon", function(){
      chip("secon", "임팩트!", "ok");
      burstAt(57.2, 74.9); puffAt(57.0, 75.2);
      flyBall({ x:57.4, y:74.8 }, { x:75.8, y:69.8 }, { dur:1500, apex:10, done:function(){
        puffAt(75.8, 69.9);
        labelAt(73.6, 67.6, "핀 3m");
        say("secon", "핀 3m 앞에 붙였습니다.", 2400);
        chip("secon", "핀 3m", "ok");
      }});
    });
  }, 1900);
}

/* ── 단계 ④ 퍼팅 ── */
function phPutt(){
  resetCast();
  setCam(PHASES[3].cam, 2000);
  cartRoll(false); cartTo(67.4, 72.2, 13.4, 1600); cartRiders(["bro","secon","instinct"]);
  mark("pin", true);
  place("muse", SPOT.greenPut, 1100); chip("muse", "④ 퍼팅 · 4.2m", "busy");
  place("gildong", SPOT.greenCaddy, 1150); chip("gildong", "그린 리딩", "caddy");
  focusPlate("muse");
  var from = { x:76.9, y:69.6 }, to = HOLE;
  puttLine(from, to, true);
  setHud("⛳ 4/5", "퍼팅 · 뮤즈 4.2m · 길동 그린 리딩");
  later(function(){ say("gildong", "왼쪽으로 반 컵 — 살짝 세게 보냅니다.", 2400); }, 900);
  later(function(){
    pose("muse", "address");
    later(function(){ pose("muse", "back"); }, 520);
    later(function(){
      pose("muse", "impact"); swingTrail("muse"); burstAt(77.1, 69.5);
      chip("muse", "퍼팅!", "ok");
      rollBall(from, to, { dur:1650, curve:0.45, done:function(){
        puttLine(null, null, false);
        confettiAt(to.x, to.y);
        labelAt(to.x, to.y - 2.2, "버디!");
        say("muse", "들어갔습니다 — 버디!", 2400);
        chip("muse", "버디!", "ok");
        chip("gildong", "홀아웃", "ok");
        var pin = document.getElementById("pin");
        if (pin){ pin.classList.add("hit"); setTimeout(function(){ pin.classList.remove("hit"); }, 1400); }
      }});
    }, 1060);
    later(function(){ pose("muse", "finish"); }, 1240);
    later(function(){ clearPose("muse"); }, 4200);
  }, 1800);
}

/* ── 단계 ⑤ 보고 ── */
function phReport(){
  resetCast();
  setCam(PHASES[4].cam, 1800);
  mark("pin", false); puttLine(null, null, false);
  cartRoll(false); cartTo(57.0, 86.6, 19.0, 2200); cartRiders([]);
  place("bro", SPOT.rep1, 1500); chip("bro", "보고 · 승인 5건", "busy");
  place("secon", SPOT.rep2, 1450); chip("secon", "대기");
  place("instinct", SPOT.rep3, 1400); chip("instinct", "대기");
  place("muse", SPOT.rep4, 1350); chip("muse", "대기");
  place("gildong", SPOT.repCaddy, 1400); chip("gildong", "정리", "caddy");
  focusPlate(null);
  var ceo = document.getElementById("ceoDesk");
  if (ceo) ceo.classList.add("pulse");
  setStatus("ceo", "승인 대기");
  renderFlow(5, false);
  setHud("⛳ 5/5", "보고 · 대표 승인 대기 5건");
  later(function(){ say("bro", "대표님, 4번 홀 버디로 마무리했습니다. 승인 대기 5건 올립니다.", 3200); }, 1600);
  later(function(){ say("gildong", "카트 정리하고 5번 홀 준비하겠습니다.", 2200); }, 3600);
}

var PH_RUN = { tee:phTee, cart:phCart, iron:phIron, putt:phPutt, report:phReport };

/* ── 실행 ── */
function goPhase(i){
  if (i == null || i < 0) i = 0;
  i = i % PHASES.length;
  clearPhaseTimers();
  curPh = i;
  var pt = PHASES[i];
  var steps = document.querySelectorAll("#rail .rstep");
  for (var k=0;k<steps.length;k++){
    var on = k === i;
    steps[k].classList.toggle("on", on);
    steps[k].classList.toggle("done", k < i);
    steps[k].setAttribute("aria-current", on ? "step" : "false");
  }
  var holeEl = document.getElementById("railHole");
  if (holeEl) holeEl.textContent = (i+1) + "/5";
  renderFlow(pt.tl, false);
  PH_RUN[pt.id]();
  if (roundOn){
    phTimer = setTimeout(function(){ goPhase(i + 1); }, pt.dur);
  }
}

function startRound(){
  clearPhaseTimers();
  if (fxHost) fxHost.innerHTML = "";
  resetCast();
  var ceo = document.getElementById("ceoDesk");
  if (ceo) ceo.classList.remove("pulse", "approved");
  setStatus("ceo", "승인 대기");
  goPhase(0);
}

function setRoundOn(on){
  roundOn = !!on;
  var btn = document.getElementById("btnPlay");
  if (btn){
    btn.textContent = roundOn ? "⏸ 정지" : "▶ 재생";
    btn.setAttribute("aria-pressed", roundOn ? "true" : "false");
  }
  var auto = document.getElementById("btnAuto");
  if (auto){
    auto.classList.toggle("on", roundOn);
    auto.textContent = roundOn ? "자동 순환 ON" : "자동 순환 OFF";
    auto.setAttribute("aria-pressed", roundOn ? "true" : "false");
  }
  clearTimeout(phTimer);
  if (roundOn && curPh >= 0){
    phTimer = setTimeout(function(){ goPhase(curPh + 1); }, 1400);
  }
}

document.getElementById("ceoDesk").addEventListener("click", function(){ select("ceo"); });

(function(){
  var rail = document.getElementById("rail");
  if (rail) rail.addEventListener("click", function(ev){
    var b = ev.target.closest ? ev.target.closest("button") : null;
    if (!b) return;
    if (b.classList.contains("rstep")){
      setRoundOn(true);
      goPhase(parseInt(b.getAttribute("data-ph"), 10) || 0);
    }
  });
  var skip = document.getElementById("btnSkip");
  if (skip) skip.addEventListener("click", function(){ goPhase(curPh + 1); });
  var play = document.getElementById("btnPlay");
  if (play) play.addEventListener("click", function(){ setRoundOn(!roundOn); });
})();

/* ── 아래 결재라인 섹션 버튼 → 라운드 단계 연결 ── */
(function(){
  var o = document.getElementById("btnOrder");
  if (o) o.addEventListener("click", function(){ setRoundOn(true); goPhase(0); });
  var r = document.getElementById("btnRevise");
  if (r) r.addEventListener("click", function(){ setRoundOn(false); goPhase(2); });
  var a = document.getElementById("btnApprove");
  if (a) a.addEventListener("click", function(){ setRoundOn(false); goPhase(4); });
  var t = document.getElementById("btnAuto");
  if (t) t.addEventListener("click", function(){ setRoundOn(!roundOn); });
})();

/* ── 창 크기 변경 시 카메라 재계산 ── */
(function(){
  var rT = null;
  window.addEventListener("resize", function(){
    clearTimeout(rT);
    rT = setTimeout(function(){ if (curCam) setCam(curCam, 60); }, 180);
  });
})();

/* ── 한글 비교용 — 파일 안에서 NFC/NFD가 섞여 있어 항상 NFC로 맞춘다 */
function norm(s){ return (s == null ? "" : String(s)).normalize("NFC"); }
var K = { idle:norm("대기"), done:norm("완료"), pass:norm("통과"), upload:norm("게시"),
          wait:norm("상신"), appr:norm("승인") };
var IDLE_TXT = [K.idle, K.done, norm("승인 완료"), norm("수정 완료")];

/* ── 대표 상태 칩 ── */
function setStatus(id, text){
  if (id === "ceo"){
    var el2 = document.getElementById("ceoSt");
    if (!el2) return;
    var t = norm(text), cls = "";
    if (t.indexOf(K.done) >= 0 || t.slice(-2) === K.appr) cls = "ok";
    else if (t.indexOf(K.idle) >= 0 || t.indexOf(K.wait) >= 0) cls = "busy";
    el2.textContent = text; el2.className = "ceo-st " + cls;
  }
}
function setAuto(on){ setRoundOn(on); }
