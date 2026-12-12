#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v7.2.2 — 잠금 팀 영역에 VIP 키 6종 보관함(원클릭 복사) + Park Lab 현황 카드 현행화.

한 번만 실행하는 패치. 조각 원본은 _dev/_v722/ 에 있다.
실행: python3 _dev/patch_v722.py   (저장소 루트 기준)
"""
import io
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IDX = os.path.join(ROOT, "index.html")
DEV = os.path.join(ROOT, "_dev", "_v722")


def read(p):
    with io.open(p, encoding="utf-8") as f:
        return f.read()


def once(s, old, new, tag):
    n = s.count(old)
    if n != 1:
        sys.exit("FAIL[%s] anchor count=%d" % (tag, n))
    return s.replace(old, new, 1)


html = read(IDX)
css = read(os.path.join(DEV, "_v722_css.html")).rstrip("\n") + "\n"
vault = read(os.path.join(DEV, "_v722_vault.html")).rstrip("\n") + "\n"
js = read(os.path.join(DEV, "_v722_vault.js")).rstrip("\n") + "\n"
clickjs = read(os.path.join(DEV, "_v722_vault_click.js")).rstrip("\n") + "\n"
hash2html = read(os.path.join(DEV, "_v722_hash2.html")).rstrip("\n") + "\n"
showplain = read(os.path.join(DEV, "_v722_showplain.js")).rstrip("\n") + "\n"
addjs = read(os.path.join(DEV, "_v722_add.js")).rstrip("\n") + "\n"

# ── 1) CSS — v7.2.0 잠금 CSS 뒤(라이트 모드 규칙 앞)에 보관함 스타일 삽입
html = once(html,
            "body.light #corpFeed .plab-card,body.light #corpFeed .vip-step",
            css + "@media (max-width:760px){\n  .vip-vrow{grid-template-columns:1fr}\n  .vip-vrow .va{justify-content:flex-start}\n}\n"
            "body.light #corpFeed .vip-vrow{background:rgba(255,255,255,.82)}\n"
            "body.light #corpFeed .vip-vrow .vl b{color:#22303f}\n"
            "body.light #corpFeed .vip-vrow .vl .vk{color:#0b6b47}\n"
            "body.light #corpFeed .plab-card,body.light #corpFeed .vip-step",
            "css")

# ── 2) Park Lab 현황 — 기준 시각·아케이드 카드·씬샷 카드 현행화
html = once(html, "<em>기준 2026-12-12 09:10 KST</em>",
            "<em>기준 2026-12-12 19:25 KST</em>", "plab-stamp")

html = once(html,
            '<span class="plab-tag plab-ok">정식 정보 확인</span>',
            '<span class="plab-tag plab-ok">v1.0.2 · 내부 테스트</span>',
            "arcade-tag")
html = once(html,
            "<dt>과금</dt><dd>무료 + AdMob 배너·보상형·전면 광고 · <b>광고 제거 인앱결제</b></dd>",
            "<dt>과금</dt><dd>무료 + AdMob(<code>pub-6270704752377155</code> · <b>12-12 승인</b>) 배너·보상형·전면 · "
            "<b>광고 제거 인앱결제</b> · v1.0.2 = <b>무스트레스 광고</b> 배치</dd>",
            "arcade-ads")
html = once(html,
            "<dt>빌드</dt><dd>공개 저장소에 빌드·버전 기록 없음 — <b>버전 번호 미확인</b></dd>\n"
            "            <dt>스토어</dt><dd>등록 상태·다운로드 링크 <b>미확인</b>(저장소에 링크 없음)</dd>",
            "<dt>버전</dt><dd><b>v1.0.2</b> — Play Console <b>내부 테스트</b> · "
            "<code>data/live-status.json</code>(2026-12-12 19:25 KST) 확인값</dd>\n"
            "            <dt>배포</dt><dd>Play Console <b>내부 테스트</b> 트랙 운영 · 공개 스토어 출시 <b>미정</b></dd>",
            "arcade-build")

html = once(html,
            '<div class="plab-t"><b>씬샷(SceneShot) AI 카메라</b><span class="plab-tag plab-wait">확인 필요</span></div>\n'
            "          <dl class=\"plab-kv\">\n"
            "            <dt>자료</dt><dd>공개 저장소 6곳(<code>gh repo list</code> 2026-12-12)과 이 현황판 어디에도 <b>씬샷 관련 자료 0건</b></dd>\n"
            "            <dt>출시</dt><dd><b>미확인</b> — 스토어 등록·출시일 자료 없음</dd>\n"
            "            <dt>빌드</dt><dd><b>미확인</b> — 패키지명·버전 기록 없음</dd>\n"
            "            <dt>정기 갱신</dt><dd><b>미확인</b> — 업데이트 계획·주기 자료 없음</dd>\n"
            "            <dt>다음 단계</dt><dd>패키지명·스토어 링크·버전을 받으면 이 카드에 그대로 채웁니다(수치는 지어내지 않음)</dd>\n"
            "          </dl>",
            '<div class="plab-t"><b>씬샷(SceneShot) AI 카메라</b><span class="plab-tag plab-ok">v1.2.0 · 내부 테스트</span></div>\n'
            "          <dl class=\"plab-kv\">\n"
            "            <dt>패키지명</dt><dd><code>com.parklab.sceneshot</code></dd>\n"
            "            <dt>버전</dt><dd><b>v1.2.0</b> — 삽화 가이드 · 색감 UI · 필터 · 여권사진 · 실시간 뷰티 "
            "(<code>data/live-status.json</code> 2026-12-12 19:25 KST)</dd>\n"
            "            <dt>배포</dt><dd>Play Console <b>내부 테스트</b> — "
            '<a href="https://play.google.com/apps/internaltest/4701586173153114571" target="_blank" rel="noopener">참여 링크</a> · 공개 출시 <b>미정</b></dd>\n'
            "            <dt>과금</dt><dd>AdMob 광고 + <b>PRO 패스</b>(광고 제거 · 전 기능 해금) — 이벤트 가격은 아래 "
            "<b>권한 모드 4단계</b>와 <code>vip-keys.json</code>이 기준</dd>\n"
            "            <dt>정기 갱신</dt><dd>내부 테스트 반복 빌드 · 공개 후 업데이트 주기 <b>미정</b></dd>\n"
            "          </dl>",
            "sceneshot-card")

html = once(html,
            "앱 상태가 갱신되면 이 카드의 <code>기준</code> 시각과 함께 고칩니다.</p>",
            "앱 상태가 갱신되면 이 카드의 <code>기준</code> 시각과 함께 고칩니다. "
            "<b>지시서(12-12 09:55)에 적힌 v1.0.1 · v1.0.0</b>은 그 뒤 커밋 <code>aa7bb5e</code>(12-12 18:53)에서 "
            "갱신된 <b>현행 확인값 v1.0.2 · v1.2.0</b>으로 바꿔 적었습니다 — 저장소 <code>live-status.json</code>과 앱 빌드가 함께 움직입니다.</p>",
            "plab-note")

# ── 3) 권한 모드 0단계 — VIP 키 6종 보관함 마크업
html = once(html,
            "새로고침·다시 잠그기·15분 유휴 시 평문 키는 즉시 지워집니다.</p>\n",
            "새로고침·다시 잠그기·15분 유휴 시 평문 키는 즉시 지워집니다.</p>\n\n" + vault,
            "vault-html")

# 3-b) 1단계에 씬샷 규격(하이픈 제거) 해시 줄 추가
html = once(html,
            '          <label for="vipHash">SHA-256 해시 <b>— vip-keys.json 에 저장되는 값</b></label>\n'
            '          <div class="vip-copy">\n'
            '            <input type="text" id="vipHash" class="vip-in none" readonly value="" placeholder="아직 없음 (변환하면 hex 64자)" aria-label="SHA-256 해시">\n'
            '            <button class="vip-btn ghost" type="button" data-vipcopy="vipHash">📋 복사</button>\n'
            "          </div>\n"
            "        </div>",
            '          <label for="vipHash">SHA-256 해시 <b>— vip-keys.json 에 저장되는 값</b></label>\n'
            '          <div class="vip-copy">\n'
            '            <input type="text" id="vipHash" class="vip-in none" readonly value="" placeholder="아직 없음 (변환하면 hex 64자)" aria-label="SHA-256 해시">\n'
            '            <button class="vip-btn ghost" type="button" data-vipcopy="vipHash">📋 복사</button>\n'
            "          </div>\n"
            + hash2html +
            "        </div>",
            "hash2-html")

# 3-c) 평문·해시 2종 표시 — vipClearPlain/vipShowPlain 교체
html = once(html,
            "function vipClearPlain(){\n"
            "  VIP.hash = null;\n"
            '  ["vipKeyIn","vipPlain","vipHash"].forEach(function(id){\n'
            "    var el = document.getElementById(id);\n"
            '    if (el){ el.value = ""; if (el.id !== "vipKeyIn") el.classList.add("none"); }\n'
            "  });\n"
            '  var p = document.getElementById("vipPending");\n'
            '  if (p) p.textContent = "해시 없음";\n'
            "}\n"
            "function vipShowPlain(key, hash){\n"
            '  var p = document.getElementById("vipPlain"), h = document.getElementById("vipHash"), pend = document.getElementById("vipPending");\n'
            '  if (p){ p.value = key || ""; p.classList.toggle("none", !key); }\n'
            '  if (h){ h.value = hash || ""; h.classList.toggle("none", !hash); }\n'
            '  if (pend) pend.textContent = hash ? "해시 준비됨" : "해시 없음";\n'
            "}",
            showplain.rstrip("\n"),
            "showplain")

# ── 4) JS — 보관함 함수(vipEnter 앞)
html = once(html, "function vipEnter(){\n  vipInit();\n  vipClearPlain();\n  vipLoad();\n}",
            js + "\nasync function vipEnter(d){\n  vipInit();\n  vipClearPlain();\n  vipKeysFromFeed(d);\n"
                 "  await vipLoad();\n  try { await vipRenderVault(); } catch(e){}\n}",
            "vipEnter")

# 잠금 해제 시 복호화된 피드를 보관함에 넘긴다
html = once(html, "    try { vipEnter(); } catch(e){}",
            "    try { vipEnter(d); } catch(e){}", "unlock-pass-feed")

# 다시 잠그면 보관함 평문 소거
html = once(html,
            "  CORP.unlocked = false;\n  clearTimeout(CORP.timer);\n  try { vipClearPlain(); } catch(e){}",
            "  CORP.unlocked = false;\n  clearTimeout(CORP.timer);\n  try { vipClearPlain(); } catch(e){}\n"
            "  try { vipClearVault(); } catch(e){}",
            "lock-clear-vault")

# 보관함 줄 [복사] · [폐기/복구]
html = once(html,
            '    var ri = t.getAttribute("data-viprev");',
            clickjs + '    var ri = t.getAttribute("data-viprev");',
            "vault-click")

# 보관함 버튼(전체 복사·다시 대조·붙여넣기 확인) 등록
html = once(html,
            '      vipMsg("err", "다운로드에 실패했습니다 — [복사]로 대신해 주세요.");\n'
            "    }\n  });\n  vipClearPlain();\n}",
            '      vipMsg("err", "다운로드에 실패했습니다 — [복사]로 대신해 주세요.");\n'
            "    }\n  });\n"
            '  var vAll = document.getElementById("vipVaultCopyAll");\n'
            '  if (vAll) vAll.addEventListener("click", vipVaultCopyAll);\n'
            '  var vRe = document.getElementById("vipVaultRefresh");\n'
            '  if (vRe) vRe.addEventListener("click", function(){\n'
            '    vipRenderVault();\n'
            '    vipMsg("ok", "vip-keys.json grants[] 와 해시를 다시 대조했습니다.");\n'
            "  });\n"
            '  var vSet = document.getElementById("vipVaultSet");\n'
            '  if (vSet) vSet.addEventListener("click", vipSetVaultFromPaste);\n'
            "  vipClearPlain();\n}",
            "vault-buttons")

# ── 5) 1단계 변환 — 두 규격 해시를 함께 계산
html = once(html,
            "      var h = await vipSha256Hex(key);\n"
            "      VIP.hash = h;\n"
            "      inp.value = key;\n"
            "      vipShowPlain(key, h);\n"
            '      vipMsg("ok", "SHA-256 변환 완료 — 2단계에서 라벨을 붙여 목록에 추가하세요.");',
            "      var h = await vipSha256Hex(key);\n"
            "      var hs = await vipSha256Hex(vipStripKey(key));\n"
            "      VIP.hash = h; VIP.hash2 = hs;\n"
            "      inp.value = key;\n"
            "      vipShowPlain(key, h, hs);\n"
            '      vipMsg("ok", "SHA-256 변환 완료 — 2단계에서 라벨을 붙여 목록에 추가하세요."\n'
            '        + (hs !== h ? " 씬샷은 하이픈·공백 제거형(두 번째 줄)을 씁니다 — 추가할 때 앱별 알맞은 해시가 자동으로 들어갑니다."\n'
            '                     : " 이 키는 하이픈·공백이 없어 두 규격의 해시가 같습니다."));',
            "hash-two-rules")

# ── 5-b) 목록 추가 — 앱별 규격 해시로 나눠 등록
html = once(html,
            '  document.getElementById("vipAdd").addEventListener("click", function(){\n'
            "    if (!VIP.hash){ vipMsg(\"err\", \"먼저 1단계에서 [SHA-256 변환]을 해 주세요.\"); return; }\n"
            "    var apps = [];\n"
            '    if (document.getElementById("vipAppParkLab").checked) apps.push("parklab-arcade");\n'
            '    if (document.getElementById("vipAppSceneShot").checked) apps.push("sceneshot");\n'
            "    if (!apps.length){ vipMsg(\"err\", \"적용할 앱을 하나 이상 고르세요.\"); return; }\n"
            "    var dup = VIP.data.grants.some(function(g){ return g.hash === VIP.hash; });\n"
            "    if (dup){ vipMsg(\"err\", \"같은 해시가 이미 목록에 있습니다.\"); return; }\n"
            '    var label = document.getElementById("vipLabel").value.trim() || ("VIP-" + new Date().toISOString().slice(2, 10).replace(/-/g, ""));\n'
            '    var note = document.getElementById("vipNote").value.trim();\n'
            "    var seq = VIP.data.grants.length + 1;\n"
            "    VIP.data.grants.push({\n"
            '      id: "vip-" + String(seq).replace(/^(\\d)$/, "0$1"),\n'
            "      label: label, apps: apps, hash: VIP.hash, status: \"active\",\n"
            "      issued: new Date().toISOString().slice(0, 10), revoked: null, note: note\n"
            "    });\n"
            '    document.getElementById("vipLabel").value = "";\n'
            '    document.getElementById("vipNote").value = "";\n'
            "    vipRenderList();\n"
            '    vipMsg("warn", "\\"" + label + "\\" 추가 — 아래 [vip-keys.json 복사] 후 GitHub에 붙여 넣어야 앱에 적용됩니다. 평문 키는 지금 지인에게 전달하고 [다시 잠그기]를 누르세요.");\n'
            "  });",
            addjs.rstrip("\n"),
            "add-per-app")
# ── 5-c) 규격 보존 — 받은 vip-keys.json 의 normalize·note·이벤트 discount·가격 확장 필드를 내보내기에도 유지
html = once(html,
            '    normalize: "trim+uppercase",\n'
            '    apps: VIP_APPS.map(function(a){ return { id:a.id, name:a.name, package:a.package }; }),\n'
            "    event: {\n"
            '      name: typeof ev.name === "string" ? ev.name : "VIP 지인 이벤트",\n'
            '      starts: typeof ev.starts === "string" ? ev.starts : null,\n'
            '      ends: typeof ev.ends === "string" ? ev.ends : null,\n'
            '      currency: "KRW",\n'
            "      prices: {}\n"
            "    },",
            '    normalize: (typeof d.normalize === "string" && d.normalize) ? d.normalize : "trim+uppercase",\n'
            '    note: (typeof d.note === "string" && d.note) ? d.note :\n'
            '      "각 앱은 입력한 키를 정규화한 뒤 SHA-256(hex 소문자 64자)을 계산해 grants[].hash 와 비교합니다. "\n'
            '      + "status가 \\"active\\"이고 apps에 앱 id가 있으면 광고 제거 + 전 기능 해금. 평문 키는 이 파일에 저장하지 않습니다.",\n'
            "    apps: VIP_APPS.map(function(a){ return { id:a.id, name:a.name, package:a.package }; }),\n"
            "    event: {\n"
            '      name: typeof ev.name === "string" ? ev.name : "VIP 지인 이벤트",\n'
            '      starts: typeof ev.starts === "string" ? ev.starts : null,\n'
            '      ends: typeof ev.ends === "string" ? ev.ends : null,\n'
            "      discount: (typeof ev.discount === \"number\" && isFinite(ev.discount)) ? ev.discount : null,\n"
            '      currency: "KRW",\n'
            "      prices: {}\n"
            "    },",
            "normalize-head")

html = once(html,
            "    out.event.prices[a.id] = {\n"
            '      adRemove: (typeof p.adRemove === "number" && isFinite(p.adRemove)) ? p.adRemove : null,\n'
            '      fullUnlock: (typeof p.fullUnlock === "number" && isFinite(p.fullUnlock)) ? p.fullUnlock : null,\n'
            '      note: typeof p.note === "string" ? p.note : "가격 미정 — 대표 확정 후 입력"\n'
            "    };",
            "    out.event.prices[a.id] = {};\n"
            '    VIP_PRICE_FIELDS.forEach(function(f){\n'
            '      out.event.prices[a.id][f] = (typeof p[f] === "number" && isFinite(p[f])) ? p[f] : null;\n'
            "    });\n"
            '    out.event.prices[a.id].note = typeof p.note === "string" ? p.note : "가격 미정 — 대표 확정 후 입력";',
            "normalize-price")

html = once(html,
            "var VIP_HASH_RE = /^[0-9a-f]{64}$/;",
            "var VIP_HASH_RE = /^[0-9a-f]{64}$/;\n"
            '/* 가격 확장 필드 — 받은 vip-keys.json(씬샷 월·연·번들)을 내보낼 때 잃지 않는다 */\n'
            'var VIP_PRICE_FIELDS = ["adRemove","fullUnlock","monthly","yearly","bundleAllInOne","bundleDiscountPercent"];',
            "price-fields")

html = once(html,
            '    normalize: "trim+uppercase",\n'
            '    note: "각 앱은 입력한 키를 trim+대문자로 정규화한 뒤 SHA-256(hex 소문자 64자)을 계산해 grants[].hash 와 비교합니다. status가 \\"active\\"이고 apps에 앱 id가 있으면 광고 제거 + 전 기능 해금. 평문 키는 이 파일에 저장하지 않습니다.",',
            '    normalize: d.normalize || "trim+uppercase",\n'
            "    note: d.note || (VIP.data && VIP.data.note) || \"각 앱은 입력한 키를 정규화한 뒤 SHA-256(hex 소문자 64자)을 계산해 grants[].hash 와 비교합니다.\",",
            "export-meta")

# ── 6) 씬샷 패키지명(받은 vip-keys.json 과 일치)
html = once(html,
            '{ id:"sceneshot", name:"씬샷(SceneShot) AI 카메라", package:null }',
            '{ id:"sceneshot", name:"씬샷(SceneShot) AI 카메라", package:"com.parklab.sceneshot" }',
            "sceneshot-pkg")

# ── 7) 각주 — 평문 키는 잠금 암호문 안에만
html = once(html,
            "평문 키는 JSON·저장소·공개 영역 어디에도 남지 않습니다.</p>",
            "평문 키는 JSON·저장소·공개 영역 어디에도 남지 않습니다. 시영 님·지인 <b>6종 키</b>는 "
            "<b>0단계 보관함</b>에서만 복사되고, 값은 잠금 영역 암호문(<code>data/private-feed.enc.json</code>) 안에만 있습니다.</p>",
            "vip-note")

# ── 8) 표기 v7.2.2 + 변경 이력
html = html.replace("Park Lab AI Office v7.2.1", "Park Lab AI Office v7.2.2")
html = html.replace("AI OFFICE v7.2.1", "AI OFFICE v7.2.2")
html = html.replace("v7.2.1 (2026-12-12)", "v7.2.2 (2026-12-12)")

anchor = "    <p><b>12-12 09:30 v7.2.0 — 잠금 영역에 Park Lab 앱 현황"
html = once(html, anchor,
            "    <p><b>12-12 20:20 v7.2.2 — 권한 모드 0단계: VIP 키 6종 보관함(원클릭 복사) · Park Lab 현황 현행화</b> — "
            "시영 님 지시 <i>\"내 마스터키도 지인키도 거기서 복사되게. 못외워.\"</i>(12-12 09:57)로 "
            "<b>비밀번호 잠금 팀 영역 안에만</b> 키 보관함을 넣었습니다. ① <b>키 6종</b> — 시영 님 마스터·지인 공용 A·B·출시 기념·가족·검증용. "
            "값은 <b>복호화된 잠금 피드의 <code>vipKeys[]</code></b> 에서만 받아 화면 메모리에 두고, 줄마다 <b>[📋 복사]</b>·<b>[6종 전체 복사]</b>·"
            "<b>[폐기/복구]</b>를 붙였습니다. 공개 HTML·JS·<code>vip-keys.json</code> 에는 평문 키 <b>0건</b>(검증 스크립트가 정적 검사). "
            "② <b>grants[] 연동</b> — 각 키의 SHA-256 을 <code>vip-keys.json</code> 해시와 대조해 <b>등록·사용 / 폐기 / 미등록</b>을 표시하고, "
            "보관함에서 바로 폐기·복구하면 3단계 목록·상태가 함께 바뀝니다. ③ <b>현황 카드</b> — 아케이드 <b>v1.0.2</b>(무스트레스 광고 · AdMob <code>pub-6270704752377155</code> 12-12 승인), "
            "씬샷 <b>v1.2.0</b>(패키지 <code>com.parklab.sceneshot</code> · Play 내부 테스트 참여 링크)로 저장소 <code>live-status.json</code>(12-12 19:25 KST) 확인값을 반영했습니다. "
            "지시서의 v1.0.1·v1.0.0 은 그 사이 갱신된 값이라 현행으로 바꿔 적었습니다. ④ <b>규격</b> — 받은 <code>vip-keys.json</code>(이벤트 <b>씬샷 PRO 50% OFF</b> · 월 2,900 / 연 19,900 / 번들 6,700원)의 "
            "<code>normalize</code>·<code>note</code>·<code>discount</code>·확장 가격 필드를 페이지에서 다시 내보낼 때도 잃지 않게 보존합니다.</p>\n" + anchor,
            "footer-entry")

with io.open(IDX, "w", encoding="utf-8") as f:
    f.write(html)

print("OK — index.html patched (v7.2.2)")
