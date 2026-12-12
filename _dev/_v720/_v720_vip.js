/* =========================================================
   v7.2.0 — 권한 모드 (VIP 무료 보안키) · Park Lab 앱 현황
   잠금이 풀린 브라우저(#lockBody) 안에서만 동작한다.
   · 평문 키는 화면 메모리에만 두고, 다시 잠그기·15분 유휴·새로고침 시 즉시 지운다.
   · 저장·전송되는 값은 SHA-256 해시(hex 64자)뿐 — vip-keys.json 에도, 이 페이지에도,
     저장소에도 평문 키를 남기지 않는다.
   · 이 페이지는 저장소에 직접 쓰지 않는다. 내보낸 JSON을 GitHub 편집 화면에 붙여 넣는다.
   ========================================================= */
var VIP_APPS = [
  { id:"parklab-arcade", name:"Park Lab 3-in-1 아케이드", package:"com.parklab.minigame3" },
  { id:"sceneshot", name:"씬샷(SceneShot) AI 카메라", package:null }
];
/* 0·O·1·I·L 을 뺀 30자 — 손으로 옮겨 적어도 헷갈리지 않는다 */
var VIP_ALPHA = "ABCDEFGHJKMNPQRSTVWXYZ23456789";
var VIP_HASH_RE = /^[0-9a-f]{64}$/;
var VIP = { data:null, hash:null, msgT:null };

function vipMsg(kind, text){
  var m = document.getElementById("vipMsg");
  if (!m) return;
  m.className = "vip-msg" + (kind ? " " + kind : "");
  m.textContent = text || "";
}
function vipStamp(t){
  var s = document.getElementById("vipStamp");
  if (s && t) s.textContent = t;
}
function vipNormKey(s){ return String(s == null ? "" : s).trim().toUpperCase(); }
function vipShort(h){ return String(h || "").slice(0, 10) + "…" + String(h || "").slice(-4); }
function vipNow(){ return new Date().toISOString().replace(/\.\d{3}Z$/, "Z"); }
function vipAppName(id){
  for (var i=0;i<VIP_APPS.length;i++) if (VIP_APPS[i].id === id) return VIP_APPS[i].name;
  return id;
}

/* 안전한 랜덤 키 — crypto.getRandomValues, 편향 없는 rejection sampling.
   20자 × log2(30) ≈ 98비트 엔트로피. 형식 PLV-XXXX-XXXX-XXXX-XXXX */
function vipRandomKey(){
  if (!(window.crypto && crypto.getRandomValues)) return null;
  var out = [];
  while (out.length < 20){
    var buf = new Uint8Array(32);
    crypto.getRandomValues(buf);
    for (var i=0;i<buf.length && out.length<20;i++){
      if (buf[i] >= 240) continue;            /* 240 = 30 × 8 — 나머지 편향 제거 */
      out.push(VIP_ALPHA.charAt(buf[i] % VIP_ALPHA.length));
    }
  }
  var s = out.join("");
  return "PLV-" + s.slice(0,4) + "-" + s.slice(4,8) + "-" + s.slice(8,12) + "-" + s.slice(12,16) + "-" + s.slice(16,20);
}
async function vipSha256Hex(text){
  if (!(window.crypto && crypto.subtle && crypto.subtle.digest))
    throw new Error("이 브라우저에서는 Web Crypto(SHA-256)를 쓸 수 없습니다. https 주소로 다시 열어 주세요.");
  var raw = new TextEncoder().encode(vipNormKey(text));
  var buf = await crypto.subtle.digest("SHA-256", raw);
  var b = new Uint8Array(buf), h = "";
  for (var i=0;i<b.length;i++) h += (b[i] < 16 ? "0" : "") + b[i].toString(16);
  return h;
}
function vipClearPlain(){
  VIP.hash = null;
  ["vipKeyIn","vipPlain","vipHash"].forEach(function(id){
    var el = document.getElementById(id);
    if (el){ el.value = ""; if (el.id !== "vipKeyIn") el.classList.add("none"); }
  });
  var p = document.getElementById("vipPending");
  if (p) p.textContent = "해시 없음";
}
function vipShowPlain(key, hash){
  var p = document.getElementById("vipPlain"), h = document.getElementById("vipHash"), pend = document.getElementById("vipPending");
  if (p){ p.value = key || ""; p.classList.toggle("none", !key); }
  if (h){ h.value = hash || ""; h.classList.toggle("none", !hash); }
  if (pend) pend.textContent = hash ? "해시 준비됨" : "해시 없음";
}

/* ── 데이터 정규화 ────────────────────────────────────────
   해시 형식(hex 64자)이 아닌 값은 목록에서 버린다 — 평문 키나 오타가
   실수로 섞여 들어와도 저장·내보내기로 이어지지 않게 하는 마지막 방어선. */
function vipNormalize(d){
  d = (d && typeof d === "object") ? d : {};
  var ev = (d.event && typeof d.event === "object") ? d.event : {};
  var pr = (ev.prices && typeof ev.prices === "object") ? ev.prices : {};
  var out = {
    schema: "parklab-vip-keys/1",
    updated: typeof d.updated === "string" ? d.updated : null,
    algo: "SHA-256",
    normalize: "trim+uppercase",
    apps: VIP_APPS.map(function(a){ return { id:a.id, name:a.name, package:a.package }; }),
    event: {
      name: typeof ev.name === "string" ? ev.name : "VIP 지인 이벤트",
      starts: typeof ev.starts === "string" ? ev.starts : null,
      ends: typeof ev.ends === "string" ? ev.ends : null,
      currency: "KRW",
      prices: {}
    },
    grants: []
  };
  VIP_APPS.forEach(function(a){
    var p = (pr[a.id] && typeof pr[a.id] === "object") ? pr[a.id] : {};
    out.event.prices[a.id] = {
      adRemove: (typeof p.adRemove === "number" && isFinite(p.adRemove)) ? p.adRemove : null,
      fullUnlock: (typeof p.fullUnlock === "number" && isFinite(p.fullUnlock)) ? p.fullUnlock : null,
      note: typeof p.note === "string" ? p.note : "가격 미정 — 대표 확정 후 입력"
    };
  });
  var seen = {};
  (Array.isArray(d.grants) ? d.grants : []).forEach(function(g, i){
    if (!g || typeof g !== "object") return;
    var h = String(g.hash || "").trim().toLowerCase();
    if (!VIP_HASH_RE.test(h) || seen[h]) return;
    seen[h] = 1;
    var apps = (Array.isArray(g.apps) ? g.apps : []).filter(function(id){
      return VIP_APPS.some(function(a){ return a.id === id; });
    });
    out.grants.push({
      id: typeof g.id === "string" && g.id ? g.id : "vip-" + String(i + 1).replace(/^(\d)$/, "0$1"),
      label: typeof g.label === "string" ? g.label : "VIP",
      apps: apps.length ? apps : ["parklab-arcade"],
      hash: h,
      status: g.status === "revoked" ? "revoked" : "active",
      issued: typeof g.issued === "string" ? g.issued : "",
      revoked: typeof g.revoked === "string" ? g.revoked : null,
      note: typeof g.note === "string" ? g.note : ""
    });
  });
  return out;
}

function vipRenderList(){
  var box = document.getElementById("vipList"), cnt = document.getElementById("vipCount");
  if (!box || !VIP.data) return;
  var gs = VIP.data.grants;
  var on = gs.filter(function(g){ return g.status === "active"; }).length;
  if (cnt) cnt.textContent = gs.length ? (gs.length + "건 · 사용 " + on + " / 폐기 " + (gs.length - on)) : "0건";
  if (!gs.length){
    box.innerHTML = '<p class="vip-empty">등록된 키가 없습니다. 위 1~2단계에서 키를 만들고 해시를 목록에 추가한 뒤, 아래 <b>vip-keys.json 복사</b>로 파일을 갱신하세요.</p>';
    return;
  }
  var h = "";
  for (var i=0;i<gs.length;i++){
    var g = gs[i], rev = g.status === "revoked";
    h += '<div class="vip-rowv' + (rev ? " rev" : "") + '">' +
      '<div class="v1"><b>' + esc(g.label || "VIP") +
        '<span class="' + (rev ? "rev" : "on") + '">' + (rev ? "폐기" : "사용") + '</span></b>' +
        '<code>' + esc(vipShort(g.hash)) + '</code>' +
        '<em>' + esc(g.apps.map(vipAppName).join(" · ")) +
          (g.issued ? " · 발급 " + esc(g.issued) : "") +
          (rev && g.revoked ? " · 폐기 " + esc(g.revoked) : "") +
          (g.note ? " · " + esc(g.note) : "") + '</em></div>' +
      '<div class="vip-act">' +
        '<button class="vip-mini' + (rev ? " undo" : "") + '" type="button" data-viprev="' + i + '">' + (rev ? "복구" : "폐기") + '</button>' +
        '<button class="vip-mini" type="button" data-vipdel="' + i + '">삭제</button>' +
      '</div></div>';
  }
  box.innerHTML = h;
}

function vipRenderPrices(){
  var box = document.getElementById("vipPrices"), st = document.getElementById("vipPriceState");
  if (!box || !VIP.data) return;
  var ev = VIP.data.event, any = false, h = "";
  VIP_APPS.forEach(function(a){
    var p = ev.prices[a.id] || { adRemove:null, fullUnlock:null };
    if (typeof p.adRemove === "number" || typeof p.fullUnlock === "number") any = true;
    h += '<div class="vip-price"><div class="vp-h"><b>' + esc(a.name) + '</b>' +
      ((typeof p.adRemove === "number" || typeof p.fullUnlock === "number") ? '' : '<em>미정</em>') + '</div>' +
      '<div class="vip-f"><label for="vipP_' + a.id + '_a">광고 제거(원)</label>' +
        '<input type="number" min="0" step="100" inputmode="numeric" class="vip-in" id="vipP_' + a.id + '_a" data-vipprice="' + a.id + '|adRemove" value="' + (typeof p.adRemove === "number" ? p.adRemove : "") + '" placeholder="미정"></div>' +
      '<div class="vip-f"><label for="vipP_' + a.id + '_f">전 기능 해금(원)</label>' +
        '<input type="number" min="0" step="100" inputmode="numeric" class="vip-in" id="vipP_' + a.id + '_f" data-vipprice="' + a.id + '|fullUnlock" value="' + (typeof p.fullUnlock === "number" ? p.fullUnlock : "") + '" placeholder="미정"></div>' +
      '</div>';
  });
  box.innerHTML = h;
  if (st) st.textContent = any ? "입력됨" : "미정 — 대표 확정 후 입력";
}
function vipRenderEvent(){
  if (!VIP.data) return;
  var ev = VIP.data.event;
  var n = document.getElementById("vipEventName"), st = document.getElementById("vipEventStart"), en = document.getElementById("vipEventEnd");
  if (n) n.value = ev.name || "";
  if (st) st.value = ev.starts || "";
  if (en) en.value = ev.ends || "";
}
function vipRender(){ vipRenderEvent(); vipRenderList(); vipRenderPrices(); }

/* 내보내기 — grants의 해시·라벨·앱·상태만 담는다. 평문 키 필드는 애초에 만들지 않는다. */
function vipExportText(){
  var d = VIP.data || vipNormalize({});
  var out = {
    schema: "parklab-vip-keys/1",
    updated: vipNow(),
    algo: "SHA-256",
    normalize: "trim+uppercase",
    note: "각 앱은 입력한 키를 trim+대문자로 정규화한 뒤 SHA-256(hex 소문자 64자)을 계산해 grants[].hash 와 비교합니다. status가 \"active\"이고 apps에 앱 id가 있으면 광고 제거 + 전 기능 해금. 평문 키는 이 파일에 저장하지 않습니다.",
    apps: d.apps,
    event: d.event,
    grants: d.grants.map(function(g){
      return { id:g.id, label:g.label, apps:g.apps, hash:g.hash, status:g.status, issued:g.issued, revoked:g.revoked, note:g.note };
    })
  };
  return JSON.stringify(out, null, 2) + "\n";
}

function vipCopyText(text, okText){
  function done(ok){
    if (ok) vipMsg("ok", okText);
    else vipMsg("err", "복사하지 못했습니다 — 값을 길게 눌러 직접 선택해 복사해 주세요.");
  }
  function fallback(){
    try {
      var ta = document.createElement("textarea");
      ta.value = text;
      ta.setAttribute("readonly", "");
      ta.style.position = "fixed"; ta.style.top = "-1000px"; ta.style.opacity = "0";
      document.body.appendChild(ta);
      ta.select(); ta.setSelectionRange(0, text.length);
      var ok = document.execCommand && document.execCommand("copy");
      ta.remove();
      done(!!ok);
    } catch(e){ done(false); }
  }
  if (navigator.clipboard && navigator.clipboard.writeText){
    navigator.clipboard.writeText(text).then(function(){ done(true); }, fallback);
  } else fallback();
}

async function vipLoad(){
  try {
    var r = await fetch("vip-keys.json", { cache:"no-store" });
    if (!r.ok) throw new Error("HTTP " + r.status);
    var d = await r.json();
    VIP.data = vipNormalize(d);
    vipStamp("vip-keys.json " + (VIP.data.updated ? String(VIP.data.updated).replace("T", " ").replace(/(\+09:00|Z)$/, " KST") : "갱신 시각 없음") + " · 키 " + VIP.data.grants.length + "건");
    vipMsg("ok", "vip-keys.json 을 불러왔습니다 — 등록 키 " + VIP.data.grants.length + "건.");
  } catch (e){
    VIP.data = vipNormalize({});
    vipStamp("vip-keys.json 없음 · 빈 목록");
    vipMsg("err", "vip-keys.json 을 읽지 못했습니다(" + ((e && e.message) ? e.message : "오류") + ") — 빈 목록으로 시작합니다. 내보낸 JSON을 저장소에 올리면 다음부터 읽힙니다.");
  }
  vipRender();
}

function vipEnter(){
  vipInit();
  vipClearPlain();
  vipLoad();
}

function vipInit(){
  var sec = document.getElementById("vipSec");
  if (!sec || VIP.inited) return;
  VIP.inited = true;

  document.getElementById("vipGen").addEventListener("click", function(){
    var k = vipRandomKey();
    if (!k){ vipMsg("err", "이 브라우저에서는 crypto.getRandomValues 를 쓸 수 없습니다."); return; }
    document.getElementById("vipKeyIn").value = k;
    vipMsg("warn", "키를 만들었습니다 — [SHA-256 변환]을 누르면 전달용 키와 저장용 해시가 나옵니다.");
  });
  document.getElementById("vipHashBtn").addEventListener("click", async function(){
    var inp = document.getElementById("vipKeyIn");
    var key = vipNormKey(inp.value);
    if (!key){ vipMsg("err", "먼저 키를 넣거나 [🎲 안전한 키 생성]을 누르세요."); inp.focus(); return; }
    try {
      var h = await vipSha256Hex(key);
      VIP.hash = h;
      inp.value = key;
      vipShowPlain(key, h);
      vipMsg("ok", "SHA-256 변환 완료 — 2단계에서 라벨을 붙여 목록에 추가하세요.");
    } catch (e){
      vipMsg("err", (e && e.message) ? e.message : "해시를 만들지 못했습니다.");
    }
  });
  sec.addEventListener("click", function(ev){
    var t = ev.target;
    if (!t || !t.getAttribute) return;
    var cid = t.getAttribute("data-vipcopy");
    if (cid){
      var el = document.getElementById(cid);
      var v = el ? el.value : "";
      if (!v){ vipMsg("err", "복사할 값이 아직 없습니다."); return; }
      vipCopyText(v, cid === "vipPlain" ? "평문 키를 복사했습니다 — 지인에게 전달한 뒤 이 화면을 다시 잠그세요." : "SHA-256 해시를 복사했습니다.");
      return;
    }
    var ri = t.getAttribute("data-viprev");
    if (ri != null && VIP.data && VIP.data.grants[+ri]){
      var g = VIP.data.grants[+ri];
      var rev = g.status !== "revoked";
      g.status = rev ? "revoked" : "active";
      g.revoked = rev ? new Date().toISOString().slice(0, 10) : null;
      vipRenderList();
      vipMsg("warn", "목록에서 " + (rev ? "폐기" : "복구") + "했습니다 — 아래 [vip-keys.json 복사]로 파일을 갱신해야 앱에 반영됩니다.");
      return;
    }
    var di = t.getAttribute("data-vipdel");
    if (di != null && VIP.data && VIP.data.grants[+di]){
      var lab = VIP.data.grants[+di].label;
      VIP.data.grants.splice(+di, 1);
      vipRenderList();
      vipMsg("warn", "\"" + lab + "\" 항목을 목록에서 뺐습니다 — 내보내기 전에는 파일이 바뀌지 않습니다.");
    }
  });
  sec.addEventListener("input", function(ev){
    var t = ev.target;
    if (!t || !t.getAttribute) return;
    var spec = t.getAttribute("data-vipprice");
    if (spec && VIP.data){
      var parts = spec.split("|"), app = parts[0], f = parts[1];
      var v = t.value.trim();
      var n = v === "" ? null : Number(v);
      if (n != null && (!isFinite(n) || n < 0)) n = null;
      if (VIP.data.event.prices[app]) VIP.data.event.prices[app][f] = n;
      var st = document.getElementById("vipPriceState");
      if (st){
        var any = false;
        VIP_APPS.forEach(function(a){
          var p = VIP.data.event.prices[a.id] || {};
          if (typeof p.adRemove === "number" || typeof p.fullUnlock === "number") any = true;
        });
        st.textContent = any ? "입력됨" : "미정 — 대표 확정 후 입력";
      }
    }
  });
  ["vipEventName","vipEventStart","vipEventEnd"].forEach(function(id){
    var el = document.getElementById(id);
    if (!el) return;
    el.addEventListener("input", function(){
      if (!VIP.data) return;
      VIP.data.event[id === "vipEventName" ? "name" : (id === "vipEventStart" ? "starts" : "ends")] = el.value.trim() || null;
    });
  });
  document.getElementById("vipAdd").addEventListener("click", function(){
    if (!VIP.hash){ vipMsg("err", "먼저 1단계에서 [SHA-256 변환]을 해 주세요."); return; }
    var apps = [];
    if (document.getElementById("vipAppParkLab").checked) apps.push("parklab-arcade");
    if (document.getElementById("vipAppSceneShot").checked) apps.push("sceneshot");
    if (!apps.length){ vipMsg("err", "적용할 앱을 하나 이상 고르세요."); return; }
    var dup = VIP.data.grants.some(function(g){ return g.hash === VIP.hash; });
    if (dup){ vipMsg("err", "같은 해시가 이미 목록에 있습니다."); return; }
    var label = document.getElementById("vipLabel").value.trim() || ("VIP-" + new Date().toISOString().slice(2, 10).replace(/-/g, ""));
    var note = document.getElementById("vipNote").value.trim();
    var seq = VIP.data.grants.length + 1;
    VIP.data.grants.push({
      id: "vip-" + String(seq).replace(/^(\d)$/, "0$1"),
      label: label, apps: apps, hash: VIP.hash, status: "active",
      issued: new Date().toISOString().slice(0, 10), revoked: null, note: note
    });
    document.getElementById("vipLabel").value = "";
    document.getElementById("vipNote").value = "";
    vipRenderList();
    vipMsg("warn", "\"" + label + "\" 추가 — 아래 [vip-keys.json 복사] 후 GitHub에 붙여 넣어야 앱에 적용됩니다. 평문 키는 지금 지인에게 전달하고 [다시 잠그기]를 누르세요.");
  });
  document.getElementById("vipCopyJson").addEventListener("click", function(){
    vipCopyText(vipExportText(), "vip-keys.json 내용을 복사했습니다 — GitHub 편집 화면에 전체를 붙여 넣고 커밋하세요.");
  });
  document.getElementById("vipDownload").addEventListener("click", function(){
    try {
      var blob = new Blob([vipExportText()], { type: "application/json" });
      var a = document.createElement("a");
      a.href = URL.createObjectURL(blob);
      a.download = "vip-keys.json";
      document.body.appendChild(a); a.click();
      setTimeout(function(){ URL.revokeObjectURL(a.href); a.remove(); }, 1500);
      vipMsg("ok", "vip-keys.json 파일을 내려받았습니다 — 저장소 루트에 같은 이름으로 올리면 됩니다.");
    } catch (e){
      vipMsg("err", "다운로드에 실패했습니다 — [복사]로 대신해 주세요.");
    }
  });
  vipClearPlain();
}