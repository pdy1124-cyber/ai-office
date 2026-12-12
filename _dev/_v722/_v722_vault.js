/* ── v7.2.2 — VIP 키 6종 보관함 ──────────────────────────────
   값의 출처는 두 곳뿐이다.
   ① 잠금 해제로 복호화된 피드의 vipKeys[] (권장 — 시영 님·지인 6종 봉인)
   ② 잠금을 푼 사람이 이 화면에서 직접 붙여넣은 키(메모리에만, 저장·전송 없음)
   어느 쪽이든 공개 HTML/JS/JSON 에는 평문이 남지 않는다.
   해시는 두 규격을 모두 계산해 grants[] 와 대조한다 — 받은 vip-keys.json 의 6건은
   전부 `하이픈·공백 제거 + 대문자` 형태이고, 아케이드 규격은 `trim + 대문자` 다. */
var VKEYS = [];   /* [{label, key, src, note}] — 메모리에만 */
var VHIT  = [];   /* VKEYS[i] 의 grants 일치 {hash, form, grant} 또는 null */

function vipVaultState(t){
  var e = document.getElementById("vipVaultState");
  if (e) e.textContent = t || "—";
}
function vipStripKey(s){ return String(s == null ? "" : s).trim().toUpperCase().replace(/[\s\-]/g, ""); }
async function vipHashesOf(key){
  var out = { plain:"", strip:"" };
  try { out.plain = await vipSha256Hex(key); } catch(e){}
  try { out.strip = await vipSha256Hex(vipStripKey(key)); } catch(e){}
  return out;
}
function vipKeysFromFeed(d){
  var arr = (d && Object.prototype.toString.call(d.vipKeys) === "[object Array]") ? d.vipKeys : [];
  var out = [];
  for (var i=0;i<arr.length && out.length<24;i++){
    var o = arr[i] || {};
    var k = String(typeof o === "string" ? o : (o.key != null ? o.key : (o.value != null ? o.value : ""))).trim();
    if (k.length < 6 || k.length > 64) continue;
    out.push({ label: String(o.label || "").slice(0,40), key: k, src:"feed", note: String(o.note || "").slice(0,80) });
  }
  VKEYS = out;
}
function vipKeysFromText(text){
  var raw = String(text || "").split(/[\s,;]+/);
  var out = [], seen = {};
  for (var i=0;i<raw.length && out.length<24;i++){
    var k = raw[i].replace(/^["'`]+|["'`]+$/g, "").trim();
    if (k.length < 6 || k.length > 64) continue;
    if (seen[k.toUpperCase()]) continue;
    seen[k.toUpperCase()] = 1;
    out.push({ label:"", key:k, src:"paste", note:"" });
  }
  return out;
}
function vipGrantByHash(h){
  if (!h || !VIP.data || !VIP.data.grants) return null;
  for (var i=0;i<VIP.data.grants.length;i++) if (VIP.data.grants[i].hash === h) return VIP.data.grants[i];
  return null;
}
/* 키 하나 → grants 일치(두 규격) */
async function vipMatchKey(key){
  var hs = await vipHashesOf(key);
  var g = vipGrantByHash(hs.strip);
  if (g) return { hash: hs.strip, form: "하이픈 제거", grant: g, plain: hs.plain, strip: hs.strip };
  g = vipGrantByHash(hs.plain);
  if (g) return { hash: hs.plain, form: "trim+대문자", grant: g, plain: hs.plain, strip: hs.strip };
  return { hash: hs.plain, form: "", grant: null, plain: hs.plain, strip: hs.strip };
}

async function vipRenderVault(){
  var box = document.getElementById("vipVaultList");
  if (!box) return;
  var tools = document.getElementById("vipVaultTools"), paste = document.getElementById("vipVaultPaste");
  if (!VKEYS.length){
    box.innerHTML = '<p class="vip-empty">이 화면에 아직 키가 없습니다. ① 잠금 피드에 봉인된 키가 있으면 자동으로 나옵니다 ② 없으면 아래 <b>키 직접 넣기</b>로 이번 화면에서만 넣을 수 있습니다(저장 안 함).</p>';
    if (tools) tools.hidden = true;
    if (paste) paste.hidden = false;
    vipVaultState("키 없음");
    return;
  }
  if (paste) paste.hidden = true;
  if (tools) tools.hidden = false;
  var h = "", used = 0, off = 0, miss = 0;
  VHIT = [];
  for (var i=0;i<VKEYS.length;i++){
    var m = { grant:null, hash:"", form:"" };
    try { m = await vipMatchKey(VKEYS[i].key); } catch(e){}
    VHIT[i] = m;
    var g = m.grant, stateHtml, rowOff = false;
    if (!m.plain && !m.strip){ stateHtml = '<span class="vip-vstate none">해시 계산 불가</span>'; }
    else if (!g){ stateHtml = '<span class="vip-vstate none">vip-keys.json 미등록</span>'; miss++; }
    else if (g.status === "revoked"){ stateHtml = '<span class="vip-vstate off">폐기</span>'; rowOff = true; off++; }
    else { stateHtml = '<span class="vip-vstate">등록 · 사용</span>'; used++; }
    var label = VKEYS[i].label || (g && g.label) || ("키 " + (i + 1));
    h += '<div class="vip-vrow' + (rowOff ? " off" : "") + '">' +
      '<div class="vl"><b>' + esc(label) + ' ' + stateHtml + '</b>' +
        '<span class="vk">' + esc(VKEYS[i].key) + '</span>' +
        '<em>' + (m.hash ? 'SHA-256(' + esc(m.form) + ') <code>' + esc(vipShort(m.hash)) + '</code>' : 'SHA-256 계산 불가') +
          (g && g.apps && g.apps.length ? ' · ' + esc(g.apps.map(vipAppName).join(" · ")) : '') +
          (VKEYS[i].note ? ' · ' + esc(VKEYS[i].note) : '') + '</em></div>' +
      '<div class="va">' +
        (g ? '<button class="vip-mini' + (rowOff ? " undo" : "") + '" type="button" data-vipkr="' + i + '">' + (rowOff ? "복구" : "폐기") + '</button>' : '') +
        '<button class="vip-mini copy" type="button" data-vipkc="' + i + '">📋 복사</button>' +
      '</div></div>';
  }
  box.innerHTML = h;
  vipVaultState(VKEYS.length + "종 · 사용 " + used + " / 폐기 " + off + (miss ? " / 미등록 " + miss : ""));
}

function vipVaultCopyAll(){
  if (!VKEYS.length){ vipMsg("err", "복사할 키가 없습니다."); return; }
  var lines = [];
  for (var i=0;i<VKEYS.length;i++){
    var m = VHIT[i] || {}, g = m.grant;
    var lab = VKEYS[i].label || (g && g.label) || ("키 " + (i + 1));
    lines.push(lab + ": " + VKEYS[i].key);
  }
  vipCopyText(lines.join("\n"), VKEYS.length + "종 키를 라벨과 함께 복사했습니다 — 전달한 뒤 [다시 잠그기]를 누르세요.");
}
function vipSetVaultFromPaste(){
  var ta = document.getElementById("vipVaultIn");
  var keys = vipKeysFromText(ta ? ta.value : "");
  if (!keys.length){ vipMsg("err", "키를 찾지 못했습니다 — 한 줄에 하나씩 붙여넣어 주세요."); return; }
  VKEYS = keys;
  if (ta) ta.value = "";
  vipRenderVault();
  vipMsg("warn", keys.length + "개 키를 이 화면에만 올렸습니다(저장 안 함) — 해시로 vip-keys.json grants[] 와 대조했습니다.");
}
/* 다시 잠글 때 호출 — 보관함의 평문·해시를 전부 소거한다. */
function vipClearVault(){
  VKEYS = []; VHIT = [];
  var box = document.getElementById("vipVaultList"); if (box) box.innerHTML = "";
  var ta = document.getElementById("vipVaultIn"); if (ta) ta.value = "";
  var tools = document.getElementById("vipVaultTools"); if (tools) tools.hidden = true;
  var paste = document.getElementById("vipVaultPaste"); if (paste) paste.hidden = false;
  vipVaultState("—");
}
