#!/usr/bin/env python3
"""Build the 25 fictional island-brand demo pages.

python3 -B tools/build_island_demos.py          write the 25 HTML files
python3 -B tools/build_island_demos.py --check  compare only, never writes
"""
import sys
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BASE = "/website-refresh/demos/"


# ---------- page parts ----------
# Verified descriptions of supporting photos -1 and -2; they override call-site alt text.
ALTS = {
    "westshore-timber": ("Wood island in an open kitchen overlooking water", "Hands chiselling a timber beam"),
    "marigold-studio": ("Paper-wrapped bouquet on pink linen", "Flowers and candles on an outdoor supper table"),
    "wildwake": ("Two kayaks on a pebble beach", "Harbour seal resting on a rock"),
    "hearth-and-grain": ("Croissants cooling on a rack", "Floured hands shaping dough"),
    "ridgeline-cycles": ("Olive mountain bike against a concrete wall", "Mechanic working on a rear cassette"),
}


def img(slug, n, alt, eager=False):
    if n:
        alt = ALTS[slug][n - 1]
    name = slug + ("-%d" % n if n else "") + ".webp"
    load = 'fetchpriority="high"' if eager else 'loading="lazy"'
    return '<img class="ph%d" src="%simages/%s" alt="%s" %s>' % (n, BASE, name, escape(alt), load)


def link(slug, path):
    return BASE + slug + "/" + (path + "/" if path else "")


def cta(slug, path, label, cls="btn"):
    return '<a class="%s" href="%s">%s <span aria-hidden="true">→</span></a>' % (cls, link(slug, path), label)


def hero(slug, head, sub, path, label, alt):
    return ('<section class="hero">%s<div class="hero-copy"><h1>%s</h1><p class="kicker">%s</p>%s</div></section>'
            % (img(slug, 0, alt, True), head, sub, cta(slug, path, label)))


def phead(slug, n, kicker, title, lead, alt):
    return ('<section class="phead"><div><p class="eyebrow">%s</p><h1>%s</h1><p class="lead">%s</p></div>%s</section>'
            % (kicker, title, lead, img(slug, n, alt, True)))


def sec(inner, cls=""):
    return '<section class="sec %s"><div class="wrap">%s</div></section>' % (cls, inner)


def split(picture, text, flip=False):
    return '<div class="split%s">%s<div>%s</div></div>' % (" flip" if flip else "", picture, text)


def ledger(rows):
    return '<ul class="ledger">%s</ul>' % "".join(
        "<li><h3>%s</h3><b>%s</b><p>%s</p></li>" % r for r in rows)


def cols(rows):
    return '<div class="cols">%s</div>' % "".join("<div><h3>%s</h3><p>%s</p></div>" % r for r in rows)


def steps(rows):
    return '<ol class="steps">%s</ol>' % "".join(
        "<li><span>%s</span><div><h3>%s</h3><p>%s</p></div></li>" % r for r in rows)


def table(caption, heads, rows):
    head = "".join('<th scope="col">%s</th>' % h for h in heads)
    body = ""
    for row in rows:
        body += '<tr><th scope="row">%s</th>%s</tr>' % (row[0], "".join(
            '<td data-h="%s">%s</td>' % (h, c) for h, c in zip(heads[1:], row[1:])))
    return ('<table><caption>%s</caption><thead><tr>%s</tr></thead><tbody>%s</tbody></table>'
            % (caption, head, body))


def faq(rows):
    return "".join("<details><summary>%s</summary><p>%s</p></details>" % r for r in rows)


def band(slug, title, text, path, label):
    return '<section class="band"><div class="wrap"><div><h2>%s</h2><p>%s</p></div>%s</div></section>' % (
        title, text, cta(slug, path, label))


# ---------- picker controls ----------
def attrs(**kw):
    return "".join(' data-%s="%s"' % (k, escape(str(v))) for k, v in kw.items() if v not in (None, ""))


def choices(kind, group, name, opts, checked=()):
    out = '<fieldset><legend>%s</legend>' % group
    for i, (text, data) in enumerate(opts):
        price = data.get("p")
        shown = text + (" · $%s" % price if price else "")
        out += '<label class="opt"><input type="%s" name="%s" autocomplete="off"%s%s> <span>%s</span></label>' % (
            kind, name, " checked" if i in checked else "", attrs(g=group, t=text, **data), shown)
    return out + "</fieldset>"


def select(group, ident, opts, mult=False, default=0):
    out = '<div class="field"><label for="%s">%s</label><select id="%s" autocomplete="off"%s>' % (
        ident, group, ident, attrs(g=group, mult=1 if mult else None))
    for i, (value, text, data) in enumerate(opts):
        out += '<option value="%s"%s%s>%s</option>' % (value, " selected" if i == default else "", attrs(**data), text)
    return out + "</select></div>"


def counter(name, price, ident, default=0, need="", why=""):
    out = '<div class="field count"><label for="%s">%s <small>$%.2f</small></label><select id="%s" autocomplete="off"%s>' % (
        ident, name, price, ident, attrs(g=name, count=price, need=need, why=why))
    for i in range(7):
        out += '<option value="%d"%s>%d</option>' % (i, " selected" if i == default else "", i)
    return out + "</select></div>"


def picker(title, intro, controls, priced=True, nothing="Nothing is ordered, booked or sent."):
    total = '<p class="total" data-total></p>' if priced else ""
    return sec('<h2>%s</h2><p>%s</p><div class="picker" data-picker><div class="controls">%s</div>'
               '<div class="summary"><h3>Your live summary</h3><noscript><p>Turn on JavaScript to build a summary. '
               'All page links work without it.</p></noscript><div data-summary aria-live="polite" aria-atomic="true">'
               '<ul data-out></ul><ul class="warn" data-warn></ul><ul data-notes></ul>%s</div>'
               '<p><strong>Demo only.</strong> %s</p><button type="button" data-reset>Reset choices</button></div></div>'
               % (title, intro, controls, total, nothing), "picksec")


SCRIPT = """(()=>{const box=document.querySelector('[data-picker]');if(!box)return;
const els=[...box.querySelectorAll('input,select')],$=s=>box.querySelector(s);
const fill=(node,list)=>node.replaceChildren(...list.map(v=>{const li=document.createElement('li');li.textContent=v;return li}));
function update(){const groups=new Map(),notes=[],keys=new Set(),need=[];let flat=0,per=0,mult=1,items=0,counting=false;
for(const el of els){if((el.type==='radio'||el.type==='checkbox')&&!el.checked)continue;
if(el.dataset.count){counting=true;const n=Number(el.value);if(n){const c=n*Number(el.dataset.count);flat+=c;items+=n;
groups.set(el.dataset.g,[n+' for $'+c.toFixed(2)]);if(el.dataset.need)need.push(el)}continue}
const d=el.tagName==='SELECT'?el.options[el.selectedIndex]:el,g=el.dataset.g;
if(!groups.has(g))groups.set(g,[]);groups.get(g).push(d.dataset.t||d.textContent);
if(el.dataset.mult)mult=Number(el.value);
const p=Number(d.dataset.p||0);if(d.dataset.per)per+=p;else flat+=p;
if(d.dataset.note)notes.push(d.dataset.note);if(d.dataset.k)keys.add(d.dataset.k);if(d.dataset.need)need.push(d)}
fill($('[data-out]'),[...groups].map(([k,v])=>k+': '+v.join(', ')));
fill($('[data-warn]'),need.filter(d=>!d.dataset.need.split(' ').some(k=>keys.has(k))).map(d=>'Please check: '+d.dataset.why));
fill($('[data-notes]'),notes);
const t=$('[data-total]');if(t)t.textContent=counting&&!items?'Add at least one item to see a total.':'Sample total: $'+(flat+per*mult).toFixed(2)+' CAD before tax'}
box.addEventListener('change',update);
$('[data-reset]').addEventListener('click',()=>{for(const el of els){if(el.tagName==='SELECT'){for(const o of el.options)o.selected=o.defaultSelected}else el.checked=el.defaultChecked}update()});
addEventListener('pageshow',update);update()})();"""

CSS = """*{box-sizing:border-box}html{-webkit-text-size-adjust:100%}
body{margin:0;background:var(--bg);color:var(--ink);font:400 17px/1.6 var(--body);overflow-wrap:break-word}
img{display:block;max-width:100%;width:100%;object-fit:cover;object-position:center;background:var(--alt)}
a{color:inherit;text-underline-offset:4px}h1,h2,h3{font-family:var(--head);line-height:1.08;margin:0 0 .5em;text-wrap:balance}
h2{font-size:clamp(1.8rem,4vw,3rem)}h3{font-size:1.3rem}p{margin:0 0 1em}
:focus-visible{outline:3px solid #fff;outline-offset:2px;box-shadow:0 0 0 7px #111}
.skip{position:absolute;left:-999em}.skip:focus{left:8px;top:8px;z-index:9;background:#fff;color:#111;padding:10px}
.demo{display:flex;flex-wrap:wrap;justify-content:center;gap:2px 20px;background:#111;color:#fff;padding:5px 12px;font:600 13px/1.6 system-ui,sans-serif}
header{display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:12px 28px;padding:16px clamp(18px,4vw,56px);background:var(--top);color:var(--topink)}
.logo{display:flex;align-items:center;gap:12px;text-decoration:none;font:700 1.35rem/1.05 var(--head)}.logo svg{width:52px;height:44px;flex:none}
.logo small{display:block;font:600 .68rem/1.4 var(--body);letter-spacing:.18em;text-transform:uppercase;margin-top:4px}
nav ul{display:flex;flex-wrap:wrap;align-items:center;gap:4px 22px;list-style:none;margin:0;padding:0}
nav a{display:inline-block;padding:8px 0;font-size:.88rem;font-weight:700;text-decoration:none}
nav a[aria-current=page]{text-decoration:underline;text-decoration-thickness:3px}
nav li:last-child a,.btn,button{background:var(--accent);color:var(--onaccent);border:0;border-radius:var(--radius);padding:12px 18px;font-weight:700}
.btn{display:inline-block;text-decoration:none}button{font:700 1rem var(--body);cursor:pointer}
.hero{position:relative;display:flex;align-items:center;min-height:clamp(520px,44vw,680px);background:var(--dark);color:var(--heroink)}
.hero>img{position:absolute;inset:0;height:100%;object-position:70% center}
.hero::after{content:"";position:absolute;inset:0;background:var(--shade)}
.hero-copy{position:relative;z-index:1;padding:48px clamp(20px,5vw,72px);max-width:680px}
.hero h1{font-size:clamp(2.7rem,6.4vw,5.8rem);line-height:.98}
.kicker{max-width:25ch;text-transform:uppercase;letter-spacing:.17em;font-weight:600;font-size:.92rem;margin-bottom:26px}
.kicker::before{content:"";display:block;width:64px;height:4px;background:var(--line);margin-bottom:18px}
.phead{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);background:var(--dark);color:var(--heroink)}
.phead>div{align-self:center;padding:56px clamp(20px,5vw,72px)}.phead h1{font-size:clamp(2.3rem,4.8vw,4.3rem)}
.phead>img{height:100%;min-height:360px;max-height:520px}
.eyebrow{text-transform:uppercase;letter-spacing:.18em;font-size:.76rem;font-weight:700}.lead{font-size:1.12rem;max-width:48ch}
.sec{padding:clamp(48px,7vw,96px) 20px}.alt{background:var(--alt)}.wrap{max-width:1140px;margin:auto}
.split{display:grid;grid-template-columns:minmax(0,1.15fr) minmax(0,1fr);gap:clamp(24px,5vw,72px);align-items:center;margin-block:32px}
.split>img{aspect-ratio:4/3}.flip>img{order:2}
.cols{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(230px,100%),1fr));gap:32px;margin-block:28px}
.cols>div{border-top:3px solid var(--line);padding-top:18px}
.ledger{list-style:none;padding:0;margin:28px 0}.ledger li{display:grid;grid-template-columns:1fr auto;gap:0 20px;padding:20px 0;border-bottom:1px solid currentColor}
.ledger h3,.ledger p{margin:0}.ledger p{grid-column:1/-1;max-width:70ch}
.steps{list-style:none;padding:0;margin:28px 0}.steps li{display:grid;grid-template-columns:150px minmax(0,1fr);gap:20px;border-top:1px solid currentColor;padding:24px 0}
.steps span{font-weight:800;text-transform:uppercase;letter-spacing:.08em;font-size:.82rem}
table{width:100%;border-collapse:collapse;margin:28px 0;table-layout:fixed}caption{text-align:left;font:700 1.35rem var(--head);margin-bottom:12px}
th,td{text-align:left;vertical-align:top;padding:14px 10px;border-bottom:1px solid currentColor}thead th{border-bottom-width:3px}
details{border-top:1px solid currentColor;padding:16px 0}summary{font-weight:700;cursor:pointer}details p{margin:12px 0 0;max-width:70ch}
dl{display:grid;grid-template-columns:auto minmax(0,1fr);gap:6px 18px}dt{font-weight:800}dd{margin:0}
.band{background:var(--dark);color:var(--heroink);padding:56px 20px}.band .wrap{display:flex;flex-wrap:wrap;gap:24px;justify-content:space-between;align-items:center}.band p{margin:0;max-width:60ch}
.band .btn{background:var(--onaccent);color:var(--accent)}
.picker{display:grid;grid-template-columns:minmax(0,1.4fr) minmax(0,1fr);gap:32px;margin-top:28px;align-items:start}
fieldset{border:0;border-top:3px solid var(--line);padding:14px 0;margin:0 0 16px;min-width:0}legend{font-weight:800;padding:0 10px 0 0}
.opt{display:flex;gap:10px;align-items:baseline;padding:7px 0;cursor:pointer}input{accent-color:var(--dark);width:18px;height:18px;flex:none}
.field{margin-bottom:18px}.field label{display:block;font-weight:800;margin-bottom:5px}
select{width:100%;font:inherit;padding:10px;border:2px solid #555;border-radius:var(--radius);background:#fff;color:#171717}
.count{display:grid;grid-template-columns:minmax(0,1fr) 90px;align-items:center;gap:14px}.count label{margin:0}
.summary{background:var(--dark);color:var(--heroink);padding:28px;border-radius:var(--radius)}.summary ul{padding-left:18px}
.warn:not(:empty){background:#fff1b8;color:#2b2100;padding:12px 12px 12px 30px}.total{font:800 1.5rem/1.25 var(--head)}
footer{background:#161616;color:#f4f1ea;padding:48px clamp(20px,5vw,72px);display:grid;grid-template-columns:repeat(auto-fit,minmax(min(260px,100%),1fr));gap:24px}
footer nav a{font-weight:500}footer nav li:last-child a{background:none;color:inherit;padding:8px 0}
@media(max-width:760px){nav ul{gap:2px 16px}
.demo{flex-wrap:nowrap;justify-content:space-between;gap:8px;padding:5px 10px;white-space:nowrap}.demo .long{display:none}
header{position:relative;display:block;padding:8px 10px 2px}
header .logo{min-height:52px;margin-right:102px;gap:6px;font-size:1.05rem}header .logo svg{width:32px;height:32px}
header .logo small{font-size:.6rem;line-height:1.35;letter-spacing:.02em;margin-top:2px}.logo .sep{display:block;font-size:0}
header nav ul{justify-content:space-between;gap:0 8px}header nav a{padding:10px 2px;font-size:.8rem;white-space:nowrap}
header nav li:last-child{position:absolute;top:8px;right:10px;height:52px;display:flex;align-items:center}
header nav li:last-child a{padding:10px;font-size:.76rem;line-height:1.4}
.hero{display:block;min-height:0}.hero>img{position:static;height:clamp(178px,55vw,320px);object-position:78% center}.hero::after{display:none}.hero-copy{padding:24px 20px 32px}.kicker{margin-bottom:20px}.kicker::before{margin-bottom:12px}
.phead,.split,.picker{grid-template-columns:minmax(0,1fr)}.phead>img{order:-1;height:auto;min-height:0;aspect-ratio:3/2;object-position:72% center}.flip>img{order:0}
.steps li{grid-template-columns:minmax(0,1fr);gap:8px}
thead{position:absolute;clip-path:inset(50%);width:1px;height:1px;overflow:hidden}table,tbody,tr,th,td,caption{display:block;width:100%}tr{border-top:3px solid;padding:8px 0}th,td{border:0;padding:5px 0}td::before{content:attr(data-h) ": ";font-weight:800}}
@media print{.demo,nav{display:none}}"""


def theme(bg, ink, dark, alt, accent, onaccent, line, top, topink, heroink, shade, head, body, radius):
    keys = "bg ink dark alt accent onaccent line top topink heroink shade head body radius".split()
    values = (bg, ink, dark, alt, accent, onaccent, line, top, topink, heroink, shade, head, body, radius)
    return ":root{" + ";".join("--%s:%s" % kv for kv in zip(keys, values)) + "}"


def svg(inner, box="0 0 60 48"):
    return ('<svg viewBox="%s" aria-hidden="true" focusable="false" fill="none" stroke="currentColor" '
            'stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round">%s</svg>' % (box, inner))


SANS = "'Avenir Next',Avenir,'Segoe UI',Helvetica,Arial,sans-serif"
SERIF = "'Iowan Old Style','Palatino Linotype',Palatino,Georgia,serif"
DISPLAY = "'Hoefler Text',Baskerville,'Book Antiqua',Georgia,serif"
CONDENSED = "'Avenir Next Condensed','Roboto Condensed','Arial Narrow',Impact,sans-serif"


# ---------- Westshore Timber ----------
def westshore():
    s = "westshore-timber"
    home = (
        hero(s, "Built for <br>the coast.", "Custom homes in the Westshore", "projects", "View projects",
             "Cedar-clad modern home among tall firs at sunset") +
        sec(split(img(s, 1, "Timber and cedar construction detail"),
                  '<p class="eyebrow">Architectural builders</p><h2>Shelter first. Then the view.</h2>'
                  '<p>A coastal house takes rain sideways, holds moss on the north face and sees salt on clear days. '
                  'We design roof edges, drainage and cedar details for February, then frame the windows for August.</p>'
                  + cta(s, "process", "See how we build", "more"))) +
        sec('<h2>Three ways we build</h2>' + ledger([
            ("Whole homes", "1,400–3,200 sq ft", "New houses shaped around slope, rock and the trees worth keeping."),
            ("Small dwellings", "400–900 sq ft", "Laneway and garden suites with full-size storage and a real entry."),
            ("Deep renovations", "Envelope first", "Windows, insulation and rainscreen before the kitchen finishes."),
        ]), "alt") +
        band(s, "Have a lot, or a leaky favourite?", "Sketch a project brief in two minutes. It stays on your screen.", "quote", "Build a brief"))
    projects = (
        phead(s, 2, "Selected projects", "Homes with mud on their boots",
              "Three illustrative builds showing the problems we like: steep rock, tight lots and tired walls.",
              "Warm wood interior detail in a coastal home") +
        sec(split(img(s, 0, "Cedar house with tall windows in the forest"),
                  '<h2>Cedar Bluff House</h2><p>The footprint steps down a granite shoulder instead of blasting it flat. '
                  'A single shed roof sends water to one planted swale.</p><dl><dt>Setting</dt><dd>Metchosin ridge</dd>'
                  '<dt>Size</dt><dd>2,150 sq ft, three bedrooms</dd><dt>Envelope</dt><dd>Western red cedar over rainscreen</dd>'
                  '<dt>Detail</dt><dd>900 mm roof overhang on the weather side</dd></dl>') +
            split(img(s, 1, "Close view of natural building materials"),
                  '<h2>Salal Laneway Suite</h2><p>A compact home for a returning parent: no-step entry, a wet room '
                  'with room to turn and a window seat that doubles as linen storage.</p><dl><dt>Setting</dt><dd>Colwood back lane</dd>'
                  '<dt>Size</dt><dd>640 sq ft, one bedroom</dd><dt>Heat</dt><dd>Ductless heat pump</dd></dl>', True) +
            split(img(s, 2, "Interior timber finishes with natural light"),
                  '<h2>Rainshadow Renovation</h2><p>We opened a 1970s split-level to find wet sheathing below two windows. '
                  'The repair came first; the fir stair and kitchen followed.</p><dl><dt>Setting</dt><dd>The Highlands</dd>'
                  '<dt>Size</dt><dd>1,700 sq ft</dd><dt>Kept</dt><dd>Original fir beams and stone hearth</dd></dl>')) +
        band(s, "Your site will have its own argument.", "Tell the planner what you are working with.", "quote", "Start your brief"))
    process = (
        phead(s, 1, "From site walk to first winter", "No mystery between drawing and door",
              "Six stages, each ending with a decision you can read. Timelines are sample planning figures.",
              "Carefully joined timber construction detail") +
        sec(steps([
            ("Week 1", "Walk the land", "We look at access, drainage, sun, neighbours and which firs an arborist should assess."),
            ("2–4 weeks", "Feasibility note", "Zoning questions, servicing unknowns and an early cost range before design fees grow."),
            ("10–16 weeks", "Design and pricing together", "Plans and budget move in step, with two checkpoints to trim or add."),
            ("8–14 weeks", "Permits and orders", "We respond to municipal comments and order long-lead windows early."),
            ("10–14 months", "Build", "A Friday photo update lists progress, next week's work and choices due."),
            ("Month 12", "Return visit", "We check caulking, gutters, doors and drainage after the house has lived a winter."),
        ])) +
        sec('<h2>Questions worth asking early</h2>' + faq([
            ("Can we live at home during a renovation?", "Sometimes. Envelope work may be staged, but a home without safe heat, water or a kitchen should be planned as a move-out."),
            ("How are changes priced?", "Each change gets a written cost and schedule effect before anyone picks up a saw."),
            ("Who looks after permits?", "We prepare and track the building package; owners sign where the municipality requires it."),
        ]), "alt") +
        band(s, "See the stages applied.", "Three sites, three very different first weeks.", "projects", "Browse projects"))
    about = (
        phead(s, 2, "About Westshore Timber", "A small crew with long eaves",
              "An imagined builder with a plain habit: explain the wall before choosing the paint.",
              "Craft detail of wood in a finished room") +
        sec('<h2>What we hold to</h2>' + cols([
            ("One site lead", "The same person runs your job from excavation to the return visit."),
            ("Repair over replace", "Sound old fir gets planed and reused. Rot gets removed, however charming."),
            ("Quiet materials", "Wood, metal and stone that can be maintained by ordinary people with a ladder."),
        ])) +
        sec(table("Coastal material notes", ["Material", "Where it works", "Care"], [
            ["Western red cedar", "Ventilated siding and soffits", "Wash gently; refinish as exposed faces weather"],
            ["Standing-seam steel", "Low shed roofs", "Clear needles and check fasteners at edges"],
            ["Douglas fir", "Beams, stairs and trim", "Keep dry and oil where hands touch"],
        ]), "alt") +
        band(s, "Follow a house from the first boot print.", "Our stages are written out in full.", "process", "Read the process"))
    quote = (
        phead(s, 1, "Project planner", "Put your plans on one page",
              "Choose what fits today. The brief gives you useful things to bring to a first site walk.",
              "Timber detail selected for a custom home") +
        picker("Sketch your project brief", "No price is estimated: real costs depend on a site and drawings.",
               choices("radio", "Project", "kind", [
                   ("New custom home", {"note": "Bring a survey, title restrictions and any geotechnical report."}),
                   ("Garden or laneway suite", {"note": "Confirm zoning, servicing and parking before drawing."}),
                   ("Renovation", {"note": "Note leaks, drafts, the home's age and any hazardous-material testing."})], (0,)) +
               select("Approximate size", "size", [("s", "Under 900 sq ft", {}), ("m", "900–2,000 sq ft", {}), ("l", "Over 2,000 sq ft", {})], default=1) +
               select("Site", "site", [("f", "Mostly flat, serviced lot", {}),
                                       ("r", "Slope or exposed rock", {"note": "Ask early about excavation, retaining and drainage."}),
                                       ("w", "Near the shoreline", {"note": "Check setbacks, flood levels and environmental permit areas."})]) +
               select("Hoped-for start", "start", [("a", "Still exploring", {}), ("b", "Within a year", {"note": "Begin feasibility now; design and permits take months."}), ("c", "One to two years", {})]) +
               choices("checkbox", "Priorities", "pri", [("Lower energy use", {}), ("Aging in place", {}), ("Keeping mature trees", {}), ("Workshop or gear storage", {})], (0,)),
               priced=False, nothing="This brief stays in your browser. Nothing is sent or booked."))
    return dict(slug=s, name="Westshore<br>Timber", plain="Westshore Timber", sub="Architectural builders · Westshore",
                line="Custom homes shaped for coastal weather.",
                nav=[("", "Home"), ("projects", "Projects"), ("process", "Process"), ("about", "About"), ("quote", "Get a quote")],
                mark=svg('<g fill="currentColor" stroke="none"><path d="M13 9 20 21h-3l6 9h-4l6 10H1l6-10H3l6-9H6z"/><path d="M30 1l8 13h-3l7 11h-4l8 14H14l8-14h-4l7-11h-3z"/><path d="M47 9l7 12h-3l6 9h-4l6 10H35l6-10h-4l6-9h-3zM11 40h4v7h-4zM28 39h4v8h-4zM45 40h4v7h-4z"/></g>'),
                css=theme("#f8f4ed", "#211e1a", "#1d251f", "#ebe2d4", "#9a4a1f", "#fff", "#b86432", "#faf7f1", "#171512", "#fffaf2",
                          "linear-gradient(90deg,rgba(12,15,11,.88),rgba(12,15,11,.62) 38%,transparent 68%)", SANS, SANS, "3px")
                + "h1,h2{font-weight:800;letter-spacing:-.03em}.logo{text-transform:uppercase;font-weight:800}",
                pages={"": ("Custom coastal homes", home), "projects": ("Projects", projects), "process": ("Our process", process),
                       "about": ("About", about), "quote": ("Project planner", quote)})


# ---------- Marigold Studio ----------
def marigold():
    s = "marigold-studio"
    home = (
        hero(s, "Flowers <br>by hand.", "Seasonal florals from Victoria, BC", "collection", "Shop the collection",
             "Coral dahlias, poppy and soft seasonal blooms") +
        sec('<div class="mosaic">' + img(s, 1, "Seasonal flower arrangement in the studio") + img(s, 2, "Close view of fresh blooms") +
            '<div><p class="eyebrow">This studio, this week</p><h2>We let the season choose.</h2><p>Every bunch starts with what is at its best: '
            'a ruffled focal flower, something airy, and a stem with a little bend in it. You pick the mood; we pick the morning’s blooms.</p>'
            + cta(s, "order", "Compose an order", "more") + "</div></div>") +
        sec('<h2>Where our flowers go</h2>' + cols([
            ("Kitchen tables", "Loose, low bouquets that leave room to see the person across from you."),
            ("Difficult weeks", "Gentle palettes, a plain card and a vase so nobody has to hunt for one."),
            ("Small weddings", "Armfuls with movement, sized for the walk from Dallas Road to dinner."),
        ]), "alt") +
        band(s, "Getting married?", "Start with colour, season and the moments you want flowers in.", "weddings", "Wedding flowers"))
    collection = (
        phead(s, 1, "The collection", "Three sizes, always in season",
              "Sample prices in Canadian dollars. Exact stems change with the market and the garden.",
              "Hand-arranged seasonal bouquet") +
        sec(ledger([
            ("The Posy", "$38", "About 9–12 stems. A desk, bedside or thank-you, wrapped in recyclable paper."),
            ("The Studio", "$68", "About 18–24 stems with one or two generous focal blooms. Our table-sized favourite."),
            ("The Armful", "$110", "Tall, abundant and textural. Best in a sturdy vase with a wide shoulder."),
        ])) +
        sec(table("Bloom calendar for south Vancouver Island", ["Season", "Look for", "Mood"], [
            ["March–May", "Narcissus, tulips, ranunculus", "Bright and newly awake"],
            ["June–July", "Peonies, poppies, sweet peas", "Ruffled and fragrant"],
            ["August–September", "Dahlias, zinnias, cosmos", "Saturated and full"],
            ["October–November", "Late dahlias, amaranth, seed heads", "Rust and wine"],
            ["December–February", "Hellebores, anemones, evergreens", "Quiet and sculptural"],
        ]), "alt") +
        band(s, "Found your size?", "Choose a palette and finishing touches next.", "order", "Order flowers"))
    weddings = (
        phead(s, 2, "Weddings", "Vows, with petals", "Flowers that photograph well and still feel like you up close.",
              "Soft petals for wedding floral design") +
        sec('<h2>Starting points</h2>' + ledger([
            ("Elopement", "from $320", "One bridal bouquet, two buttonholes and a petal pouch, collected from the studio."),
            ("Ceremony and party", "from $1,450", "Personal flowers, one ceremony focal piece and delivery within Victoria."),
            ("Morning to last dance", "from $3,200", "Ceremony, reception tables, installation and a late-evening reset."),
        ])) +
        sec('<h2>From mood to morning</h2>' + steps([
            ("9 months", "Hold the date", "Share venue, guest count and three words. We suggest what the season can honestly offer."),
            ("3 months", "Palette study", "A sample stem tray tests colour beside fabric and table linen."),
            ("3 weeks", "Final counts", "Confirm boutonnieres, tables and who receives each delivery."),
            ("The day", "Placed and checked", "Bouquets arrive in water with a note on drying stems before holding them."),
        ]), "alt") +
        band(s, "Curious what will be blooming?", "Match your month to the studio calendar.", "collection", "See the seasons"))
    about = (
        phead(s, 2, "About the studio", "Small studio, loose stems", "A fictional Victoria workroom where no two bunches are expected to match.",
              "Florist’s flowers in gentle studio light") +
        sec(split(img(s, 1, "Flowers arranged by hand"),
                  '<h2>How we choose</h2><p>We favour island growers when the season allows, and say so when a stem has travelled. '
                  'Foam-free mechanics, reusable frogs and paper wrap are our default.</p><p>Imperfect curves are welcome. '
                  'A tulip that leans toward the window is doing its job.</p>')) +
        sec('<h2>Make them last</h2>' + steps([
            ("Day one", "Trim and settle", "Cut 2 cm on an angle and place in a clean vase of cool water, away from the stove."),
            ("Every other day", "Refresh", "Change the water, rinse the vase and remove leaves below the waterline."),
            ("Later in the week", "Edit down", "Lift out tired stems and regroup the rest in something shorter."),
            ("Pet homes", "Check first", "Lilies and several other flowers are harmful to animals. Verify every stem before bringing it home."),
        ]), "alt") +
        band(s, "Celebrating something larger?", "See how a wedding comes together.", "weddings", "Explore weddings"))
    order = (
        phead(s, 1, "Order preview", "Gather your bouquet", "Choose a size, colour mood and handover. Watch the sample total follow.",
              "Bouquet ready for a sample order") +
        picker("Compose your flowers", "Stems are chosen from the season, so colours are a direction rather than a guarantee.",
               choices("radio", "Bouquet", "size", [("The Posy", {"p": 38, "per": 1}), ("The Studio", {"p": 68, "per": 1}), ("The Armful", {"p": 110, "per": 1})], (1,)) +
               select("Palette", "palette", [("c", "Coral and apricot", {}), ("b", "Blush and cream", {}), ("w", "Wine and rust", {}), ("f", "Florist’s choice", {})]) +
               select("Quantity", "qty", [(n, "%d bouquet%s" % (n, "s" if n > 1 else ""), {}) for n in range(1, 6)], mult=True) +
               choices("checkbox", "Finishing touches (each bouquet)", "extra", [("Ceramic vase", {"p": 24, "per": 1}), ("Hand-lettered card", {"p": 6, "per": 1})]) +
               choices("radio", "Handover", "hand", [("Studio pickup, Tuesday to Saturday", {}),
                                                    ("Victoria core delivery", {"p": 15, "note": "Sample delivery fee for one Victoria address; no address is collected."})], (0,)),
               nothing="No order is placed and no flowers are reserved. Nothing is sent."))
    return dict(slug=s, name="Marigold<br>Studio", plain="Marigold Studio", sub="Victoria", line="Seasonal flowers, arranged by hand.",
                nav=[("", "Home"), ("collection", "Collection"), ("weddings", "Weddings"), ("about", "About"), ("order", "Order flowers")],
                mark=svg('<path stroke-width="1.4" d="M30 8c6-8 17-2 13 6 12-1 14 13 3 15 5 10-8 17-16 10-8 7-21 0-16-10C3 27 5 13 17 14c-4-8 7-14 13-6zM30 17c-9-2-13 11-4 15 9 5 19-6 11-12-5-4-12 2-8 6 2 2 6 0 5-2M17 14c1 6 4 9 8 10M43 14c-1 6-3 8-7 9M14 29c6-1 8 0 11 3M46 29c-5 0-7 2-10 4"/>'),
                css=theme("#fff6f0", "#3b1b20", "#5c1020", "#f8e0d5", "#6b0f22", "#fff", "#b3452f", "#fbe3d9", "#4d0d1b", "#fff4ee",
                          "linear-gradient(90deg,#fbe1d6 0,rgba(251,225,214,.94) 36%,rgba(251,225,214,0) 62%)", DISPLAY, SANS, "2px")
                + ".hero,.phead{background:var(--alt);color:#560d1d}.logo{font-weight:400;font-size:1.55rem}h1,h2{font-weight:700}"
                  ".mosaic{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:14px;align-items:center}.mosaic img{aspect-ratio:3/4}.mosaic>div{padding:20px}"
                  "@media(max-width:760px){.mosaic{grid-template-columns:repeat(2,minmax(0,1fr))}.mosaic>div{grid-column:1/-1;padding:0}}",
                pages={"": ("Flowers by hand", home), "collection": ("Collection", collection), "weddings": ("Wedding flowers", weddings),
                       "about": ("About the studio", about), "order": ("Order preview", order)})


# ---------- Wildwake ----------
def wildwake():
    s = "wildwake"
    icons = [
        ('<path d="M3 36 20 14l9 11 9-15 19 26M14 22l6 3 4-4M32 19l6 4 5-4"/>', "Coastal tours", "Half-day &amp; full-day"),
        ('<path d="M30 42c0-12-2-17-11-18C9 23 4 17 3 9c10 0 22 3 27 13C35 12 47 9 57 9c-1 8-6 14-16 15-9 1-11 6-11 18z"/>', "Wildlife viewing", "Seals, seabirds &amp; more"),
        ('<path d="M14 9 5 34h18zM30 3 19 34h22zM46 9l-9 25h18zM14 34v10M30 34v10M46 34v10"/>', "Sooke coastline", "Rugged beauty, close by"),
        ('<path d="M14 34 46 14M46 14c2-8 9-11 12-9s-2 11-12 9zM14 34c-2 8-9 11-12 9s2-11 12-9z"/>', "Paddling gear included", "Kayaks, PFDs &amp; safety kit"),
    ]
    strip = '<ul class="strip">%s</ul>' % "".join("<li>%s<div><strong>%s</strong><span>%s</span></div></li>" % (svg(a), b, c) for a, b, c in icons)
    home = (
        hero(s, "Paddle the <br>Pacific.", "Guided sea kayaking in Sooke, BC", "booking", "Book a tour",
             "Aerial view of kayakers beside a rocky, forested coast") + strip +
        sec(split(img(s, 1, "Sea kayaking detail on the west coast"),
                  '<p class="eyebrow">Small groups, slow water</p><h2>Close enough to hear the kelp.</h2>'
                  '<p>We paddle at the pace of the most curious person. Expect basalt shorelines, bull kelp beds and pauses '
                  'to watch harbour seals from a respectful distance. Wildlife comes and goes on its own schedule.</p>'
                  + cta(s, "tours", "Compare the routes", "more"))) +
        sec('<h2>First time in a sea kayak?</h2>' + cols([
            ("Stable doubles", "Share the work in a wide boat with a rudder the stern paddler controls."),
            ("Beach lesson", "Fit, strokes and what happens in a capsize, all before your feet leave the sand."),
            ("Weather has the last word", "Guides shorten, move or cancel a route when wind or swell say so."),
        ]), "alt") +
        band(s, "Pack warm layers, even in July.", "Our planning page covers what the water is really like.", "planning", "Plan your paddle"))
    tours = (
        phead(s, 2, "Kayak tours", "Pick your stretch of shore", "Three sample routes, May to September. Guides choose the exact line on the day.",
              "Kayak equipment and coastal water") +
        sec(table("Compare tours", ["Tour", "Time", "Experience", "Sample price"], [
            ["Harbour Glide", "3 hours", "First-timers welcome", "$89 per person"],
            ["Coast Explorer", "4.5 hours", "Comfortable paddling 2 hours", "$129 per person"],
            ["Headlands Day", "7 hours", "Some sea kayak experience", "$219 per person"],
        ])) +
        sec('<h2>Harbour Glide, minute by minute</h2>' + steps([
            ("0:00", "Meet and fit", "Choose a PFD, adjust foot pegs and learn the group signals."),
            ("0:30", "Sheltered crossing", "Practise turning and rafting up in the protected inner water."),
            ("1:30", "Shoreline drift", "Look into eelgrass shallows and listen for kingfishers."),
            ("2:30", "Paddle home", "Return with time to rinse hands and compare sightings."),
        ]), "alt") +
        sec(split(img(s, 0, "Kayaks on turquoise water near rugged shore"),
                  '<h2>Going longer</h2><p><b>Coast Explorer</b> adds a shore stop with hot tea and a rocky-edge paddle. '
                  '<b>Headlands Day</b> reaches more exposed water only when the forecast allows, with a lunch landing and a slower return.</p>')) +
        band(s, "Found your route?", "Price it for your group with the trip preview.", "booking", "Book a tour"))
    planning = (
        phead(s, 1, "Trip planning", "Dress for the water", "The Pacific here stays cold all summer. Comfort starts before the launch.",
              "Paddling gear prepared for cool water") +
        sec(table("Typical conditions to plan around", ["Months", "Often feels like", "Bring"], [
            ["May–June", "Cool, bright or showery", "Fleece, warm hat, rain shell"],
            ["July–August", "Morning fog, afternoon breeze", "Synthetic layers, sun hat"],
            ["September", "Calm spells and crisp starts", "Wool socks, spare layer"],
        ]) + '<p>Conditions change. Follow your local guide’s advice on protection against cold-water immersion.</p>') +
        sec('<h2>Before you launch</h2>' + cols([
            ("Wear", "Quick-dry or wool layers and shoes that can get wet. Leave cotton jeans ashore."),
            ("Carry", "Water, a snack, sunscreen and any medication you may need within reach."),
            ("We supply", "Kayak, paddle, spray skirt, PFD, dry bag and guide safety equipment."),
        ]) + faq([
            ("Do I need to swim?", "Tell your guide your comfort in water. Everyone wears a PFD the whole time on the water."),
            ("What is the youngest age?", "Twelve, paddling in a double with an adult, on the Harbour Glide."),
            ("What if the wind picks up?", "A sample operator would offer a sheltered route, a new date or a refund. This demo takes no payment."),
        ]), "alt") +
        band(s, "Ready for salt air?", "See how long each route keeps you out.", "tours", "Kayak tours"))
    about = (
        phead(s, 2, "About Wildwake", "Guides who look twice", "An imagined Sooke outfit built around patient paddling and honest forecasts.",
              "Quiet detail from a guided coastal paddle") +
        sec(split(img(s, 1, "Kayaking along a rugged coast"),
                  '<h2>Our turnaround rule</h2><p>A guide sets a time and a wind limit before launching. Reaching either means heading back, '
                  'even if the next cove looks tempting. Nobody has to argue for caution.</p><p>Groups stay at six guests per guide.</p>')) +
        sec('<h2>Leave the coast as you found it</h2>' + cols([
            ("Give room", "Stay well beyond legal wildlife approach distances; never chase, circle or block an animal."),
            ("Land lightly", "Step on rock or sand, not living intertidal beds. Pack out every crumb."),
            ("Listen first", "These are First Nations territories and living waters. Some places are not ours to visit."),
        ]), "alt") +
        band(s, "Questions about cold water?", "Start with layers, conditions and safety.", "planning", "Plan your paddle"))
    booking = (
        phead(s, 1, "Booking preview", "Line up a morning on the water", "Try group sizes and extras. This fictional booking never leaves the page.",
              "Sea kayak ready for a coastal tour") +
        picker("Preview your trip", "Sample pricing per paddler includes boat and safety gear.",
               choices("radio", "Tour", "tour", [("Harbour Glide, 3 hours", {"p": 89, "per": 1}),
                                                 ("Coast Explorer, 4.5 hours", {"p": 129, "per": 1}),
                                                 ("Headlands Day, 7 hours", {"p": 219, "per": 1, "need": "some confident", "why": "Headlands Day suits people who have sea kayaked before."})], (0,)) +
               select("Paddlers", "party", [(n, "%d paddler%s" % (n, "s" if n > 1 else ""), {}) for n in range(1, 7)], mult=True, default=1) +
               select("Experience", "exp", [("n", "New to sea kayaking", {"k": "new", "note": "Plan on a double kayak and the beach lesson."}),
                                            ("s", "Paddled a few times", {"k": "some"}), ("c", "Confident sea paddler", {"k": "confident"})]) +
               select("Preferred month", "month", [(m, m, {}) for m in ["May", "June", "July", "August", "September"]], default=2) +
               choices("checkbox", "Extras (each paddler)", "extra", [("Dry top hire", {"p": 12, "per": 1}), ("Local picnic", {"p": 18, "per": 1})]),
               nothing="No seat is held, no payment is taken and nothing is booked or sent."))
    return dict(slug=s, name="Wildwake", plain="Wildwake", sub="Sooke, BC", line="Guided sea kayaking on the edge of the Pacific.",
                nav=[("", "Home"), ("tours", "Kayak tours"), ("planning", "Planning"), ("about", "About"), ("booking", "Book a tour")],
                mark=svg('<path stroke-width="4" d="M3 33c12-3 17-21 31-21-7 5-5 13 2 12M15 39c11-2 15-16 28-16-5 4-3 10 5 8M31 41c8-1 12-9 26-6"/>'),
                css=theme("#fbfcfb", "#0c2832", "#07303d", "#e6f0ef", "#b84600", "#fff", "#e96412", "#07303d", "#fff", "#fff",
                          "linear-gradient(90deg,rgba(3,28,39,.9),rgba(3,28,39,.62) 38%,transparent 68%)", SANS, SANS, "3px")
                + "h1,h2{font-weight:800;letter-spacing:-.025em}.logo{font-size:1.7rem}"
                  ".strip{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));list-style:none;margin:0;padding:22px 20px;background:#fff}"
                  ".strip li{display:flex;align-items:center;gap:14px;padding:6px 18px;border-left:1px solid #9bb}.strip li:first-child{border:0}.strip svg{width:48px;flex:none}"
                  ".strip strong,.strip span{display:block;font-size:.85rem;line-height:1.5}.strip strong{text-transform:uppercase}"
                  "@media(max-width:900px){.strip{grid-template-columns:repeat(2,minmax(0,1fr))}.strip li{border:0;padding:10px 4px;gap:8px}.strip svg{width:36px}}@media(max-width:420px){.strip li{flex-direction:column;align-items:flex-start}}",
                pages={"": ("Guided sea kayaking", home), "tours": ("Kayak tours", tours), "planning": ("Trip planning", planning),
                       "about": ("About our guides", about), "booking": ("Booking preview", booking)})


# ---------- Hearth & Grain ----------
def hearth():
    s = "hearth-and-grain"
    prices = [("Country sourdough", "$9.50", "Wheat, a little rye, water and salt. Dark crust, open tender crumb. Wednesday to Saturday."),
              ("Seeded rye", "$10.50", "Caraway, flax and sunflower in a close, moist loaf. Friday and Saturday."),
              ("Walnut fig loaf", "$11.00", "Toasted walnuts and dried figs; lovely with sharp cheese. Saturday only."),
              ("Butter croissant", "$4.75", "Folded over two days, baked deeply bronze. Contains wheat, milk and egg."),
              ("Morning bun", "$5.00", "Orange zest and cardamom sugar. Contains wheat, milk and egg.")]
    home = (
        hero(s, "Fresh from <br>the oven.", "Artisan breads &amp; pastries in Duncan", "menu", "View today’s menu",
             "Crusty sourdough loaf resting on a linen cloth") +
        sec('<p class="eyebrow">On the shelf</p><h2>Start with the crust.</h2>' + ledger(prices[:2] + prices[3:4]) +
            cta(s, "menu", "Read the whole menu", "more")) +
        sec(split(img(s, 1, "Fresh bakery goods"),
                  '<h2>Slow dough, early ovens</h2><p>Tomorrow’s loaves are shaped this afternoon and left to rise in the cold. '
                  'That quiet night builds flavour and gives the crust its blisters.</p>' + cta(s, "story", "Follow a loaf", "more")), "alt") +
        band(s, "Saving a loaf for Saturday?", "Fill a sample basket and check which day each bake appears.", "order", "Order ahead"))
    menu = (
        phead(s, 2, "The menu", "Bread, butter, morning things", "A short sample menu with prices in Canadian dollars.",
              "Selection of artisan bakes") +
        sec('<h2>Loaves and pastries</h2>' + ledger(prices) +
            '<p><strong>Allergen note:</strong> everything shares a kitchen with wheat, milk, egg, tree nuts and seeds. '
            'No item is offered as allergen-free.</p>') +
        sec(table("When it leaves the oven", ["Time", "Bake", "Days"], [
            ["8:00", "Croissants and morning buns", "Wednesday–Saturday"],
            ["10:00", "Country sourdough", "Wednesday–Saturday"],
            ["11:30", "Seeded rye", "Friday and Saturday"],
            ["Noon", "Walnut fig loaf", "Saturday"],
        ]), "alt") +
        band(s, "Know what you want?", "Build a pickup basket and see its total.", "order", "Order ahead"))
    story = (
        phead(s, 1, "Our story", "A loaf takes its time", "An imagined Duncan bakery that would rather sell out than rush the dough.",
              "Bread and baking detail") +
        sec(steps([
            ("Day 1 · 7 am", "Feed the starter", "Flour and water wake the culture that leavens every sourdough."),
            ("Day 1 · 1 pm", "Mix and fold", "Gentle folds build strength without beating the air out."),
            ("Day 1 · 4 pm", "Shape", "Each round goes into a floured basket, seam upward."),
            ("Overnight", "Cold rise", "Around 4 °C, fermentation slows while flavour deepens."),
            ("Day 2 · morning", "Score and bake", "Steam first for spring, then dry heat for a chestnut crust."),
        ])) +
        sec(split(img(s, 2, "Close view of artisan baked goods"),
                  '<h2>Grain with a name</h2><p>We blend sturdy bread flour with stone-milled rye and whole wheat, choosing BC grain '
                  'when it bakes well. A crop changes from year to year, so water and timing change with it.</p>'
                  '<p>Day-old bread becomes croutons or goes home at a gentler price.</p>'), "alt") +
        band(s, "Smell it in person, in theory.", "Plan an imaginary Duncan stop.", "visit", "Plan your visit"))
    visit = (
        phead(s, 2, "Visit", "Follow the warm bread", "Our pretend counter is in Duncan. There is no real shopfront or address to travel to.",
              "Pastries ready for a bakery visit") +
        sec(table("Sample counter hours", ["Day", "Hours", "What to expect"], [
            ["Wednesday–Thursday", "8 am–3 pm", "Calm mornings, sourdough and pastry"],
            ["Friday", "8 am–3 pm", "Rye joins the shelf"],
            ["Saturday", "8 am–2 pm", "Every bake, busiest before ten"],
            ["Sunday–Tuesday", "Closed", "Starter feeding and rest"],
        ])) +
        sec('<h2>Make the visit easy</h2>' + cols([
            ("Bring a bag", "Cloth keeps the crust crisper than sealed plastic on the way home."),
            ("Step-free counter", "In this concept, the door is level and one low counter section serves seated guests."),
            ("Eat outside", "Two benches and a water bowl; the croissant crumbs are shared with nobody."),
        ]) + '<h2>Keep it good</h2>' + faq([
            ("Today and tomorrow", "Rest a cut loaf face down on a board and cover loosely with a clean towel."),
            ("Longer than two days", "Slice, seal and freeze. Toast slices straight from frozen."),
            ("Revive a whole loaf", "Lightly dampen the crust and warm at 200 °C for about ten minutes, watching closely."),
        ]), "alt") +
        band(s, "Want it waiting?", "Try an order-ahead basket.", "order", "Order ahead"))
    order = (
        phead(s, 1, "Order ahead preview", "Fill your bread basket", "Choose amounts and a pickup day. We’ll flag anything not baked then.",
              "Crusty bread for a pickup basket") +
        picker("Your sample basket", "Up to six of each item. Dietary needs can’t be guaranteed in a shared kitchen.",
               choices("radio", "Pickup day", "day", [("Wednesday", {"k": "wed"}), ("Thursday", {"k": "thu"}), ("Friday", {"k": "fri"}), ("Saturday", {"k": "sat"})], (3,)) +
               counter("Country sourdough", 9.5, "sour", 1) +
               counter("Seeded rye", 10.5, "rye", need="fri sat", why="Seeded rye is baked Friday and Saturday only.") +
               counter("Walnut fig loaf", 11, "fig", need="sat", why="Walnut fig loaf is baked Saturday only.") +
               counter("Butter croissant", 4.75, "croissant", 2) + counter("Morning bun", 5, "bun") +
               choices("radio", "Loaf finish", "slice", [("Leave loaves whole", {}), ("Slice my loaves", {"note": "Sliced bread dries sooner; freeze what you won’t eat today."})], (0,)),
               nothing="No bread is set aside, no payment is taken and nothing is sent."))
    return dict(slug=s, name="Hearth &amp; Grain", plain="Hearth & Grain", sub="Artisan bakery · Duncan", line="Naturally leavened bread and morning pastry.",
                nav=[("", "Home"), ("menu", "Menu"), ("story", "Our story"), ("visit", "Visit"), ("order", "Order ahead")],
                mark=svg('<path d="M30 45V10M30 45C24 34 17 25 8 19M30 45c6-11 13-20 22-26M30 9V3M30 18l-6-7M30 18l6-7M30 27l-7-7M30 27l7-7M12 22l-9-2M12 22l2-9M19 30l-10-1M19 30l2-10M48 22l9-2M48 22l-2-9M41 30l10-1M41 30l-2-10"/>'),
                css=theme("#fbf5ea", "#3a2318", "#552514", "#f1e5d1", "#6f2f17", "#fff", "#a95f28", "#f8efdf", "#48200f", "#fff6e9",
                          "linear-gradient(90deg,#f8efdf 0,rgba(248,239,223,.94) 36%,rgba(248,239,223,0) 62%)", SERIF, SERIF, "2px")
                + ".hero,.phead{background:var(--alt);color:#48200f}.logo{text-transform:uppercase;letter-spacing:.03em}"
                  ".ledger li{border-bottom:2px dotted currentColor}.ledger b{font-size:1.25rem}",
                pages={"": ("Artisan bakery", home), "menu": ("Menu", menu), "story": ("Our story", story),
                       "visit": ("Visit the bakery", visit), "order": ("Order ahead preview", order)})


# ---------- Ridgeline Cycles ----------
def ridgeline():
    s = "ridgeline-cycles"
    home = (
        hero(s, "<span>Ride </span><span>local.</span>", "Bikes, gear &amp; service in Langford, BC", "bikes", "Explore bikes",
             "Mountain biker cornering on a fern-lined forest trail") +
        sec('<p class="eyebrow">Find your line</p><h2>Built for roots, rock and after work.</h2>' + cols([
            ("Flow &amp; family", "Light hardtails for smooth climbs, skill loops and the ride to the trailhead."),
            ("All-round trail", "Balanced suspension for long climbs and rowdy returns on south-island ground."),
            ("Steep &amp; technical", "Longer travel, stronger tires and brakes for descending with intent."),
        ]) + cta(s, "bikes", "Compare four builds", "more")) +
        sec(split(img(s, 1, "Mountain bike component detail"),
                  '<h2>Creak? Click? Bring it in.</h2><p>We put your bike in the stand, spin what spins and tell you what is urgent, '
                  'what can wait and what is simply mud.</p>' + cta(s, "service", "Service levels", "more")), "alt") +
        band(s, "Book your bench time.", "Price a sample service before you wash off the trail.", "booking", "Book service"))
    bikes = (
        phead(s, 2, "Bikes", "Four bikes. Four moods.", "Fictional house builds with sample prices. Fit and terrain matter more than the badge.",
              "Mountain bike parts in close detail") +
        sec(table("Compare the range", ["Bike", "Travel", "Best for", "Sample price"], [
            ["Fern 120", "120 mm front, hardtail", "First trails and fitness loops", "$1,899"],
            ["Ridge 140", "140 mm front / 130 mm rear", "One bike for most local riding", "$3,899"],
            ["Summit 160", "170 mm front / 160 mm rear", "Steep descents and bike parks", "$5,299"],
            ["Townline E", "150 mm front / 140 mm rear, e-assist", "More laps with less climbing strain", "$6,499"],
        ])) +
        sec(split(img(s, 0, "Rider on a technical forest trail"),
                  '<h2>Get your fit before your colour</h2><p>Bring the shoes you ride in. We check standover, reach, saddle height and suspension sag, '
                  'then ask where you actually go on a Tuesday, not only on holiday.</p><p>Trail access for e-bikes varies, so check local signs and land-manager rules.</p>'), "alt") +
        sec('<h2>Gear that earns its space</h2>' + ledger([
            ("Trail helmet", "from $119", "Choose fit first; replace after a significant impact."),
            ("Repair roll", "$42", "Plugs, levers, quick link and multitool in a frame strap."),
            ("Shoulder-season gloves", "$39", "Grippy palms for wet bars without heavy insulation."),
        ])) +
        band(s, "Already own the right bike?", "Make it brake, shift and roll properly.", "service", "See service"))
    service = (
        phead(s, 1, "Workshop", "Quiet bikes, loud rides", "Clear service levels. Parts are approved with you before fitting.",
              "Bicycle drivetrain ready for service") +
        sec(table("What each service covers", ["Check", "Safety $45", "Tune-up $95", "Overhaul $229"], [
            ["Brakes, bolts and tire condition", "Inspect", "Inspect and adjust", "Strip, inspect and adjust"],
            ["Shifting and drivetrain", "Function check", "Adjust and lubricate", "Deep clean and rebuild"],
            ["Wheels", "Spin check", "Minor truing", "Tension and true"],
            ["Bearings", "Check for play", "Check and report", "Service serviceable units"],
        ]) + '<p>Parts, suspension internals and tax are extra. E-bikes add $30 for a diagnostic check.</p>') +
        sec('<h2>Between visits</h2>' + steps([
            ("After a wet ride", "Rinse gently", "Skip the pressure washer. Dry the chain and apply a little lube, then wipe off the excess."),
            ("Before you roll", "Squeeze and spin", "Check brakes, tire pressure, axles and anything that rattles."),
            ("Monthly", "Measure wear", "A worn chain replaced early can spare the cassette."),
        ]), "alt") +
        band(s, "Pick a level.", "Add brake or tubeless work and see the sample total.", "booking", "Book service"))
    about = (
        phead(s, 2, "About Ridgeline", "No gatekeeping at the counter", "A fictional Langford shop for people who are learning, returning or already sending it.",
              "Workshop and bike detail") +
        sec(split(img(s, 1, "Close view of a trail bicycle"),
                  '<h2>Ask the basic question</h2><p>We name the part, show the wear and put it in your hand when we can. '
                  'You should leave knowing what changed and why.</p>')) +
        sec('<h2>Wednesday ride nights</h2>' + table("Sample spring and summer rotation", ["Week", "Ride", "Pace"], [
            ["First", "Skills and short loops", "Relaxed, frequent stops"],
            ["Second and fourth", "After-work trail ride", "Intermediate, regroup at junctions"],
            ["Third", "Trail care evening", "Bring gloves; follow the trail steward"],
        ]) + '<p>Yield as posted, stay off closed trails and let soaked ground recover.</p>', "alt") +
        band(s, "Need a bike for those Wednesdays?", "Compare travel, use and price.", "bikes", "Explore bikes"))
    booking = (
        phead(s, 1, "Booking preview", "Put it in the stand", "Choose your bike, service and drop-off day. See the sample cost as you go.",
              "Bike components on the workshop bench") +
        picker("Build a service ticket", "Sample labour prices; replacement parts are not included.",
               choices("radio", "Bike", "bike", [("Hardtail", {"k": "hard"}), ("Full suspension", {"note": "Tell the shop about suspension noise or oil marks."}),
                                                 ("E-mountain bike", {"p": 30, "note": "E-bike diagnostic adds $30. Bring the charger and key."})], (1,)) +
               choices("radio", "Service", "level", [("Safety check", {"p": 45}), ("Tune-up", {"p": 95}), ("Full overhaul", {"p": 229, "note": "Plan for several workshop days."})], (1,)) +
               choices("checkbox", "Add-ons", "extra", [("Brake bleed, per pair", {"p": 40}), ("Tubeless setup, pair", {"p": 35, "note": "Rim and tire compatibility must be checked."}), ("Frame wash", {"p": 20})]) +
               select("Drop-off day", "day", [(d, d, {}) for d in ["Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"]]),
               nothing="No workshop slot is reserved and nothing is booked or sent."))
    return dict(slug=s, name="Ridgeline<br>Cycles", plain="Ridgeline Cycles", sub="Langford", line="Mountain bikes, gear and straight-talking service.",
                nav=[("", "Home"), ("bikes", "Bikes"), ("service", "Service"), ("about", "About"), ("booking", "Book service")],
                mark=svg('<path stroke="#d6f526" stroke-width="5" stroke-linejoin="miter" d="M2 39 22 14l11 14M22 39l18-28 18 28M14 39l9-10 7 9"/>'),
                css=theme("#f4f5ef", "#17191a", "#151819", "#e5e8da", "#d6f526", "#111", "#728500", "#151819", "#fff", "#fff",
                          "linear-gradient(90deg,rgba(12,14,15,.94),rgba(12,14,15,.72) 36%,transparent 66%)", CONDENSED, SANS, "1px")
                + "h1,h2,.logo{font-style:italic;font-weight:900;font-stretch:condensed;text-transform:uppercase}"
                  ".hero h1{font-size:clamp(4rem,10vw,9rem);line-height:.86}.hero h1 span{display:block}.hero h1 span+span,.phead h1,.band h2{color:#d6f526}",
                pages={"": ("Bikes, gear and service", home), "bikes": ("Bikes", bikes), "service": ("Workshop service", service),
                       "about": ("About the shop", about), "booking": ("Service booking preview", booking)})


# ---------- assembly ----------
def document(b, path):
    title, body = b["pages"][path]
    slug = b["slug"]

    def menu(label):
        items = "".join('<li><a href="%s"%s>%s</a></li>' % (
            link(slug, p), ' aria-current="page"' if p == path else "", t) for p, t in b["nav"])
        return '<nav aria-label="%s"><ul>%s</ul></nav>' % (label, items)

    brand = '<a class="logo" href="%s">%s<span>%s<small>%s</small></span></a>' % (link(slug, ""), b["mark"], b["name"], b["sub"].replace(" · ", '<i class="sep"> · </i>'))
    return "\n".join([
        "<!doctype html>", '<html lang="en-CA">', "<head>", '<meta charset="utf-8">',
        '<meta name="viewport" content="width=device-width, initial-scale=1">', '<meta name="robots" content="noindex, nofollow">',
        "<title>%s | %s · Fictional demo</title>" % (escape(title), escape(b["plain"])), '<link rel="icon" href="data:,">',
        "<style>" + b["css"].split("}", 1)[0] + "}\n" + CSS + "\n" + b["css"].split("}", 1)[1] + "</style>",
        "<noscript><style>[data-reset],[data-summary]{display:none}</style></noscript>", "</head>", "<body>",
        '<a class="skip" href="%s#main">Skip to content</a>' % link(slug, path),
        '<div class="demo"><span>Fictional demo<span class="long"> · not a real business</span></span><a href="/website-refresh/#demos">← Back to all demos</a></div>',
        "<header>" + brand + menu("Main") + "</header>",
        '<main id="main" tabindex="-1">' + body + "</main>",
        "<footer><div>%s<p>%s</p></div><div>%s<p>A design concept. The business, prices, hours and projects are invented.</p>"
        '<p><a href="/website-refresh/#demos">Return to the demo collection</a></p></div></footer>' % (brand, b["line"], menu("Footer")),
        "<script>" + SCRIPT + "</script>" if "data-picker" in body else "",
        "</body>", "</html>", ""])


def target(slug, path):
    """Return the output path, refusing any symlink between the repo root and the file."""
    parts = ["website-refresh", "demos", slug] + ([path] if path else []) + ["index.html"]
    current = ROOT
    for part in parts:
        current = current / part
        if current.is_symlink():
            sys.exit("Refusing symlinked output path: %s" % current)
    if ROOT not in current.resolve().parents:
        sys.exit("Refusing output outside the repository: %s" % current)
    return current


def main():
    args = sys.argv[1:]
    if args not in ([], ["--check"]):
        sys.exit("usage: build_island_demos.py [--check]")
    outputs = []
    for make in (westshore, marigold, wildwake, hearth, ridgeline):
        brand = make()
        for path, _ in brand["nav"]:
            outputs.append((target(brand["slug"], path), document(brand, path).encode("utf-8")))
    if len(outputs) != 25:
        sys.exit("Expected 25 pages, built %d" % len(outputs))
    if args:
        stale = [p for p, data in outputs if not p.is_file() or p.read_bytes() != data]
        for p in stale:
            print("stale or missing: %s" % p.relative_to(ROOT))
        print("check: %d of 25 match" % (25 - len(stale)))
        sys.exit(1 if stale else 0)
    for p, data in outputs:
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(data)
        print(p.relative_to(ROOT))
    print("wrote 25 pages")


if __name__ == "__main__":
    main()
