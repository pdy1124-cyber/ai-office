#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v3.7.1 — 유튜브 4채널 · 블로그 3곳 바로가기 복원 (v3.5.3 대비 회귀 수정)

- 씬·칩 바로 아래 '바로가기' 스트립 신설 (4채널 + 3블로그 실제 URL)
- '유튜브 4대 채널' / '블로그' 카드 캡션에 채널·블로그 바로가기 링크 복원
- 공개된 영상 4편 링크(v3.5.3에서 클릭되던 동작) 복구
"""
import io
import re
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
CSS = u"""/* ══════ 바로가기 — 유튜브 4채널 · 블로그 3곳 (v3.7.1) ══════ */
.quick{
  margin-top:16px;border-radius:var(--r2);padding:13px 15px 14px;
  background:linear-gradient(180deg,rgba(19,27,42,.78),rgba(11,17,27,.68));
  border:1px solid var(--line);box-shadow:0 18px 40px -30px rgba(0,0,0,.9);
}
.quick-h{display:flex;align-items:baseline;justify-content:space-between;gap:10px;flex-wrap:wrap;margin-bottom:10px}
.quick-h h2{margin:0;font-size:13px;font-weight:750;display:flex;align-items:center;gap:7px;flex-wrap:wrap}
.quick-h p{margin:0;font-size:10.5px;color:var(--mute2)}
.qg{display:grid;gap:7px}
.qg+.qg{margin-top:10px;padding-top:10px;border-top:1px solid rgba(255,255,255,.06)}
.qg-h{display:flex;align-items:center;gap:6px;font-size:10px;font-weight:750;letter-spacing:.05em;color:var(--mute);text-transform:uppercase}
.qg-h b{font-size:10px;font-weight:800;letter-spacing:0;padding:2px 6px;border-radius:5px;background:rgba(255,255,255,.06);border:1px solid var(--line);color:var(--ink2)}
.qrows{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:8px}
.qrows.b3{grid-template-columns:repeat(3,minmax(0,1fr))}
.ql{
  display:flex;align-items:center;gap:9px;min-width:0;min-height:52px;padding:9px 11px;border-radius:11px;
  text-decoration:none;color:inherit;background:rgba(255,255,255,.035);border:1px solid rgba(255,255,255,.08);
  transition:.16s ease;
}
.ql:hover,.ql:focus-visible{background:rgba(255,255,255,.075);border-color:var(--qc,var(--line2));transform:translateY(-1px);box-shadow:0 14px 26px -20px #000;outline:none}
.ql .ico{
  width:28px;height:28px;border-radius:9px;flex:0 0 auto;display:grid;place-items:center;
  font-size:12px;font-weight:800;color:var(--qc);background:rgba(0,0,0,.3);
  box-shadow:inset 0 0 0 1.5px var(--qc);
}
.ql .tx{min-width:0;flex:1 1 auto}
.ql b{display:block;font-size:12.5px;font-weight:750;color:#eaf2fd;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.ql em{display:block;font-style:normal;font-size:10px;color:var(--mute);margin-top:2px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.ql .go{flex:0 0 auto;font-size:11px;font-weight:750;color:var(--qc);opacity:.85}
.ql .qst{flex:0 0 auto;font-size:9px;font-weight:750;padding:2px 6px;border-radius:5px;background:rgba(74,222,128,.12);border:1px solid rgba(74,222,128,.28);color:#a8f3c9;white-space:nowrap}
.ql .qst.off{background:rgba(255,255,255,.05);border-color:var(--line2);color:var(--mute)}
.ql.off{background:rgba(255,255,255,.02);border-style:dashed}
.ql.off b{color:var(--ink2)}
.card .cap a{color:#a9cdff;text-decoration:none;border-bottom:1px solid rgba(169,205,255,.32);font-weight:650}
.card .cap a:hover{color:#fff;border-color:#fff}
.card .cap b{color:var(--ink2);font-weight:750}
.vlinks{display:flex;flex-wrap:wrap;gap:5px;margin:-3px 0 8px 20px}
.vlinks a{font-size:9.5px;font-weight:650;text-decoration:none;color:#cfe2ff;padding:3px 7px;border-radius:6px;background:rgba(90,162,255,.12);border:1px solid rgba(90,162,255,.24)}
.vlinks a:hover{background:rgba(90,162,255,.24);color:#fff}
@media (max-width:1020px){ .qrows{grid-template-columns:repeat(2,minmax(0,1fr))} }
@media (max-width:760px){
  .qrows,.qrows.b3{grid-template-columns:repeat(2,minmax(0,1fr))}
  .ql{min-height:46px;padding:8px 9px}
  .ql b{font-size:11.5px}
  .ql em{font-size:9.5px}
}
@media (max-width:430px){
  .qrows,.qrows.b3{gap:7px}
  .ql{gap:7px;padding:7px 8px}
  .ql .ico{width:24px;height:24px;border-radius:8px;font-size:11px}
  .ql .go{display:none}
}

"""
rep(u"/* ══════ 결재라인 ══════ */", CSS + u"/* ══════ 결재라인 ══════ */")

# ─────────────────────────────────────────────── 2) HTML — 바로가기 스트립
HTML = u"""  <nav class="chips" id="chips" aria-label="멤버·워크스테이션 바로가기"></nav>

  <section class="quick" id="quick" aria-label="유튜브 4채널 · 블로그 3곳 바로가기">
    <div class="quick-h">
      <h2>바로가기 <span class="tag">유튜브 4채널 · 블로그 3곳</span></h2>
      <p>탭하면 새 창에서 바로 열립니다 · v3.7.1 복원</p>
    </div>
    <div class="qg">
      <div class="qg-h"><b>▶</b> 유튜브 4채널</div>
      <div class="qrows" id="quickYt"></div>
    </div>
    <div class="qg">
      <div class="qg-h"><b>✎</b> 블로그 3곳</div>
      <div class="qrows b3" id="quickBlog"></div>
    </div>
  </section>
"""
rep(u'  <nav class="chips" id="chips" aria-label="멤버·워크스테이션 바로가기"></nav>\n', HTML)

# ─────────────────────────────────────────────── 3) 카드 캡션에 바로가기 링크 자리
rep(
    u'''        <p class="cap">공개 전 대표 승인 → 승인 후 인스팅트 업로드 · 공개된 편만 클릭하면 유튜브로 이동</p>''',
    u'''        <p class="cap">공개 전 대표 승인 → 승인 후 인스팅트 업로드 · <b>채널 바로가기</b> <span id="ytJump">—</span></p>''',
)
rep(
    u'''        <p class="cap">블로그스팟 A·C 공개 완료 · B(v5) 확인 대기 · 티스토리 6편 게시 대기</p>''',
    u'''        <p class="cap">블로그스팟 A·C 공개 완료 · B(v5) 확인 대기 · 티스토리 6편 게시 대기 · <b>블로그 바로가기</b> <span id="blogJump">—</span></p>''',
)

# ─────────────────────────────────────────────── 4) DATA — 채널·블로그 실제 URL
rep(
    u'''    { no:"T", state:"wait", st:"게시 대기", title:"티스토리 11-27·28 6편",
      meta:"게시 슬롯 대기 · 인스팅트 발행" }
  ],
''',
    u'''    { no:"T", state:"wait", st:"게시 대기", url:"https://pdy1124.tistory.com",
      title:"티스토리 11-27·28 6편", meta:"게시 슬롯 대기 · 인스팅트 발행" }
  ],

  /* 실제 채널·블로그 주소 — 핸들은 youtube-auto-uploader/config/channels.json 기준,
     URL 4개는 2026-11-29 브라우저로 직접 열어 채널명까지 확인함 */
  links: {
    yt: [
      { name:"골프랩", handle:"@골프랩_GolfLab",
        url:"https://www.youtube.com/@골프랩_GolfLab", c:"#4ade80" },
      { name:"꿀팁랩", handle:"@꿀팁랩_TipsLab",
        url:"https://www.youtube.com/@꿀팁랩_TipsLab", c:"#ffd166" },
      { name:"1분 용어사전", handle:"@1분사전_1minDict",
        url:"https://www.youtube.com/@1분사전_1minDict", c:"#7fb0ff" },
      { name:"사운드랩", handle:"@사운드랩_SoundLab",
        url:"https://www.youtube.com/@사운드랩_SoundLab", c:"#b18cff" }
    ],
    blog: [
      { name:"블로그스팟", handle:"pparkdoo.blogspot.com", c:"#ff9f43",
        url:"https://pparkdoo.blogspot.com" },
      { name:"티스토리", handle:"pdy1124.tistory.com", c:"#ff7a7a",
        url:"https://pdy1124.tistory.com" },
      { name:"워드프레스", handle:"11-18 정지 · 410", c:"#8595ad", st:"정지", off:true,
        url:"https://pparkdoo.wordpress.com" }
    ]
  },
''',
)

# 공개 영상 4편 링크 (v3.5.3에서 클릭되던 항목)
rep(
    u'''    { ch:"4대 채널", color:"#7fb0ff", title:"11-26 즉시 공개 4편", len:"4편",
      meta:"골프·꿀팁·용어사전·사운드랩 공개 완료 · 고정댓글 등록", st:"공개 완료", state:"done" }''',
    u'''    { ch:"4대 채널", color:"#7fb0ff", title:"11-26 즉시 공개 4편", len:"4편",
      meta:"골프·꿀팁·용어사전·사운드랩 공개 완료 · 고정댓글 등록", st:"공개 완료", state:"done",
      links:[{ t:"골프 · 캐리와 런", u:"https://youtu.be/CqmZnxa_SWw" },
             { t:"꿀팁 · 창문 결로", u:"https://youtu.be/LMzdGL0zZ94" },
             { t:"용어 · 택시 영어", u:"https://youtu.be/OBhoVFFuwWM" },
             { t:"사운드 · 카페 재즈", u:"https://youtu.be/ljGTeUpCHDw" }] }''',
)

# ─────────────────────────────────────────────── 5) JS — 바로가기 렌더 + 카드 링크
rep(
    u'''function renderVideos(){''',
    u'''function renderQuick(){
  function tile(o, kind){
    var ico = kind === "yt" ? "▶" : (o.name === "블로그스팟" ? "B" : o.name === "티스토리" ? "T" : "W");
    var badge = o.st
      ? '<span class="qst '+(o.off ? "off" : "")+'">'+o.st+'</span>'
      : '<span class="go" aria-hidden="true">↗</span>';
    return '<a class="ql'+(o.off ? " off" : "")+'" href="'+o.url+'" target="_blank" rel="noopener"'+
      ' style="--qc:'+o.c+'" title="'+o.name+' · '+o.handle+'">'+
      '<span class="ico" aria-hidden="true">'+ico+'</span>'+
      '<span class="tx"><b>'+o.name+'</b><em>'+o.handle+'</em></span>'+badge+'</a>';
  }
  var L = DATA.links, i, y = "", b = "";
  for (i=0;i<L.yt.length;i++)   y += tile(L.yt[i], "yt");
  for (i=0;i<L.blog.length;i++) b += tile(L.blog[i], "blog");

  var qy = document.getElementById("quickYt");
  var qb = document.getElementById("quickBlog");
  if (qy) qy.innerHTML = y;
  if (qb) qb.innerHTML = b;

  function jump(list, host){
    var out = "";
    for (var k=0;k<list.length;k++){
      var o = list[k];
      out += (k ? ' · ' : '') + '<a href="'+o.url+'" target="_blank" rel="noopener">'
        + (o.off ? o.name + '(' + o.st + ')' : o.name) + '</a>' + (host && o.handle ? ' <span style="color:var(--mute2);font-size:9.5px">'+o.handle+'</span>' : '');
    }
    return out;
  }
  var cy = document.getElementById("ytJump");
  var cb = document.getElementById("blogJump");
  if (cy) cy.innerHTML = jump(L.yt, false);
  if (cb) cb.innerHTML = jump(L.blog, false);
}

function renderVideos(){''',
)

rep(
    u'''    var inner = '<span class="dot" style="color:'+v.color+'"></span>'+
      '<span class="vmain"><b>'+v.title+'</b><em>'+v.ch+' · '+v.len+' · '+v.meta+'</em></span>'+
      '<span class="st '+v.state+'">'+v.st+'</span>';
    html += v.id
      ? '<a class="vrow" href="https://youtu.be/'+v.id+'" target="_blank" rel="noopener">'+inner+'</a>'
      : '<div class="vrow">'+inner+'</div>';''',
    u'''    var inner = '<span class="dot" style="color:'+v.color+'"></span>'+
      '<span class="vmain"><b>'+v.title+'</b><em>'+v.ch+' · '+v.len+' · '+v.meta+'</em></span>'+
      '<span class="st '+v.state+'">'+v.st+'</span>';
    html += v.id
      ? '<a class="vrow" href="https://youtu.be/'+v.id+'" target="_blank" rel="noopener">'+inner+'</a>'
      : '<div class="vrow">'+inner+'</div>';
    if (v.links && v.links.length){
      var ex = "";
      for (var q=0;q<v.links.length;q++)
        ex += '<a href="'+v.links[q].u+'" target="_blank" rel="noopener">▶ '+v.links[q].t+'</a>';
      html += '<div class="vlinks">'+ex+'</div>';
    }''',
)

rep(
    u'''renderVideos();
renderBlogs();''',
    u'''renderQuick();
renderVideos();
renderBlogs();''',
)

# ─────────────────────────────────────────────── 6) 오늘 처리 기록
rep(
    u'''    { t:"ai-office v3.7 전신 골프모델 · 스윙 모션", d:"전신 8인 크로마키 컷아웃 · 아이들 스윙/퍼팅 연습 · 보고 오면 정지" }''',
    u'''    { t:"ai-office v3.7 전신 골프모델 · 스윙 모션", d:"전신 8인 크로마키 컷아웃 · 아이들 스윙/퍼팅 연습 · 보고 오면 정지" },
    { t:"ai-office v3.7.1 유튜브 4채널 · 블로그 3곳 바로가기 복원", d:"씬 아래 바로가기 스트립 신설 · 4채널 실제 채널 URL · 블로그 3곳(워드프레스 정지 표기) · 공개 4편 영상 링크 복구" }''',
)

# ─────────────────────────────────────────────── 7) 버전 표기
rep(u'<title>Park Lab AI Office v3.7 · ', u'<title>Park Lab AI Office v3.7.1 바로가기 복원 · ')
rep(u'content="Park Lab AI 실사 오피스 v3.7 — ', u'content="Park Lab AI 실사 오피스 v3.7.1 — ')
rep(u'<meta property="og:title" content="Park Lab AI Office v3.7 · ', u'<meta property="og:title" content="Park Lab AI Office v3.7.1 · ')
rep(u'(v3.7)">', u'(v3.7.1)">')
rep(u'<b style="color:var(--teal)">v3.7 · 전신 골프모델 라운딩</b>', u'<b style="color:var(--teal)">v3.7.1 · 유튜브 4채널 · 블로그 3곳 바로가기</b>')
rep(u'<p>v3.7 전신 골프모델 에디션', u'<p>v3.7.1 바로가기 복원 판 — 유튜브 4채널 · 블로그 3곳 바로가기 신설. v3.7 전신 골프모델 에디션', 1)

io.open(P, "w", encoding="utf-8").write(src)
print("patched ok: %d -> %d bytes" % (len(orig.encode("utf-8")), len(src.encode("utf-8"))))
