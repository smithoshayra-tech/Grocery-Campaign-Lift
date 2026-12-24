"""One self-contained HTML dashboard built from outputs/ (no server, no external files)."""
import json, pandas as pd
from common import *

def read(n): return pd.read_csv(OUT / n, dtype={"campaign": str}).round(4)
def rec(n): return json.loads(read(n).to_json(orient="records"))

HTML = r"""<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Did the mailed campaigns lift spend?</title>
<style>
:root{--bg:#fff;--ink:#191919;--mut:#666;--line:#e3e3e3;--a:#257de0;--b:#f47230}
@media(prefers-color-scheme:dark){:root{--bg:#191919;--ink:#efefef;--mut:#9c9c9c;--line:#333;--a:#338ced;--b:#e76624}}
body{margin:0 auto;max-width:900px;padding:20px;background:var(--bg);color:var(--ink);font:15px/1.45 system-ui,sans-serif}
h1{font-size:24px;margin:0 0 4px}h2{font-size:17px;margin:28px 0 6px}p{margin:4px 0}.mut{color:var(--mut);font-size:13px}
.tiles{display:flex;gap:10px;flex-wrap:wrap;margin-top:14px}.tile{flex:1 1 180px;border:1px solid var(--line);border-radius:8px;padding:10px 12px}
.tile b{display:block;font-size:26px}select,input{font:inherit;background:var(--bg);color:var(--ink);border:1px solid var(--line);border-radius:6px;padding:4px 8px}
svg{width:100%;height:auto;display:block}svg text{fill:var(--mut);font-size:11px}table{border-collapse:collapse;width:100%;font-size:13px}
td,th{border-bottom:1px solid var(--line);padding:5px 8px;text-align:right}td:first-child,th:first-child{text-align:left}
.wrap{overflow-x:auto}#tip{position:fixed;display:none;background:var(--ink);color:var(--bg);padding:6px 9px;border-radius:6px;font-size:12px;pointer-events:none}
</style>
<h1>Did the mailed campaigns lift household spend?</h1>
<p>No lift can be shown. Mailed households were already pulling ahead before the campaign was mailed. Run a randomized holdout before crediting sales to mailings.</p>
<p class="mut">dunnhumby Complete Journey sample, 2017. Observational data: the retailer chose who was mailed.</p>
<p style="margin-top:14px"><label>Campaign <select id="c"></select></label></p>
<div class="tiles" id="tiles"></div>
<h2>Weekly gap: mailed minus comparable households</h2>
<p class="mut">Orange weeks are before the mailing, blue weeks are the campaign. Hover or tap a point.</p>
<svg id="gap" viewBox="0 0 860 300" role="img" aria-label="Weekly spend gap"></svg>
<h2>Every estimate for this campaign</h2><div class="wrap"><table id="est"></table></div>
<h2>Plan the next test</h2>
<p><label>Smallest weekly lift per household worth detecting: $<input id="d" type="number" min="0.5" step="0.5" value="2" style="width:80px"></label></p>
<p id="n"></p>
<h2>Who redeems a coupon? (tested on campaign 18)</h2><div class="wrap"><table id="model"></table></div>
<h2>Segments (campaign 8)</h2><div class="wrap"><table id="seg"></table></div>
<div id="tip"></div>
<script>
const D=__DATA__, $=s=>document.querySelector(s), money=v=>v==null?'n/a':(v<0?'-$':'$')+Math.abs(v).toFixed(2);
const table=(el,rows)=>el.innerHTML=rows.map((r,i)=>'<tr>'+r.map(c=>i?'<td>'+c+'</td>':'<th>'+c+'</th>').join('')+'</tr>').join('');
for(const r of D.results){const o=new Option(r.campaign+': '+r.label,r.campaign);$('#c').add(o)}
function draw(){const id=$('#c').value,r=D.results.find(x=>x.campaign===id),x=D.extra.find(x=>x.campaign===id);
$('#tiles').innerHTML=[['Raw gap, mailed vs not',money(r.naive_gap),'per household per week'],
['Adjusted estimate',money(r.did_overlap),'95% interval '+money(r.ci_low)+' to '+money(r.ci_high)],
['Same method before mailing',money(r.placebo),'should be near $0; it is not'],
['Extra after mailing',money(x.extra_after_mailing),'95% interval '+money(x.low)+' to '+money(x.high)]]
.map(t=>'<div class="tile">'+t[0]+'<b>'+t[1]+'</b><span class="mut">'+t[2]+'</span></div>').join('');
const g=D.gaps.filter(d=>d.campaign===id),lo=-9,hi=16,w0=g[0].week,w1=g[g.length-1].week,
X=w=>45+(w-w0)*(800/(w1-w0)),Y=v=>270-(v-lo)/(hi-lo)*255;
let s=`<rect x="${X(-8.5)}" y="15" width="${X(-.5)-X(-8.5)}" height="255" fill="var(--b)" opacity=".12"/><rect x="${X(-.5)}" y="15" width="${X(w1)-X(-.5)}" height="255" fill="var(--a)" opacity=".12"/>`;
for(const v of[-5,0,5,10,15])s+=`<line x1="45" x2="845" y1="${Y(v)}" y2="${Y(v)}" stroke="var(${v?'--line':'--mut'})"/><text x="8" y="${Y(v)+4}">${v<0?'-':''}$${Math.abs(v)}</text>`;
for(const d of g)if(d.week%4==0)s+=`<text x="${X(d.week)}" y="290" text-anchor="middle">${d.week}</text>`;
s+=`<polyline fill="none" stroke="var(--ink)" stroke-width="2" points="${g.map(d=>X(d.week)+','+Y(d.gap)).join(' ')}"/>`;
for(const d of g)s+=`<circle cx="${X(d.week)}" cy="${Y(d.gap)}" r="4" fill="var(--ink)"/><circle cx="${X(d.week)}" cy="${Y(d.gap)}" r="11" fill="transparent" data-t="Week ${d.week} (${d.period}): ${money(d.gap)}"/>`;
$('#gap').innerHTML=s;
table($('#est'),[['Method','Weekly $ difference'],['Mailed minus not mailed',money(r.naive_gap)],['Difference in differences, unweighted',money(r.did_unweighted)],
['Overlap weights (main)',money(r.did_overlap)],['Random forest weights',money(r.did_random_forest_weights)],['Matched pairs',money(r.did_matched)],
['Only this campaign',money(r.did_only_this_campaign)],['Spend capped at 99th percentile',money(r.did_capped_99th)],['Before mailing (placebo)',money(r.placebo)]])}
function power(){const d=+$('#d').value;if(!(d>0)){$('#n').textContent='Enter a lift above 0.';return}
$('#n').innerHTML=D.power.map(p=>p.analysis+': <b>'+Math.ceil(2*(2.8016*p.weekly_sd/d)**2).toLocaleString()+'</b> households per group').join('<br>')}
table($('#model'),[['Method','ROC AUC','Redeemers reached in top 20%']].concat(D.model.map(m=>[m.model,m.roc_auc.toFixed(3),m.redeemers_in_top_20pct+' of '+m.redeemers])));
table($('#seg'),[['Segment','Households','Weekly spend','Campaign estimate','Before mailing']].concat(D.prof.map(p=>{const e=D.seg.find(s=>s.segment===p.segment);
return[p.segment,p.households,money(p.weekly_spend),money(e.effect),money(e.placebo)]})));
document.addEventListener('pointerover',show);document.addEventListener('pointerdown',show);
function show(e){const t=e.target.dataset&&e.target.dataset.t,tip=$('#tip');if(!t){tip.style.display='none';return}
tip.textContent=t;tip.style.display='block';tip.style.left=Math.min(e.clientX+12,innerWidth-230)+'px';tip.style.top=(e.clientY-34)+'px'}
$('#c').onchange=draw;$('#d').oninput=power;draw();power();
</script></html>"""

def main():
    power = read("power.csv").drop_duplicates("analysis")
    data = {"results": rec("campaign_results.csv"), "extra": rec("extra_after_mailing.csv"),
            "gaps": rec("weekly_gaps.csv"), "model": rec("model_comparison.csv"),
            "seg": rec("segment_effects.csv"), "prof": rec("segment_profiles.csv"),
            "power": json.loads(power.to_json(orient="records"))}
    (ROOT / "dashboard.html").write_text(HTML.replace("__DATA__", json.dumps(data)))

if __name__ == "__main__":
    main()
