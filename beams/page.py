# Copyright (c) 2026 Tzach Aldes (צח אלדס). All rights reserved. See LICENSE.
import json
D=json.load(open('work/out/order.json'))
import hashlib,base64
U=[];FS={};idx={}
for i in range(1,len(D['rows'])+1):
    b=open(f'work/out/shapes/F{i}.png','rb').read(); k=hashlib.md5(b).hexdigest()
    if k not in idx: idx[k]=len(U); U.append('data:image/png;base64,'+base64.b64encode(b).decode())
    FS[i]=idx[k]
D['SH']=U; D['FS']=FS
CC=json.load(open('work/callouts.json'))
D['CB']={c['id']:[c['x']-4980,c['y']-100,c['x1']-4980,c['y1']-100] for c in CC}
D['SEC']=json.load(open('work/out/secmap.json'))
data=json.dumps(D,ensure_ascii=False)
html=r'''<!DOCTYPE html>
<!-- Copyright (c) 2026 Tzach Aldes (צח אלדס). All rights reserved. -->
<html lang="he" dir="rtl"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>הזמנת ברזל</title>
<meta name="claude:search" content="Draft rebar order for beams read from a structural drawing, in the style of a supplier bar schedule, with plan markers, shape editor, checks and a PDF report.">
<link rel="preconnect" href="https://fonts.googleapis.com"><link href="https://fonts.googleapis.com/css2?family=Assistant:wght@400;600;700;800&display=swap" rel="stylesheet">
<style>
:root{color-scheme:light dark;--bg:light-dark(#fff,#10191e);--ink:light-dark(#121212,#e9eef1);--mute:light-dark(#5b646a,#9fb0ba);--red:#e3120b;--slate:light-dark(#2e6f8e,#7fb7d2);--panel:light-dark(#e3ecf0,#18262e);--line:light-dark(#cfd8dd,#2a3a44);--ok:light-dark(#1f7a3a,#6fcf8a);--mid:light-dark(#9a6a00,#f0c35a);--low:light-dark(#c0150f,#ff7b73)}
:root[data-theme=light]{color-scheme:light}:root[data-theme=dark]{color-scheme:dark}
*{box-sizing:border-box;min-width:0}
body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.55 Heebo,Arial,sans-serif;overflow-x:clip}
.w{max-width:1240px;margin:0 auto;padding:0 18px}
header{border-top:6px solid var(--red);padding:22px 0 8px}
.tab{display:inline-block;background:var(--red);color:#fff;font-weight:700;font-size:13px;padding:3px 10px;margin-bottom:10px}
h1{font:700 clamp(30px,5vw,48px)/1.08 "Frank Ruhl Libre",serif;margin:0 0 8px}
.sub{color:var(--mute);margin:0 0 18px;max-width:70ch}
.kpi{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:0;border-top:1px solid var(--line);border-bottom:1px solid var(--line)}
.kpi div{padding:14px 12px;border-inline-start:1px solid var(--line)}.kpi div:first-child{border:0}
.kpi b{display:block;font:700 34px/1.1 "Frank Ruhl Libre",serif}.kpi span{color:var(--mute);font-size:14px}
.kpi .r b{color:var(--red)}
@media(max-width:700px){.kpi{grid-template-columns:repeat(2,minmax(0,1fr))}.kpi div:nth-child(3){border:0}}
section{padding:22px 0}
h2{font:700 24px/1.2 "Frank Ruhl Libre",serif;margin:0 0 4px}
.hint{color:var(--mute);font-size:14px;margin:0 0 12px}
.bars{background:var(--panel);padding:14px;display:grid;gap:5px}
.bar{display:grid;grid-template-columns:9em minmax(0,1fr) 5.5em;gap:10px;align-items:center;background:none;border:0;color:inherit;font:inherit;font-size:14px;text-align:start;padding:3px 4px;cursor:pointer;min-height:30px}
.bar:hover,.bar.on{background:color-mix(in srgb,var(--slate) 14%,transparent)}
.bar i{display:block;height:14px;background:var(--slate)}.bar.on i{background:var(--red)}
.bar em{font-style:normal;font-weight:700;text-align:end}
.ctl{display:flex;flex-wrap:wrap;gap:10px;align-items:end;margin:0 0 12px}
.ctl label{display:grid;font-size:13px;color:var(--mute);gap:3px}
select,input,button.b{font:inherit;font-size:16px;min-height:44px;padding:6px 10px;border:1px solid var(--line);background:var(--bg);color:var(--ink)}
button.b{cursor:pointer;background:var(--ink);color:var(--bg);border-color:var(--ink)}
:focus-visible{outline:3px solid var(--red);outline-offset:2px}
.scroll{overflow-x:auto}
table{border-collapse:collapse;width:100%;font-size:15px}
th{font-size:13px;color:var(--mute);font-weight:500;text-align:start;border-bottom:2px solid var(--ink);padding:6px;white-space:nowrap;position:sticky;top:0;background:var(--bg)}
td{border-bottom:1px solid var(--line);padding:6px;vertical-align:middle}
td.n{text-align:end;font-variant-numeric:tabular-nums;white-space:nowrap}
tr.g td{background:var(--panel);font-weight:700;border-bottom:0;padding-top:12px}
tr.t td{font-weight:700;border-bottom:2px solid var(--ink)}
.plan{position:relative}.pw{direction:ltr;overflow:auto;height:min(78vh,900px);border:1px solid var(--line);background:#fff;touch-action:pan-x pan-y}
.pi{position:relative;transform-origin:0 0}.pi img{display:block;width:100%;height:auto;user-select:none}
.pi svg{position:absolute;inset:0;width:100%;height:100%}
.mk rect{fill:transparent;stroke:#2e6f8e;stroke-width:1.4;cursor:pointer}.mk .lk{stroke:#2e6f8e;stroke-width:1.2}.mk.m .lk{stroke:#c98a00}.mk.l .lk{stroke:#e3120b}
.mk.m rect{stroke:#c98a00}.mk.l rect{stroke:#e3120b}
.mk text{font:700 11px Heebo,Arial;fill:#fff;pointer-events:none}.mk circle{fill:#2e6f8e;cursor:pointer}.mk.m circle{fill:#c98a00}.mk.l circle{fill:#e3120b}
.mk.dim{opacity:.18}.mk.on rect{stroke-width:3}.mk.on circle{r:12}
.ping{fill:none;stroke:#0071e3;stroke-width:5;animation:pg 1.3s ease-out 2}@keyframes pg{from{r:60;opacity:1}to{r:14;opacity:.2}}@media(prefers-reduced-motion:reduce){.ping{animation:none}}
.eb{fill:none;stroke:#e3120b;stroke-width:2.5;stroke-dasharray:8 5;pointer-events:none}
.pbar{display:flex;flex-wrap:wrap;gap:8px;align-items:center;margin:0 0 10px}
.pbar button{font:inherit;font-size:15px;min-height:44px;min-width:44px;padding:6px 12px;border:1px solid var(--line);background:var(--bg);color:var(--ink);cursor:pointer}
.pbar button.on{background:var(--ink);color:var(--bg)}
.info{border-inline-start:6px solid var(--red);background:var(--panel);padding:12px 14px;margin:10px 0 0;display:grid;grid-template-columns:auto minmax(0,1fr);gap:6px 16px;align-items:center}
.info img{background:#fff;border:1px solid var(--line);width:200px;height:60px}.info b.big{font:700 22px/1.2 "Frank Ruhl Libre",serif}
.info .acts{grid-column:1/-1;display:flex;gap:8px;flex-wrap:wrap}
@media(max-width:600px){.info{grid-template-columns:1fr}}
td.fig button{font:inherit;font-weight:700;color:var(--slate);background:none;border:1px solid var(--line);min-width:44px;min-height:36px;cursor:pointer}
.ed{all:unset;cursor:pointer;display:block;position:relative;border-radius:4px}.ed:focus-visible{outline:3px solid var(--red)}
.ed svg.s{background:#fff;border:1px solid var(--line);border-radius:4px;width:200px;height:60px}.ed svg.s path{stroke:#121212}.ed svg.s text{fill:#121212}
.pen{position:absolute;inset-inline-start:4px;bottom:2px;font-size:11px;background:var(--red);color:#fff;padding:0 5px;border-radius:3px;opacity:.85}
.mod{position:fixed;inset:0;background:rgba(0,0,0,.45);display:grid;place-items:center;z-index:9;padding:12px}.mod[hidden]{display:none}
.box{background:var(--bg);color:var(--ink);max-width:640px;width:100%;max-height:92vh;overflow:auto;padding:18px;border-top:6px solid var(--red)}
.box h3{font:700 22px/1.2 "Frank Ruhl Libre",serif;margin:0 0 6px}
.pv{background:#fff;border:1px solid var(--line);margin:10px 0}.pv svg{width:100%;height:auto;display:block}.pv svg path,.pv svg rect{fill:none;stroke:#121212;stroke-width:2.4;stroke-linejoin:round}.pv svg text{font:11px Heebo,Arial;fill:#121212}
.sg{display:grid;grid-template-columns:2.5em minmax(0,1fr) minmax(0,1.3fr) 44px;gap:6px;align-items:center;margin-bottom:6px}
.sg input,.sg select,.box select,.box input{font:inherit;font-size:16px;min-height:44px;padding:4px 8px;border:1px solid var(--line);background:var(--bg);color:var(--ink);width:100%}
.sg button,.box .row button{font:inherit;min-height:44px;padding:6px 12px;border:1px solid var(--line);background:var(--bg);color:var(--ink);cursor:pointer}
.box .row{display:flex;flex-wrap:wrap;gap:8px;margin-top:10px}.box .row .b{background:var(--ink);color:var(--bg)}
.tot{font-size:18px;font-weight:700;margin:8px 0}.tot span{color:var(--red)}
.hg{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:10px 14px}.hg label{display:grid;gap:3px;font-size:13px;color:var(--mute)}
.hg input,.hg textarea{font:inherit;font-size:16px;min-height:44px;padding:6px 10px;border:1px solid var(--line);background:var(--bg);color:var(--ink);width:100%}
.hg .w2{grid-column:span 2}.hg .w3{grid-column:1/-1}#h_del{color:var(--red);font-weight:700}
@media(max-width:800px){.hg{grid-template-columns:repeat(2,minmax(0,1fr))}.hg .w2{grid-column:1/-1}}
.row2{display:flex;flex-wrap:wrap;gap:10px;align-items:center;margin-top:12px}.b.on{background:var(--red);border-color:var(--red)}
.rg{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:18px}@media(max-width:800px){.rg{grid-template-columns:1fr}}
.rg h3{display:inline-block;background:#26313a;color:#fff;font-size:15px;margin:0;padding:6px 16px;border-radius:8px 8px 0 0}
.nin{width:72px;text-align:center;font:inherit;font-size:16px;font-weight:700;min-height:40px;padding:2px 4px;border:1px solid var(--line);background:var(--bg);color:var(--ink)}body.rep .nin{border-color:transparent;-moz-appearance:textfield}body.rep .nin::-webkit-inner-spin-button{display:none}
.dsel{font:inherit;font-size:16px;min-height:40px;padding:2px 4px;border:1px solid var(--line);background:var(--bg);color:var(--ink);font-weight:700}body.rep .dsel{border-color:transparent;appearance:none}
.rt{border:1px solid var(--line)}.rt th{position:static;border-bottom:1px solid var(--line);font-weight:700;color:var(--ink);font-size:15px}.rt td,.rt th{padding:8px}
.rt tr.t td,.rt tr.t th{background:var(--panel);font-weight:700;border-top:2px solid var(--ink)}
.fg{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:8px;margin-bottom:10px}.fg label{display:grid;gap:3px;font-size:13px;color:var(--mute)}
@media(max-width:600px){.fg{grid-template-columns:1fr 1fr}}
.sg.hd span{font-size:12px;color:var(--mute)}.an{display:flex;gap:4px}.an input{min-width:0}.an button{flex:none}
body.rep .plan,body.rep .ctl,body.rep #msg,body.rep .note,body.rep section:has(#bars),body.rep .pen,body.rep #hdr .hint,body.rep #repc+span{display:none}
body.rep .hg input,body.rep .hg textarea{border-color:transparent;padding-inline:0;font-weight:700}
body.rep td:last-child,body.rep th:last-child{display:none}body.rep .rt td:last-child,body.rep .rt th:last-child{display:table-cell}
tr.flash td{background:color-mix(in srgb,var(--red) 18%,transparent)}

.fig{font-weight:700;color:var(--slate)}
td.sh img{display:block;width:200px;height:60px;background:#fff;border:1px solid var(--line);border-radius:4px}svg.s{width:210px;height:64px;display:block}
svg.s path,svg.s rect{fill:none;stroke:var(--ink);stroke-width:2.4;stroke-linejoin:round;stroke-linecap:round}
svg.s text{font:11px Heebo,Arial;fill:var(--ink)}
.c{display:inline-block;font-weight:700;padding:1px 7px;font-size:13px;border:1.5px solid}
.c.h{color:var(--ok)}.c.m{color:var(--mid)}.c.l{color:var(--low)}
.why{display:block;font-size:13px;color:var(--mute);max-width:42ch}
.loc{font-size:14px}
tfoot td{font-weight:700;font-size:17px;border-top:3px solid var(--ink)}
.dia{display:flex;flex-wrap:wrap;gap:0;border:1px solid var(--line)}
.dia div{padding:10px 14px;border-inline-start:1px solid var(--line);flex:1 1 110px}
.dia b{display:block;font-size:20px}.dia span{font-size:13px;color:var(--mute)}
.note{font-size:14px;color:var(--mute);border-top:1px solid var(--line);padding:16px 0 40px}
.note li{margin-bottom:4px}
#msg{font-size:14px;color:var(--ok);min-height:1.4em}
@media(max-width:600px){td.sh img{width:150px;height:45px}svg.s{width:150px;height:52px}.bar{grid-template-columns:7em minmax(0,1fr) 4.6em}}

/* ---- Apple-style layer ---- */
.logo{display:inline-flex;align-items:center;justify-content:center;height:36px;min-width:44px;padding:0 10px;border-radius:10px;border:1px dashed var(--line);cursor:pointer;font-size:13px;color:var(--mute);background:var(--card)}
.logo:has(img:not([hidden])){border:0;padding:0;background:none}.logo img{max-height:34px;max-width:120px;object-fit:contain;display:block}
.lx{font:inherit;font-size:12px;border:0;background:none;color:var(--mute);cursor:pointer;min-width:28px;min-height:36px}
body.rep .lx,body.rep .logo:not(:has(img:not([hidden]))){display:none}
.pdfp .lg{position:absolute;top:30px;left:44px;max-height:44px;max-width:150px;object-fit:contain}

tr.ok td{background:light-dark(#eef9f0,#14251a)!important}td.ck{text-align:center}
.cb{appearance:none;-webkit-appearance:none;width:26px;height:26px;border:2px solid var(--line);border-radius:8px;cursor:pointer;display:inline-grid;place-items:center;background:var(--card);margin:0;vertical-align:middle}
.cb:checked{background:var(--ok);border-color:var(--ok)}.cb:checked::after{content:"";width:7px;height:13px;border:solid #fff;border-width:0 3px 3px 0;transform:translateY(-2px) rotate(45deg)}
.cb:focus-visible{outline:3px solid var(--blue);outline-offset:2px}
button.see{font:inherit;font-size:14px;font-weight:600;min-height:36px;padding:4px 12px;border:0;border-radius:999px;background:color-mix(in srgb,var(--blue) 12%,transparent);color:var(--blue);cursor:pointer;white-space:nowrap}
body.rep #ordS thead th:first-child,body.rep #ordS thead th:nth-child(3),body.rep #ordS td.ck,body.rep #ordS td:has(>button.see){display:none}

:root{--bg:light-dark(#f5f5f7,#000);--card:light-dark(#fff,#1c1c1e);--ink:light-dark(#1d1d1f,#f5f5f7);--mute:light-dark(#6e6e73,#a1a1a6);--line:light-dark(#d2d2d7,#38383a);--panel:light-dark(#f5f5f7,#2c2c2e);--blue:light-dark(#0071e3,#2997ff);--slate:var(--blue);--red:light-dark(#d70015,#ff453a);--ok:light-dark(#248a3d,#30d158);--mid:light-dark(#b25000,#ff9f0a);--low:var(--red)}
body{font:17px/1.5 Assistant,-apple-system,"SF Pro Text","Segoe UI",Arial,sans-serif;letter-spacing:-.01em;background:var(--bg)}
h1,h2,h3,.kpi b,.info b.big,.box h3{font-family:Assistant,-apple-system,"SF Pro Display",Arial,sans-serif!important;letter-spacing:-.02em}
nav.top{position:sticky;top:0;z-index:5;background:color-mix(in srgb,var(--bg) 78%,transparent);backdrop-filter:saturate(180%) blur(20px);-webkit-backdrop-filter:saturate(180%) blur(20px);border-bottom:1px solid color-mix(in srgb,var(--line) 60%,transparent)}
nav.top .w{display:flex;align-items:center;gap:6px;min-height:52px;flex-wrap:wrap}
nav.top b{font-weight:800;font-size:19px;margin-inline-end:auto}
nav.top a{color:var(--ink);text-decoration:none;font-size:14px;padding:6px 10px;border-radius:999px}nav.top a:hover{background:var(--panel)}
@media(max-width:700px){nav.top a{display:none}}
header{border:0;padding:44px 0 18px;text-align:center}
.tab{background:none;color:var(--mute);font-weight:600;font-size:15px;padding:0;margin:0}
h1{font-size:clamp(34px,6vw,56px);font-weight:800;line-height:1.05;margin:6px 0 10px}
.sub{color:var(--mute);margin:0 auto 26px;font-size:18px}
.kpi{border:0;gap:12px;grid-template-columns:repeat(5,minmax(0,1fr))}.kpi .g2 b{color:var(--ok)}
.kpi div{background:var(--card);border:0!important;border-radius:18px;padding:18px 14px;text-align:center}
.kpi b{font-size:40px;font-weight:800}.kpi .r b{color:var(--mid)}.kpi span{font-size:14px}
@media(max-width:700px){.kpi{grid-template-columns:repeat(2,minmax(0,1fr))}.kpi div:last-child{grid-column:1/-1}}
section.w,#hdr{background:var(--card);border-radius:22px;padding:26px clamp(16px,3vw,30px);margin:18px auto;max-width:1240px;width:calc(100% - 32px)}
section.w>h2,#hdr>h2{font-size:28px;font-weight:800;margin:0 0 4px}
.hint{font-size:15px}
.bars{background:none;padding:0;gap:2px 28px;grid-template-columns:repeat(auto-fill,minmax(300px,1fr))}
.bar{border-radius:8px;padding:2px 8px;min-height:28px;grid-template-columns:7.5em minmax(0,1fr) 4.4em;gap:8px;font-size:13px}
.bar u{display:block;height:8px;border-radius:999px;background:color-mix(in srgb,var(--ink) 8%,transparent);overflow:hidden;text-decoration:none}
.bar i{height:8px;border-radius:999px;background:var(--blue);min-width:4px}.bar:hover{background:color-mix(in srgb,var(--blue) 6%,transparent)}
.bar.on{background:color-mix(in srgb,var(--blue) 12%,transparent)}.bar.on i{background:var(--blue)}.bar em{font-variant-numeric:tabular-nums}
select,input,textarea,button.b,.hg input,.hg textarea,.sg input,.sg select,.box select,.box input,.dsel,.nin{border-radius:12px!important;border:1px solid var(--line)!important;background:var(--card)!important}
button.b,.pbar button,.sg button,.box .row button{border-radius:999px!important;font-weight:600;padding-inline:18px!important;border:0!important;background:var(--panel)!important;color:var(--ink)!important}
button.b:hover,.pbar button:hover{filter:brightness(.96)}
#copy,#msave,#repv,#addfig,#pdfb,.box .row .b,.info .acts .b:first-child{background:var(--blue)!important;color:#fff!important}
.pbar button.on,.b.on{background:var(--ink)!important;color:var(--bg)!important}
.pw{border:0;border-radius:16px;background:#fff}
.info{border:0;border-radius:16px;background:var(--panel)}
table{font-size:15px}th{background:var(--card);border-bottom:1px solid var(--line);color:var(--mute);font-weight:600}
td{border-bottom:1px solid color-mix(in srgb,var(--line) 55%,transparent)}
tr.g td{background:none;font-size:19px;font-weight:800;padding-top:22px;border-bottom:1px solid var(--line)}
tr.t td{border-bottom:0;color:var(--mute);font-weight:700}
tfoot td{border-top:2px solid var(--ink)}
td.fig button{border:0;border-radius:999px;background:var(--panel);color:var(--blue)}
.c{border:0;border-radius:999px;padding:2px 10px;background:color-mix(in srgb,currentColor 12%,transparent)}
.ed svg.s,td.sh img{border:0!important;border-radius:10px!important;background:#fff!important;box-shadow:inset 0 0 0 1px var(--line)}
.pen{background:var(--blue);border-radius:999px;padding:0 7px}
.mod{background:rgba(0,0,0,.32);backdrop-filter:blur(8px);-webkit-backdrop-filter:blur(8px)}
.box{border:0;border-radius:22px;box-shadow:0 20px 60px rgba(0,0,0,.25);padding:24px}
.pv{border:0;border-radius:14px;box-shadow:inset 0 0 0 1px var(--line)}
.rg h3{background:none;color:var(--ink);padding:0 0 6px;font-size:19px;font-weight:800}
.rt{border:0;border-radius:14px;overflow:hidden;background:var(--panel)}.rt th,.rt td{border-bottom:1px solid color-mix(in srgb,var(--line) 55%,transparent);background:none}
.rt tr.t td,.rt tr.t th{background:color-mix(in srgb,var(--blue) 10%,transparent);border-top:0}
.dia{border:0;gap:10px}.dia div{border:0;border-radius:14px;background:var(--panel)}
.note{border:0}
#h_del{color:var(--red)}
.pdfz{text-align:center;padding:10px 0 4px}#pdfb{font-size:19px;min-height:56px;padding:0 40px!important}
#pdfmsg{display:block;margin-top:8px}
/* headers bigger + compact split */
#ordS th{font-size:15px;font-weight:800;color:var(--ink)}
@media(min-width:1280px){
 body:not(.nosplit) .split{grid-template-columns:minmax(0,1.6fr) minmax(0,1fr);gap:18px;padding:0 14px}
 body:not(.nosplit) #ordS table{font-size:14px}
 body:not(.nosplit) #ordS th{font-size:14px;padding:6px 5px;white-space:normal;line-height:1.2}
 body:not(.nosplit) #ordS td{padding:5px 5px}
 body:not(.nosplit) td.sh img{width:170px;height:51px}
 body:not(.nosplit) td.sh svg.s,body:not(.nosplit) .ed svg.s{width:170px;height:51px}
 body:not(.nosplit) button.see{font-size:13px;padding:3px 10px;min-height:32px}
 body:not(.nosplit) .dsel,body:not(.nosplit) .nin{font-size:14px;min-height:34px}
 body:not(.nosplit) .nin{width:60px}
 body:not(.nosplit) td.loc{max-width:240px;font-size:13.5px;line-height:1.35}
 body:not(.nosplit) .why{font-size:12.5px}
}
/* phone layout: applies only on narrow screens, desktop unchanged */
@media(max-width:700px){
 .w{padding:0 12px}
 h1{font-size:28px!important;line-height:1.15}
 nav.top .w{gap:4px;min-height:48px}
 nav.top .logo{max-width:96px}
 #ordS .scroll{overflow:visible}
 #ordS table,#ordS tbody,#ordS tfoot{display:block;width:100%}
 #ordS thead{display:none}
 #tb tr.g,#tb tr.t,#tf tr{display:flex;flex-wrap:wrap;gap:4px 10px;align-items:baseline}
 #tb tr.g td,#tb tr.t td,#tf td{display:block;border:0;padding:6px 2px}
 #tb tr.g td{font-size:16px;font-weight:800;padding-top:16px}
 #tb tr:not(.g):not(.t){display:grid;grid-template-columns:auto auto 1fr auto;grid-template-areas:"ck fig cert see" "sh sh sh sh" "d n L tot" "loc loc loc loc";gap:6px 10px;align-items:center;padding:12px 10px;margin:8px 0;border:1px solid var(--line);border-radius:16px;background:var(--card)}
 #tb tr.ok:not(.g):not(.t){background:color-mix(in srgb,#34c759 12%,var(--card))}
 #tb tr:not(.g):not(.t) td{display:block;border:0;padding:0;min-width:0}
 #tb td:nth-child(1){grid-area:ck}#tb td:nth-child(2){grid-area:fig}#tb td:nth-child(3){grid-area:see;justify-self:end}
 #tb td:nth-child(4){grid-area:sh}#tb td:nth-child(5){grid-area:d}#tb td:nth-child(6){grid-area:n}#tb td:nth-child(7){grid-area:L}
 #tb td:nth-child(8){display:none!important}#tb td:nth-child(9){grid-area:tot}#tb td:nth-child(10){grid-area:loc}#tb td:nth-child(11){grid-area:cert}
 #tb td:nth-child(5)::before,#tb td:nth-child(6)::before,#tb td:nth-child(7)::before,#tb td:nth-child(9)::before{display:block;font-size:11.5px;color:var(--mute);font-weight:500;margin-bottom:2px}
 #tb td:nth-child(5)::before{content:"קוטר"}#tb td:nth-child(6)::before{content:"כמות"}#tb td:nth-child(7)::before{content:"אורך L"}#tb td:nth-child(9)::before{content:"סה\"כ ק\"ג"}
 #tb td:nth-child(7),#tb td:nth-child(9){font-size:16px;font-weight:700}
 #tb td.fig button{font-size:18px;font-weight:800}
 #tb td.ck input{width:24px;height:24px}
 #tb td.sh button.ed{width:100%}#tb td.sh img,#tb td.sh svg.s{width:100%;max-width:340px;height:auto;aspect-ratio:10/3}
 #tb .dsel{min-height:40px;font-size:15px}#tb .nin{width:64px;min-height:40px;font-size:15px}
 #tb td.loc{font-size:13.5px;line-height:1.4;color:var(--mute)}
 #tb .why{max-width:none}
 .pw{height:62vh}
 .pbar{flex-wrap:wrap;gap:6px}
 .info{max-height:none}
 .sec .si{width:100%}
 .gd{inset-inline:8px;bottom:8px;width:auto;max-height:72vh;overflow:auto;padding:12px}
 .gd .gb .s,.gd .gb img{width:100%;max-width:320px;height:auto}
 .gd .ga button{flex:1 1 40%}
 .box{max-height:100vh;border-radius:18px 18px 0 0!important;padding:16px!important}
 .mod{place-items:end center;padding:0}
 .pvbar{flex-wrap:wrap}
 .bars{grid-template-columns:1fr}
}
.splb{display:none}
@media(min-width:1280px){
 .splb{display:inline-flex}
 body:not(.nosplit) .split{display:grid;grid-template-columns:minmax(0,1.45fr) minmax(0,1fr);grid-template-areas:"ord plan";gap:20px;max-width:1900px;margin:0 auto;padding:0 18px;align-items:start}
 body:not(.nosplit) .split>section.w{max-width:none;padding:0;margin:0}
 body:not(.nosplit) #ordS{grid-area:ord}
 body:not(.nosplit) #planS{grid-area:plan;position:sticky;top:60px;max-height:calc(100vh - 72px);display:flex;flex-direction:column;overflow:hidden}
 body:not(.nosplit) #planS>.hint{display:none}
 body:not(.nosplit) #planS .pw{flex:1;height:auto;min-height:300px}
 body:not(.nosplit) #planS .info{max-height:46vh;overflow:auto;flex:none}
 body:not(.nosplit) .splb{background:var(--blue)!important;color:#fff!important;border-color:var(--blue)!important}
}
body.rep .split{display:block!important}body.rep #planS{display:none}
.gd{position:fixed;bottom:16px;inset-inline-end:16px;z-index:60;width:min(560px,calc(100vw - 32px));background:var(--card);color:var(--ink);border:1px solid var(--line);border-radius:18px;box-shadow:0 12px 40px rgba(0,0,0,.28);padding:14px 16px;display:grid;gap:10px}.gd[hidden]{display:none}
.gd .gh{display:flex;align-items:center;gap:10px}.gd .gh b{font-size:15px}.gd .gh span{color:var(--mute);font-size:13px;margin-inline-end:auto}
.gd .gp{height:5px;border-radius:999px;background:color-mix(in srgb,var(--ink) 10%,transparent);overflow:hidden}.gd .gp i{display:block;height:100%;background:var(--blue);border-radius:999px}
.gd .gb{display:grid;grid-template-columns:auto minmax(0,1fr);gap:4px 14px;align-items:center}.gd .gb .s{width:200px;height:68px}.gd .gb img{width:200px;height:60px}
.gd .gf{font-size:22px;font-weight:800}.gd .gm{font-size:14px}.gd .gw{grid-column:1/-1;font-size:14px;padding:8px 10px;border-radius:10px;background:color-mix(in srgb,#e3120b 9%,transparent)}
.gd .ga{display:flex;gap:8px;flex-wrap:wrap}.gd .ga button{min-height:40px}.gd .ga .pri{background:var(--blue)!important;color:#fff!important;border-color:var(--blue)!important}
.gd kbd{font:600 11px system-ui;border:1px solid var(--line);border-radius:5px;padding:0 4px;margin-inline-start:4px;opacity:.75}
@media(max-width:700px){.gd .gb{grid-template-columns:1fr}.gd kbd{display:none}}
body.rep .gd{display:none}
.sec{grid-column:1/-1;margin:4px 0 0;display:grid;gap:4px;justify-items:start}.sec .si{position:relative;width:min(300px,100%);cursor:zoom-in;border-radius:10px;overflow:hidden;box-shadow:inset 0 0 0 1px var(--line);background:#fff}.sec.big .si{width:min(620px,100%);cursor:zoom-out}
.sec img{display:block;width:100%;height:auto}.sec .sb{position:absolute;border:2.5px solid #e3120b;border-radius:4px;box-shadow:0 0 0 3px rgba(227,18,11,.18);animation:pg 1.3s ease-out 2;margin:-4px;padding:4px}.sec figcaption{font-size:13px;color:var(--mute)}
@media(prefers-reduced-motion:reduce){.sec .sb{animation:none}}
.pvw{position:fixed;inset:0;z-index:80;background:rgba(20,20,22,.72);backdrop-filter:blur(6px);display:flex;flex-direction:column}.pvw[hidden]{display:none}
.pvbar{display:flex;gap:10px;align-items:center;padding:10px 16px;background:var(--card);border-bottom:1px solid var(--line);color:var(--ink)}.pvbar b{margin-inline-end:auto;font-size:16px}
.pvs{overflow:auto;flex:1;padding:20px 12px 40px;display:flex;flex-direction:column;align-items:center;gap:16px}
.pvf{position:relative;flex:none;box-shadow:0 6px 24px rgba(0,0,0,.35);background:#fff;overflow:hidden}
.pdfp.pvin{position:absolute;left:auto;right:0;top:0;transform-origin:top right}
.pdfp{position:fixed;left:-10000px;top:0;width:794px;background:#fff;color:#1d1d1f;font:13px/1.45 Assistant,Arial,sans-serif;direction:rtl}
.pdfp .pg{width:794px;height:1123px;padding:40px 44px 34px;box-sizing:border-box;position:relative;background:#fff}
.pdfp h1{font-size:30px;margin:0 0 4px;text-align:start;color:#1d1d1f}.pdfp .mu{color:#6e6e73}
.pdfp table{width:100%;border-collapse:collapse;font-size:12.5px}.pdfp th{color:#6e6e73;font-weight:600;border-bottom:1.5px solid #1d1d1f;padding:5px 6px;text-align:start;background:#fff;position:static}
.pdfp td{border-bottom:1px solid #e5e5ea;padding:4px 6px;color:#1d1d1f}.pdfp td.n{text-align:end}
.pdfp tr.g td{font-size:14px;font-weight:800;padding-top:10px;border-bottom:1px solid #d2d2d7}.pdfp tr.t td{font-weight:700;color:#6e6e73}
.pdfp img,.pdfp svg{width:170px;height:51px;display:block}.pdfp svg path,.pdfp svg rect{stroke:#1d1d1f!important;fill:none}.pdfp svg text{fill:#1d1d1f!important}
.pdfp .hd{display:grid;grid-template-columns:repeat(3,1fr);gap:6px 18px;margin:16px 0;padding:14px 16px;background:#f5f5f7;border-radius:12px}
.pdfp .hd div span{display:block;color:#6e6e73;font-size:11px}.pdfp .hd div b{font-size:13px}
.pdfp .sm{display:grid;grid-template-columns:repeat(3,1fr);gap:14px;margin-top:14px}.pdfp .sm h3{font-size:15px;margin:0 0 6px}
.pdfp .ft{position:absolute;bottom:18px;left:44px;right:44px;display:flex;justify-content:space-between;color:#86868b;font-size:11px}
.pdfp .big{font-size:44px;font-weight:800;line-height:1}
</style></head><body>
<nav class="top"><div class="w"><b><a href="../home/index.html" style="font-size:19px;font-weight:800;padding:0">RebarOS</a></b><a href="#hdr">פרטי הזמנה</a><a href="#planS">תוכנית</a><a href="#ordS">הזמנה</a><a href="#rep">דוח</a><button type="button" class="b" id="pdfb2">הפק דוח</button><label class="logo" id="logoL" title="לוגו חברה"><input type="file" id="logoF" accept="image/png,image/jpeg,image/svg+xml,image/webp" hidden><img id="logoI" alt="לוגו חברה" hidden><span id="logoT">לוגו חברה</span></label><button type="button" id="logoX" class="lx" hidden aria-label="הסר לוגו">✕</button></div></nav>
<header class="w"><span class="tab">טיוטה לבדיקה</span>
<h1 id="ttl">הזמנת ברזל</h1>
<p class="sub">טיוטה שהופקה מתוכנית ברזל קורות. לא נשלח לספק.</p>
<div class="kpi" id="kpi"></div></header>
<section class="w" id="hdr"><h2>פרטי הזמנה</h2><p class="hint">אפשר לערוך כל שדה. הפרטים נשמרים בדפדפן הזה ומופיעים בדוח.</p><div class="hg">
<label>מספר הזמנה<input id="h_no"></label><label>תאריך<input id="h_date" type="date"></label><label>שם ההזמנה<input id="h_name" value=""></label>
<label class="w2">הלקוח (המזמין)<input id="h_cust" value=""></label><label>טלפון משרד<input id="h_ph" type="tel"></label><label>דואר אלקטרוני<input id="h_mail" type="email"></label><label>כתובת<input id="h_addr"></label>
<label>יוצר ההזמנה<input id="h_by"></label><label>טלפון<input id="h_byph" type="tel"></label>
<label>תאריך אספקה נדרש<input id="h_del" type="date"></label><label>שם האתר<input id="h_sname" value=""></label><label>כתובת האתר<input id="h_site"></label>
<label>מנהל עבודה<input id="h_mgr"></label><label>איש קשר בשטח<input id="h_con"></label><label>פחת (%)<input id="h_waste" type="number" inputmode="decimal" min="0" max="20" step="0.5" value="3"></label>
<label class="w3">הערות הגעה<textarea id="h_notes" rows="2"></textarea></label></div>
<div class="row2"><button type="button" class="b" id="repv">תצוגת דוח</button></div></section>
<section class="w"><h2>טון לכל אלמנט</h2><p class="hint">לחיצה על אלמנט מסננת את ההזמנה אליו. לחיצה נוספת מחזירה הכל.</p><div class="bars" id="bars"></div></section>
<div class="split" id="split"><section class="w plan" id="planS"><h2>על התוכנית</h2><p class="hint">כל מסגרת היא כיתוב של מוט בתוכנית, עם מספר הפיגורה שלו. לחיצה על מסגרת מציגה את המוט, ולחיצה על מספר פיגורה בטבלה מראה איפה הוא בתוכנית. כחול 90% ומעלה, כתום 75-89%, אדום מתחת ל-75%.</p>
<div class="pbar"><button type="button" id="spl" class="splb">פיצול מסך</button><button type="button" id="zo" aria-label="הקטן">−</button><button type="button" id="zi" aria-label="הגדל">+</button><button type="button" id="zf">כל התוכנית</button><button type="button" id="onlyc">רק לבדיקה</button><span id="pel" class="hint" style="margin:0"></span></div>
<div class="pw" id="pw"><div class="pi" id="pi"><img src="plan.jpg" width="2574" height="3198" alt="תוכנית"><svg id="ps" viewBox="0 0 1980 2460" preserveAspectRatio="none"></svg></div></div>
<div class="info" id="info" hidden></div></section>
<div class="mod" id="mod" hidden><div class="box" role="dialog" aria-modal="true" aria-labelledby="mt"><h3 id="mt"></h3><p class="hint" id="msub" style="margin:0"></p><div class="pv" id="pv"></div><div id="mf"></div><div class="tot" id="mtot"></div><p class="hint" style="margin:0">הסכום מחושב לבד מהמקטעים. השינויים נשמרים בדפדפן הזה בלבד. כדי שאעדכן גם את האקסל, לחץ "העתק שינויים" ושלח לי.</p><div class="row"><button type="button" class="b" id="msave">שמור</button><button type="button" id="mreset">חזרה לפי התוכנית</button><button type="button" id="mdel" hidden>מחק פיגורה</button><button type="button" id="mcancel">ביטול</button></div></div></div>
<section class="w" id="ordS"><h2>ההזמנה</h2><div class="row2"><button type="button" class="b" id="gst">התחל בדיקה מודרכת</button><span class="hint" id="gsh" style="margin:0"></span></div><p class="hint">ירוק 90% ומעלה, צהוב 75-89%, אדום מתחת ל-75%. בשורות מתחת ל-85% כתוב מה לבדוק.</p>
<div class="ctl">
<label>אלמנט<select id="fel"></select></label>
<label>קוטר<select id="fd"></select></label>
<label>סוג<select id="fk"><option value="">הכל</option><option>אורך</option><option>חישוק</option><option>ברזל אמצע ב.א</option><option>קלמרה</option><option>סיכה</option><option>נוסף</option></select></label>
<label>ודאות<select id="fc"><option value="">כל השורות</option><option value="85">רק לבדיקה (מתחת ל-85%)</option><option value="75">רק אדום (מתחת ל-75%)</option><option value="nc">רק מה שלא נבדק</option><option value="ck">רק מה שנבדק</option></select></label>
<label>חיפוש<input id="q" type="search" placeholder="פיגורה, מיקום, הערה"></label>
<button class="b" id="copy" type="button">העתק כטבלה</button><button class="b" id="copyed" type="button">העתק שינויים</button><button class="b" id="addfig" type="button">+ פיגורה חדשה</button></div><div id="msg"></div>
<div class="scroll"><table><thead><tr><th>נבדק</th><th>פיגורה</th><th>בתוכנית</th><th>צורה</th><th>קוטר</th><th>כמות</th><th>אורך L (ס"מ)</th><th>ק"ג ליח'</th><th>סה"כ ק"ג</th><th>מיקום והערות</th><th>ודאות</th></tr></thead><tbody id="tb"></tbody><tfoot id="tf"></tfoot></table></div></section></div>
<section class="w" id="rep"><h2>דוח הזמנה מלא</h2><p class="hint" id="rhead"></p><div class="rg">
<div><h3>הזמנה</h3><table class="rt"><thead><tr><th></th><th>יחידות</th><th>משקל (טון)</th></tr></thead><tbody id="rord"></tbody></table></div>
<div><h3>קטרים</h3><table class="rt"><thead><tr><th></th><th>אורך (מטר)</th><th>משקל (ק"ג)</th></tr></thead><tbody id="rdia"></tbody></table></div>
<div><h3>עיבוד ופחת</h3><table class="rt"><tbody id="rproc"></tbody></table></div></div>
<div class="row2"><button type="button" class="b" id="repc">העתק דוח</button><span id="rmsg" class="hint" style="margin:0"></span></div><div class="pdfz"><button type="button" class="b" id="pdfb">הפק דוח</button><span class="hint" id="pdfmsg">תצוגה מקדימה של הדוח המלא, ומשם הורדה כקובץ PDF לשליחה במייל.</span></div></section><div class="pdfp" id="pdfp" aria-hidden="true"></div><div class="gd" id="gd" hidden role="region" aria-label="בדיקה מודרכת" aria-live="polite"></div><div class="pvw" id="pvw" hidden role="dialog" aria-modal="true" aria-label="תצוגה מקדימה של הדוח"><div class="pvbar"><b id="pvt">תצוגה מקדימה</b><button type="button" class="b" id="pvd">הורד PDF</button><button type="button" class="b" id="pvx">סגור</button></div><div class="pvs" id="pvs"></div></div>
<section class="w"><h2>לפי קוטר</h2><div class="dia" id="dia"></div></section>
<div class="w note"><ul>
<li>ק"ג למטר לפי 0.00617·d². אין תוספת פחת וחפיפות מעבר למה שבתוכנית.</li>
<li>מספר חישוקים בכל אזור = אורך האזור חלקי הפסיעה, מעוגל למעלה, ועוד 1.</li>
<li>ברזל אמצע ב.א: הכמות מהחתך, באורך החלק הישר של המוט העליון או התחתון, בלי האוזניים. ב-@15 הכמות לכל פאה היא גובה הדופן חלקי 15.</li>
<li>לא כולל ברזל רצפה וקירות (תוכניות נפרדות) ופרטים טיפוסיים בצד שמאל של הגיליון.</li>
<li>© 2026 צח אלדס. RebarOS, כל הזכויות שמורות.</li><li>אותה הזמנה כקובץ Excel שמורה בתיקיית RebarOS בפרויקט.</li></ul></div>
<script>
{
const D=__DATA__;
const R=D.rows, EL=Object.fromEntries(D.elems.map(e=>[e.code,e]));
const esc=s=>String(s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const kgm=d=>0.00617*d*d, f1=x=>x.toLocaleString('he-IL',{maximumFractionDigits:1}), t2=kg=>(kg/1000).toFixed(2);
const ORIG=Object.fromEntries(R.map(r=>[r.fig,{L:r.L,segs:r.segs.slice(),shape:r.shape,kg:r.kg,n:r.n,d:r.d,loc:r.loc}]));
const lsg=k=>{try{return JSON.parse(localStorage.getItem(k)||'null')}catch(e){return null}},lss=(k,v)=>{try{localStorage.setItem(k,JSON.stringify(v))}catch(e){}};
const SK='rebaros-edits-v1';let ED=lsg(SK)||{};let ADD=lsg(SK+'-add')||[];
ADD.forEach(a=>{R.push(a);ORIG[a.fig]={L:a.L,segs:a.segs.slice(),shape:a.shape,kg:0,n:a.n,d:a.d,loc:a.loc,added:1}});
const applyEd=r=>{const e=ED[r.fig],o=ORIG[r.fig];if(o.added){r.ed=0}else if(e){r.segs=e.segs;r.ang=e.ang;r.shape=e.shape;r.L=e.L;r.n=e.n??o.n;r.d=e.d??o.d;r.loc=e.loc??o.loc;r.ed=1}else{r.segs=o.segs.slice();r.shape=o.shape;r.L=o.L;r.n=o.n;r.d=o.d;r.loc=o.loc;r.ang=null;r.ed=0}r.kg=Math.round(r.n*r.L/100*0.00617*r.d*r.d*10)/10};
R.forEach(applyEd);
let byEl={},mx=1;let CK=lsg(SK+'-chk')||{};
function top(){const tot=R.reduce((a,r)=>a+r.kg,0),chk=R.filter(r=>r.cert<85).length,ne=R.filter(r=>r.ed||ORIG[r.fig].added).length;
byEl={};R.forEach(r=>byEl[r.el]=(byEl[r.el]||0)+r.kg);mx=Math.max(...Object.values(byEl));
document.getElementById('kpi').innerHTML=`<div><b>${(tot/1000).toFixed(1)}</b><span>טון סה"כ</span></div><div><b>${R.length}</b><span>שורות (פיגורות)</span></div><div class="r"><b>${chk}</b><span>שורות לבדיקה</span></div><div class="g2"><b>${Object.keys(CK).filter(f=>BY[f]).length}/${R.length}</b><span>נבדקו</span></div><div><b>${ne?ne:D.elems.length}</b><span>${ne?'פיגורות שערכת':'אלמנטים'}</span></div>`}
let sel='';
function drawBars(){document.getElementById('bars').innerHTML=D.elems.map(e=>`<button type="button" class="bar${sel===e.code?' on':''}" data-e="${esc(e.code)}" title="${esc(e.name)}"><span>${esc(e.code)}</span><u><i style="width:${(byEl[e.code]/mx*100).toFixed(1)}%"></i></u><em>${t2(byEl[e.code])} ט'</em></button>`).join('')}
const fel=document.getElementById('fel'),fd=document.getElementById('fd'),fk=document.getElementById('fk'),fc=document.getElementById('fc'),q=document.getElementById('q');
fel.innerHTML='<option value="">כל האלמנטים</option>'+D.elems.map(e=>`<option value="${esc(e.code)}">${esc(e.code)} · ${esc(e.name)}</option>`).join('');
fd.innerHTML='<option value="">הכל</option>'+[...new Set(R.map(r=>r.d))].sort((a,b)=>a-b).map(d=>`<option value="${d}">Ø${d}</option>`).join('');
function shape(r){
 const W=210,H=64,s=r.segs;
 if(r.shape==='stirrup'){const [w,h]=s,k=Math.min(130/Math.max(w,1),44/Math.max(h,1),1.2),rw=Math.max(14,w*k),rh=Math.max(14,h*k),x=(W-rw)/2-30,y=(H-rh)/2;
  return `<svg class="s" viewBox="0 0 ${W} ${H}"><rect x="${x}" y="${y}" width="${rw}" height="${rh}" rx="3"/><path d="M${x+2} ${y+9} l9 -9 M${x+6} ${y+12} l9 -9"/><text x="${x+rw/2}" y="${y-2>9?y-2:y+rh+11}" text-anchor="middle">${w}</text><text x="${x+rw+4}" y="${y+rh/2+4}">${h}</text><text x="${W-4}" y="${H/2+4}" text-anchor="end">L=${r.L}</text></svg>`}
 if(r.shape==='tie'){return `<svg class="s" viewBox="0 0 ${W} ${H}"><path d="M78 34 h-16 a10 10 0 0 1 0 -20 h86 a10 10 0 0 1 0 20 h-16"/><text x="105" y="56" text-anchor="middle">L=${r.L} · ${s[0]}</text></svg>`}
 return poly(r.segs,r.ang||defAng(r.segs),W,H)}
function defAng(s){if(s.length<2)return [];return s.slice(1).map(()=>90)}
function poly(s,ang,W,H,lt){const main=s.indexOf(Math.max(...s));let h=0;for(let k=0;k<main;k++)h-=ang[k];
 const P=[[0,0]];let x=0,y=0;s.forEach((v,k)=>{if(k)h+=ang[k-1];const t=h*Math.PI/180;x+=v*Math.cos(t);y-=v*Math.sin(t);P.push([x,y])});
 const xs=P.map(p=>p[0]),ys=P.map(p=>p[1]),bw=Math.max(...xs)-Math.min(...xs)||1,bh=Math.max(...ys)-Math.min(...ys)||1;
 const pad=16,k=Math.min((W-2*pad-20)/bw,(H-2*pad)/bh),ox=(W-bw*k)/2-Math.min(...xs)*k,oy=(H-bh*k)/2-Math.min(...ys)*k;
 const Q=P.map(p=>[ox+p[0]*k,oy+p[1]*k]);
 let t='';for(let i=0;i<s.length;i++){const a=Q[i],b=Q[i+1],mxp=(a[0]+b[0])/2,myp=(a[1]+b[1])/2,dx=b[0]-a[0],dy=b[1]-a[1],L=Math.hypot(dx,dy)||1,nx=-dy/L*11,ny=dx/L*11;
  const cx=W/2,cy=H/2,sg=((mxp+nx-cx)**2+(myp+ny-cy)**2)>((mxp-nx-cx)**2+(myp-ny-cy)**2)?1:-1;
  t+=`<text x="${(mxp+sg*nx).toFixed(1)}" y="${(myp+sg*ny+4).toFixed(1)}" text-anchor="middle">${lt?String.fromCharCode(65+i)+' · ':''}${s[i]}</text>`}
 return `<svg class="s" viewBox="0 0 ${W} ${H}"><path d="M${Q.map(p=>p[0].toFixed(1)+' '+p[1].toFixed(1)).join(' L')}"/>${t}</svg>`}
const cc=c=>c>=90?'h':c>=75?'m':'l';
function list(){const e=fel.value,d=fd.value,k=fk.value,cv=fc.value,c=+cv||0,s=q.value.trim();
 return R.filter(r=>(!e||r.el===e)&&(!d||r.d==d)&&(!k||r.kind===k)&&(!c||r.cert<c)&&(cv!=='nc'||!CK[r.fig])&&(cv!=='ck'||CK[r.fig])&&(!s||(r.fig+' '+r.loc+' '+r.why+' '+r.el+' '+EL[r.el].name).includes(s)))}
function draw(){top();if(typeof report==='function'&&document.getElementById('h_waste'))report();const L=list();let h='',cur=null,sub=0;
 const close=()=>{if(cur!==null)h+=`<tr class="t"><td colspan="8">סה"כ ${esc(cur)}</td><td class="n">${f1(sub)}</td><td colspan="2">${t2(sub)} טון</td></tr>`};
 L.forEach(r=>{if(r.el!==cur){close();cur=r.el;sub=0;h+=`<tr class="g"><td colspan="11">${esc(r.el)} · ${esc(EL[r.el].name)}</td></tr>`}sub+=r.kg;
  h+=`<tr id="r${r.fig}"${CK[r.fig]?' class="ok"':''}><td class="ck"><input type="checkbox" class="cb" data-f="${r.fig}" aria-label="נבדק פיגורה ${r.fig}"${CK[r.fig]?' checked':''}></td><td class="fig"><button type="button" data-f="${r.fig}" title="הצג בתוכנית">${r.fig}</button></td><td><button type="button" class="see" data-f="${r.fig}" aria-label="ראה פיגורה ${r.fig} בתכנית" title="ראה בתכנית">ראה בתכנית</button></td><td class="sh"><button type="button" class="ed" data-e="${r.fig}" title="ערוך צורה">${(r.ed||ORIG[r.fig].added)?shape(r):`<img src="${D.SH[D.FS[r.fig]]}" width="200" height="60" alt="צורת פיגורה ${r.fig}" loading="lazy">`}<span class="pen">${ORIG[r.fig].added?"נוסף · ":r.ed?"נערך · ":""}ערוך</span></button></td><td class="n"><select class="dsel" data-f="${r.fig}" aria-label="קוטר פיגורה ${r.fig}">${[8,10,12,14,16,18,20,22,25,28,32,36,40].map(d=>`<option value="${d}"${d===r.d?' selected':''}>Ø${d}</option>`).join('')}</select></td><td class="n"><input type="number" class="nin" data-f="${r.fig}" value="${r.n}" min="0" max="9999" step="1" inputmode="numeric" aria-label="כמות פיגורה ${r.fig}"></td><td class="n">${r.L}</td><td class="n">${(r.L/100*kgm(r.d)).toFixed(2)}</td><td class="n"><b>${f1(r.kg)}</b></td><td class="loc">${esc(r.kind)} · ${esc(r.loc)}</td><td><span class="c ${cc(r.cert)}">${r.cert}%</span>${r.cert<85&&r.why?`<span class="why">${esc(r.why)}</span>`:''}</td></tr>`});
 close();document.getElementById('tb').innerHTML=h||'<tr><td colspan="11">אין שורות שמתאימות לסינון</td></tr>';
 const T=L.reduce((a,r)=>a+r.kg,0);document.getElementById('tf').innerHTML=`<tr><td colspan="8">סה"כ ${L.length===R.length?'הזמנה':'בסינון'} (${L.length} שורות)</td><td class="n">${f1(T)}</td><td colspan="2">${(T/1000).toFixed(2)} טון</td></tr>`;
 const bd={};L.forEach(r=>{bd[r.d]=bd[r.d]||[0,0];bd[r.d][0]+=r.kg;bd[r.d][1]+=r.n*r.L/100});
 document.getElementById('dia').innerHTML=Object.keys(bd).sort((a,b)=>a-b).map(d=>`<div><b>Ø${d}</b>${t2(bd[d][0])} טון<span> · ${Math.round(bd[d][1]).toLocaleString('he-IL')} מ'</span></div>`).join('');
 drawBars();drawPlan()}
[fel,fd,fk,fc].forEach(x=>x.addEventListener('change',()=>{sel=fel.value;draw()}));q.addEventListener('input',draw);
document.getElementById('bars').addEventListener('click',ev=>{const b=ev.target.closest('.bar');if(!b)return;sel=sel===b.dataset.e?'':b.dataset.e;fel.value=sel;draw();document.getElementById('tb').scrollIntoView({behavior:matchMedia('(prefers-reduced-motion: reduce)').matches?'auto':'smooth'})});
document.getElementById('copy').addEventListener('click',()=>{const L=list();const txt=['פיגורה\tאלמנט\tסוג\tקוטר\tכמות\tאורך\tצורה\tק"ג\tמיקום\tודאות'].concat(L.map(r=>[r.fig,r.el,r.kind,r.d,r.n,r.L,r.shape==='stirrup'?r.segs.join('x'):r.segs.join('-'),r.kg,r.loc+(r.ed?' (צורה נערכה)':''),r.cert+'%'].join('\t'))).join('\n');
 navigator.clipboard.writeText(txt).then(()=>{document.getElementById('msg').textContent='הועתק. אפשר להדביק באקסל.'}).catch(()=>{document.getElementById('msg').textContent='ההעתקה נחסמה בדפדפן הזה. הקובץ ב-Excel נמצא בתיקיית הפרויקט.'})});
const ps=document.getElementById('ps'),pw=document.getElementById('pw'),pi=document.getElementById('pi'),info=document.getElementById('info');
let zoom=1,onlyC=false,curF=null;
let BY=Object.fromEntries(R.map(r=>[r.fig,r]));
const mkRows=R.filter(r=>r.cid&&D.CB[r.cid]);
function elBox(e){const b=R.filter(r=>r.el===e&&r.cid&&D.CB[r.cid]).map(r=>D.CB[r.cid]);if(!b.length)return null;return [Math.min(...b.map(q=>q[0]))-20,Math.min(...b.map(q=>q[1]))-20,Math.max(...b.map(q=>q[2]))+20,Math.max(...b.map(q=>q[3]))+20]}
function drawPlan(){let h='';const eb=sel?elBox(sel):null;
 if(eb)h+=`<rect class="eb" x="${eb[0]}" y="${eb[1]}" width="${eb[2]-eb[0]}" height="${eb[3]-eb[1]}"/>`;
 mkRows.forEach(r=>{const [x0,y0,x1,y1]=D.CB[r.cid];const dim=(sel&&r.el!==sel)||(onlyC&&r.cert>=85);
  const vt=(y1-y0)>(x1-x0);const cx=vt?x0+(x1-x0)/2:x0-17,cy=vt?y0-17:y0+(y1-y0)/2;
  h+=`<g class="mk ${r.cert>=90?'':cc(r.cert)}${dim?' dim':''}${curF===r.fig?' on':''}" data-f="${r.fig}"><rect x="${x0-3}" y="${y0-3}" width="${x1-x0+6}" height="${y1-y0+6}" rx="2"/><line class="lk" x1="${vt?cx:x0-3}" y1="${vt?y0-3:cy}" x2="${vt?cx:cx+9}" y2="${vt?cy+9:cy}"/><circle cx="${cx}" cy="${cy}" r="10"/><text x="${cx}" y="${cy+4}" text-anchor="middle">${r.fig}</text></g>`});
 ps.innerHTML=h;document.getElementById('pel').textContent=sel?('מסומן: '+sel+' · '+EL[sel].name):''}
function setZoom(z){const c=[pw.scrollLeft+pw.clientWidth/2,pw.scrollTop+pw.clientHeight/2],w0=pi.offsetWidth||1;zoom=Math.max(1,Math.min(6,z));pi.style.width=(zoom*100)+'%';const k=pi.offsetWidth/w0;pw.scrollLeft=c[0]*k-pw.clientWidth/2;pw.scrollTop=c[1]*k-pw.clientHeight/2}
function focusPt(x,y){if(zoom<2.5){zoom=2.5;pi.style.width='250%'}const s=pi.offsetWidth/1980;pw.scrollLeft=Math.max(0,x*s-pw.clientWidth/2);pw.scrollTop=Math.max(0,y*s-pw.clientHeight/2);
 const old=ps.querySelector('.ping');if(old)old.remove();const c=document.createElementNS('http://www.w3.org/2000/svg','circle');c.setAttribute('class','ping');c.setAttribute('cx',x);c.setAttribute('cy',y);c.setAttribute('r',40);ps.appendChild(c);setTimeout(()=>c.remove(),2600)}
function secHtml(f){const v=D.SEC[f];if(!v)return'';const r=BY[f],n=v[0],hb=v.length>1;
 return `<figure class="sec"><div class="si" title="לחיצה מגדילה"><img src="sec/S${n}.jpg" alt="חתך 101-${n}" loading="lazy">${hb?`<span class="sb" style="left:${v[1]*100}%;top:${v[2]*100}%;width:${v[3]*100}%;height:${v[4]*100}%"></span>`:''}</div><figcaption>חתך 101-${n}${hb?' · המוט מסומן באדום':' · לא מצאתי את הכיתוב בחתך, זה החתך של הקורה'}</figcaption></figure>`}
document.addEventListener('click',ev=>{const s=ev.target.closest('.sec .si');if(s)s.parentElement.classList.toggle('big')});
function showInfo(f){const r=BY[f];curF=f;
 const sibs=R.filter(q=>q.el===r.el);const kg=sibs.reduce((a,q)=>a+q.kg,0);
 info.hidden=false;info.innerHTML=`<img src="${D.SH[D.FS[f]]}" alt=""><div><b class="big">פיגורה ${f} · ${r.n} × Ø${r.d} · L=${r.L}</b><div>${esc(r.kind)} · ${esc(r.loc)} · ${f1(r.kg)} ק"ג · <span class="c ${cc(r.cert)}">${r.cert}%</span></div><div class="hint" style="margin:0">${esc(r.el)} · ${esc(EL[r.el].name)} · ${sibs.length} פיגורות, ${t2(kg)} טון</div>${r.cert<85&&r.why?`<div class="why">${esc(r.why)}</div>`:''}</div><div class="acts"><button type="button" class="b" data-row="${f}">הצג בטבלה</button><button type="button" class="b" data-sel="${esc(r.el)}">סמן את כל ${esc(r.el)}</button></div>${secHtml(f)}`;
 drawPlan()}
function pick(f,scrollPlan){const r=BY[f];if(!r)return;showInfo(f);
 if(scrollPlan){let b=r.cid&&D.CB[r.cid]?D.CB[r.cid]:elBox(r.el);if(sel!==r.el){sel=r.el;drawPlan()}else if(r.cid)drawPlan()
  if(!isSplit())document.querySelector('.plan').scrollIntoView({behavior:'auto',block:'start'});if(b){focusPt((b[0]+b[2])/2,(b[1]+b[3])/2)}}}
const isSplit=()=>matchMedia('(min-width:1280px)').matches&&!document.body.classList.contains('nosplit');
if(lsg(SK+'-nosplit'))document.body.classList.add('nosplit');
document.getElementById('spl').onclick=()=>{const on=document.body.classList.toggle('nosplit');lss(SK+'-nosplit',on?1:0)};
ps.addEventListener('click',ev=>{const g=ev.target.closest('.mk');if(g)pick(+g.dataset.f,false)});
info.addEventListener('click',ev=>{const a=ev.target.closest('[data-row]'),b=ev.target.closest('[data-sel]');
 if(a){const f=+a.dataset.row;if(list().every(r=>r.fig!==f)){fel.value='';fd.value='';fk.value='';fc.value='';q.value='';sel=''}draw();const tr=document.getElementById('r'+f);if(tr){tr.classList.add('flash');tr.scrollIntoView({block:'center'});setTimeout(()=>tr.classList.remove('flash'),2500)}}
 if(b){sel=b.dataset.sel;fel.value=sel;draw();const e=elBox(sel);if(e)focusPt((e[0]+e[2])/2,(e[1]+e[3])/2)}});
document.getElementById('tb').addEventListener('click',ev=>{const b=ev.target.closest('td.fig button');if(b)pick(+b.dataset.f,true)});
document.getElementById('zi').onclick=()=>setZoom(zoom*1.5);document.getElementById('zo').onclick=()=>setZoom(zoom/1.5);document.getElementById('zf').onclick=()=>setZoom(1);
document.getElementById('onlyc').onclick=ev=>{onlyC=!onlyC;ev.currentTarget.classList.toggle('on',onlyC);drawPlan()};

const mod=document.getElementById('mod'),mf=document.getElementById('mf'),pv=document.getElementById('pv'),mtot=document.getElementById('mtot');
const DIAS=[8,10,12,14,16,18,20,22,25,28,32,36,40];let E=null;
function eL(){if(E.shape==='stirrup')return 2*(E.segs[0]+E.segs[1])+30;if(E.shape==='tie')return E.segs[0]+13;return E.segs.reduce((a,b)=>a+b,0)}
function renderE(){const L=eL();
 pv.innerHTML=(E.shape==='stirrup'||E.shape==='tie')?shape({segs:E.segs,shape:E.shape,L}).replace('class="s"','width="600" height="183"'):poly(E.segs,E.ang,600,230,1).replace('class="s"','');
 const u=L/100*kgm(E.d);
 mtot.innerHTML=`<div>יחידה: <span>${L}</span> ס"מ · ${u.toFixed(2)} ק"ג</div><div>סה"כ: ${E.n} יח' · ${Math.round(E.n*L/100)} מ' · <span>${f1(Math.round(E.n*u*10)/10)}</span> ק"ג</div>${E.orig&&L!==E.orig?`<div class="hint" style="margin:0">בתוכנית: L=${E.orig}</div>`:''}`}
function formE(){let h=`<div class="fg"><label>כינוי / מיקום<input id="e_loc" value="${esc(E.loc)}"></label><label>קוטר (מ"מ)<select id="e_d">${DIAS.map(d=>`<option${d===E.d?' selected':''}>${d}</option>`).join('')}</select></label><label>כמות (יח')<input id="e_n" type="number" inputmode="numeric" min="1" value="${E.n}"></label>${E.isNew?`<label>אלמנט<select id="e_el">${D.elems.map(e=>`<option value="${esc(e.code)}"${e.code===E.el?' selected':''}>${esc(e.code)}</option>`).join('')}</select></label><label>צורה<select id="e_sh"><option value="bar"${E.shape==='bar'?' selected':''}>מוט (מקטעים)</option><option value="stirrup"${E.shape==='stirrup'?' selected':''}>חישוק סגור</option><option value="tie"${E.shape==='tie'?' selected':''}>קלמרה / סיכה</option></select></label>`:''}</div>`;
 if(E.shape==='stirrup')h+=`<div class="sg"><b>רוחב</b><input type="number" inputmode="numeric" min="1" data-i="0" value="${E.segs[0]}"><span>ס"מ</span><span></span></div><div class="sg"><b>גובה</b><input type="number" inputmode="numeric" min="1" data-i="1" value="${E.segs[1]}"><span>L = 2×(רוחב+גובה)+30</span><span></span></div>`;
 else if(E.shape==='tie')h+=`<div class="sg"><b>אורך</b><input type="number" inputmode="numeric" min="1" data-i="0" value="${E.segs[0]}"><span>L = אורך + 13</span><span></span></div>`;
 else h+=`<div class="sg hd"><b></b><span>אורך (ס"מ)</span><span>זווית אחרי המקטע</span><span></span></div>`+E.segs.map((v,i)=>`<div class="sg"><b>${String.fromCharCode(65+i)}</b><input type="number" inputmode="numeric" min="1" data-i="${i}" value="${v}" aria-label="אורך ${String.fromCharCode(65+i)}">${i<E.segs.length-1?`<span class="an"><input type="number" inputmode="numeric" min="-180" max="180" step="5" data-a="${i}" value="${E.ang[i]}" aria-label="זווית אחרי ${String.fromCharCode(65+i)}"><button type="button" data-f="${i}" title="הפוך כיוון" aria-label="הפוך כיוון">⇄</button></span>`:'<span></span>'}${E.segs.length>1?`<button type="button" data-x="${i}" aria-label="מחק מקטע ${String.fromCharCode(65+i)}">✕</button>`:'<span></span>'}</div>`).join('')+`<div class="row"><button type="button" id="addS">+ מקטע בסוף</button><button type="button" id="addS0">+ מקטע בהתחלה</button></div>`;
 mf.innerHTML=h;renderE()}
function openE(f){const r=BY[f],o=ORIG[f];E={fig:f,isNew:false,added:!!o.added,el:r.el,shape:r.shape==='u'?'bar':r.shape,segs:r.segs.slice(),ang:(r.ang||(r.shape==='u'?[90,90]:defAng(r.segs))).slice(),n:r.n,d:r.d,loc:r.loc,orig:o.added?0:o.L};
 document.getElementById('mt').textContent=`עריכת פיגורה ${f}`;document.getElementById('msub').textContent=`${r.el} · ${EL[r.el].name} · ${r.kind}`;
 document.getElementById('msave').textContent='שמור';document.getElementById('mreset').hidden=E.added;document.getElementById('mdel').hidden=!E.added;
 formE();mod.hidden=false;mf.querySelector('input')?.focus()}
function newE(){const f=Math.max(...R.map(r=>r.fig))+1;E={fig:f,isNew:true,added:true,el:sel||D.elems[0].code,shape:'bar',segs:[100,300,15],ang:[90,90],n:1,d:12,loc:'',orig:0};
 document.getElementById('mt').textContent=`פיגורה חדשה ${f}`;document.getElementById('msub').textContent='תוסיף את הפיגורה לאלמנט שבחרת';
 document.getElementById('msave').textContent='הוסף';document.getElementById('mreset').hidden=true;document.getElementById('mdel').hidden=true;
 formE();mod.hidden=false;mf.querySelector('input')?.focus()}
mf.addEventListener('input',ev=>{const t=ev.target;
 if(t.dataset.i!=null){E.segs[+t.dataset.i]=Math.max(1,Math.round(+t.value||0));renderE()}
 if(t.dataset.a!=null){E.ang[+t.dataset.a]=Math.max(-180,Math.min(180,+t.value||0));renderE()}
 if(t.id==='e_n'){E.n=Math.max(1,Math.round(+t.value||1));renderE()}
 if(t.id==='e_loc')E.loc=t.value});
mf.addEventListener('change',ev=>{const t=ev.target;
 if(t.id==='e_d'){E.d=+t.value;renderE()}
 if(t.id==='e_el')E.el=t.value;
 if(t.id==='e_sh'){E.shape=t.value;E.segs=t.value==='stirrup'?[14,104]:t.value==='tie'?[14]:[100,300,15];E.ang=t.value==='bar'?[90,90]:[];formE()}});
mf.addEventListener('click',ev=>{const t=ev.target.closest('button');if(!t)return;
 if(t.dataset.x!=null){const i=+t.dataset.x;E.segs.splice(i,1);E.ang.splice(Math.min(i,E.ang.length-1),1);formE()}
 if(t.dataset.f!=null){const i=+t.dataset.f;E.ang[i]=-E.ang[i];formE()}
 if(t.id==='addS'){E.segs.push(25);E.ang.push(90);formE()}
 if(t.id==='addS0'){E.segs.unshift(25);E.ang.unshift(90);formE()}});
function closeE(){mod.hidden=true;E=null}
document.getElementById('mcancel').onclick=closeE;
mod.addEventListener('click',ev=>{if(ev.target===mod)closeE()});
addEventListener('keydown',ev=>{if(ev.key==='Escape'&&!mod.hidden)closeE()});
function flash(f){const tr=document.getElementById('r'+f);if(tr){tr.classList.add('flash');tr.scrollIntoView({block:'center'});setTimeout(()=>tr.classList.remove('flash'),2000)}}
document.getElementById('msave').onclick=()=>{const L=eL(),f=E.fig;
 if(E.added){const row={fig:f,el:E.el,kind:'נוסף',n:E.n,d:E.d,L,segs:E.segs.slice(),ang:E.ang.slice(),shape:E.shape,loc:E.loc||'נוסף ידנית',cert:100,why:'',kg:0,cid:null};
  row.kg=Math.round(row.n*L/100*kgm(row.d)*10)/10;
  const i=ADD.findIndex(a=>a.fig===f);if(i>=0){ADD[i]=row;const j=R.findIndex(r=>r.fig===f);R[j]=row}else{ADD.push(row);R.push(row)}
  ORIG[f]={L,segs:row.segs.slice(),shape:row.shape,kg:row.kg,n:row.n,d:row.d,loc:row.loc,added:1};lss(SK+'-add',ADD);
  R.sort((a,b)=>D.elems.findIndex(e=>e.code===a.el)-D.elems.findIndex(e=>e.code===b.el)||a.fig-b.fig);BY=Object.fromEntries(R.map(r=>[r.fig,r]))}
 else{ED[f]={segs:E.segs.slice(),ang:E.ang.slice(),shape:E.shape,L,n:E.n,d:E.d,loc:E.loc};lss(SK,ED);applyEd(BY[f])}
 closeE();fel.value='';fd.value='';fk.value='';fc.value='';q.value='';draw();flash(f)};
document.getElementById('mreset').onclick=()=>{const f=E.fig;delete ED[f];lss(SK,ED);applyEd(BY[f]);closeE();draw();flash(f)};
document.getElementById('mdel').onclick=()=>{const f=E.fig;ADD=ADD.filter(a=>a.fig!==f);lss(SK+'-add',ADD);const j=R.findIndex(r=>r.fig===f);if(j>=0)R.splice(j,1);delete ORIG[f];BY=Object.fromEntries(R.map(r=>[r.fig,r]));closeE();draw()};
document.getElementById('addfig').onclick=newE;
document.getElementById('tb').addEventListener('click',ev=>{const b=ev.target.closest('button.ed');if(b)openE(+b.dataset.e)});
document.getElementById('copyed').addEventListener('click',()=>{const L=R.filter(r=>r.ed||ORIG[r.fig].added);const m=document.getElementById('msg');
 if(!L.length){m.textContent='עוד לא ערכת או הוספת פיגורה.';return}
 const txt='שינויים בהזמנת ברזל:\n'+L.map(r=>`${ORIG[r.fig].added?'חדשה':'נערכה'} פיגורה ${r.fig} (${r.el}, ${esc(r.loc)}): ${r.n}×Ø${r.d}, ${r.shape==='stirrup'?'חישוק '+r.segs.join('×'):r.shape==='tie'?'קלמרה '+r.segs[0]:'מקטעים '+r.segs.map((v,i)=>String.fromCharCode(65+i)+'='+v).join(' ')+(r.ang&&r.ang.length?' · זוויות '+r.ang.join('/'):'')}, L=${r.L}${ORIG[r.fig].added?'':' במקום '+ORIG[r.fig].L}`).join('\n');
 navigator.clipboard.writeText(txt).then(()=>{m.textContent=`הועתקו ${L.length} שינויים. אפשר להדביק לי בצ'אט.`}).catch(()=>{m.textContent='ההעתקה נחסמה בדפדפן הזה.'})});
// ---- order header
const HF=['h_no','h_date','h_cust','h_ph','h_mail','h_addr','h_by','h_byph','h_del','h_site','h_mgr','h_con','h_name','h_sname','h_notes','h_waste'];
const HV=lsg(SK+'-hdr')||{};HF.forEach(i=>{const e=document.getElementById(i);if(e&&HV[i]!=null)e.value=HV[i]});
if(!document.getElementById('h_date').value)document.getElementById('h_date').value=new Date(Date.now()-new Date().getTimezoneOffset()*6e4).toISOString().slice(0,10);
document.getElementById('hdr').addEventListener('input',()=>{HF.forEach(i=>{const e=document.getElementById(i);if(e)HV[i]=e.value});lss(SK+'-hdr',HV);report()});
// ---- report
function report(){const T=R.reduce((a,r)=>a+r.kg,0),U=R.reduce((a,r)=>a+r.n,0),w=Math.max(0,+document.getElementById('h_waste').value||0);
 const bend=R.filter(r=>r.shape!=='bar'||r.segs.length>1).reduce((a,r)=>a+r.kg,0);
 const bd={};R.forEach(r=>{bd[r.d]=bd[r.d]||[0,0];bd[r.d][0]+=r.n*r.L/100;bd[r.d][1]+=r.kg});
 const ds=Object.keys(bd).sort((a,b)=>a-b);
 document.getElementById('rdia').innerHTML=ds.map(d=>`<tr><th>Ø${d}</th><td class="n">${Math.round(bd[d][0]).toLocaleString('he-IL')}</td><td class="n">${f1(bd[d][1])}</td></tr>`).join('')+`<tr class="t"><th>סה"כ</th><td class="n">${Math.round(ds.reduce((a,d)=>a+bd[d][0],0)).toLocaleString('he-IL')}</td><td class="n">${f1(T)}</td></tr>`;
 document.getElementById('rproc').innerHTML=`<tr><th>חיתוך (ק"ג)</th><td class="n">${f1(T)}</td></tr><tr><th>כיפוף (ק"ג)</th><td class="n">${f1(bend)}</td></tr><tr><th>יחידות</th><td class="n">${U.toLocaleString('he-IL')}</td></tr><tr><th>פחת ${w}% (טון)</th><td class="n">${(T*w/100/1000).toFixed(3)}</td></tr><tr class="t"><th>סה"כ כולל פחת (טון)</th><td class="n">${(T*(1+w/100)/1000).toFixed(3)}</td></tr>`;
 document.getElementById('rord').innerHTML=`<tr><th>מוטות</th><td class="n">${U.toLocaleString('he-IL')}</td><td class="n">${(T/1000).toFixed(2)}</td></tr><tr class="t"><th>סה"כ</th><td class="n">${U.toLocaleString('he-IL')}</td><td class="n">${(T/1000).toFixed(2)}</td></tr>`;
 const g=i=>document.getElementById(i).value;
 document.getElementById('rhead').textContent=[g('h_name'),g('h_no')&&('הזמנה '+g('h_no')),g('h_del')&&('אספקה '+g('h_del').split('-').reverse().join('/'))].filter(Boolean).join(' · ')}
document.getElementById('repv').onclick=ev=>{const on=document.body.classList.toggle('rep');ev.currentTarget.textContent=on?'חזרה לעריכה':'תצוגת דוח';ev.currentTarget.classList.toggle('on',on);if(on)document.getElementById('hdr').scrollIntoView()};
document.getElementById('repc').onclick=()=>{const g=i=>document.getElementById(i).value,lb={h_no:'מספר הזמנה',h_date:'תאריך',h_cust:'לקוח',h_ph:'טלפון משרד',h_mail:'דואר אלקטרוני',h_addr:'כתובת',h_by:'יוצר ההזמנה',h_byph:'טלפון',h_del:'תאריך אספקה נדרש',h_site:'כתובת האתר',h_mgr:'מנהל עבודה',h_con:'איש קשר בשטח',h_name:'שם ההזמנה',h_sname:'שם האתר',h_notes:'הערות הגעה'};
 const head=Object.entries(lb).filter(([i])=>g(i)).map(([i,l])=>`${l}: ${g(i)}`).join('\n');
 const rows=['מספר\tשרטוט\tכינוי\tקוטר\tאורך\tכמות\tק"ג יחידה\tק"ג סה"כ'].concat(R.map(r=>[r.fig,r.shape==='stirrup'?'חישוק '+r.segs.join('×'):r.shape==='tie'?'קלמרה '+r.segs[0]:r.segs.join('-'),r.el+' · '+r.loc,r.d,r.L,r.n,(r.L/100*kgm(r.d)).toFixed(2),r.kg.toFixed(1)].join('\t')));
 const T=R.reduce((a,r)=>a+r.kg,0),w=+g('h_waste')||0;
 const txt=head+'\n\n'+rows.join('\n')+`\n\nסה"כ: ${R.reduce((a,r)=>a+r.n,0)} יח', ${(T/1000).toFixed(3)} טון. פחת ${w}%: ${(T*w/100000).toFixed(3)} טון. סה"כ כולל פחת: ${(T*(1+w/100)/1000).toFixed(3)} טון.`;
 navigator.clipboard.writeText(txt).then(()=>{document.getElementById('rmsg').textContent='הדוח הועתק. אפשר להדביק באקסל או במייל.'}).catch(()=>{document.getElementById('rmsg').textContent='ההעתקה נחסמה בדפדפן הזה.'})};

document.getElementById('tb').addEventListener('change',ev=>{const t=ev.target.closest('select.dsel');if(!t)return;const f=+t.dataset.f,r=BY[f],d=+t.value;
 if(ORIG[f].added){r.d=d;r.kg=Math.round(r.n*r.L/100*kgm(d)*10)/10;const a=ADD.find(x=>x.fig===f);if(a){a.d=d;a.kg=r.kg}lss(SK+'-add',ADD)}
 else{const e=ED[f]||{segs:r.segs.slice(),ang:r.ang?r.ang.slice():null,shape:r.shape,L:r.L,n:r.n,d:r.d,loc:r.loc};e.d=d;ED[f]=e;lss(SK,ED);applyEd(r)}
 draw();flash(f)});

document.getElementById('tb').addEventListener('change',ev=>{const t=ev.target.closest('input.nin');if(!t)return;const f=+t.dataset.f,r=BY[f];let n=Math.round(+t.value);
 if(!isFinite(n)||n<0){t.value=r.n;return}
 if(ORIG[f].added){r.n=n;r.kg=Math.round(n*r.L/100*kgm(r.d)*10)/10;const a=ADD.find(x=>x.fig===f);if(a){a.n=n;a.kg=r.kg}lss(SK+'-add',ADD)}
 else{const e=ED[f]||{segs:r.segs.slice(),ang:r.ang?r.ang.slice():null,shape:r.shape,L:r.L,n:r.n,d:r.d,loc:r.loc};e.n=n;ED[f]=e;lss(SK,ED);applyEd(r)}
 draw();flash(f)});
document.getElementById('tb').addEventListener('keydown',ev=>{if(ev.key==='Enter'&&ev.target.closest('input.nin'))ev.target.blur()});
document.getElementById('tb').addEventListener('change',ev=>{const t=ev.target.closest('input.cb');if(!t)return;const f=+t.dataset.f;
 if(t.checked)CK[f]=1;else delete CK[f];lss(SK+'-chk',CK);t.closest('tr').classList.toggle('ok',t.checked);top();if(typeof gHint==='function')gHint()});
document.getElementById('tb').addEventListener('click',ev=>{const b=ev.target.closest('button.see');if(b)pick(+b.dataset.f,true)});

// ---- company logo
let LOGO=lsg(SK+'-logo');
function showLogo(){const i=document.getElementById('logoI');i.hidden=!LOGO;if(LOGO)i.src=LOGO;document.getElementById('logoT').hidden=!!LOGO;document.getElementById('logoX').hidden=!LOGO}
document.getElementById('logoF').addEventListener('change',ev=>{const f=ev.target.files[0];if(!f)return;const rd=new FileReader();
 rd.onload=()=>{const im=new Image();im.onload=()=>{const k=Math.min(1,320/im.width,120/im.height),c=document.createElement('canvas');c.width=Math.max(1,Math.round(im.width*k));c.height=Math.max(1,Math.round(im.height*k));c.getContext('2d').drawImage(im,0,0,c.width,c.height);LOGO=c.toDataURL('image/png');lss(SK+'-logo',LOGO);showLogo()};im.src=rd.result};rd.readAsDataURL(f);ev.target.value=''});
document.getElementById('logoX').onclick=()=>{LOGO=null;try{localStorage.removeItem(SK+'-logo')}catch(e){}showLogo()};
showLogo();

// ---- PDF report
let DL=null;
(window.claude?.use?window.claude.use('downloads'):Promise.resolve(null)).then(x=>{DL=x;if(!x){document.getElementById('pdfmsg').textContent='הפקת PDF זמינה כשהדף פתוח בתוך Claude. בינתיים אפשר להשתמש ב"העתק דוח".'}}).catch(()=>{});
const loadJs=src=>new Promise((ok,no)=>{if(document.querySelector(`script[data-s="${src}"]`))return ok();const e=document.createElement('script');e.src=src;e.dataset.s=src;e.onload=ok;e.onerror=no;document.head.appendChild(e)});
function pdfPages(){const g=i=>esc(document.getElementById(i).value||''),dt=v=>v?v.split('-').reverse().join('/'):'';
 const T=R.reduce((a,r)=>a+r.kg,0),U=R.reduce((a,r)=>a+r.n,0),w=+document.getElementById('h_waste').value||0;
 const lb=[['h_no','מספר הזמנה'],['h_date','תאריך',1],['h_cust','לקוח'],['h_ph','טלפון משרד'],['h_mail','דואר אלקטרוני'],['h_addr','כתובת'],['h_by','יוצר ההזמנה'],['h_byph','טלפון'],['h_del','תאריך אספקה נדרש',1],['h_sname','שם האתר'],['h_site','כתובת האתר'],['h_mgr','מנהל עבודה'],['h_con','איש קשר בשטח'],['h_notes','הערות הגעה']];
 const hd=lb.filter(([i])=>document.getElementById(i).value).map(([i,l,d])=>`<div><span>${l}</span><b>${d?dt(document.getElementById(i).value):g(i)}</b></div>`).join('');
 const bd={};R.forEach(r=>{bd[r.d]=bd[r.d]||[0,0];bd[r.d][0]+=r.n*r.L/100;bd[r.d][1]+=r.kg});const ds=Object.keys(bd).sort((a,b)=>a-b);
 const bend=R.filter(r=>r.shape!=='bar'||r.segs.length>1).reduce((a,r)=>a+r.kg,0);
 const p1=`<h1>${g('h_name')||'הזמנת ברזל'}</h1><div class="mu">טיוטה מ-RebarOS. משקל לפי 0.00617·d² ק"ג למטר.</div><div class="hd">${hd}</div>
 <div style="display:flex;gap:30px;align-items:flex-end;margin:6px 0 4px"><div><div class="big">${(T/1000).toFixed(2)}</div><div class="mu">טון</div></div><div><div class="big">${U.toLocaleString('he-IL')}</div><div class="mu">יחידות</div></div><div><div class="big">${(T*(1+w/100)/1000).toFixed(2)}</div><div class="mu">טון כולל פחת ${w}%</div></div></div>
 <div class="sm"><div><h3>קטרים</h3><table><thead><tr><th>קוטר</th><th>מטר</th><th>ק"ג</th></tr></thead><tbody>${ds.map(d=>`<tr><td>Ø${d}</td><td class="n">${Math.round(bd[d][0]).toLocaleString('he-IL')}</td><td class="n">${f1(bd[d][1])}</td></tr>`).join('')}<tr class="t"><td>סה"כ</td><td class="n">${Math.round(ds.reduce((a,d)=>a+bd[d][0],0)).toLocaleString('he-IL')}</td><td class="n">${f1(T)}</td></tr></tbody></table></div>
 <div><h3>עיבוד ופחת</h3><table><tbody><tr><td>חיתוך (ק"ג)</td><td class="n">${f1(T)}</td></tr><tr><td>כיפוף (ק"ג)</td><td class="n">${f1(bend)}</td></tr><tr><td>יחידות</td><td class="n">${U.toLocaleString('he-IL')}</td></tr><tr><td>פחת ${w}% (טון)</td><td class="n">${(T*w/100000).toFixed(3)}</td></tr><tr class="t"><td>סה"כ כולל פחת (טון)</td><td class="n">${(T*(1+w/100)/1000).toFixed(3)}</td></tr></tbody></table></div>
 <div><h3>לפי אלמנט</h3><table><tbody>${D.elems.map(e=>{const k=R.filter(r=>r.el===e.code).reduce((a,r)=>a+r.kg,0);return k?`<tr><td>${esc(e.code)}</td><td class="n">${t2(k)}</td></tr>`:''}).join('')}</tbody></table></div></div>`;
 // rows paginated
 const items=[];let cur=null,sub=0;
 R.forEach(r=>{if(r.el!==cur){if(cur!==null)items.push({t:'t',el:cur,kg:sub});cur=r.el;sub=0;items.push({t:'g',el:r.el})}sub+=r.kg;items.push({t:'r',r})});if(cur!==null)items.push({t:'t',el:cur,kg:sub});
 const H={g:34,t:26,r:62},cap=1123-40-34-60-40;const pages=[];let pg=[],h=0;
 items.forEach(it=>{if(h+H[it.t]>cap||(it.t==='g'&&h+H.g+H.r>cap)){pages.push(pg);pg=[];h=0}pg.push(it);h+=H[it.t]});if(pg.length)pages.push(pg);
 const head='<thead><tr><th>מספר</th><th>שרטוט</th><th>כינוי</th><th>קוטר</th><th>אורך</th><th>כמות</th><th>ק"ג ליח\'</th><th>סה"כ ק"ג</th></tr></thead>';
 const rowH=it=>it.t==='g'?`<tr class="g"><td colspan="8">${esc(it.el)} · ${esc(EL[it.el].name)}</td></tr>`:it.t==='t'?`<tr class="t"><td colspan="7">סה"כ ${esc(it.el)}</td><td class="n">${f1(it.kg)}</td></tr>`:
  (r=>`<tr><td><b>${r.fig}</b></td><td>${(r.ed||ORIG[r.fig].added)?shape(r):`<img src="${D.SH[D.FS[r.fig]]}" alt="">`}</td><td>${esc(r.kind)} · ${esc(r.loc)}</td><td class="n">${r.d}</td><td class="n">${r.L}</td><td class="n">${r.n}</td><td class="n">${(r.L/100*kgm(r.d)).toFixed(2)}</td><td class="n"><b>${f1(r.kg)}</b></td></tr>`)(it.r);
 const all=[p1].concat(pages.map(p=>`<table>${head}<tbody>${p.map(rowH).join('')}</tbody></table>`));
 const N=all.length;return all.map((c,i)=>`<div class="pg">${LOGO?`<img class="lg" src="${LOGO}" alt="">`:''}${c}<div class="ft"><span>© 2026 צח אלדס · RebarOS</span><span>${g('h_name')||'הזמנת ברזל'}${g('h_no')?' · הזמנה '+g('h_no'):''}</span><span>עמוד ${i+1} מתוך ${N}</span></div></div>`)}
async function makePdf(){const m=document.getElementById('pdfmsg'),btns=[document.getElementById('pdfb'),document.getElementById('pdfb2')];
 if(!DL){m.textContent='הפקת PDF זמינה כשהדף פתוח בתוך Claude. בינתיים אפשר להשתמש ב"העתק דוח".';document.getElementById('rep').scrollIntoView();return}
 btns.forEach(b=>b.disabled=true);
 try{m.textContent='טוען...';await loadJs('html2canvas.min.js');await loadJs('jspdf.umd.min.js');
  const box=document.getElementById('pdfp'),P=pdfPages(),pdf=new window.jspdf.jsPDF({unit:'pt',format:'a4',compress:true});
  for(let i=0;i<P.length;i++){m.textContent=`מכין עמוד ${i+1} מתוך ${P.length}...`;box.innerHTML=P[i];
   const c=await window.html2canvas(box.firstElementChild,{scale:1.6,backgroundColor:'#ffffff',logging:false});
   if(i)pdf.addPage();pdf.addImage(c.toDataURL('image/jpeg',0.9),'JPEG',0,0,595.28,841.89)}
  box.innerHTML='';const no=(document.getElementById('h_no').value||'').replace(/[^\w\u0590-\u05FF.-]+/g,'-');
  m.textContent='הקובץ מוכן, מאשרים את השמירה...';
  const res=await DL.save({filename:`הזמנת-ברזל${no?'-'+no:''}.pdf`,data:pdf.output('blob')});
  m.textContent=res&&res.status==='delivered'?'הקובץ נמסר.':'הקובץ נשמר. אפשר לצרף אותו למייל.'}
 catch(e){const c=e&&e.code;m.textContent=c==='declined'?'השמירה בוטלה.':c==='rate_limited'?'יש כבר חלון שמירה פתוח. נסה שוב בעוד רגע.':c==='host_unavailable'?'האפליקציה הזו לא שומרת קבצים. פתח את הדף בדפדפן במחשב.':'לא הצלחתי להפיק את הקובץ. נסה שוב, או השתמש ב"העתק דוח".'}
 finally{btns.forEach(b=>b.disabled=false);document.getElementById('pdfp').innerHTML=''}}
function openPv(){const P=pdfPages(),w=document.getElementById('pvw'),sc=document.getElementById('pvs');const k=Math.min(1,(innerWidth-32)/794);
 sc.innerHTML=P.map(p=>`<div class="pvf" style="width:${Math.round(794*k)}px;height:${Math.round(1123*k)}px"><div class="pdfp pvin" style="transform:scale(${k})">${p}</div></div>`).join('');
 document.getElementById('pvt').textContent=`תצוגה מקדימה · ${P.length} עמודים`;w.hidden=false;document.body.style.overflow='hidden';sc.scrollTop=0;document.getElementById('pvd').focus()}
function closePv(){document.getElementById('pvw').hidden=true;document.getElementById('pvs').innerHTML='';document.body.style.overflow=''}

/* guided check */
const GD={q:[],i:0,done:0,fixed:new Set(),ed0:{}};const gd=document.getElementById('gd');
function gQueue(){return R.filter(r=>r.cert<85&&!CK[r.fig]).sort((a,b)=>a.cert-b.cert||a.fig-b.fig).map(r=>r.fig)}
function gHint(){const n=gQueue().length;document.getElementById('gsh').textContent=n?`${n} שורות מתחת ל-85% ודאות שעוד לא סומנו כנבדקו.`:'כל השורות לבדיקה סומנו כנבדקו.';document.getElementById('gst').disabled=!n}
function gStart(){GD.q=gQueue();GD.i=0;GD.done=0;GD.fixed=new Set();GD.ed0={};R.forEach(r=>GD.ed0[r.fig]=r.ed?JSON.stringify([r.n,r.L,r.d,r.segs]):'');if(!GD.q.length){gHint();return}gd.hidden=false;gGo()}
function gGo(){const f=GD.q[GD.i];if(f==null){gEnd();return}const r=BY[f];pick(f,true);flash(f);gRender()}
function gRender(){const f=GD.q[GD.i];if(f==null)return;const r=BY[f],N=GD.q.length,k=Math.round(GD.i/N*100);
 const sh=(r.ed||ORIG[f].added)?shape(r):`<img src="${D.SH[D.FS[f]]}" alt="צורת פיגורה ${f}">`;
 gd.innerHTML=`<div class="gh"><b>בדיקה מודרכת</b><span>${GD.i+1} מתוך ${N} · סומנו ${GD.done}</span><button type="button" class="b" data-g="x">סיים</button></div>
 <div class="gp"><i style="width:${k}%"></i></div>
 <div class="gb"><div>${sh}</div><div><div class="gf">פיגורה ${f} <span class="c ${cc(r.cert)}">${r.cert}%</span></div><div class="gm">${esc(r.el)} · ${esc(r.kind)} · Ø${r.d} · ${r.n} יח' · L=${r.L} · ${f1(r.kg)} ק"ג</div><div class="gm hint" style="margin:0">${esc(r.loc)}</div></div>
 ${r.why?`<div class="gw">${esc(r.why)}</div>`:''}${r.cid&&D.CB[r.cid]?'':secHtml(f)}</div>
 <div class="ga"><button type="button" class="b pri" data-g="ok">נבדק, הבא<kbd>רווח</kbd></button><button type="button" class="b" data-g="ed">ערוך<kbd>E</kbd></button><button type="button" class="b" data-g="nx">דלג<kbd>←</kbd></button><button type="button" class="b" data-g="pv"${GD.i?'':' disabled'}>הקודם<kbd>→</kbd></button></div>`}
function gEnd(){const fx=R.filter(r=>GD.q.includes(r.fig)&&(r.ed?JSON.stringify([r.n,r.L,r.d,r.segs]):'')!==GD.ed0[r.fig]).length,left=gQueue().length;
 gd.innerHTML=`<div class="gh"><b>הבדיקה הסתיימה</b><span></span><button type="button" class="b" data-g="x">סגור</button></div><div class="gm">סימנת ${GD.done} שורות כנבדקו ותיקנת ${fx}. ${left?`נשארו ${left} שורות שדילגת עליהן.`:'כל השורות לבדיקה סומנו.'}</div>${left?'<div class="ga"><button type="button" class="b pri" data-g="re">עבור על מה שדילגתי</button></div>':''}`;GD.i=GD.q.length}
function gAct(a){if(a==='x'){gd.hidden=true;gd.innerHTML='';gHint();return}if(a==='re'){gStart();return}
 const f=GD.q[GD.i];if(f==null)return;
 if(a==='ok'){CK[f]=1;lss(SK+'-chk',CK);GD.done++;draw();GD.i++;gGo()}
 else if(a==='nx'){GD.i++;gGo()}else if(a==='pv'&&GD.i>0){GD.i--;gGo()}else if(a==='ed')openE(f)}
gd.addEventListener('click',ev=>{const b=ev.target.closest('[data-g]');if(b&&!b.disabled)gAct(b.dataset.g)});
document.getElementById('gst').onclick=gStart;
addEventListener('keydown',ev=>{if(gd.hidden||!document.getElementById('mod').hidden||!document.getElementById('pvw').hidden)return;if(ev.target.closest('input,select,textarea,[contenteditable]'))return;
 const m={' ':'ok','e':'ed','E':'ed','ArrowLeft':'nx','ArrowRight':'pv','Escape':'x'}[ev.key];if(!m||GD.i>=GD.q.length&&m!=='x')return;ev.preventDefault();gAct(m)});
new MutationObserver(()=>{if(!gd.hidden&&document.getElementById('mod').hidden)gRender()}).observe(document.getElementById('mod'),{attributes:true,attributeFilter:['hidden']});
gHint();
document.getElementById('pdfb').onclick=openPv;document.getElementById('pdfb2').onclick=openPv;
document.getElementById('pvx').onclick=closePv;
document.getElementById('pvd').onclick=()=>{closePv();document.getElementById('rep').scrollIntoView({behavior:'auto'});makePdf()};
addEventListener('keydown',ev=>{if(ev.key==='Escape'&&!document.getElementById('pvw').hidden)closePv()});

draw();setZoom(1);
}
</script><script type="module">const h=self.claude?.hot,$=i=>document.getElementById(i),v=e=>/checkbox|radio/.test(e.type)?e.checked:e.value,was={},t={},L=new Promise(r=>addEventListener('DOMContentLoaded',r)).then(()=>document.querySelectorAll('input,textarea,select').forEach(e=>{if(/^[cr]|-o/.test(e.type)||!/[^a-z](file|select-m.*|pass(wd|words?|code|phrase|port)?|pwd|[a-z]*(secret|token)|(api|private)[\W_]*keys?|cc(n.*)?|(credit|debit)?card(n.*)?|cv[vc]|security[\W_]*(code|num.*)|ssn|iban|pin(code)?|t?otp|(account|routing)[\W_]*n(um(ber)?|o)|one-time)[^a-z]/i.test(['',e.type,e.id,e.name,e.autocomplete,e.ariaLabel,e.placeholder,e.labels?.[0]?.textContent,''].join().replace(/[A-Z]+/g,c=>' '+c)))was[e.id]=v(e)}));let n=0;for(const x of['keydown','pointerdown'])addEventListener(x,e=>e.isTrusted&&(n=0),true);addEventListener('input',e=>{t[e.target.id]=1;h?.snapshot(()=>({_:Object.keys(t).filter(i=>i in was&&$(i)).map(i=>[i,was[i],v($(i))]),n:n+1}))},true);h?.ready(async d=>{await L;if((n=d.n|0)<9)d._?.forEach(([i,a,b])=>{const e=$(i),c=e&&v(e);if(e&&was[i]===a&&c!==b)if(b===!!b)e.click();else if(e.value=b,e.value!==b)e.value=c;else for(const x of['input','change'])e.dispatchEvent(new Event(x,{bubbles:true}))})})</script></body></html>'''
open('work/order.html','w').write(html.replace('__DATA__',data))
print(len(html))
