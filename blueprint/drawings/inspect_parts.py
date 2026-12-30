"""Generate a self-contained component browser from this checkout. Python 3.10+."""
from pathlib import Path
import csv
import json

D = Path(__file__).resolve().parent

def data(filename):
    with (D.parent / filename).open(encoding="utf8") as f:
        return list(csv.DictReader(f))

def make():
    values = [data(path) for path in ('data/placement.csv','electrical/hardware.csv','mechanical/interfaces.csv')]
    return PAGE.replace('/*DATA*/', json.dumps(values, separators=(',',':')).replace('<',r'\u003c'))

PAGE = """<!DOCTYPE html>
<html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none';script-src 'unsafe-inline';style-src 'unsafe-inline';base-uri 'none';form-action 'none'">
<title>gpTARS MK1 · Placement explorer</title>
<style>
*{box-sizing:border-box}body{font:16px/1.45 system-ui,sans-serif;color:#112d50;background:white;max-width:1260px;margin:auto;padding:3vw}
header,nav,.label,footer{display:flex;justify-content:space-between;align-items:center;gap:12px;flex-wrap:wrap}
header{border-bottom:2px solid;padding-bottom:16px}b,h2{color:#0050dc}header b{font-size:24px}
small,.label,h2{font:600 13px/1.5 system-ui;letter-spacing:.04em;text-transform:uppercase}h1{font-size:clamp(23px,3vw,36px);letter-spacing:-.03em;margin:10px 0 22px;line-height:1.1}
h2{margin:26px 0 8px}nav{padding:24px 0}select,button{font:inherit;border:1px solid #97aec9;padding:9px 12px;border-radius:5px;background:white;color:inherit;cursor:pointer;max-width:100%}
select{flex:1 1 260px;font-weight:600}button:hover,button[aria-pressed=true]{background:#004edb;color:white}
main{display:grid;grid-template-columns:1.2fr 1fr;gap:4%}figure{margin:0}svg{display:block;width:100%;max-height:59vh;background:#f5f9ff}
p{margin:8px 0 14px}.label,footer,figcaption{color:#465d75;font-size:13px}.label{margin-top:6px}
.row{border-top:1px solid #d1dce8;padding:9px 0}.row button{font-size:14px;margin-right:8px}
footer{margin-top:28px;padding:16px 0;border-top:1px solid #9bb1c9}figcaption{padding:12px 0}
em{color:#a33b15;font-style:normal}output{font-variant-numeric:tabular-nums}button:focus-visible,select:focus-visible{outline:3px solid #019975}
@media(max-width:760px){main{display:block}svg{height:46vh}nav{gap:6px}nav button{font-size:14px}}
</style>
<header><b>gpTARS</b><small>MK1 &nbsp; / &nbsp; C03 &nbsp; + &nbsp; Placement explorer</small><small><em>Design review only</em></small></header>
<nav><select id="part" aria-label="Select a component group"></select>
<button data-view="0">Front</button><button data-view="1">Side</button><button data-view="2">Plan</button></nav>
<main><figure>
<svg id="plot" viewBox="0 0 580 560" role="img" aria-label="Neutral projected envelopes"></svg>
<figcaption>Blue marks the selected box. Grey shows the three pod zones. The dashed lines cross at the box centre. All dimensions are in millimetres.</figcaption>
<nav style="padding:0"><button data-id="P36">Camera</button><button data-id="P52">Pack</button><button data-id="P53">Board</button><button data-id="P60">Loom</button></nav>
</figure>
<section aria-live="polite"><div class="label" id="label"></div><h1 id="title"></h1>
<div id="dims"></div><h2>Hardware schedule</h2><div id="hardware"></div>
<h2>Interfaces under review</h2><div id="pairs"></div></section></main>
<footer><span>Neutral bounding boxes only. A projected overlap cannot establish a collision or fit.</span><span>30 Dec 2026 &nbsp; / &nbsp; 66 groups</span></footer>
<script>
'use strict';
const [parts,bom,pairs]=/*DATA*/;
const el=id=>document.getElementById(id);
const part=el('part');
for(const p of parts)part.add(new Option(p.id+'   /   '+p.group,p.id));
let view=0;
function go(id){part.value=id;render()}
function row(parent,text,link){
 const d=document.createElement('div');
 d.className='row';
 if(link){const b=document.createElement('button');b.textContent=link;b.onclick=()=>go(link);d.append(b)}
 d.append(document.createTextNode(text));el(parent).append(d);
}
function render(){
 const p=parts.find(z=>z.id===part.value);
 const n=['x','y','z','width','height','depth'].map(k=>Number(p[k+'_mm']));
 const [a,b]=[[0,1],[2,1],[0,2]][view];
 const sx=u=>290+1.89*u,sy=v=>280-1.89*(v-(b===1?127:0));
 let svg='<defs><pattern id="squares" width="37.8" height="37.8" patternUnits="userSpaceOnUse"><path d="M0 37.8V0H37.8" fill="none" stroke="#d4e2f2"/></pattern></defs><rect width="580" height="560" fill="url(#squares)"/>';
 function box(t,on){
  const x=sx(t[a]-t[a+3]/2),y=sy(t[b]+t[b+3]/2);
  return '<rect x="'+x+'" y="'+y+'" width="'+t[a+3]*1.89+'" height="'+t[b+3]*1.89+'" stroke="'+(on?'#004bdf':'#8fa9c8')+'" fill="'+(on?'#005afe':'#c2d0df')+'" fill-opacity=".16" stroke-width="'+(on?2.4:1.3)+'"/>';
 }
 for(const x of (view===1?[0]:[-88.9,0,88.9]))svg+=box([x,127,0,x===0?110:65,254,65],false);
 const X=sx(n[a]),Y=sy(n[b]);
 svg+=box(n,true)+'<path d="M15 '+Y+'H565 M'+X+' 25V542" stroke="#004bdf" stroke-dasharray="4 5"/><circle cx="'+X+'" cy="'+Y+'" r="4" fill="#004bdf"/>';
 svg+='<text x="16" y="20" font-size="13" fill="#304a69">+'+'XYZ'[b]+' up</text><text x="564" y="548" text-anchor="end" fill="#304a69" font-size="13">+'+'XYZ'[a]+' right</text>';
 el('plot').innerHTML=svg;
 el('label').textContent=p.id+'   /   Bench review · '+p.bench_review;
 el('title').textContent=p.group;
 for(const k of ['dims','hardware','pairs'])el(k).replaceChildren();
 row('dims','Centre (X, Y, Z)     '+n.slice(0,3).map(v=>v.toFixed(3)).join('  /  '));
 row('dims','W × H × D     '+n.slice(3).map(v=>v.toFixed(3)).join(' × '));
 for(const r of bom.filter(t=>p.bom_refs.split(' ').includes(t.id)))row('hardware',r.id+' · '+r.item+' · '+r.order_state+'. '+r.outstanding_evidence);
 const rr=pairs.filter(r=>[r.part_a,r.part_b].includes(p.id));
 for(const r of rr)row('pairs',[r.static_review,r.swept_result,'Physical check open'].filter(Boolean).join(' · '),p.id===r.part_a?r.part_b:r.part_a);
 if(!rr.length)row('pairs','No listed pair. Physical clearance remains unverified.');
 for(const b of document.querySelectorAll('[data-view]'))b.setAttribute('aria-pressed',Number(b.dataset.view)===view);
}
part.onchange=render;
for(const b of document.querySelectorAll('[data-view]'))b.onclick=()=>{view=Number(b.dataset.view);render()};
for(const b of document.querySelectorAll('[data-id]'))b.onclick=()=>go(b.dataset.id);
go('P36');
</script></html>
"""

if __name__ == '__main__':
    (D/'gpTARS-Placement.html').write_text(make(), encoding='utf8')
