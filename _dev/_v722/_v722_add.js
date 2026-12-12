  document.getElementById("vipAdd").addEventListener("click", function(){
    if (!VIP.hash){ vipMsg("err", "먼저 1단계에서 [SHA-256 변환]을 해 주세요."); return; }
    var apps = [];
    if (document.getElementById("vipAppParkLab").checked) apps.push("parklab-arcade");
    if (document.getElementById("vipAppSceneShot").checked) apps.push("sceneshot");
    if (!apps.length){ vipMsg("err", "적용할 앱을 하나 이상 고르세요."); return; }
    var inp = document.getElementById("vipKeyIn");
    var key = vipNormKey(inp ? inp.value : "");
    var base = document.getElementById("vipLabel").value.trim() || ("VIP-" + new Date().toISOString().slice(2, 10).replace(/-/g, ""));
    var note = document.getElementById("vipNote").value.trim();
    var added = 0, skipped = 0;
    for (var i=0;i<apps.length;i++){
      /* 앱 규격이 다르다 — 아케이드 trim+대문자, 씬샷 하이픈·공백 제거 */
      var h = apps[i] === "sceneshot" ? (VIP.hash2 || VIP.hash) : VIP.hash;
      var dup = VIP.data.grants.some(function(g){ return g.hash === h; });
      if (dup){ skipped++; continue; }
      var seq = VIP.data.grants.length + 1;
      VIP.data.grants.push({
        id: "vip-" + String(seq).replace(/^(\d)$/, "0$1"),
        label: apps.length > 1 ? (base + " · " + (apps[i] === "sceneshot" ? "씬샷" : "아케이드")) : base,
        apps: [apps[i]], hash: h, status: "active",
        issued: new Date().toISOString().slice(0, 10), revoked: null, note: note
      });
      added++;
    }
    if (!skipped){ document.getElementById("vipLabel").value = ""; document.getElementById("vipNote").value = ""; }
    vipRenderList();
    vipRenderVault();
    if (added) vipMsg("warn", added + "건 추가" + (skipped ? " · 이미 있는 해시 " + skipped + "건 건너뜀" : "")
      + " — 앱별 규격(아케이드 trim+대문자 / 씬샷 하이픈 제거)으로 해시를 나눠 넣었습니다. [vip-keys.json 복사] 후 GitHub에 붙여 넣어야 앱에 적용됩니다. 평문 키는 지금 전달하고 [다시 잠그기]를 누르세요.");
    else vipMsg("err", "이미 등록된 해시입니다 — 3단계 목록에서 확인하세요.");
  });
