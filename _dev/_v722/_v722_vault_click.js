    var kc = t.getAttribute("data-vipkc");
    if (kc != null && VKEYS[+kc]){
      var klab = VKEYS[+kc].label || "VIP";
      vipCopyText(VKEYS[+kc].key, klab + " 키를 복사했습니다 — 지인에게 전달한 뒤 [다시 잠그기]를 누르세요.");
      return;
    }
    var kr = t.getAttribute("data-vipkr");
    if (kr != null && VKEYS[+kr]){
      var vg = (VHIT[+kr] && VHIT[+kr].grant) ? VHIT[+kr].grant : null;
      if (!vg){ vipMsg("err", "이 키의 해시가 vip-keys.json 에 없습니다 — 1~2단계에서 먼저 목록에 추가하세요."); return; }
      var vrev = vg.status !== "revoked";
      vg.status = vrev ? "revoked" : "active";
      vg.revoked = vrev ? new Date().toISOString().slice(0, 10) : null;
      vipRenderList();
      vipRenderVault();
      vipMsg("warn", (vg.label || "VIP") + " 키를 " + (vrev ? "폐기" : "복구") + "했습니다 — 아래 [vip-keys.json 복사]로 파일을 갱신해야 앱에 반영됩니다.");
      return;
    }
