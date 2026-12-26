# Throwaway: screens.html -> designs.html (layout fixed to dashboard A + import C, four looks).
import re
h = open('screens.html', encoding='utf-8').read()
css = r'''
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--ink);font:14px/1.5 var(--font);font-variant-numeric:tabular-nums}
.app{display:flex;min-height:760px}
nav{width:216px;flex:none;background:var(--nav);color:var(--navink);padding:22px 14px}
nav b{display:block;color:var(--navstrong);font-size:17px;padding:0 10px}
nav small{display:block;padding:2px 10px 18px;opacity:.75}
nav a{display:block;padding:8px 10px;border-radius:var(--r);cursor:pointer;margin-bottom:2px}
nav a.on{background:var(--navon);color:var(--navonink);font-weight:600}
main{flex:1;min-width:0;padding:24px 28px 40px}
header{display:flex;gap:12px;align-items:baseline;flex-wrap:wrap;margin-bottom:20px}
h1{font-size:24px;margin:0;flex:1;letter-spacing:-.02em}
h2{font-size:15px;margin:0 0 10px}
.card{background:var(--card);border:1px solid var(--line);border-radius:var(--r);padding:18px;margin-bottom:14px;overflow-x:auto;box-shadow:var(--shadow)}
.grid{display:grid;gap:14px;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));margin-bottom:14px}
.grid .card{margin:0}
.big{font-size:28px;font-weight:650;letter-spacing:-.025em;line-height:1.25}
.mute{color:var(--mute);font-size:12px}
.bad{color:var(--bad)}.good{color:var(--good)}.warn{color:var(--warn)}
.tag{display:inline-block;padding:1px 9px;border-radius:var(--pill);font-size:12px;font-weight:600;background:var(--chip);color:var(--mute)}
.tag.alert{color:var(--bad);background:color-mix(in srgb,var(--bad) 13%,transparent)}
.tag.gap{color:var(--warn);background:color-mix(in srgb,var(--warn) 15%,transparent)}
.tag.rise{color:var(--good);background:color-mix(in srgb,var(--good) 13%,transparent)}
table{width:100%;border-collapse:collapse}
th,td{text-align:left;padding:8px;border-bottom:1px solid var(--line);white-space:nowrap}
th{font-size:12px;color:var(--mute);font-weight:500}
td.n,th.n{text-align:right}
.click{cursor:pointer}
tr.click:hover,tr.sel{background:var(--hover)}
.card .card{box-shadow:none;margin-bottom:8px;padding:12px 14px}
.card .card.sel{border-color:var(--accent);background:var(--hover)}
button,select{font:inherit;border:1px solid var(--line);background:var(--card);color:var(--ink);border-radius:var(--r);padding:7px 14px;cursor:pointer}
button.pri{background:var(--accent);border-color:var(--accent);color:var(--onaccent);font-weight:600}
.split{display:grid;gap:18px;grid-template-columns:minmax(240px,1fr) 2.5fr;align-items:start}
.two{display:grid;gap:14px;grid-template-columns:3fr 2fr;align-items:start}
.drop{border:1.5px dashed var(--mute);border-radius:var(--r);padding:44px;text-align:center;cursor:pointer;margin-bottom:14px}
.note{border-radius:var(--r);padding:11px 14px;margin-bottom:14px;color:var(--warn);background:color-mix(in srgb,var(--warn) 12%,transparent)}
#bar{display:flex;flex-wrap:wrap;gap:6px;justify-content:center;padding:8px;background:#111;color:#fff;font:13px system-ui}
#bar button,#bar select{background:#2a2a2a;color:#fff;border:1px solid #444;border-radius:6px;padding:4px 10px}
#bar button.on{background:#fff;color:#111}

/* 1 Plain: white, hairlines, no boxes, top navigation, black actions */
body[data-d="1"]{--font:"Segoe UI Variable Text","Segoe UI",system-ui,sans-serif;--bg:#fff;--card:#fff;--ink:#111214;--mute:#6e7177;--line:#e8e8ea;--accent:#111214;--onaccent:#fff;--bar:#d4d5d9;--hot:#111214;--bad:#c4261d;--good:#18794e;--warn:#9a5b00;--chip:#f1f1f3;--hover:#f6f6f7;--r:6px;--pill:4px;--shadow:none;--nav:#fff;--navink:#6e7177;--navstrong:#111214;--navon:transparent;--navonink:#111214}
[data-d="1"] .app,[data-d="3"] .app{display:block}
[data-d="1"] nav,[data-d="3"] nav{width:auto;display:flex;flex-wrap:wrap;align-items:center;gap:4px;padding:10px 28px;border-bottom:1px solid var(--line)}
[data-d="1"] nav b,[data-d="3"] nav b{margin-right:14px;padding:0}
[data-d="1"] nav small,[data-d="3"] nav small{order:9;margin-left:auto;padding:0}
[data-d="1"] nav a,[data-d="3"] nav a{margin:0}
[data-d="1"] nav a.on{border-radius:0;box-shadow:inset 0 -2px var(--ink)}
[data-d="1"] main{max-width:1200px;margin:auto}
[data-d="1"] .card{border-width:1px 0 0;border-radius:0;padding:14px 0 18px}
[data-d="1"] .card .card{border-width:0 0 0 2px;border-color:transparent;padding:8px 12px;margin:0}
[data-d="1"] .card .card.sel{border-color:var(--ink)}
[data-d="1"] .big{font-weight:500;font-size:32px}

/* 2 Operations: dark, dense, one cyan accent */
body[data-d="2"]{--font:"Segoe UI",system-ui,sans-serif;--bg:#0d0f12;--card:#15181d;--ink:#e8eaed;--mute:#8b929d;--line:#252a32;--accent:#3cc8e0;--onaccent:#04181c;--bar:#333b46;--hot:#3cc8e0;--bad:#ff6b61;--good:#4cd08a;--warn:#f0b13e;--chip:#222730;--hover:#1d222a;--r:4px;--pill:3px;--shadow:none;--nav:#101216;--navink:#8b929d;--navstrong:#fff;--navon:#1d222a;--navonink:#3cc8e0}
[data-d="2"]{font-size:13px}
[data-d="2"] nav{width:180px;border-right:1px solid var(--line)}
[data-d="2"] main{padding:16px 18px 30px}
[data-d="2"] .card{padding:12px 14px;margin-bottom:8px}
[data-d="2"] .grid,[data-d="2"] .split,[data-d="2"] .two{gap:8px;margin-bottom:8px}
[data-d="2"] th,[data-d="2"] td{padding:5px 8px}
[data-d="2"] .big{font-size:23px}

/* 3 Retail: warm red brand header, big heavy figures, soft grey ground */
body[data-d="3"]{--font:Bahnschrift,"Segoe UI",system-ui,sans-serif;--bg:#f2f3f3;--card:#fff;--ink:#14201c;--mute:#5d6b66;--line:#e1e5e3;--accent:#0b6b50;--onaccent:#fff;--bar:#bcd8cd;--hot:#0b6b50;--bad:#d1341f;--good:#0b7a4b;--warn:#a96200;--chip:#edf0ef;--hover:#eaf4f0;--r:14px;--pill:20px;--shadow:none;--nav:#0b3d30;--navink:#b7d3c9;--navstrong:#fff;--navon:#d7f25c;--navonink:#0b3d30}
[data-d="3"] nav{padding:16px 28px;border:0}
[data-d="3"] nav a{border-radius:30px;padding:7px 14px}
[data-d="3"] .card{border:0}
[data-d="3"] h1{font-size:32px}
[data-d="3"] .big{font-size:36px;font-weight:700}
[data-d="3"] .grid .card:first-child{background:#0b3d30;color:#fff}
[data-d="3"] .grid .card:first-child .mute,[data-d="3"] .grid .card:first-child .bad,[data-d="3"] .grid .card:first-child .warn{color:#d7f25c}
[data-d="3"] .card .card{border:1px solid var(--line)}

/* 4 Navy: the map's direction, calmer */
body[data-d="4"]{--font:"Segoe UI Variable Text","Segoe UI",system-ui,sans-serif;--bg:#f7f8fa;--card:#fff;--ink:#101828;--mute:#667085;--line:#eaecf0;--accent:#2f5bea;--onaccent:#fff;--bar:#c9d6fb;--hot:#2f5bea;--bad:#d92d20;--good:#067647;--warn:#b54708;--chip:#f2f4f7;--hover:#f0f4ff;--r:10px;--pill:20px;--shadow:0 1px 2px #1018280d,0 4px 14px #1018280a;--nav:#0c1530;--navink:#a4aecb;--navstrong:#fff;--navon:#ffffff17;--navonink:#fff}

/* 5 Atlas: the globe page's look (showcase/site/style.css). Near black, white, one coral red. */
body[data-d="5"]{color-scheme:dark;--font:system-ui,-apple-system,"Segoe UI",sans-serif;--bg:#0a0a0a;--card:#141414;--ink:#f2f2f2;--mute:#949494;--line:#272727;--accent:#fff;--onaccent:#0a0a0a;--bar:#3a3a3a;--hot:#f2f2f2;--bad:#ff5a4f;--good:#f2f2f2;--warn:#ff5a4f;--chip:#242424;--hover:#1e1e1e;--r:10px;--pill:20px;--shadow:none;--nav:#0a0a0a;--navink:#949494;--navstrong:#f2f2f2;--navon:#fff;--navonink:#0a0a0a}
[data-d="5"] nav{border-right:1px solid var(--line)}
[data-d="5"] nav a{border-radius:22px;padding:8px 14px}
[data-d="5"] h1{font-size:22px}
[data-d="5"] h2{font-size:17px;font-weight:650}
[data-d="5"] .card{padding:18px 20px}
[data-d="5"] .big{font-weight:700;font-size:28px}
[data-d="5"] button,[data-d="5"] select{border-radius:22px}
[data-d="5"] .card .card{border-color:transparent;background:#1b1b1b;border-radius:8px}
[data-d="5"] .card .card.sel{border-color:#f2f2f2;background:#242424}
[data-d="5"] .tag.gap{background:none;border:1px dashed var(--bad)}

/* Atlas, light mode: same shapes, black on white. The red is darker so it stays readable. */
body[data-d="5"][data-mode="light"]{color-scheme:light;--bg:#fafafa;--card:#fff;--ink:#0a0a0a;--mute:#666;--line:#e6e6e6;--accent:#0a0a0a;--onaccent:#fff;--bar:#d6d6d6;--hot:#0a0a0a;--bad:#c92a20;--good:#0a0a0a;--warn:#c92a20;--chip:#efefef;--hover:#f3f3f3;--nav:#fff;--navink:#666;--navstrong:#0a0a0a;--navon:#0a0a0a;--navonink:#fff}
[data-mode="light"] .card .card{background:#f6f6f6}
[data-mode="light"] .card .card.sel{background:#ececec;border-color:#0a0a0a}

@media(max-width:800px){.split,.two{grid-template-columns:1fr}[data-d="2"] nav,[data-d="4"] nav,[data-d="5"] nav{width:120px;padding:14px 6px;font-size:12px}main{padding:14px}}
'''
def sub(a, b):
    global h
    assert a in h, a
    h = h.replace(a, b, 1)
h = re.sub(r'<style>.*?</style>', lambda m: '<style>' + css + '</style>', h, flags=re.S)
sub('<div class="app">', '<div id="bar"></div><div class="app">')
sub('\n<div id="bar"></div>\n<script>', '\n<script>')
sub("v:NAMES[q.get('variant')]?q.get('variant'):'A',", "d:+q.get('design')||5,")
sub("const NAMES={A:'Attention first',B:'Store table',C:'Weekly report'};", "const LOOKS=['Plain','Operations','Retail','Navy','Atlas (globe)'];")
sub("""style="${s===sel?'border-color:#4f46e5;background:#f3f4ff':''}\"""", '')
sub('class="click card" data-store', 'class="click card ${s===sel?\'sel\':\'\'}" data-store')
sub("'#6d4ae8':'#b9bdf0'", "'var(--hot)':'var(--bar)'")
h = h.replace('fill="#6b7090"', 'fill="var(--mute)"').replace('stroke="#c22f46"', 'stroke="var(--bad)"')
sub('DASH[S.v]()', 'DASH.A()')
sub('IMPORT[S.v]()', 'IMPORT.C()')
h = re.sub(r'bar\.innerHTML=`.*?`;\n', lambda m: """document.body.dataset.d=S.d;
  bar.innerHTML=LOOKS.map((n,i)=>`<button class="${S.d===i+1?'on':''}" data-look="${i+1}">${i+1} ${n}</button>`).join('')+`<select id="role"><option value="admin">as admin</option><option value="manager" ${S.role==='manager'?'selected':''}>as store manager</option></select><button id="off">Databricks: ${S.offline?'down':'up'}</button>`;
""", h, flags=re.S)
h = re.sub(r'function cycle\(d\).*?(?=document\.addEventListener\(\'click\')', '', h, flags=re.S)
sub('[data-v],', '[data-look],')
sub('if(d.v)return cycle(+d.v);\n  if', 'if(d.look)S.d=+d.look;\n  else if')
h = re.sub(r"document\.addEventListener\('keydown'.*?\n", '', h)
# Look 5 is the chosen one: no look switcher, plus a light/dark button in the header.
sub("d:+q.get('design')||5,", "d:5,mode:q.get('mode')==='light'?'light':'dark',")
sub("document.body.dataset.d=S.d;", "document.body.dataset.d=S.d;document.body.dataset.mode=S.mode;")
h = re.sub(r'LOOKS\.map\(.*?\.join\(\x27\x27\)\+', '', h, count=1)
sub('data as of 26.12. 09:21</span>', 'data as of 26.12. 09:21</span><button id="mode">${S.mode===\'dark\'?\'Light\':\'Dark\'} mode</button>')
sub('[data-online],#off', '[data-online],#off,#mode')
sub("if(t.id==='off')S.offline=!S.offline;", "if(t.id==='off')S.offline=!S.offline;\n  else if(t.id==='mode')S.mode=S.mode==='dark'?'light':'dark';")
open('designs.html', 'w', encoding='utf-8').write(h)
