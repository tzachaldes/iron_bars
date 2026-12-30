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
data=json.dumps(D,ensure_ascii=False)
html=r'''<!DOCTYPE html>
<html lang="he" dir="rtl"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>הזמנת ברזל</title>
<meta name="claude:search" content="Draft rebar order for beams read from a structural drawing, in the style of a supplier bar schedule: drawn bend shapes, diameter, quantity, length, weight, certainty per row, editable shapes and a full order report.">
<link rel="preconnect" href="https://fonts.googleapis.com"><link href="https://fonts.googleapis.com/css2?family=Frank+Ruhl+Libre:wght@500;700&family=Heebo:wght@400;500;700&display=swap" rel="stylesheet">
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
.plan{position:relative}.pw{overflow:auto;height:min(78vh,900px);border:1px solid var(--line);background:#fff;touch-action:pan-x pan-y}
.pi{position:relative;transform-origin:0 0}.pi img{display:block;width:100%;height:auto;user-select:none}
.pi svg{position:absolute;inset:0;width:100%;height:100%}
.mk rect{fill:rgba(46,111,142,.13);stroke:#2e6f8e;stroke-width:1.6;cursor:pointer}
.mk.m rect{fill:rgba(240,160,0,.16);stroke:#c98a00}.mk.l rect{fill:rgba(227,18,11,.14);stroke:#e3120b}
.mk text{font:700 11px Heebo,Arial;fill:#fff;pointer-events:none}.mk circle{fill:#2e6f8e;cursor:pointer}.mk.m circle{fill:#c98a00}.mk.l circle{fill:#e3120b}
.mk.dim{opacity:.18}.mk.on rect{stroke-width:3.5;fill:rgba(227,18,11,.28)}.mk.on circle{r:12}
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
</style></head><body>
<header class="w"><span class="tab">RebarOS · טיוטה לבדיקה</span>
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
<section class="w plan"><h2>על התוכנית</h2><p class="hint">כל מסגרת היא כיתוב של מוט בתוכנית, עם מספר הפיגורה שלו. לחיצה על מסגרת מציגה את המוט, ולחיצה על מספר פיגורה בטבלה מראה איפה הוא בתוכנית. כחול 90% ומעלה, כתום 75-89%, אדום מתחת ל-75%.</p>
<div class="pbar"><button type="button" id="zo" aria-label="הקטן">−</button><button type="button" id="zi" aria-label="הגדל">+</button><button type="button" id="zf">כל התוכנית</button><button type="button" id="onlyc">רק לבדיקה</button><span id="pel" class="hint" style="margin:0"></span></div>
<div class="pw" id="pw"><div class="pi" id="pi"><img src="plan.jpg" width="2574" height="3198" alt="תוכנית"><svg id="ps" viewBox="0 0 1980 2460" preserveAspectRatio="none"></svg></div></div>
<div class="info" id="info" hidden></div></section>
<div class="mod" id="mod" hidden><div class="box" role="dialog" aria-modal="true" aria-labelledby="mt"><h3 id="mt"></h3><p class="hint" id="msub" style="margin:0"></p><div class="pv" id="pv"></div><div id="mf"></div><div class="tot" id="mtot"></div><p class="hint" style="margin:0">הסכום מחושב לבד מהמקטעים. השינויים נשמרים בדפדפן הזה בלבד. כדי שאעדכן גם את האקסל, לחץ "העתק שינויים" ושלח לי.</p><div class="row"><button type="button" class="b" id="msave">שמור</button><button type="button" id="mreset">חזרה לפי התוכנית</button><button type="button" id="mdel" hidden>מחק פיגורה</button><button type="button" id="mcancel">ביטול</button></div></div></div>
<section class="w"><h2>טון לכל אלמנט</h2><p class="hint">לחיצה על אלמנט מסננת את ההזמנה אליו. לחיצה נוספת מחזירה הכל.</p><div class="bars" id="bars"></div></section>
<section class="w"><h2>ההזמנה</h2><p class="hint">ירוק 90% ומעלה, צהוב 75-89%, אדום מתחת ל-75%. בשורות מתחת ל-85% כתוב מה לבדוק.</p>
<div class="ctl">
<label>אלמנט<select id="fel"></select></label>
<label>קוטר<select id="fd"></select></label>
<label>סוג<select id="fk"><option value="">הכל</option><option>אורך</option><option>חישוק</option><option>צד</option><option>קלמרה</option><option>סיכה</option><option>נוסף</option></select></label>
<label>ודאות<select id="fc"><option value="">כל השורות</option><option value="85">רק לבדיקה (מתחת ל-85%)</option><option value="75">רק אדום (מתחת ל-75%)</option></select></label>
<label>חיפוש<input id="q" type="search" placeholder="פיגורה, מיקום, הערה"></label>
<button class="b" id="copy" type="button">העתק כטבלה</button><button class="b" id="copyed" type="button">העתק שינויים</button><button class="b" id="addfig" type="button">+ פיגורה חדשה</button></div><div id="msg"></div>
<div class="scroll"><table><thead><tr><th>פיגורה</th><th>צורה</th><th>קוטר</th><th>כמות</th><th>אורך L (ס"מ)</th><th>ק"ג ליח'</th><th>סה"כ ק"ג</th><th>מיקום והערות</th><th>ודאות</th></tr></thead><tbody id="tb"></tbody><tfoot id="tf"></tfoot></table></div></section>
<section class="w" id="rep"><h2>דוח הזמנה מלא</h2><p class="hint" id="rhead"></p><div class="rg">
<div><h3>הזמנה</h3><table class="rt"><thead><tr><th></th><th>יחידות</th><th>משקל (טון)</th></tr></thead><tbody id="rord"></tbody></table></div>
<div><h3>קטרים</h3><table class="rt"><thead><tr><th></th><th>אורך (מטר)</th><th>משקל (ק"ג)</th></tr></thead><tbody id="rdia"></tbody></table></div>
<div><h3>עיבוד ופחת</h3><table class="rt"><tbody id="rproc"></tbody></table></div></div>
<div class="row2"><button type="button" class="b" id="repc">העתק דוח</button><span id="rmsg" class="hint" style="margin:0"></span></div></section>
<section class="w"><h2>לפי קוטר</h2><div class="dia" id="dia"></div></section>
<div class="w note"><ul>
<li>ק"ג למטר לפי 0.00617·d². אין תוספת פחת וחפיפות מעבר למה שבתוכנית.</li>
<li>מספר חישוקים בכל אזור = אורך האזור חלקי הפסיעה, מעוגל למעלה, ועוד 1.</li>
<li>ברזלי אמצע (צד): הכמות מהחתך, באורך החלק הישר של המוט העליון או התחתון, בלי האוזניים. ב-@15 הכמות לכל פאה היא גובה הדופן חלקי 15.</li>
<li>לא כולל ברזל רצפה וקירות (תוכניות נפרדות) ופרטים טיפוסיים בצד שמאל של הגיליון.</li>
<li>אותה הזמנה כקובץ Excel שמורה בתיקיית RebarOS בפרויקט.</li></ul></div>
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
let byEl={},mx=1;
function top(){const tot=R.reduce((a,r)=>a+r.kg,0),chk=R.filter(r=>r.cert<85).length,ne=R.filter(r=>r.ed||ORIG[r.fig].added).length;
byEl={};R.forEach(r=>byEl[r.el]=(byEl[r.el]||0)+r.kg);mx=Math.max(...Object.values(byEl));
document.getElementById('kpi').innerHTML=`<div><b>${(tot/1000).toFixed(1)}</b><span>טון סה"כ</span></div><div><b>${R.length}</b><span>שורות (פיגורות)</span></div><div class="r"><b>${chk}</b><span>שורות לבדיקה</span></div><div><b>${ne?ne:D.elems.length}</b><span>${ne?'פיגורות שערכת':'אלמנטים'}</span></div>`}
let sel='';
function drawBars(){document.getElementById('bars').innerHTML=D.elems.map(e=>`<button type="button" class="bar${sel===e.code?' on':''}" data-e="${esc(e.code)}" title="${esc(e.name)}"><span>${esc(e.code)}</span><i style="width:${(byEl[e.code]/mx*100).toFixed(1)}%"></i><em>${t2(byEl[e.code])} ט'</em></button>`).join('')}
const fel=document.getElementById('fel'),fd=document.getElementById('fd'),fk=document.getElementById('fk'),fc=document.getElementById('fc'),q=document.getElementById('q');
fel.innerHTML='<option value="">כל האלמנטים</option>'+D.elems.map(e=>`<option value="${esc(e.code)}">${esc(e.code)} · ${esc(e.name)}</option>`).join('');
fd.innerHTML='<option value="">הכל</option>'+[...new Set(R.map(r=>r.d))].sort((a,b)=>a-b).map(d=>`<option value="${d}">Ø${d}</option>`).join('');
function shape(r){
 const W=210,H=64,s=r.segs;
 if(r.shape==='stirrup'){const [w,h]=s,k=Math.min(130/Math.max(w,1),44/Math.max(h,1),1.2),rw=Math.max(14,w*k),rh=Math.max(14,h*k),x=(W-rw)/2-30,y=(H-rh)/2;
  return `<svg class="s" viewBox="0 0 ${W} ${H}"><rect x="${x}" y="${y}" width="${rw}" height="${rh}" rx="3"/><path d="M${x+2} ${y+9} l9 -9 M${x+6} ${y+12} l9 -9"/><text x="${x+rw/2}" y="${y-2>9?y-2:y+rh+11}" text-anchor="middle">${w}</text><text x="${x+rw+4}" y="${y+rh/2+4}">${h}</text><text x="${W-4}" y="${H/2+4}" text-anchor="end">L=${r.L}</text></svg>`}
 if(r.shape==='tie'){return `<svg class="s" viewBox="0 0 ${W} ${H}"><path d="M40 34 h130 M40 34 a7 7 0 0 1 0 -14 M170 34 a7 7 0 0 0 0 -14"/><text x="105" y="52" text-anchor="middle">${s[0]} · L=${r.L}</text></svg>`}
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
function list(){const e=fel.value,d=fd.value,k=fk.value,c=+fc.value||0,s=q.value.trim();
 return R.filter(r=>(!e||r.el===e)&&(!d||r.d==d)&&(!k||r.kind===k)&&(!c||r.cert<c)&&(!s||(r.fig+' '+r.loc+' '+r.why+' '+r.el+' '+EL[r.el].name).includes(s)))}
function draw(){top();if(typeof report==='function'&&document.getElementById('h_waste'))report();const L=list();let h='',cur=null,sub=0;
 const close=()=>{if(cur!==null)h+=`<tr class="t"><td colspan="6">סה"כ ${esc(cur)}</td><td class="n">${f1(sub)}</td><td colspan="2">${t2(sub)} טון</td></tr>`};
 L.forEach(r=>{if(r.el!==cur){close();cur=r.el;sub=0;h+=`<tr class="g"><td colspan="9">${esc(r.el)} · ${esc(EL[r.el].name)}</td></tr>`}sub+=r.kg;
  h+=`<tr id="r${r.fig}"><td class="fig"><button type="button" data-f="${r.fig}" title="הצג בתוכנית">${r.fig}</button></td><td class="sh"><button type="button" class="ed" data-e="${r.fig}" title="ערוך צורה">${(r.ed||ORIG[r.fig].added)?shape(r):`<img src="${D.SH[D.FS[r.fig]]}" width="200" height="60" alt="צורת פיגורה ${r.fig}" loading="lazy">`}<span class="pen">${ORIG[r.fig].added?"נוסף · ":r.ed?"נערך · ":""}ערוך</span></button></td><td class="n"><select class="dsel" data-f="${r.fig}" aria-label="קוטר פיגורה ${r.fig}">${[8,10,12,14,16,18,20,22,25,28,32,36,40].map(d=>`<option value="${d}"${d===r.d?' selected':''}>Ø${d}</option>`).join('')}</select></td><td class="n">${r.n}</td><td class="n">${r.L}</td><td class="n">${(r.L/100*kgm(r.d)).toFixed(2)}</td><td class="n"><b>${f1(r.kg)}</b></td><td class="loc">${esc(r.kind)} · ${esc(r.loc)}</td><td><span class="c ${cc(r.cert)}">${r.cert}%</span>${r.cert<85&&r.why?`<span class="why">${esc(r.why)}</span>`:''}</td></tr>`});
 close();document.getElementById('tb').innerHTML=h||'<tr><td colspan="9">אין שורות שמתאימות לסינון</td></tr>';
 const T=L.reduce((a,r)=>a+r.kg,0);document.getElementById('tf').innerHTML=`<tr><td colspan="6">סה"כ ${L.length===R.length?'הזמנה':'בסינון'} (${L.length} שורות)</td><td class="n">${f1(T)}</td><td colspan="2">${(T/1000).toFixed(2)} טון</td></tr>`;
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
  const cx=x0-9,cy=y0+(y1-y0)/2;
  h+=`<g class="mk ${r.cert>=90?'':cc(r.cert)}${dim?' dim':''}${curF===r.fig?' on':''}" data-f="${r.fig}"><rect x="${x0-3}" y="${y0-3}" width="${x1-x0+6}" height="${y1-y0+6}" rx="2"/><circle cx="${cx}" cy="${cy}" r="10"/><text x="${cx}" y="${cy+4}" text-anchor="middle">${r.fig}</text></g>`});
 ps.innerHTML=h;document.getElementById('pel').textContent=sel?('מסומן: '+sel+' · '+EL[sel].name):''}
function setZoom(z){const c=[pw.scrollLeft+pw.clientWidth/2,pw.scrollTop+pw.clientHeight/2],w0=pi.offsetWidth||1;zoom=Math.max(1,Math.min(6,z));pi.style.width=(zoom*100)+'%';const k=pi.offsetWidth/w0;pw.scrollLeft=c[0]*k-pw.clientWidth/2;pw.scrollTop=c[1]*k-pw.clientHeight/2}
function focusPt(x,y){if(zoom<2.5)setZoom(2.5);const s=pi.offsetWidth/1980;pw.scrollTo({left:x*s-pw.clientWidth/2,top:y*s-pw.clientHeight/2,behavior:matchMedia('(prefers-reduced-motion: reduce)').matches?'auto':'smooth'})}
function showInfo(f){const r=BY[f];curF=f;
 const sibs=R.filter(q=>q.el===r.el);const kg=sibs.reduce((a,q)=>a+q.kg,0);
 info.hidden=false;info.innerHTML=`<img src="${D.SH[D.FS[f]]}" alt=""><div><b class="big">פיגורה ${f} · ${r.n} × Ø${r.d} · L=${r.L}</b><div>${esc(r.kind)} · ${esc(r.loc)} · ${f1(r.kg)} ק"ג · <span class="c ${cc(r.cert)}">${r.cert}%</span></div><div class="hint" style="margin:0">${esc(r.el)} · ${esc(EL[r.el].name)} · ${sibs.length} פיגורות, ${t2(kg)} טון</div>${r.cert<85&&r.why?`<div class="why">${esc(r.why)}</div>`:''}</div><div class="acts"><button type="button" class="b" data-row="${f}">הצג בטבלה</button><button type="button" class="b" data-sel="${esc(r.el)}">סמן את כל ${esc(r.el)}</button></div>`;
 drawPlan()}
function pick(f,scrollPlan){const r=BY[f];if(!r)return;showInfo(f);
 if(scrollPlan){let b=r.cid&&D.CB[r.cid]?D.CB[r.cid]:elBox(r.el);if(!r.cid&&b){sel=r.el;drawPlan()}
  if(b){focusPt((b[0]+b[2])/2,(b[1]+b[3])/2)}document.querySelector('.plan').scrollIntoView({behavior:'auto',block:'start'})}}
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

draw();setZoom(1);
}
</script><script type="module">const h=self.claude?.hot,$=i=>document.getElementById(i),v=e=>/checkbox|radio/.test(e.type)?e.checked:e.value,was={},t={},L=new Promise(r=>addEventListener('DOMContentLoaded',r)).then(()=>document.querySelectorAll('input,textarea,select').forEach(e=>{if(/^[cr]|-o/.test(e.type)||!/[^a-z](file|select-m.*|pass(wd|words?|code|phrase|port)?|pwd|[a-z]*(secret|token)|(api|private)[\W_]*keys?|cc(n.*)?|(credit|debit)?card(n.*)?|cv[vc]|security[\W_]*(code|num.*)|ssn|iban|pin(code)?|t?otp|(account|routing)[\W_]*n(um(ber)?|o)|one-time)[^a-z]/i.test(['',e.type,e.id,e.name,e.autocomplete,e.ariaLabel,e.placeholder,e.labels?.[0]?.textContent,''].join().replace(/[A-Z]+/g,c=>' '+c)))was[e.id]=v(e)}));let n=0;for(const x of['keydown','pointerdown'])addEventListener(x,e=>e.isTrusted&&(n=0),true);addEventListener('input',e=>{t[e.target.id]=1;h?.snapshot(()=>({_:Object.keys(t).filter(i=>i in was&&$(i)).map(i=>[i,was[i],v($(i))]),n:n+1}))},true);h?.ready(async d=>{await L;if((n=d.n|0)<9)d._?.forEach(([i,a,b])=>{const e=$(i),c=e&&v(e);if(e&&was[i]===a&&c!==b)if(b===!!b)e.click();else if(e.value=b,e.value!==b)e.value=c;else for(const x of['input','change'])e.dispatchEvent(new Event(x,{bubbles:true}))})})</script></body></html>'''
open('work/order.html','w').write(html.replace('__DATA__',data))
print(len(html))
