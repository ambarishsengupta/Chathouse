"""Build the one-file dashboard from output/metrics/bundle.json (written by run_full_pipeline.py).
Writes dashboard/chathouse_medallion_dashboard.html. No libraries; charts are hand-drawn SVG."""
import json, collections
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
B = json.loads((ROOT / "output" / "metrics" / "bundle.json").read_text())
d=B["gold_daily_activity"]
daily=[[x["event_date"][:10],x["conversations"],x["heavy_ip_conversations"],x["active_hashed_ips"],x["active_hashed_ips_excl_heavy"]] for x in d]
mm=collections.defaultdict(lambda:[0,0,0])
for x in B["gold_model_mix_daily"]:
    k=x["event_date"][:7]; f=0 if x["model"].startswith("gpt-3.5") else 1
    mm[k][f]+=x["conversations"]
models=[[k,v[0],v[1]] for k,v in sorted(mm.items())]
hourly=[[x["iso_weekday"],x["hour_utc"],x["conversations"]] for x in B["gold_hourly_pattern"]]
rr=B["gold_return_rates"]
ret=[[x["cohort_date"][:10],x["new_hashed_ips"],x["returned_within_7_days"]] for x in rr]
lang=[[x["language"],x["conversations"]] for x in B["gold_language_mix"][:10]]
ctry=[[x["country"],x["conversations"]] for x in B["gold_country_mix"][:10]]
turns=[[x["turn_bucket"],x["conversations"]] for x in B["gold_turns_distribution"]]
conc=[[x["conversations_per_ip"],x["hashed_ips"],int(x["conversations"])] for x in B["gold_user_concentration"]]
dq=[[x["check"],x["dimension"],x["failed"],x["total"],x["limit"],x["status"]] for x in B["dq"]]
rec=[[x["check"],x["gold"],x["silver"],x["match"]] for x in B["recon"]]
out=dict(rows=B["rows"],span=B["span"],distinct=B["distinct"],daily=daily,models=models,hourly=hourly,ret=ret,lang=lang,ctry=ctry,turns=turns,conc=conc,dq=dq,rec=rec,heavy=B["heavy"],prompt=B["prompt"],timings=B["timings"],
 nlang=B["distinct"]["languages"],nctry=B["distinct"]["countries"]-1)
TEMPLATE = r'''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Chathouse: medallion pipeline dashboard</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:ital,wght@0,400;0,500;0,600;1,400&display=swap" rel="stylesheet">
<style>
/* Chathouse dashboard. Colours live on :root. Square corners, hairlines, no gradients. One file, no libraries. */
:root {
  --bg:#fff; --text:#0a0a0a; --muted:#595959; --hairline:#d4d4d4; --rule:#0B1F4D;
  --navy:#0B1F4D; --navy-2:#1C3A7A; --navy-tint:#E8EDF7; --paper:#FBFBF7; --grey-line:#bdbdbd;
  --red:#D32F2F; --red-tint:#FBE9E9; --gold:#B8860B; --green:#2E7D32; --green-tint:#E6F2E7; --white:#fff; --ink:#000;
  --navy-soft:color-mix(in srgb,var(--navy) 60%,var(--white)); --navy-pale:color-mix(in srgb,var(--navy) 22%,var(--white));
  --font:'IBM Plex Mono',ui-monospace,'SF Mono',Menlo,Consolas,'Liberation Mono',monospace; --track:-0.045em;
}
*{box-sizing:border-box;border-radius:0}
html,body{margin:0;height:100%;background:var(--white);overflow:hidden}
body{font:400 12px/1.4 var(--font);color:var(--text)}
button{font:inherit;color:inherit}
b,strong{font-weight:600}
p{margin:0}
.stage{position:absolute;left:50%;top:50%;width:1280px;height:720px;margin:-360px 0 0 -640px;transform-origin:center center;background:var(--bg);overflow:hidden}

.topbar{position:absolute;left:0;right:0;top:0;height:40px;display:flex;align-items:center;justify-content:space-between;padding:0 24px;border-bottom:1px solid var(--rule);background:var(--white);z-index:5}
.brand{font-size:18px;font-weight:500;letter-spacing:var(--track);color:var(--navy)}
.brand i{font-style:normal;color:var(--red)}
.stagebar{display:flex;gap:16px;align-items:flex-end}
.ngrp .nlab{font-size:9px;line-height:11px;text-transform:uppercase;letter-spacing:.06em;color:var(--muted);border-bottom:1px solid var(--hairline);padding-bottom:1px;margin-bottom:2px}
.ngrp.on .nlab{color:var(--navy);font-weight:600;border-bottom-color:var(--navy)}
.nrow{display:flex;gap:12px}
.st{background:none;border:0;border-bottom:2px solid transparent;cursor:pointer;font-size:11px;line-height:14px;text-transform:uppercase;color:var(--muted);padding:1px 0;letter-spacing:.02em}
.st:hover{color:var(--navy)}
.st.on{color:var(--navy);font-weight:600;border-bottom-color:var(--navy)}

.slides{position:absolute;left:0;right:0;top:40px;bottom:36px}
.slide{position:absolute;inset:0;padding:14px 24px 0;display:none;overflow:hidden}
.slide.active{display:block}
.kick{font-size:11px;text-transform:uppercase;color:var(--muted);letter-spacing:.04em;line-height:16px}
h1,h2{font-weight:500;text-transform:uppercase;margin:0;color:var(--navy)}
h2.title{font-size:24px;line-height:28px;letter-spacing:var(--track);margin:0 0 6px}
.sub{color:var(--muted);font-size:12px;margin:0 0 10px}
.lead{font-size:16px;line-height:24px}
.tag{display:inline-block;font-size:10px;text-transform:uppercase;letter-spacing:.03em;background:var(--navy);color:var(--white);padding:1px 6px;line-height:15px;margin-right:6px}
.tag.red{background:var(--red)} .tag.green{background:var(--green)} .tag.ghost{background:var(--navy-tint);color:var(--navy)}
.label{font-size:10px;text-transform:uppercase;letter-spacing:.04em;color:var(--muted);margin-bottom:4px}
.tabs{display:flex;gap:22px;align-items:center;border-bottom:1px solid var(--hairline);margin-bottom:8px}
.tab{background:none;border:0;border-bottom:2px solid transparent;padding:6px 0 5px;font-size:13px;text-transform:uppercase;font-weight:500;letter-spacing:-.02em;cursor:pointer;color:var(--muted);margin-bottom:-1px}
.tab:hover,.tab.on{color:var(--navy);border-bottom-color:var(--navy)}
:focus-visible{outline:2px solid var(--navy-2);outline-offset:2px}

@keyframes rise{from{opacity:0;transform:translateY(8px)}to{opacity:1;transform:none}}
@keyframes grow{from{transform:scaleY(0)}to{transform:scaleY(1)}}
@keyframes growx{from{transform:scaleX(0)}to{transform:scaleX(1)}}
@keyframes draw{from{stroke-dashoffset:var(--len)}to{stroke-dashoffset:0}}
.slide.play .rv{animation:rise .5s cubic-bezier(.2,.7,.2,1) backwards;animation-delay:calc(var(--i,0)*50ms)}
.slide.play .gy{transform-origin:50% 100%;transform-box:fill-box;animation:grow .6s cubic-bezier(.2,.7,.2,1) backwards;animation-delay:calc(var(--i,0)*6ms + 150ms)}
.slide.play .gx{transform-origin:0 50%;transform-box:fill-box;animation:growx .6s cubic-bezier(.2,.7,.2,1) backwards;animation-delay:calc(var(--i,0)*40ms + 150ms)}
.slide.play .ln{stroke-dasharray:var(--len);animation:draw 1.1s ease-out backwards;animation-delay:.2s}
@media (prefers-reduced-motion:reduce){.slide.play .rv,.slide.play .gy,.slide.play .gx,.slide.play .ln{animation:none}}

.tip{position:absolute;z-index:60;max-width:340px;background:var(--navy);color:var(--white);padding:8px 10px;font-size:11px;line-height:1.4;pointer-events:none}
.tip[hidden]{display:none} .tip small{opacity:.8}

.bottombar{position:absolute;left:0;right:0;bottom:0;height:36px;display:flex;align-items:center;gap:8px;padding:0 24px;border-top:1px solid var(--hairline);background:var(--white);z-index:5}
.progress{position:absolute;left:0;right:0;top:-1px;height:2px}
.progress i{display:block;height:2px;width:0;background:var(--navy);transition:width .3s ease}
.navbtn{background:var(--white);border:1px solid var(--navy);color:var(--navy);height:24px;min-width:32px;padding:0 10px;font-size:11px;text-transform:uppercase;cursor:pointer;transition:background-color .12s linear,color .12s linear}
.navbtn:hover{background:var(--navy);color:var(--white)}
.counter{font-size:12px;font-weight:500;letter-spacing:.02em;min-width:62px;text-align:center}
.spacer{flex:1}
.hint{font-size:10px;color:var(--muted);text-transform:uppercase}
.credit{font-size:10px;color:var(--muted)}
.credit a{color:var(--navy)}

.grid-overlay{position:absolute;inset:0;background:var(--white);z-index:40;padding:20px 24px}
.grid-overlay[hidden]{display:none}
.grid-head{display:flex;justify-content:space-between;align-items:center;font-size:20px;text-transform:uppercase;letter-spacing:var(--track);color:var(--navy);margin-bottom:14px}
.grid-wrap{display:grid;grid-template-columns:repeat(3,1fr);gap:10px}
.gcard{text-align:left;background:var(--white);border:1px solid var(--hairline);padding:12px;height:84px;display:flex;flex-direction:column;justify-content:space-between;cursor:pointer;transition:background-color .12s,color .12s}
.gcard:hover,.gcard.cur{background:var(--navy);color:var(--white);border-color:var(--navy)}
.gn{font-size:11px;opacity:.7}.gt{font-size:13px;font-weight:500;text-transform:uppercase;letter-spacing:-.02em}.gs{font-size:10px;text-transform:uppercase;opacity:.7}

/* ---- title ---- */
.s-title.active{display:flex;flex-direction:column;justify-content:center;padding-top:0;padding-bottom:16px}
.s-title h1{font-size:54px;line-height:56px;letter-spacing:-.05em;max-width:1100px;margin:12px 0 30px}
.counters{display:flex;align-items:flex-end;gap:22px;border-top:1px solid var(--rule);border-bottom:1px solid var(--rule);padding:16px 0;margin-bottom:24px}
.cnt b{display:block;font-size:46px;line-height:48px;font-weight:500;letter-spacing:var(--track);color:var(--navy)}
.cnt span{font-size:12px;text-transform:uppercase;color:var(--muted)}
.dot{font-size:28px;color:var(--hairline);padding-bottom:14px}
.s-title .lead{max-width:960px;font-size:19px;line-height:28px}
.s-title .lead b{color:var(--navy);background:var(--navy-tint);padding:0 4px}
.titlestages{display:flex;gap:10px;margin-top:30px}
.tchip{flex:1;font-size:15px;font-weight:500;text-transform:uppercase;color:var(--navy);letter-spacing:-.02em;border:1px solid var(--navy);border-top:5px solid var(--navy);background:var(--navy-tint);padding:8px 10px;cursor:pointer;transition:background-color .12s,color .12s}
.tchip:hover{background:var(--navy);color:var(--white)}
.tchip small{display:block;font-size:10px;font-weight:400;opacity:.75;letter-spacing:0;margin-top:2px}

/* ---- cards and stat rows ---- */
.stats{display:grid;gap:10px;margin-bottom:10px}
.stat{border:1px solid var(--hairline);border-top:4px solid var(--navy);padding:8px 12px;background:var(--white)}
.stat.red{border-top-color:var(--red)} .stat.gold{border-top-color:var(--gold)} .stat.green{border-top-color:var(--green)}
.stat b{display:block;font-size:34px;line-height:38px;font-weight:500;letter-spacing:var(--track);color:var(--navy)}
.stat.red b{color:var(--red)}
.stat span{font-size:10px;text-transform:uppercase;color:var(--muted);letter-spacing:.03em}
.panel{border:1px solid var(--hairline);background:var(--white);padding:10px 12px}
.panel.paper{background-color:var(--paper)}
.note{border-left:3px solid var(--navy);padding:4px 0 4px 12px;font-size:13px;line-height:20px}
.note.red{border-left-color:var(--red)}
svg{display:block;overflow:visible}
svg text{font-family:var(--font)}
.ax{font-size:10px;fill:var(--muted)}
.axl{font-size:10px;fill:var(--muted);text-transform:uppercase;letter-spacing:.04em}
.gridl{stroke:var(--hairline);stroke-width:1}
.hov{cursor:pointer}
.hov:hover{opacity:.78}

/* ---- pipeline ---- */
.flow{display:grid;grid-template-columns:repeat(5,1fr);gap:26px;margin:4px 0 14px;position:relative}
.box{border:1px solid var(--navy);border-top:5px solid var(--navy);background:var(--navy-tint);padding:12px 14px;position:relative;min-height:150px}
.box.raw{border-top-color:var(--grey-line);background:#f3f3f3;border-color:var(--grey-line)}
.box.bronze{border-top-color:#9a6a3a} .box.silver{border-top-color:#6b7a8f} .box.gold{border-top-color:var(--gold)} .box.dash{border-top-color:var(--navy);background:var(--navy);color:var(--white)}
.box .l{font-size:10px;text-transform:uppercase;color:var(--muted);letter-spacing:.05em}
.box.dash .l{color:#c9d3ea}
.box b{display:block;font-size:21px;line-height:24px;font-weight:500;letter-spacing:var(--track);margin:2px 0 4px;color:var(--navy)}
.box.dash b{color:var(--white)}
.box p{font-size:12px;line-height:17px}
.box .gap{margin-top:6px;font-size:10px;text-transform:uppercase;color:var(--red);font-weight:600}
.box.dash .gap{color:#ffb3b3}
.box:not(:last-child)::after{content:"→";position:absolute;right:-22px;top:50%;margin-top:-12px;font-size:20px;color:var(--navy)}
table.t{width:100%;border-collapse:collapse;font-size:11px}
table.t th{font-size:10px;text-transform:uppercase;letter-spacing:.04em;color:var(--muted);text-align:left;font-weight:500;padding:4px 8px;border-bottom:1px solid var(--navy)}
table.t td{padding:7px 8px;border-bottom:1px solid var(--hairline);vertical-align:middle}
table.t tr:nth-child(even) td{background:color-mix(in srgb,var(--navy) 4%,var(--white))}
table.t.rec td{padding:4px 8px}
table.t td.n,table.t th.n{text-align:right;font-variant-numeric:tabular-nums}
.ok{color:var(--green);font-weight:600}.bad{color:var(--red);font-weight:600}
.chip{display:inline-block;font-size:10px;text-transform:uppercase;padding:0 6px;line-height:16px;color:var(--white);background:var(--green)}
.chip.fail{background:var(--red)}
.bar{position:relative;height:10px;background:var(--navy-tint);width:100%}
.bar i{position:absolute;left:0;top:0;bottom:0;background:var(--navy)}
.bar i.red{background:var(--red)}
.bar u{position:absolute;top:-3px;bottom:-3px;width:2px;background:var(--ink)}

/* ---- recommendation ---- */
.pb0{background:var(--navy);color:var(--white);padding:24px 28px 28px;margin-bottom:18px}
.pb0 .tag{background:var(--white);color:var(--navy);margin-bottom:8px}
.pb0 p{font-size:29px;line-height:38px;font-weight:500;letter-spacing:-.04em;text-transform:uppercase;max-width:1160px}
.pb0 p em{font-style:normal;background:var(--red);padding:0 5px}
.three{display:grid;grid-template-columns:repeat(3,1fr);gap:10px}
.four{display:grid;grid-template-columns:repeat(4,1fr);gap:10px}
.cell{border:1px solid var(--hairline);border-top:4px solid var(--navy);padding:12px 14px;background:var(--white);min-height:112px}
.cell b.h{display:block;font-size:13px;text-transform:uppercase;letter-spacing:-.03em;color:var(--navy);margin-bottom:4px}
.cell p{font-size:12px;line-height:18px}
.big{font-size:22px !important;line-height:28px !important;font-weight:500;letter-spacing:-.03em;color:var(--navy)}
.toggle{display:inline-flex;border:1px solid var(--navy)}
.toggle button{background:var(--white);border:0;padding:4px 10px;font-size:10px;text-transform:uppercase;cursor:pointer;color:var(--navy)}
.toggle button.on{background:var(--navy);color:var(--white)}
.legend{display:flex;gap:16px;font-size:10px;text-transform:uppercase;color:var(--muted);align-items:center}
.legend i{display:inline-block;width:10px;height:10px;margin-right:5px;vertical-align:-1px}
.cols2{display:grid;grid-template-columns:1fr 1fr;gap:14px}
</style>
</head>
<body>
<div class="stage" id="stage">
  <div class="topbar">
    <div class="brand">Chat<i>house</i></div>
    <div class="stagebar" id="stagebar"></div>
  </div>
  <div class="slides" id="slides">

    <!-- 0 title -->
    <section class="slide s-title" data-name="Overview" data-group="Start">
      <div class="kick rv" style="--i:0">Medallion pipeline dashboard · WildChat-1M · 14 of 14 files</div>
      <h1 class="rv" style="--i:1">One trusted view of chat product usage</h1>
      <div class="counters rv" style="--i:2">
        <div class="cnt"><b data-count="rows.bronze_conv">0</b><span>Conversations</span></div><div class="dot">·</div>
        <div class="cnt"><b data-count="rows.silver_utt">0</b><span>Turns</span></div><div class="dot">·</div>
        <div class="cnt"><b data-count="rows.dim_user">0</b><span>Hashed IPs</span></div><div class="dot">·</div>
        <div class="cnt"><b data-count="distinct.days">0</b><span>Days with data</span></div><div class="dot">·</div>
        <div class="cnt"><b data-count="distinct.languages">0</b><span>Languages</span></div>
      </div>
      <p class="lead rv" style="--i:3"><b id="lead1"></b> The pipeline cleans <b id="lead2"></b> of the raw rows and flags the heavy IPs that distort volume. Use the tabs above or the arrow keys to move.</p>
      <div class="titlestages rv" style="--i:4" id="tstages"></div>
    </section>

    <!-- 1 pipeline -->
    <section class="slide" data-name="Pipeline" data-group="Build">
      <div class="kick rv" style="--i:0">1 · Build</div>
      <h2 class="title rv" style="--i:1">Five layers from raw file to decision</h2>
      <p class="sub rv" style="--i:2">Every layer keeps its row count. The log below checks that gold ties back to silver and bronze.</p>
      <div class="flow rv" style="--i:3" id="flow"></div>
      <div class="cols2 rv" style="--i:4">
        <div class="panel"><div class="label">Reconciliation: 10 checks</div><table class="t rec" id="rectab"></table></div>
        <div>
          <div class="stats" style="grid-template-columns:1fr 1fr">
            <div class="stat green"><b id="recok">0</b><span>Checks matched</span></div>
            <div class="stat"><b id="tsec">0</b><span>Seconds, silver and gold build</span></div>
          </div>
          <div class="note">Bronze is a view over 14 Parquet files, so no data is copied. Silver flattens turns and flags empty inputs and heavy IPs. Gold holds eight tables, one per business question.</div>
        </div>
      </div>
    </section>

    <!-- 2 quality -->
    <section class="slide" data-name="Quality" data-group="Build">
      <div class="kick rv" style="--i:0">2 · Trust</div>
      <h2 class="title rv" style="--i:1" id="dqtitle">Data quality</h2>
      <p class="sub rv" style="--i:2">Each rule has a limit. The black tick on a bar marks the limit. A bar past the tick is a failure.</p>
      <div class="panel rv" style="--i:3"><table class="t" id="dqtab"></table></div>
      <div class="note red rv" style="--i:4;margin-top:10px" id="dqnote"></div>
    </section>

    <!-- 3 daily -->
    <section class="slide" data-name="Daily volume" data-group="Findings">
      <div class="kick rv" style="--i:0">3 · Finding F1</div>
      <h2 class="title rv" style="--i:1">Volume swings, and heavy IPs drive the spikes</h2>
      <div class="stats rv" style="--i:2;grid-template-columns:repeat(4,1fr)" id="dstats"></div>
      <div class="panel rv" style="--i:3">
        <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:6px">
          <div class="toggle" id="dtoggle"><button class="on" data-v="conv">Conversations</button><button data-v="ips">Active IPs</button></div>
          <div class="legend" id="dlegend"></div>
        </div>
        <div id="dchart"></div>
      </div>
    </section>

    <!-- 4 heavy -->
    <section class="slide" data-name="Heavy IPs" data-group="Findings">
      <div class="kick rv" style="--i:0">4 · Finding F2</div>
      <h2 class="title rv" style="--i:1" id="htitle">Heavy IPs</h2>
      <div class="cols2" style="grid-template-columns:7fr 5fr">
        <div class="panel rv" style="--i:2">
          <div style="display:flex;justify-content:space-between;margin-bottom:6px"><div class="label">Share of hashed IPs and share of conversations, by conversations per IP</div>
          <div class="legend"><span><i style="background:var(--navy-pale)"></i>IPs</span><span><i style="background:var(--navy)"></i>Conversations</span></div></div>
          <div id="cchart"></div>
        </div>
        <div>
          <div class="stats" style="grid-template-columns:1fr 1fr 1fr">
            <div class="stat red rv" style="--i:3"><b id="h1">0</b><span>Heavy IPs</span></div>
            <div class="stat red rv" style="--i:4"><b id="h2">0</b><span>Of IPs</span></div>
            <div class="stat red rv" style="--i:5"><b id="h3">0</b><span>Of conversations</span></div>
          </div>
          <div class="panel paper rv" style="--i:6"><div class="label">Daily average, all IPs and without heavy IPs</div><div id="wchart"></div></div>
          <div class="note red rv" style="--i:7;margin-top:10px" id="hnote"></div>
        </div>
      </div>
    </section>

    <!-- 5 engagement -->
    <section class="slide" data-name="Engagement" data-group="Findings">
      <div class="kick rv" style="--i:0">5 · Finding F3</div>
      <h2 class="title rv" style="--i:1" id="etitle">Engagement</h2>
      <div class="cols2">
        <div class="panel rv" style="--i:2"><div class="label">Share of conversations by number of turns</div><div id="tchart"></div></div>
        <div class="panel rv" style="--i:3"><div class="label">New IPs that return within 7 days (28-day moving average)</div><div id="rchart"></div></div>
      </div>
      <div class="stats rv" style="--i:4;grid-template-columns:repeat(4,1fr);margin-top:10px" id="estats"></div>
    </section>

    <!-- 6 who and what -->
    <section class="slide" data-name="Who and what" data-group="Findings">
      <div class="kick rv" style="--i:0">6 · Mix</div>
      <h2 class="title rv" style="--i:1">Who sends the chats, and to which model</h2>
      <div class="three">
        <div class="panel rv" style="--i:2"><div class="label">Top 10 languages</div><div id="lchart"></div></div>
        <div class="panel rv" style="--i:3"><div class="label">Top 10 countries</div><div id="nchart"></div></div>
        <div class="panel rv" style="--i:4"><div class="label">Model family share by month</div><div id="mchart"></div>
          <div class="legend" style="margin-top:6px"><span><i style="background:var(--navy)"></i>GPT-3.5</span><span><i style="background:var(--red)"></i>GPT-4</span></div></div>
      </div>
      <div class="note rv" style="--i:5;margin-top:10px" id="mixnote"></div>
    </section>

    <!-- 7 hourly -->
    <section class="slide" data-name="Time of day" data-group="Findings">
      <div class="kick rv" style="--i:0">7 · Rhythm</div>
      <h2 class="title rv" style="--i:1" id="ttitle">When people chat</h2>
      <p class="sub rv" style="--i:2">Conversations by weekday and hour in UTC. A darker cell means more conversations.</p>
      <div class="panel paper rv" style="--i:3"><div id="hchart"></div></div>
    </section>

    <!-- 8 recommendation -->
    <section class="slide" data-name="Decision" data-group="Act">
      <div class="kick rv" style="--i:0">8 · Recommendation</div>
      <div class="pb0 rv" style="--i:1"><span class="tag">Because the data shows</span>
        <p id="rec"></p></div>
      <div class="three rv" style="--i:2">
        <div class="cell"><b class="h">Owner</b><p class="big">Product Analytics lead</p></div>
        <div class="cell"><b class="h">Success metric</b><p class="big">100% of weekly volume figures shown in both versions</p></div>
        <div class="cell"><b class="h">Expected effect</b><p class="big" id="eff"></p></div>
      </div>
      <div class="kick rv" style="--i:3;margin:14px 0 6px">Governance</div>
      <div class="four rv" style="--i:4">
        <div class="cell"><b class="h">Licence</b><p>ODC-BY 1.0. Credit goes to the Allen Institute for AI and Zhao et al. (2024).</p></div>
        <div class="cell"><b class="h">Privacy</b><p>IPs are hashed in the source. This dashboard shows counts only and no message text.</p></div>
        <div class="cell"><b class="h">Bias</b><p>One free chatbot service. English, Chinese and Russian dominate. Small languages are thin.</p></div>
        <div class="cell"><b class="h">Limit</b><p>We chose the 100-conversation cutoff ourselves. A hashed IP is not a person.</p></div>
      </div>
    </section>
  </div>

  <div class="bottombar">
    <div class="progress"><i id="prog"></i></div>
    <button class="navbtn" id="prev">◀ Prev</button><div class="counter" id="counter">1 / 9</div><button class="navbtn" id="next">Next ▶</button>
    <button class="navbtn" id="gridbtn">Grid</button>
    <div class="spacer"></div>
    <div class="credit">Data: <a href="https://huggingface.co/datasets/allenai/WildChat-1M" target="_blank" rel="noopener">WildChat-1M</a>, Allen Institute for AI, ODC-BY 1.0 · Team Chathouse · <a href="https://github.com/ambarishsengupta/Chathouse" target="_blank" rel="noopener">github.com/ambarishsengupta/Chathouse</a></div>
    <div class="hint">← → keys · G grid</div>
  </div>
  <div class="grid-overlay" id="grid" hidden>
    <div class="grid-head"><span>All views</span><button class="navbtn" id="gridclose">Close</button></div>
    <div class="grid-wrap" id="gridwrap"></div>
  </div>
  <div class="tip" id="tip" hidden></div>
</div>

<script type="application/json" id="data">__DATA__</script>
<script>
(function(){
"use strict";
const D=JSON.parse(document.getElementById('data').textContent);
const $=s=>document.querySelector(s), $$=s=>[...document.querySelectorAll(s)];
const NS='http://www.w3.org/2000/svg';
const f0=n=>Math.round(n).toLocaleString('en-US');
const pc=(v,d=1)=>(100*v).toFixed(d)+'%';
const C={navy:'#0B1F4D',navy2:'#1C3A7A',pale:'#B9C3DA',tint:'#E8EDF7',red:'#D32F2F',gold:'#B8860B',grey:'#d4d4d4',muted:'#595959'};
function S(tag,attrs,parent,text){const e=document.createElementNS(NS,tag);for(const k in attrs)e.setAttribute(k,attrs[k]);if(text!=null)e.textContent=text;if(parent)parent.appendChild(e);return e}
const stage=$('#stage'), tip=$('#tip');
function scaleStage(){const k=Math.min(innerWidth/1280,innerHeight/720);stage.style.transform='scale('+k+')'}
addEventListener('resize',scaleStage);scaleStage();
function showTip(e,html){tip.innerHTML=html;tip.hidden=false;const r=stage.getBoundingClientRect(),k=r.width/1280;let x=(e.clientX-r.left)/k+14,y=(e.clientY-r.top)/k+14;const w=tip.offsetWidth,h=tip.offsetHeight;if(x+w>1270)x=(e.clientX-r.left)/k-w-14;if(y+h>712)y=(e.clientY-r.top)/k-h-14;tip.style.left=x+'px';tip.style.top=y+'px'}
function hideTip(){tip.hidden=true}
function hov(el,html){el.classList.add('hov');el.addEventListener('mousemove',e=>showTip(e,html));el.addEventListener('mouseleave',hideTip)}
function niceMax(v){const p=Math.pow(10,Math.floor(Math.log10(v)));const m=v/p;return (m<=1?1:m<=2?2:m<=2.5?2.5:m<=5?5:10)*p}
function yAxis(g,w,h,max,ticks,fmt){const n=ticks;for(let i=0;i<=n;i++){const v=max*i/n,y=h-h*i/n;S('line',{x1:0,x2:w,y1:y,y2:y,class:'gridl'},g);S('text',{x:-8,y:y+3,'text-anchor':'end',class:'ax'},g,fmt?fmt(v):f0(v))}}

/* ---- derived numbers ---- */
const R=D.rows, H=D.heavy, dl=D.daily;
const mid=dl.slice(1,-1);
const avg=a=>a.reduce((s,x)=>s+x,0)/a.length;
const validTotal=dl.reduce((s,x)=>s+x[1],0);
const heavyConv=dl.reduce((s,x)=>s+x[2],0);
const avgConv=avg(mid.map(x=>x[1])), avgEx=avg(mid.map(x=>x[1]-x[2]));
const avgIp=avg(mid.map(x=>x[3])), avgIpEx=avg(mid.map(x=>x[4]));
const peak=mid.reduce((a,b)=>b[1]>a[1]?b:a);
const keep=R.valid_conv/R.bronze_conv, hshare=H.heavy_convs/H.convs, ipshare=H.heavy/H.ips;
const month={};mid.forEach(x=>{(month[x[0].slice(0,7)]=month[x[0].slice(0,7)]||[]).push(x[1])});
const mAvg=Object.entries(month).map(([k,v])=>[k,avg(v)]);
const mMax=mAvg.reduce((a,b)=>b[1]>a[1]?b:a), mMin=mAvg.reduce((a,b)=>b[1]<a[1]?b:a);
const MN=['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'];
const mname=k=>MN[+k.slice(5)-1]+' '+k.slice(0,4);
const dname=s=>{const [y,m,d]=s.split('-');return +d+' '+MN[+m-1]+' '+y};
const tt=D.turns, tTot=tt.reduce((s,x)=>s+x[1],0), one=tt[0][1]/tTot;
const retA=D.ret.reduce((s,x)=>s+x[2],0)/D.ret.reduce((s,x)=>s+x[1],0);

/* ---- text hooks ---- */
$('#lead1').textContent='Raw chat logs hold empty inputs, repeats and a few very heavy IPs.';
$('#lead2').textContent=pc(keep)+' ('+f0(R.valid_conv)+' conversations)';
$('#dqtitle').textContent=D.dq.filter(x=>x[5]==='PASS').length+' of '+D.dq.length+' rules pass, '+pc(keep)+' of rows kept';
$('#htitle').textContent=f0(H.heavy)+' heavy IPs send '+pc(hshare)+' of conversations';
$('#etitle').textContent=pc(one)+' of conversations end after one turn';
const hh=D.hourly.reduce((m,x)=>{m[x[1]]=(m[x[1]]||0)+x[2];return m},{});
const hp=Object.entries(hh).sort((a,b)=>b[1]-a[1]);
$('#ttitle').textContent='Busiest hour is '+String(hp[0][0]).padStart(2,'0')+':00 UTC, quietest is '+String(hp[hp.length-1][0]).padStart(2,'0')+':00';
$('#rec').innerHTML=f0(H.heavy)+' heavy IPs ('+pc(ipshare,2)+' of hashed IPs) send '+pc(hshare)+' of conversations, so we recommend publishing every volume metric <em>with and without heavy IPs</em>, with the limit that we chose the 100-conversation cutoff ourselves.';
$('#eff').textContent='Reported daily volume falls about '+Math.round(100*(1-avgEx/avgConv))+'% ('+f0(avgConv)+' to '+f0(avgEx)+' a day)';
$('#h1').textContent=f0(H.heavy);$('#h2').textContent=pc(ipshare,2);$('#h3').textContent=pc(hshare);
$('#tsec').textContent=Math.round(D.timings['Silver+gold build']);
const ok=D.rec.filter(x=>x[3]).length;$('#recok').textContent=ok+' of '+D.rec.length;
$('#dqnote').innerHTML='<b>One failure, explained.</b> The conversation hash is not unique for '+f0(D.dq[7][2])+' rows ('+pc(D.dq[7][2]/D.dq[7][3],2)+'). The limit is 1%. A user can send the same prompt twice, so we keep these rows and flag them.';
$('#hnote').innerHTML='<b>Why it matters.</b> Removing heavy IPs cuts daily conversations by '+pc(1-avgEx/avgConv)+' but daily active IPs by only '+pc(1-avgIpEx/avgIp)+'. Volume overstates typical use. User counts hold steady.';
const fam=D.models.reduce((a,x)=>[a[0]+x[1],a[1]+x[2]],[0,0]);
$('#mixnote').innerHTML='GPT-3.5 handles '+pc(fam[0]/(fam[0]+fam[1]),0)+' of valid conversations and GPT-4 handles '+pc(fam[1]/(fam[0]+fam[1]),0)+'. '+D.lang[0][0]+' is '+pc(D.lang[0][1]/R.valid_conv,1)+' of chats, and '+D.nlang+' languages appear in all.';

/* ---- count-up on title ---- */
function lookup(p){return p.split('.').reduce((o,k)=>o[k],D)}
function countUp(){$$('[data-count]').forEach(el=>{const v=lookup(el.dataset.count),t0=performance.now(),dur=900;(function step(t){const k=Math.min(1,(t-t0)/dur),e=1-Math.pow(1-k,3);el.textContent=f0(v*e);if(k<1)requestAnimationFrame(step)})(t0)})}

/* ---- pipeline ---- */
(function(){
const boxes=[['raw','Raw','14 files','3.1 GB of Parquet part files from Hugging Face.','Gap: Git, GitHub'],
['bronze','Bronze',f0(R.bronze_conv)+' rows','A DuckDB view over the files. Schema as received.','Gap: SQL'],
['silver','Silver',f0(R.silver_utt)+' turns','Typed, flattened, one row per turn. Flags empty inputs and heavy IPs.','Gap: dbt-style ETL'],
['gold','Gold','8 tables','One table per business question, built from valid conversations.','Gap: data modelling'],
['dash','Dashboard','1 file','Nine views and a quality scorecard. No libraries.','Gap: dashboards']];
const fl=$('#flow');boxes.forEach(b=>{const d=document.createElement('div');d.className='box '+b[0];d.innerHTML='<div class="l">'+b[1]+'</div><b>'+b[2]+'</b><p>'+b[3]+'</p><div class="gap">'+b[4]+'</div>';fl.appendChild(d)});
const t=$('#rectab');t.innerHTML='<tr><th>Check</th><th class="n">Gold or target</th><th class="n">Source</th><th>OK</th></tr>'+D.rec.map(x=>'<tr><td>'+x[0].replace('gold_','').replace(': conversations',' (conversations)')+'</td><td class="n">'+f0(x[1])+'</td><td class="n">'+f0(x[2])+'</td><td class="'+(x[3]?'ok':'bad')+'">'+(x[3]?'✓ match':'✗ differ')+'</td></tr>').join('')
})();

/* ---- quality ---- */
(function(){
const t=$('#dqtab');
t.innerHTML='<tr><th>Rule</th><th>Dimension</th><th class="n">Failed rows</th><th class="n">Share</th><th style="width:230px">Share against limit</th><th>Status</th></tr>'+D.dq.map(x=>{
  const sh=x[2]/x[3],lim=x[4],scale=Math.max(lim*2,sh*1.15,0.01),fail=x[5]!=='PASS';
  const w=Math.min(100,100*sh/scale),lp=Math.min(100,100*lim/scale);
  return '<tr><td>'+x[0]+'</td><td>'+x[1]+'</td><td class="n">'+f0(x[2])+'</td><td class="n">'+(sh===0?'0%':sh<0.001?'<0.1%':pc(sh,2))+'</td><td><div class="bar"><i class="'+(fail?'red':'')+'" style="width:'+w+'%"></i><u style="left:'+lp+'%"></u></div></td><td><span class="chip '+(fail?'fail':'')+'">'+(fail?'Fail':'Pass')+'</span> <span style="color:var(--muted)">limit '+(lim===0?'0%':pc(lim,0))+'</span></td></tr>'}).join('');
})();

/* ---- daily chart ---- */
let dview='conv';
function drawDaily(){
const el=$('#dchart');el.innerHTML='';
const W=1180,Hh=392,L=44,B=34,w=W-L,h=Hh-B;
const svg=S('svg',{width:W,height:Hh,viewBox:'0 0 '+W+' '+Hh},el);const g=S('g',{transform:'translate('+L+',4)'},svg);
const n=dl.length,bw=w/n;
if(dview==='conv'){
  const max=niceMax(Math.max(...dl.map(x=>x[1]))*1.05);yAxis(g,w,h,max,4);
  dl.forEach((x,i)=>{const partial=i===0||i===n-1;const hv=x[2],ot=x[1]-x[2];
    const y1=h*ot/max,y2=h*hv/max;
    const r1=S('rect',{x:i*bw+.3,y:h-y1,width:Math.max(1,bw-.6),height:y1,fill:partial?C.pale:C.navy,class:'gy',style:'--i:'+Math.round(i/4)},g);
    const r2=S('rect',{x:i*bw+.3,y:h-y1-y2,width:Math.max(1,bw-.6),height:y2,fill:C.red,class:'gy',style:'--i:'+Math.round(i/4)},g);
    const html='<b>'+dname(x[0])+'</b><br>'+f0(x[1])+' conversations<br><small>'+f0(hv)+' from heavy IPs ('+pc(hv/x[1],0)+')'+(partial?'<br>Partial day':'')+'</small>';
    [r1,r2].forEach(r=>hov(r,html))});
  const pi=dl.indexOf(peak),px=pi*bw,py=h-h*peak[1]/max;
  S('line',{x1:px,x2:px,y1:py-4,y2:py-22,stroke:C.ink||'#000'},g);
  S('text',{x:px-6,y:py-28,'text-anchor':'end',class:'ax',style:'fill:#000;font-weight:600'},g,'Peak: '+f0(peak[1])+' on '+dname(peak[0])+', '+pc(peak[2]/peak[1],0)+' heavy IPs');
  $('#dlegend').innerHTML='<span><i style="background:'+C.navy+'"></i>Other IPs</span><span><i style="background:'+C.red+'"></i>Heavy IPs</span><span><i style="background:'+C.pale+'"></i>Partial day</span>';
}else{
  const max=niceMax(Math.max(...dl.map(x=>x[3]))*1.05);yAxis(g,w,h,max,4);
  const path=(k)=>dl.map((x,i)=>(i?'L':'M')+(i*bw+bw/2).toFixed(1)+' '+(h-h*x[k]/max).toFixed(1)).join('');
  const a=S('path',{d:path(3),fill:'none',stroke:C.navy,'stroke-width':1.6,class:'ln'},g);a.style.setProperty('--len',4000);
  const b=S('path',{d:path(4),fill:'none',stroke:C.red,'stroke-width':1.6,class:'ln'},g);b.style.setProperty('--len',4000);
  const hit=S('rect',{x:0,y:0,width:w,height:h,fill:'transparent'},g);
  const guide=S('line',{y1:0,y2:h,stroke:'#000','stroke-width':1,opacity:0},g);
  hit.addEventListener('mousemove',e=>{const r=svg.getBoundingClientRect(),k=r.width/W,i=Math.max(0,Math.min(n-1,Math.floor(((e.clientX-r.left)/k-L)/bw)));const x=dl[i];guide.setAttribute('x1',i*bw+bw/2);guide.setAttribute('x2',i*bw+bw/2);guide.setAttribute('opacity',1);showTip(e,'<b>'+dname(x[0])+'</b><br>'+f0(x[3])+' active IPs<br>'+f0(x[4])+' without heavy IPs <small>('+pc(1-x[4]/x[3],1)+' fewer)</small>')});
  hit.addEventListener('mouseleave',()=>{hideTip();guide.setAttribute('opacity',0)});
  $('#dlegend').innerHTML='<span><i style="background:'+C.navy+'"></i>All active IPs</span><span><i style="background:'+C.red+'"></i>Without heavy IPs</span>';
}
for(let m=0;m<13;m++){const mo=new Date(Date.UTC(2023,3+m,1)),key=mo.toISOString().slice(0,10);let i=dl.findIndex(x=>x[0]>=key);if(i<0)continue;
  S('text',{x:i*bw,y:h+16,class:'ax'},g,MN[mo.getUTCMonth()]+(mo.getUTCMonth()===0||m===0?' '+String(mo.getUTCFullYear()).slice(2):''))}
}
$('#dtoggle').addEventListener('click',e=>{const b=e.target.closest('button');if(!b)return;dview=b.dataset.v;$$('#dtoggle button').forEach(x=>x.classList.toggle('on',x===b));hideTip();drawDaily()});
$('#dstats').innerHTML=[['',f0(avgConv),'Average conversations a day'],['gold',f0(mMax[1])+' / '+f0(mMin[1]),'Best month ('+mname(mMax[0])+') / worst ('+mname(mMin[0])+')'],['red',f0(peak[1]),'Peak day, '+dname(peak[0])],['red',pc(hshare),'Conversations from heavy IPs']].map(x=>'<div class="stat '+x[0]+'"><b>'+x[1]+'</b><span>'+x[2]+'</span></div>').join('');

/* ---- concentration ---- */
function drawConc(){
const el=$('#cchart');el.innerHTML='';const W=690,Hh=452,L=44,B=48,w=W-L,h=Hh-B;
const svg=S('svg',{width:W,height:Hh,viewBox:'0 0 '+W+' '+Hh},el);const g=S('g',{transform:'translate('+L+',16)'},svg);
const iT=D.conc.reduce((s,x)=>s+x[1],0),cT=D.conc.reduce((s,x)=>s+x[2],0);const max=0.7;
yAxis(g,w,h,max,7,v=>Math.round(v*100)+'%');
const gw=w/D.conc.length,bw=gw*0.36;
D.conc.forEach((x,i)=>{const a=x[1]/iT,b=x[2]/cT,gx=i*gw+gw*.12,heavy=i>=4;
  const r1=S('rect',{x:gx,y:h-h*a/max,width:bw,height:h*a/max,fill:C.pale,class:'gy',style:'--i:'+i},g);
  const r2=S('rect',{x:gx+bw+2,y:h-h*b/max,width:bw,height:h*b/max,fill:heavy?C.red:C.navy,class:'gy',style:'--i:'+(i+1)},g);
  const fm=v=>v<0.05?pc(v,1):pc(v,0);
  S('text',{x:gx+bw/2,y:h-h*a/max-5,'text-anchor':'middle',class:'ax'},g,fm(a));
  S('text',{x:gx+bw+2+bw/2,y:h-h*b/max-5,'text-anchor':'middle',class:'ax',style:'fill:#000;font-weight:600'},g,fm(b));
  S('text',{x:gx+bw,y:h+16,'text-anchor':'middle',class:'ax'},g,x[0]);
  const html='<b>'+x[0]+' conversations per IP</b><br>'+f0(x[1])+' IPs ('+pc(a,2)+')<br>'+f0(x[2])+' conversations ('+pc(b,1)+')';hov(r1,html);hov(r2,html)});
S('text',{x:w/2,y:h+36,'text-anchor':'middle',class:'axl'},g,'Valid conversations per hashed IP');
const hx=4*gw+gw*.05;S('line',{x1:hx,x2:hx,y1:-4,y2:h,stroke:C.red,'stroke-dasharray':'3 3'},g);S('text',{x:hx+6,y:6,class:'ax',style:'fill:'+C.red+';font-weight:600'},g,'Heavy: 100 or more');
}
function drawW(){
const el=$('#wchart');el.innerHTML='';const W=470,Hh=124;
const svg=S('svg',{width:W,height:Hh,viewBox:'0 0 '+W+' '+Hh},el);
const rows=[['Conversations a day',avgConv,avgEx],['Active IPs a day',avgIp,avgIpEx]];
rows.forEach((r,j)=>{const y=j*56+4,max=r[1]*1.0,wmax=330;
  S('text',{x:0,y:y+9,class:'axl'},svg,r[0]);
  const a=S('rect',{x:0,y:y+14,width:wmax,height:14,fill:C.navy,class:'gx',style:'--i:'+j},svg);
  const b=S('rect',{x:0,y:y+30,width:wmax*r[2]/max,height:14,fill:C.red,class:'gx',style:'--i:'+(j+1)},svg);
  S('text',{x:wmax+8,y:y+25,class:'ax',style:'fill:#000'},svg,f0(r[1]));S('text',{x:wmax*r[2]/max+8,y:y+41,class:'ax',style:'fill:'+C.red+';font-weight:600'},svg,f0(r[2])+'  ('+pc(r[2]/r[1]-1,1).replace('-','−')+')');
  hov(a,'<b>'+r[0]+'</b><br>All IPs: '+f0(r[1]));hov(b,'<b>'+r[0]+'</b><br>Without heavy IPs: '+f0(r[2]))});
}

/* ---- engagement ---- */
function drawTurns(){
const el=$('#tchart');el.innerHTML='';const W=560,Hh=392,L=44,B=40,w=W-L,h=Hh-B;
const svg=S('svg',{width:W,height:Hh,viewBox:'0 0 '+W+' '+Hh},el);const g=S('g',{transform:'translate('+L+',14)'},svg);
yAxis(g,w,h,0.7,7,v=>Math.round(v*100)+'%');const gw=w/tt.length,bw=gw*.6;const lab=['1 turn','2-3 turns','4-10 turns','Over 10 turns'],col=[C.navy,C.navy2,C.pale,C.red];
tt.forEach((x,i)=>{const v=x[1]/tTot,bx=i*gw+(gw-bw)/2;const r=S('rect',{x:bx,y:h-h*v/0.7,width:bw,height:h*v/0.7,fill:col[i],class:'gy',style:'--i:'+(i*4)},g);
  S('text',{x:bx+bw/2,y:h-h*v/0.7-6,'text-anchor':'middle',class:'ax',style:'fill:#000;font-weight:600;font-size:12px'},g,pc(v,1));S('text',{x:bx+bw/2,y:h+16,'text-anchor':'middle',class:'ax'},g,lab[i]);
  hov(r,'<b>'+lab[i]+'</b><br>'+f0(x[1])+' conversations<br>'+pc(v,2)+' of valid conversations')});
}
function drawRet(){
const el=$('#rchart');el.innerHTML='';const W=560,Hh=392,L=44,B=40,w=W-L,h=Hh-B;
const svg=S('svg',{width:W,height:Hh,viewBox:'0 0 '+W+' '+Hh},el);const g=S('g',{transform:'translate('+L+',14)'},svg);
yAxis(g,w,h,0.4,4,v=>Math.round(v*100)+'%');
const r=D.ret,n=r.length,k=28,pts=r.map((x,i)=>{let a=0,b=0;for(let j=Math.max(0,i-k+1);j<=i;j++){a+=r[j][2];b+=r[j][1]}return b?a/b:0});
const d=pts.map((v,i)=>(i?'L':'M')+(i*w/(n-1)).toFixed(1)+' '+(h-h*v/0.4).toFixed(1)).join('');
S('path',{d:d+'L'+w+' '+h+'L0 '+h+'Z',fill:C.tint},g);
const p=S('path',{d:d,fill:'none',stroke:C.navy,'stroke-width':2,class:'ln'},g);p.style.setProperty('--len',3000);
const ya=h-h*retA/0.4;S('line',{x1:0,x2:w,y1:ya,y2:ya,stroke:C.red,'stroke-dasharray':'4 3'},g);S('text',{x:w-4,y:12,'text-anchor':'end',class:'ax',style:'fill:'+C.red+';font-weight:600'},g,'All cohorts: '+pc(retA,1));
for(let m=0;m<13;m+=2){const key=new Date(Date.UTC(2023,3+m,1)).toISOString().slice(0,10);const i=r.findIndex(x=>x[0]>=key);if(i>=0)S('text',{x:i*w/(n-1),y:h+16,class:'ax'},g,MN[(3+m)%12]+' '+String(2023+Math.floor((3+m)/12)).slice(2))}
const hit=S('rect',{x:0,y:0,width:w,height:h,fill:'transparent'},g),gd=S('line',{y1:0,y2:h,stroke:'#000',opacity:0},g);
hit.addEventListener('mousemove',e=>{const rc=svg.getBoundingClientRect(),kk=rc.width/W,i=Math.max(0,Math.min(n-1,Math.round(((e.clientX-rc.left)/kk-L)/(w/(n-1)))));gd.setAttribute('x1',i*w/(n-1));gd.setAttribute('x2',i*w/(n-1));gd.setAttribute('opacity',1);showTip(e,'<b>Cohort to '+dname(r[i][0])+'</b><br>'+pc(pts[i],1)+' return within 7 days<br><small>28-day window</small>')});
hit.addEventListener('mouseleave',()=>{hideTip();gd.setAttribute('opacity',0)});
}
$('#estats').innerHTML=[['',pc(one,1),'One-turn conversations'],['',pc(tt[1][1]/tTot,1),'Two or three turns'],['green',pc(retA,1),'New IPs back within 7 days'],['gold',(R.silver_utt/R.silver_conv).toFixed(1),'Turns per conversation']].map(x=>'<div class="stat '+x[0]+'"><b>'+x[1]+'</b><span>'+x[2]+'</span></div>').join('');

/* ---- mix ---- */
function hbars(sel,rows,color){
const el=$(sel);el.innerHTML='';const W=370,rh=40,Hh=rows.length*rh+6,L=100;
const svg=S('svg',{width:W,height:Hh,viewBox:'0 0 '+W+' '+Hh},el);const max=rows[0][1];
rows.forEach((x,i)=>{const y=i*rh+3,w=(W-L-52)*x[1]/max;
  S('text',{x:0,y:y+17,class:'ax',style:'fill:#000;font-size:11px'},svg,x[0].length>14?x[0].slice(0,13)+'…':x[0]);
  const r=S('rect',{x:L,y:y+2,width:w,height:22,fill:i===0?C.red:color,class:'gx',style:'--i:'+i},svg);
  S('text',{x:L+w+6,y:y+17,class:'ax'},svg,pc(x[1]/R.valid_conv,1));
  hov(r,'<b>'+x[0]+'</b><br>'+f0(x[1])+' conversations<br>'+pc(x[1]/R.valid_conv,2)+' of valid conversations')})}
function drawModels(){
const el=$('#mchart');el.innerHTML='';const W=370,Hh=400,L=30,B=26,w=W-L,h=Hh-B;
const svg=S('svg',{width:W,height:Hh,viewBox:'0 0 '+W+' '+Hh},el);const g=S('g',{transform:'translate('+L+',4)'},svg);
yAxis(g,w,h,1,4,v=>Math.round(v*100)+'%');const gw=w/D.models.length,bw=gw*.7;
D.models.forEach((x,i)=>{const t=x[1]+x[2],a=x[1]/t,b=x[2]/t,bx=i*gw+(gw-bw)/2;
  const r1=S('rect',{x:bx,y:h-h*a,width:bw,height:h*a,fill:C.navy,class:'gy',style:'--i:'+i},g),r2=S('rect',{x:bx,y:0,width:bw,height:h*b,fill:C.red,class:'gy',style:'--i:'+i},g);
  const html='<b>'+mname(x[0])+'</b><br>GPT-3.5: '+f0(x[1])+' ('+pc(a,0)+')<br>GPT-4: '+f0(x[2])+' ('+pc(b,0)+')';hov(r1,html);hov(r2,html);
  if(i%2===0)S('text',{x:bx+bw/2,y:h+14,'text-anchor':'middle',class:'ax',style:'font-size:9px'},g,MN[+x[0].slice(5)-1])})}

/* ---- heatmap ---- */
function drawHeat(){
const el=$('#hchart');el.innerHTML='';const W=1180,L=44,cw=(W-L)/24,ch=66,Hh=7*ch+34;
const svg=S('svg',{width:W,height:Hh,viewBox:'0 0 '+W+' '+Hh},el);const g=S('g',{transform:'translate('+L+',0)'},svg);
const max=Math.max(...D.hourly.map(x=>x[2])),min=Math.min(...D.hourly.map(x=>x[2]));const DN=['Mon','Tue','Wed','Thu','Fri','Sat','Sun'];
D.hourly.forEach(x=>{const t=(x[2]-min)/(max-min);const c='color-mix(in srgb,#0B1F4D '+Math.round(8+t*92)+'%,#fff)';
  const r=S('rect',{x:(x[1])*cw+1,y:(x[0]-1)*ch+1,width:cw-2,height:ch-2,fill:c,class:'gy',style:'--i:'+(x[1]+x[0]*2)},g);
  S('text',{x:x[1]*cw+cw/2,y:(x[0]-1)*ch+ch/2+4,'text-anchor':'middle',class:'ax',style:'font-size:9px;fill:'+(t>0.45?'#fff':'#0B1F4D')},g,(x[2]/1000).toFixed(1)+'k');
  hov(r,'<b>'+DN[x[0]-1]+' '+String(x[1]).padStart(2,'0')+':00 UTC</b><br>'+f0(x[2])+' conversations')});
for(let i=0;i<7;i++)S('text',{x:-8,y:i*ch+ch/2+4,'text-anchor':'end',class:'ax'},g,DN[i]);
for(let hr=0;hr<24;hr+=1)S('text',{x:hr*cw+cw/2,y:7*ch+16,'text-anchor':'middle',class:'ax'},g,String(hr).padStart(2,'0'));
S('text',{x:(W-L)/2,y:7*ch+32,'text-anchor':'middle',class:'axl'},g,'Hour of day, UTC');
}

/* ---- slides, nav, grid ---- */
const slides=$$('.slide'),N=slides.length;let cur=0;
const groups=[...new Set(slides.map(s=>s.dataset.group))];
const bar=$('#stagebar');groups.forEach(gn=>{const gd=document.createElement('div');gd.className='ngrp';gd.dataset.g=gn;gd.innerHTML='<div class="nlab">'+gn+'</div><div class="nrow"></div>';slides.forEach((s,i)=>{if(s.dataset.group===gn){const b=document.createElement('button');b.className='st';b.textContent=s.dataset.name;b.addEventListener('click',()=>go(i));b.dataset.i=i;gd.querySelector('.nrow').appendChild(b)}});bar.appendChild(gd)});
const ts=$('#tstages');[[1,'Pipeline','Five layers'],[2,'Quality','10 of 11 rules'],[3,'Findings','Volume, heavy IPs, depth'],[8,'Decision','Recommendation']].forEach(x=>{const b=document.createElement('div');b.className='tchip';b.innerHTML=x[1]+'<small>'+x[2]+'</small>';b.addEventListener('click',()=>go(x[0]));ts.appendChild(b)});
const gw=$('#gridwrap');slides.forEach((s,i)=>{const b=document.createElement('button');b.className='gcard';b.innerHTML='<span class="gn">'+(i+1)+'</span><span class="gt">'+s.dataset.name+'</span><span class="gs">'+s.dataset.group+'</span>';b.addEventListener('click',()=>{closeGrid();go(i)});gw.appendChild(b)});
const drawn={};
function render(i){
 if(i===3&&!drawn[3]){drawDaily();drawn[3]=1}
 if(i===4&&!drawn[4]){drawConc();drawW();drawn[4]=1}
 if(i===5&&!drawn[5]){drawTurns();drawRet();drawn[5]=1}
 if(i===6&&!drawn[6]){hbars('#lchart',D.lang,C.navy2);hbars('#nchart',D.ctry,C.navy2);drawModels();drawn[6]=1}
 if(i===7&&!drawn[7]){drawHeat();drawn[7]=1}
}
function go(i){i=Math.max(0,Math.min(N-1,i));hideTip();slides.forEach((s,k)=>{s.classList.toggle('active',k===i);s.classList.remove('play')});cur=i;render(i);const s=slides[i];void s.offsetWidth;s.classList.add('play');
 $('#counter').textContent=(i+1)+' / '+N;$('#prog').style.width=(100*(i+1)/N)+'%';
 $$('.st').forEach(b=>b.classList.toggle('on',+b.dataset.i===i));$$('.ngrp').forEach(g=>g.classList.toggle('on',g.dataset.g===s.dataset.group));
 $$('.gcard').forEach((b,k)=>b.classList.toggle('cur',k===i));
 if(i===0)countUp();history.replaceState(null,'','#'+(i+1))}
function openGrid(){$('#grid').hidden=false}function closeGrid(){$('#grid').hidden=true}
$('#prev').onclick=()=>go(cur-1);$('#next').onclick=()=>go(cur+1);$('#gridbtn').onclick=openGrid;$('#gridclose').onclick=closeGrid;
addEventListener('keydown',e=>{if(e.key==='ArrowRight'||e.key==='PageDown'||e.key===' ')go(cur+1);else if(e.key==='ArrowLeft'||e.key==='PageUp')go(cur-1);else if(e.key==='g'||e.key==='G')($('#grid').hidden?openGrid():closeGrid());else if(e.key==='Escape')closeGrid();else if(e.key==='Home')go(0);else if(e.key==='End')go(N-1)});
const start=parseInt(location.hash.slice(1))||1;go(start-1);
addEventListener('hashchange',()=>{const k=parseInt(location.hash.slice(1));if(k&&k-1!==cur)go(k-1)});
})();
</script>
</body>
</html>
'''
dest = ROOT / "dashboard" / "chathouse_medallion_dashboard.html"
dest.parent.mkdir(exist_ok=True)
dest.write_text(TEMPLATE.replace("__DATA__", json.dumps(out, separators=(",", ":"))), encoding="utf-8")
print("wrote", dest, dest.stat().st_size, "bytes")
