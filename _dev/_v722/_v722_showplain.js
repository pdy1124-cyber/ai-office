function vipClearPlain(){
  VIP.hash = null; VIP.hash2 = null;
  ["vipKeyIn","vipPlain","vipHash","vipHash2"].forEach(function(id){
    var el = document.getElementById(id);
    if (el){ el.value = ""; if (el.id !== "vipKeyIn") el.classList.add("none"); }
  });
  var w2 = document.getElementById("vipHash2Wrap");
  if (w2) w2.hidden = true;
  var p = document.getElementById("vipPending");
  if (p) p.textContent = "해시 없음";
}
function vipShowPlain(key, hash, hash2){
  var p = document.getElementById("vipPlain"), h = document.getElementById("vipHash"), pend = document.getElementById("vipPending");
  var h2 = document.getElementById("vipHash2"), w2 = document.getElementById("vipHash2Wrap");
  if (p){ p.value = key || ""; p.classList.toggle("none", !key); }
  if (h){ h.value = hash || ""; h.classList.toggle("none", !hash); }
  var show2 = !!(hash2 && hash2 !== hash);
  if (h2){ h2.value = show2 ? hash2 : ""; h2.classList.toggle("none", !show2); }
  if (w2) w2.hidden = !show2;
  if (pend) pend.textContent = hash ? "해시 준비됨" : "해시 없음";
}
