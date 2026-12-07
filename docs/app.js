const $=s=>document.querySelector(s), E=(t,c,h)=>{const e=document.createElement(t);if(c)e.className=c;if(h!=null)e.innerHTML=h;return e};
const esc=s=>String(s??'').replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
const fmt=n=>n==null?'–':n>=1e6?(n/1e6).toFixed(1)+'M':n>=1e3?(n/1e3).toFixed(1)+'k':n;
const ago=iso=>{if(!iso)return'';const m=(Date.now()-new Date(iso))/6e4;return m<60?Math.round(m)+'m ago':m<1440?Math.round(m/60)+'h ago':Math.round(m/1440)+'d ago'};
const D={};const files=['meta','feed','trends','github','hf','community','agentreach','history','pipeline','posts_index','usage','images'];
const MAIN=[['sources','Sources'],['latest','Latest'],['website','Website'],['pipeline','Runs'],['usage','Usage']];
const SUB=[['sources','Sources'],['overview','Overview'],['news','News'],['trends','Google Trends'],['models','Models & Tools'],['github','GitHub'],['hf','Hugging Face'],['china','China'],['money','Money'],['mobile','Mobile & Chips'],['videos','Videos']];
async function load(){await Promise.all(files.map(async f=>{try{D[f]=await (await fetch(`data/${f}.json?t=${Date.now()}`)).json()}catch{D[f]=null}}));
 D.byId=Object.fromEntries((D.feed?.items||[]).map(i=>[i.id,i]));
 $('#nav').innerHTML=MAIN.map(([k,l])=>`<a href="#${k}" data-k="${k}">${l}</a>`).join('');strip();route()}
function route(){let k=(location.hash||'#sources').slice(1).split('?')[0];if(k==='articles'||k==='blog')k='website';document.querySelectorAll('#nav a').forEach(a=>a.classList.toggle('on',a.dataset.k===k));document.querySelectorAll('nav details').forEach(d=>{d.open=false;d.classList.toggle('on',!!d.querySelector('a.on'))});const app=$('#app');app.innerHTML='';(V[k]||V.sources)(app)}
addEventListener('hashchange',route);

const item=i=>`<div class="item"><a class="t" href="${esc(i.url)}" target="_blank" rel="noopener">${esc(i.title)}</a><div class="meta"><span class="src">${esc(i.source)}</span><span>${i.region}</span>${i.lang&&i.lang!=='en'?`<span class="tag" style="cursor:default">${i.lang.toUpperCase()} → EN</span>`:''}<span>${ago(i.published)}</span>${i.points?`<span>▲${i.points}</span>`:''}${i.hn?`<a href="${i.hn}" target="_blank">HN thread</a>`:''}${(i.topics||[]).slice(0,3).map(t=>`<span class="tag" data-t="${t}">${esc(D.meta.topics[t]?.label||t)}</span>`).join('')}</div>${i.summary&&i.group!=='community'?`<div class="sm muted">${esc(i.summary.slice(0,180))}</div>`:''}</div>`;
const list=(arr,n=8)=>arr.slice(0,n).map(item).join('')||'<p class="muted sm">Nothing yet.</p>';
const card=(title,body,cls='')=>`<div class="card ${cls}"><h3>${title}</h3>${body}</div>`;
const byTopic=(t,n=8)=>(D.meta.top[t]||[]).map(i=>D.byId[i]).filter(Boolean).slice(0,n);
const recent=(f,n=8)=>(D.feed.items.filter(f)).slice(0,n);
function bars(rows,key='n',label='l'){const m=Math.max(...rows.map(r=>r[key]),1);return `<table>${rows.map(r=>`<tr><td style="width:42%">${esc(r[label])}</td><td><div class="bar" style="width:${r[key]/m*100}%"></div></td><td style="width:50px;text-align:right">${r[key]}</td></tr>`).join('')}</table>`}
function line(dates,series,h=130){const W=520,all=Object.values(series).flat(),mx=Math.max(...all,1),cols=['#7c9cff','#34d399','#fbbf24','#f87171','#c084fc'];const x=i=>10+i*(W-20)/Math.max(dates.length-1,1),y=v=>h-14-(v/mx)*(h-24);
 return `<svg viewBox="0 0 ${W} ${h}" width="100%">${Object.entries(series).map(([k,v],j)=>`<polyline fill="none" stroke="${cols[j%5]}" stroke-width="1.8" points="${v.map((p,i)=>x(i)+','+y(p)).join(' ')}"/>`).join('')}<text x="10" y="${h-1}">${dates[0]}</text><text x="${W-70}" y="${h-1}">${dates.at(-1)}</text></svg><div class="meta">${Object.keys(series).map((k,j)=>`<span><i class="dot" style="background:${cols[j%5]}"></i>${esc(k)}</span>`).join('')}</div>`}
const repo=r=>`<div class="item"><a class="t" href="${r.url}" target="_blank">${esc(r.name)}</a> <span class="muted sm">★ ${fmt(r.stars)}</span><div class="sm muted">${esc(r.desc)}</div><div class="meta">${r.lang||''}<span>pushed ${ago(r.pushed)}</span>${r.release?`<a href="${r.release.url}" target="_blank">${esc(r.release.tag)}</a>`:''}</div></div>`;

const LN={en:'English',zh:'中文 Chinese',de:'Deutsch',fr:'Français',ja:'日本語',ko:'한국어',ru:'Русский',pt:'Português',es:'Español'};
const V={};
V.overview=app=>{if(!D.meta){app.innerHTML='<p>No data yet — run the <b>Collect</b> workflow.</p>';return}const m=D.meta;
 const dg=D.digest;let h=`<div class="grid"><div class="card"><div class="kpi">${m.items_24h}</div><div class="muted">stories in last 24h</div></div><div class="card"><div class="kpi">${m.items_week}</div><div class="muted">in last 7 days</div></div><div class="card"><div class="kpi">${Object.values(m.health).filter(h=>h.ok).length}/${Object.keys(m.health).length}</div><div class="muted">sources healthy · <a href="#sources">details</a></div></div><div class="card"><div class="kpi">${(D.github?.new_this_week||[]).length}</div><div class="muted">new AI repos (7d, ≥50★)</div></div></div>`;
 if(dg)h+=`<h2>AI briefing</h2><div class="card brief"><b>${esc(dg.headline)}</b><ul>${(dg.bullets||[]).map(b=>`<li>${esc(b)}</li>`).join('')}</ul><div class="grid g2"><div><h3>Watch next</h3><ul>${(dg.watchlist||[]).map(b=>`<li>${esc(b)}</li>`).join('')}</ul></div><div><h3>Monetization</h3><ul>${(dg.monetization||[]).map(b=>`<li>${esc(b)}</li>`).join('')}</ul></div></div></div>`;
 h+=`<h2>Top stories (ranked)</h2><div class="card">${m.top._all.slice(0,12).map(i=>D.byId[i]).filter(Boolean).map(item).join('')}</div>`;
 const tr=Object.entries(m.topics).map(([k,v])=>({l:v.label,n:v.week})).sort((a,b)=>b.n-a.n);
 h+=`<div class="grid g2"><div>${card('Topic volume · 7d',bars(tr.slice(0,14)))}</div><div>${card('Rising terms (48h vs prior week)',`<table>${m.rising_terms.slice(0,14).map(t=>`<tr><td>${esc(t.term)}</td><td class="up">×${t.lift}</td><td class="muted">${t.count}</td></tr>`).join('')}</table>`)}</div></div>`;
 const hist=D.history||[];if(hist.length>1){const ks=['video','image','audio','agents'];h+=card('Daily story volume by topic (history)',line(hist.map(x=>x.date),Object.fromEntries(ks.map(k=>[m.topics[k].label,hist.map(x=>x.topics[k]||0)]))),'')}
 app.innerHTML=h};
V.news=app=>{const q=new URLSearchParams(location.hash.split('?')[1]||'');let f={t:q.get('t')||'',r:'',l:'',s:''};
 const ctl=E('div','',`<input class="q" placeholder="Search ${D.feed.count} stories…" id="sq"><div class="chips" id="ct"></div><div class="chips" id="cr"></div><div class="chips" id="cl"></div><div id="res"></div>`);app.append(ctl);
 const chips=(id,opts,key)=>{$(id).innerHTML=opts.map(([v,l])=>`<span class="chip ${f[key]===v?'on':''}" data-v="${v}">${esc(l)}</span>`).join('');$(id).onclick=e=>{if(!e.target.dataset.v&&e.target.dataset.v!=='')return;f[key]=e.target.dataset.v;draw()}};
 const draw=()=>{chips('#ct',[['','All topics'],...Object.entries(D.meta.topics).map(([k,v])=>[k,`${v.label} ${v.week}`])],'t');chips('#cr',[['','All regions'],['US','USA'],['CN','China'],['EU','Europe'],['JP','Japan'],['KR','Korea'],['RU','Russia'],['BR','Brazil']],'r');chips('#cl',[['','All languages'],...Object.entries(D.meta.languages||{}).sort((a,b)=>b[1]-a[1]).map(([k,n])=>[k,`${LN[k]||k} ${n}`])],'l');
  const s=$('#sq').value.toLowerCase();const r=D.feed.items.filter(i=>(!f.t||i.topics.includes(f.t))&&(!f.r||i.region===f.r)&&(!f.l||(i.lang||'en')===f.l)&&(!s||(i.title+i.summary+i.source).toLowerCase().includes(s)));$('#res').innerHTML=`<p class="muted sm">${r.length} stories</p><div class="card">${r.slice(0,150).map(item).join('')}</div>`};
 $('#sq').oninput=draw;draw()};
V.trends=app=>{const t=D.trends;if(!t){app.innerHTML='<p>No trends data.</p>';return}let h='<h2>Google Trends · interest over 3 months</h2><div class="grid g2">'+Object.entries(t.interest||{}).map(([k,v])=>card(k,line(v.dates,v.series))).join('')+'</div>';
 h+='<h2>Rising search queries (past month)</h2><div class="grid">'+Object.entries(t.related||{}).map(([k,v])=>card(`“${k}” — rising`,`<table>${v.rising.map(r=>`<tr><td><a target="_blank" href="https://trends.google.com/trends/explore?q=${encodeURIComponent(r.q)}">${esc(r.q)}</a></td><td class="up">${r.v>=5000?'Breakout':'+'+r.v+'%'}</td></tr>`).join('')}</table>`)).join('')+'</div>';
 h+='<h2>Trending searches now (AI-related flagged)</h2><div class="grid">'+Object.entries(t.trending||{}).map(([g,v])=>card(v.name,`<table>${v.rows.slice(0,25).map(r=>`<tr><td>${r.ai?'🤖 ':''}${esc(r.term)}${r.news[0]?`<div class="sm muted"><a target="_blank" href="${esc(r.news[0].url)}">${esc(r.news[0].title)}</a></div>`:''}</td><td class="muted">${esc(r.traffic)}</td></tr>`).join('')}</table>`)).join('')+'</div>';app.innerHTML=h};
V.models=app=>{const b=D.meta.buzz;let h='<h2>Hosted / online products — news buzz (7d mentions)</h2><div class="grid">';const gs={};Object.entries(b).forEach(([n,v])=>(gs[v.group]??=[]).push({n,...v}));
 h+=Object.entries(gs).map(([g,r])=>card(g,`<table>${r.sort((a,b)=>b.week-a.week).map(x=>`<tr><td>${esc(x.n)}</td><td>${x.week}</td><td class="${x.week>=x.prev_week?'up':'dn'}">${x.week>=x.prev_week?'▲':'▼'} ${x.prev_week} prev</td></tr>`).join('')}</table>`)).join('')+'</div>';
 const w=Object.values(D.github?.watch||{});const kinds=[...new Set(w.map(x=>x.kind))];h+='<h2>Open / offline model & tool repos (live from GitHub)</h2><div class="grid">'+kinds.map(k=>card(k,w.filter(x=>x.kind===k).sort((a,b)=>b.stars-a.stars).map(repo).join(''))).join('')+'</div>';
 for(const t of ['video','image','audio','captions','lipsync'])h+=`<h2>${D.meta.topics[t].label} — latest news</h2><div class="card">${list(byTopic(t,6))}</div>`;app.innerHTML=h};
V.github=app=>{const g=D.github;if(!g){app.innerHTML='<p>No GitHub data.</p>';return}let h=`<h2>New AI repos this week</h2><div class="card">${g.new_this_week.slice(0,15).map(repo).join('')}</div>`;
 h+='<h2>By category — rising (created ≤30d) & active (pushed ≤7d)</h2><div class="grid g2">'+Object.entries(g.categories).map(([k,v])=>card(k,`<b class="sm">Rising</b>${v.rising.slice(0,5).map(repo).join('')}<b class="sm">Active</b>${v.active.slice(0,4).map(repo).join('')}`)).join('')+'</div>';app.innerHTML=h};
V.hf=app=>{const x=D.hf;if(!x){app.innerHTML='<p>No HF data.</p>';return}let h='<h2>Trending models by task</h2><div class="grid">'+Object.entries(x.models).map(([k,v])=>card(k,`<table>${v.slice(0,10).map(m=>`<tr><td><a target="_blank" href="${m.url}">${esc(m.id)}</a></td><td class="muted">♥ ${fmt(m.likes)}</td><td class="muted">⬇ ${fmt(m.downloads)}</td></tr>`).join('')}</table>`)).join('')+'</div>';
 h+=`<h2>Trending Spaces (live demos)</h2><div class="card"><table>${x.spaces.map(s=>`<tr><td><a target="_blank" href="${s.url}">${esc(s.title||s.id)}</a></td><td class="muted">${esc(s.id)}</td><td class="muted">♥ ${fmt(s.likes)}</td></tr>`).join('')}</table></div><h2>Daily papers</h2><div class="card">${x.papers.map(p=>`<div class="item"><a class="t" target="_blank" href="${p.url}">${esc(p.title)}</a> <span class="muted sm">▲${p.upvotes}</span><div class="sm muted">${esc(p.summary)}</div></div>`).join('')}</div>`;app.innerHTML=h};
V.china=app=>{const c=D.community||{},a=D.agentreach||{};let h=`<h2>China AI news</h2><div class="card">${list(recent(i=>i.region==='CN',25),25)}</div><div class="grid g2">`;
 h+=card('Bilibili — AI videos trending',(c.bilibili||[]).concat(a.bilibili||[]).slice(0,15).map(v=>`<div class="item"><a class="t" target="_blank" href="${v.url}">${esc(v.title)}</a><div class="meta"><span>${esc(v.author||'')}</span>${v.views?`<span>▶ ${fmt(v.views)}</span>`:''}</div></div>`).join('')||'<p class="muted sm">none right now</p>');
 h+=card('V2EX — AI discussions',(c.v2ex||[]).slice(0,15).map(v=>`<div class="item"><a class="t" target="_blank" href="${v.url}">${esc(v.title)}</a><div class="meta"><span>${v.replies} replies</span><span>node: ${v.node}</span></div></div>`).join(''))+'</div>';
 h+=`<h2>Chinese labs & models</h2><div class="card">${list(byTopic('china',10),10)}</div>`;app.innerHTML=h};
V.money=app=>{app.innerHTML=`<h2>Monetization</h2><div class="card">${list(byTopic('monetization',10),10)}</div><h2>Funding, deals & business</h2><div class="card">${list(byTopic('business',12),12)}</div><h2>Product launches</h2><div class="card">${list(recent(i=>i.group==='launch',12),12)}</div><h2>Policy & safety</h2><div class="card">${list(byTopic('policy',8),8)}</div>`};
V.mobile=app=>{app.innerHTML=`<div class="grid g2">${card('AI in mobile',list(byTopic('mobile',12),12))}${card('NVIDIA & chips',list(byTopic('nvidia',12),12))}</div><div class="grid g2">${card('Agents & coding',list(byTopic('agents',8),8))}${card('Robotics',list(byTopic('robotics',8),8))}</div>`};
V.videos=app=>{const y=D.agentreach?.youtube||[];app.innerHTML=`<h2>YouTube (via Agent Reach)</h2><p class="muted sm">Searches: ${[...new Set(y.map(v=>v.query))].map(esc).join(' · ')}</p><div class="card">${y.map(v=>`<div class="item"><a class="t" target="_blank" href="${v.url}">${esc(v.title)}</a><div class="meta"><span class="src">${esc(v.channel||'')}</span><span>▶ ${fmt(v.views)}</span></div></div>`).join('')||'<p class="muted">No YouTube data (Agent Reach step pending).</p>'}</div>`};
V.srclist=app=>{const h=D.meta.health,ents=Object.entries(h);const q=new URLSearchParams(location.hash.split('?')[1]||''),sid=q.get('src');const cnt={},c3={},c6={},nowT=Date.now();(D.feed.items||[]).forEach(i=>{cnt[i.source_id]=(cnt[i.source_id]||0)+1;const a=nowT-new Date(i.published);if(a<108e5)c3[i.source_id]=(c3[i.source_id]||0)+1;if(a<216e5)c6[i.source_id]=(c6[i.source_id]||0)+1});
 if(sid&&h[sid]){const v=h[sid],its=(D.feed.items||[]).filter(i=>i.source_id===sid);app.innerHTML=`<p><a href="#sources?v=sources">← all sources</a></p><h2>${esc(v.name||sid)} <span class="${v.ok?'ok':'bad'} sm">${v.ok?'● OK':'● failed'}</span></h2><p class="muted sm">${v.group||''} · ${v.region||''} · ${LN[v.lang||'en']||v.lang} · ${its.length} stories kept (last 48h)${v.ms?' · '+v.ms+' ms':''}${v.error?' · '+esc(v.error):''}${v.url?` · <a target="_blank" href="${esc(v.url)}">feed</a>`:''}</p><div class="card">${its.slice(0,150).map(item).join('')||'<p class="muted sm">Nothing from this source in the last 48 hours.</p>'}</div>`;return}const byLang={};ents.forEach(([k,v])=>(byLang[v.lang||'en']??=[]).push([k,v]));
 const row=([k,v])=>`<tr><td><a href="#sources?v=sources&src=${encodeURIComponent(k)}">${esc(v.name||k)}</a></td><td>${v.group||''}</td><td>${v.region||''}</td><td class="${v.ok?'ok':'bad'}">${v.ok?'● OK':'● failed'}</td><td>${c3[k]||0}</td><td>${c6[k]||0}</td><td>${cnt[k]||0}</td><td class="muted sm">${v.url?`<a target="_blank" href="${esc(v.url)}">feed</a> `:''}${esc(v.error||(v.ms?v.ms+' ms':''))}</td></tr>`;
 app.innerHTML=`<h2>Where the data comes from — click a source to see its stories</h2><p class="muted sm">Run at ${new Date(D.meta.generated).toLocaleString()} · ${ents.length} sources in ${Object.keys(byLang).length} languages · workflow <a href="https://github.com/MirzaNumanBaig/AI-xplorekit-dashboard/actions/workflows/collect.yml">Collect &amp; Deploy</a> · raw data <a href="https://github.com/MirzaNumanBaig/AI-xplorekit-dashboard/tree/main/docs/data">docs/data</a> · add a source in <code>collector/config.py</code></p>`+Object.entries(byLang).sort((a,b)=>b[1].length-a[1].length).map(([l,rows])=>`<h2>${LN[l]||l} <span class="muted sm">${rows.filter(r=>r[1].ok).length}/${rows.length} OK${l!=='en'?' · rewritten to English by the blog writer':''}</span></h2><div class="card"><table><tr><th>Source</th><th>Type</th><th>Region</th><th>Status</th><th>Last 3h</th><th>Last 6h</th><th>Last 48h</th><th>Detail</th></tr>${rows.sort((a,b)=>a[1].ok-b[1].ok).map(row).join('')}</table></div>`).join('')};
const dur=s=>s==null?'–':s<60?s+'s':Math.floor(s/60)+'m '+(s%60)+'s';
const nextCollect=()=>{const n=new Date();let t=new Date(Date.UTC(n.getUTCFullYear(),n.getUTCMonth(),n.getUTCDate(),0,17));while(t<=n)t=new Date(t.getTime()+3*36e5);return t};
const until=t=>{const x=Math.max(0,Math.floor((t-Date.now())/1e3)),h=Math.floor(x/3600),m=Math.floor(x%3600/60),sc=x%60;return h?`${h}h ${m}m ${sc}s`:m?`${m}m ${sc}s`:`${sc}s`};
setInterval(()=>document.querySelectorAll('.cd').forEach(e=>{e.textContent=until(nextCollect())}),1000);
const REPO='https://github.com/MirzaNumanBaig/AI-xplorekit-dashboard',WEB='https://github.com/MirzaNumanBaig/AI-xplorekit';
const runTable=(runs,cols)=>runs?.length?`<table><tr>${cols.map(c=>`<th>${c[0]}</th>`).join('')}</tr>${[...runs].reverse().slice(0,12).map(r=>`<tr>${cols.map(c=>`<td>${c[1](r)}</td>`).join('')}</tr>`).join('')}</table>`:'<p class="muted sm">No runs recorded yet — the first one appears after the next run.</p>';
const postState=x=>x.live?'<span class="tag live-b">LIVE</span>':x.url?'<span class="tag hid-b">HIDDEN · draft</span>':'<span class="tag hid-b">NOT PUBLISHED</span>';
const postRows=(list,n=12)=>`<table><tr><th>Post</th><th>Status</th><th>Category</th><th>Written</th><th>By</th></tr>${list.slice(0,n).map(x=>`<tr><td>${x.live&&x.url?`<a target="_blank" href="${esc(x.url)}">${esc(x.title)}</a>`:esc(x.title)}${x.url?`<div class="sm muted">${esc(x.url)}</div>`:''}</td><td>${postState(x)}</td><td>${esc(x.category||'–')}</td><td class="sm">${ago(x.date)}</td><td class="sm">${esc(x.writer_name||'AI Xplorekit Team')} <span class="muted">(${esc(x.account)})</span></td></tr>`).join('')}</table>`;
V.pipeline=app=>{const m=D.meta,p=D.pipeline||{},hl=Object.entries(m.health),ok=hl.filter(([,x])=>x.ok).length,posts=p.posts||[],live=posts.filter(x=>x.live).length,accts=p.accounts_configured||0;
 const nc=nextCollect(),colAge=(Date.now()-new Date(m.generated))/6e4,crun=m.run||{},wrun=p.run||{};
 const bad=hl.filter(([,x])=>!x.ok);
 const NODES=[
  {id:'sched',x:70,y:130,icon:'⏱️',t:'Schedule',s:'every 3 hours',time:`next in ${until(nc)}`,st:'ok',
   d:()=>`<p>GitHub Actions cron <code>17 */3 * * *</code> (UTC). Next collection: <b>${nc.toLocaleString()}</b> (in ${until(nc)}).</p><p>When a collection finishes <b>successfully</b>, the Write Blog workflow starts <b>automatically</b> (no separate timer). Later we can switch it to a fixed twice-a-day schedule.</p><p><a target="_blank" href="${REPO}/actions">Open GitHub Actions →</a></p>`},
  {id:'src',x:250,y:130,icon:'🌐',t:'Sources',s:`${hl.length} feeds · ${Object.keys(m.feed_languages||{}).length} languages`,time:`${ok}/${hl.length} healthy`,st:ok>hl.length*.7?'ok':'warn',
   d:()=>`<p>Free public sources only: RSS/Atom, Hacker News, Hugging Face, GitHub, Google Trends, YouTube via Agent Reach. <b>No paid APIs and no Claude tokens are used to collect.</b></p>${bad.length?`<h3>Failing right now (${bad.length})</h3><table>${bad.map(([k,x])=>`<tr><td>${esc(x.name||k)}</td><td class="bad sm">${esc(x.error||'failed')}</td></tr>`).join('')}</table>`:'<p class="ok">All sources healthy.</p>'}<p><a href="#sources">See every source →</a> · add one in <code>collector/config.py</code></p>`},
  {id:'col',x:430,y:130,icon:'⚙️',t:'Collector',s:`${m.items_total} stories`,time:`ran ${ago(m.generated)}${crun.seconds!=null?' · took '+dur(crun.seconds):''}`,st:colAge<250?'ok':'warn',
   d:()=>`<p>Workflow <a target="_blank" href="${REPO}/actions/workflows/collect.yml">Collect &amp; Deploy</a>: fetches, tags topic/language, de-duplicates, ranks, commits JSON to git.</p>${runTable(m.runs,[['When',r=>ago(r.at)],['Took',r=>dur(r.seconds)],['Stories',r=>r.items],['Sources OK',r=>r.sources_ok+'/'+r.sources_total]])}`},
  {id:'data',x:610,y:130,icon:'🗄️',t:'Data in git',s:`${m.items_24h} new in 24h`,time:`${m.items_week} this week`,st:'ok',
   d:()=>`<p>Everything is committed as JSON in <a target="_blank" href="${REPO}/tree/main/docs/data"><code>docs/data</code></a> — full history in <code>git log</code>.</p><p>Languages this week: ${Object.entries(m.languages||{}).map(([k,n])=>`${LN[k]||k} (${n})`).join(', ')}.</p>`},
  {id:'pick',x:790,y:130,icon:'🧭',t:'Story picker',s:`${wrun.picked??'–'} picked last run`,time:wrun.at?`ran ${ago(wrun.at)}`:'not run yet',st:wrun.at?'ok':'todo',
   d:()=>`<p>Ranks stories, skips ones already written about, spreads topics, and groups the same story from different outlets and languages into one cluster.</p>${posts.length?`<h3>Latest picks</h3>${posts.slice(0,6).map(x=>`<div class="item"><b>${esc(x.title)}</b><div class="sm muted">${x.sources.map(esc).join(' · ')} · ${x.langs.map(l=>LN[l]||l).join(', ')}</div></div>`).join('')}`:''}`},
  {id:'wri',x:970,y:130,icon:'✍️',t:'Claude writer',s:accts?`${accts} account${accts>1?'s':''} · ${p.model||'sonnet'}`:'no account yet',time:wrun.at?`ran ${ago(wrun.at)} · took ${dur(wrun.seconds)}`:'waiting for first run',st:!accts?'todo':(p.errors||[]).length?'warn':'ok',
   d:()=>`<p>Claude Code CLI with <b>account OAuth tokens</b> (no API key). Rewrites each cluster as an original plain-English post for <b>AI Xplorekit Team</b>, picks a category, cites sources. Failed accounts are skipped and the next one takes over.</p><p>Accounts used last run: ${Object.entries(p.accounts_used||{}).map(([k,v])=>`${k}: ${v} post${v>1?'s':''}`).join(', ')||'–'}</p>${(p.errors||[]).length?`<h3 class="bad">Problems last run</h3>${p.errors.map(e=>`<div class="sm muted">${esc(e)}</div>`).join('')}`:''}${runTable(p.runs,[['When',r=>ago(r.at)],['Took',r=>dur(r.seconds)],['Picked',r=>r.picked??'–'],['Written',r=>r.written],['Failed',r=>r.failed]])}`},
  {id:'repo',x:970,y:400,icon:'📁',t:'Website repo',s:p.target_repo||'AI-xplorekit',time:`${posts.length} posts in content/posts`,st:p.target_configured?'ok':'todo',
   d:()=>`<p>The writer pushes markdown to <code>content/posts/</code> on <b>main</b> of <a target="_blank" href="${WEB}">${esc(p.target_repo||'MirzaNumanBaig/AI-xplorekit')}</a>. Posts start as <code>draft: true</code> (mode: <b>${p.mode||'draft'}</b>).</p>${posts.slice(0,8).map(x=>`<div class="item sm"><a target="_blank" href="${WEB}/blob/main/content/posts/${esc(x.file)}">${esc(x.file)}</a></div>`).join('')}`},
  {id:'cf',x:790,y:400,icon:'☁️',t:'Cloudflare',s:'builds on every push',time:'~1–2 min to deploy',st:p.site_url?'ok':'todo',
   d:()=>`<p>Cloudflare watches the website repo's <b>main</b> branch. Each push runs <code>npm run build</code> and deploys the static site. Draft posts are left out of the public build.</p>`},
  {id:'live',x:610,y:400,icon:'🚀',t:'Live website',s:p.site_url?p.site_url.replace(/^https?:\/\//,''):'—',time:`${live} live · ${posts.length-live} hidden`,st:p.site_url?'ok':'todo',
   d:()=>`<p>${p.site_url?`<a target="_blank" href="${esc(p.site_url)}">${esc(p.site_url)}</a>`:''} — status is checked automatically (HTTP 200 = live) at the end of each writer run.</p>${posts.length?postRows(posts,20):'<p class="muted">No posts yet.</p>'}`},
  {id:'dash',x:430,y:400,icon:'📊',t:'This dashboard',s:'reads the JSON',time:`updated ${ago(m.generated)}`,st:'ok',d:()=>`<p>Static page in <code>docs/</code>; re-reads <code>data/*.json</code> on every visit.</p>`}];
 const EDGES=[['sched','src',''],['src','col',`${hl.length} feeds`],['col','data',`${m.items_total} stories`],['data','pick',''],['pick','wri',`${wrun.picked??0} clusters`],['wri','repo',`${wrun.written??0} drafts`],['repo','cf','push'],['cf','live',`${live} live`],['data','dash','']];
 const by=Object.fromEntries(NODES.map(n=>[n.id,n])),R=44;
 const path=(a,b)=>{let x1=a.x,y1=a.y,x2=b.x,y2=b.y;const dx=x2-x1,dy=y2-y1;if(Math.abs(dx)>=Math.abs(dy)){const s=Math.sign(dx);x1+=s*R;x2-=s*R;const k=Math.abs(x2-x1)/2;return[`M${x1},${y1} C${x1+s*k},${y1} ${x2-s*k},${y2} ${x2},${y2}`,(x1+x2)/2,(y1+y2)/2]}const s=Math.sign(dy);y1+=s>0?R+92:-R;y2-=s>0?R:-(R+92);const k=Math.abs(y2-y1)/2;return[`M${x1},${y1} C${x1},${y1+s*k} ${x2},${y2-s*k} ${x2},${y2}`,(x1+x2)/2,(y1+y2)/2]};
 const svg=`<svg class="wires" width="1080" height="560">${EDGES.map(([f,t,l])=>{const[d,mx,my]=path(by[f],by[t]);return`<path class="wire ${by[f].st}" d="${d}"/>${l?`<g transform="translate(${mx},${my})"><rect x="-${l.length*3.4+8}" y="-10" width="${l.length*6.8+16}" height="20" rx="10" class="pill"/><text text-anchor="middle" y="4">${esc(l)}</text></g>`:''}`}).join('')}</svg>`;
 const nodeHtml=n=>`<div class="mnode ${n.st}" data-n="${n.id}" style="left:${n.x-70}px;top:${n.y-R}px"><div class="circ"><span>${n.icon}</span><i class="st"></i></div><b>${n.t}</b><span class="sm">${esc(n.s)}</span><span class="sm tm">${esc(n.time)}</span></div>`;
 app.innerHTML=`<p class="muted sm" style="margin:10px 0">Click any circle to open its details. Green = healthy, yellow = needs attention, dashed = not set up.</p><div class="boardwrap"><div class="board">${svg}${NODES.map(nodeHtml).join('')}</div></div><div class="card" id="detail" style="margin-top:14px"><h3>Details</h3><p class="muted">Select a circle above.</p></div><p class="muted sm" style="margin-top:12px">Posts, their status and SEO live in the <a href="#articles">Articles</a> tab.</p>`;
 const sel=id=>{app.querySelectorAll('.mnode').forEach(x=>x.classList.toggle('sel',x.dataset.n===id));const n=by[id];$('#detail').innerHTML=`<h3>${n.icon} ${n.t}</h3>${n.d()}`;sessionStorage.pn=id};
 app.querySelectorAll('.mnode').forEach(el=>el.onclick=()=>sel(el.dataset.n));if(sessionStorage.pn&&by[sessionStorage.pn])sel(sessionStorage.pn)};
document.addEventListener('click',e=>{if(e.target.dataset?.t){location.hash='sources?v=news&t='+e.target.dataset.t}});
/* ====================== controls: GitHub token, status strip, articles, usage ====================== */
const store={get:k=>{try{return localStorage.getItem(k)||''}catch{return''}},set:(k,v)=>{try{v?localStorage.setItem(k,v):localStorage.removeItem(k)}catch{}}};
const DASH='MirzaNumanBaig/AI-xplorekit-dashboard';
const WEBREPO=()=>(D.pipeline&&D.pipeline.target_repo)||'MirzaNumanBaig/AI-xplorekit';
async function gh(path,opt={},repo=DASH){const t=store.get('gh_token');if(!t)throw new Error('No GitHub token yet. Open Setup and add one.');
 const r=await fetch('https://api.github.com/repos/'+repo+path,{...opt,headers:{Accept:'application/vnd.github+json',Authorization:'Bearer '+t,'X-GitHub-Api-Version':'2022-11-28',...(opt.headers||{})}});
 if(r.status===401){store.set('gh_token','');strip();throw new Error('GitHub rejected the saved token. Add a new one in Setup.')}
 if(!r.ok){let m='';try{m=(await r.json()).message}catch{}
  if(r.status===403&&/personal access token/i.test(m))throw new Error('Your token cannot write to '+repo+'. In GitHub → Settings → Developer settings → Fine-grained tokens, add that repository and set Contents + Actions to Read and write, then paste the token again in Setup.');
  throw new Error('GitHub '+r.status+(m?': '+m:''))}return r.status===204?null:r.json()}
async function checkWrite(){const bad=[];for(const repo of[DASH,WEBREPO()]){try{const r=await gh('',{},repo);if(!r.permissions||!r.permissions.push)bad.push(repo)}catch{bad.push(repo)}}return bad}
const b64d=s=>new TextDecoder().decode(Uint8Array.from(atob(s.replace(/\n/g,'')),c=>c.charCodeAt(0)));
const b64e=s=>{let x='';new TextEncoder().encode(s).forEach(c=>x+=String.fromCharCode(c));return btoa(x)};
function fmSet(t,k,v){const m=t.match(/^---\n([\s\S]*?)\n---/);if(!m)return t;const re=new RegExp('^'+k+':.*$','m'),line=k+': '+v;const f=re.test(m[1])?m[1].replace(re,()=>line):m[1]+'\n'+line;return'---\n'+f+'\n---'+t.slice(m[0].length)}
async function setPostFields(file,kv){const path='content/posts/'+encodeURIComponent(file);
 const f=await gh('/contents/'+path,{},WEBREPO());let t=b64d(f.content);for(const[k,v]of Object.entries(kv))t=fmSet(t,k,JSON.stringify(String(v)));
 await gh('/contents/'+path,{method:'PUT',body:JSON.stringify({message:'Dashboard: update image for '+file,sha:f.sha,content:b64e(t)})},WEBREPO())}
async function setPostStatus(file,status){const path='content/posts/'+encodeURIComponent(file);
 const f=await gh('/contents/'+path,{},WEBREPO());let t=fmSet(fmSet(b64d(f.content),'status',status),'draft',status==='live'?'false':'true');
 await gh('/contents/'+path,{method:'PUT',body:JSON.stringify({message:'Dashboard: set '+file+' to '+status,sha:f.sha,content:b64e(t)})},WEBREPO())}
let toastT;const say=m=>{const t=$('#toast');t.textContent=m;t.hidden=false;clearTimeout(toastT);toastT=setTimeout(()=>t.hidden=true,6000)};
const STL={draft:'Draft',review:'Pending review',live:'Live'};

/* ---- status strip (what is happening, in one row) ---- */
let RUNS=null;
let CFG={};
async function loadCfg(){try{const r=await fetch('https://api.github.com/repos/'+DASH+'/contents/config.json');if(r.ok){CFG=JSON.parse(b64d((await r.json()).content))}}catch{}strip()}
async function setNewStatus(v){if(!store.get('gh_token')){openSetup();strip();return}
 try{const f=await gh('/contents/config.json');const c=JSON.parse(b64d(f.content));c.new_articles_status=v;
  await gh('/contents/config.json',{method:'PUT',body:JSON.stringify({message:'Dashboard: new articles arrive as '+v,sha:f.sha,content:b64e(JSON.stringify(c,null,2)+'\n')})});CFG=c;say('New articles will arrive as: '+STL[v]+'.')}catch(e){say('Could not save: '+e.message)}strip()}
function alertBar(){const el=$('#alert');if(!el)return;const out=[],m=D.meta||{};
 const last=n=>(RUNS||[]).filter(r=>r.name===n&&r.status==='completed'&&!['skipped','cancelled'].includes(r.conclusion))[0];
 for(const n of['Collect & Deploy','Write Blog']){const r=last(n);if(r&&r.conclusion==='failure')out.push(`<b>${n}</b> failed ${ago(r.updated_at)} · <a target="_blank" href="${r.html_url}">open the log</a>`)}
 const age=(Date.now()-new Date(m.generated))/36e5;if(m.generated&&age>5&&!PAUSED)out.push(`<b>Collector is stale</b> · last data ${Math.round(age)}h ago (expected every 3h)`);
 if(PAUSED)out.push('<b>Schedule is paused</b> · nothing runs until you click Resume');
 el.hidden=!out.length;el.innerHTML=out.map(x=>`<div>⚠ ${x}</div>`).join('')}
function strip(){alertBar();const m=D.meta||{},p=D.pipeline||{},P=posts(),n=s=>P.filter(x=>x.status===s).length,crun=m.run||{},wrun=p.run||{},U=(D.usage&&D.usage.entries)||[],now=Date.now();
 const pill=(cls,b,t,id,href)=>{const tag=href?'a':id?'button':'span',at=href?` href="${href}"${/^https?:/.test(href)?' target="_blank" rel="noopener"':''} title="Click to open"`:'';return `<${tag}${id?' id="'+id+'"':''}${at} class="hc ${cls}${href?' lk':''}"><i></i><b>${b}</b><span class="muted">${t}</span></${tag}>`};
 const tk=e=>(+e.input_tokens||0)+(+e.output_tokens||0)+(+e.cache_read_tokens||0)+(+e.cache_creation_tokens||0),d1=U.filter(e=>now-new Date(e.at)<864e5),d7=U.filter(e=>now-new Date(e.at)<7*864e5);
 const fresh=m.generated&&(now-new Date(m.generated))<4*36e5;
 const run=(name,label,fallback)=>{const r=RUNS&&RUNS.find(x=>x.name===name&&!['skipped','cancelled'].includes(x.conclusion));if(!r)return fallback;const going=r.status!=='completed',ok=r.conclusion==='success';
  return pill(going?'run':ok?'ok':'bad',label,going?'running · '+ago(r.run_started_at||r.created_at):(ok?'passed':'failed')+' · '+ago(r.updated_at),'',r.html_url)};
 const acc=p.accounts_configured||0,cur=CFG.new_articles_status||'draft';
 $('#sub').textContent=`${fmt((D.feed&&D.feed.items||[]).length)} stories · updated ${ago(m.generated)}`;
 $('#strip').innerHTML=`<div class="rowf">${acc===0?pill('bad','No writer account','add CLAUDE_TOKEN_1'):pill(acc===1?'warn':'ok',acc+' writer account'+(acc>1?'s':''),acc===1?'no backup if it hits its limit':'backup ready','','#usage')}
  ${pill('ok','Claude',`${fmt(d1.reduce((a,e)=>a+tk(e),0))} tokens today · ${d1.filter(e=>e.ok).length} articles · 7 days ${fmt(d7.reduce((a,e)=>a+tk(e),0))}`,'','#usage')}
  ${PAUSED?pill('warn','Paused','click Resume to run every 3h'):pill('ok','Runs every 3h','next in <span class="cd">'+until(nextCollect())+'</span>','',REPO+'/actions/workflows/collect.yml')}
  ${run('Collect & Deploy','Collect',pill(fresh?'ok':'warn','Collect',m.generated?(fresh?'ok':'stale')+' · '+ago(m.generated)+(crun.seconds!=null?' · took '+dur(crun.seconds):''):'no data','',REPO+'/actions/workflows/collect.yml'))}
  ${run('Write Blog','Write',pill(wrun.at?(wrun.failed&&!wrun.written?'bad':'ok'):'warn','Write',wrun.at?`${wrun.written} written${wrun.failed?', '+wrun.failed+' failed':''} · ${ago(wrun.at)}`:'not run yet','',REPO+'/actions/workflows/write-blog.yml'))}
  ${store.get('gh_token')?pill('ok','Controls on','token saved in this browser','h-tok'):pill('warn','Controls off','add a GitHub token to change things','h-tok')}</div>
 <div class="rowf"><label class="ctl">New articles go to <select id="nsel">${['draft','review','live'].map(v=>`<option value="${v}"${v===cur?' selected':''}>${{draft:'Draft (hidden)',review:'Pending review (hidden)',live:'Published (live)'}[v]}</option>`).join('')}</select></label>
  <div class="nums"><a class="rc" href="#latest"><b>${(D.feed?.items||[]).filter(i=>now-new Date(i.published)<108e5).length}</b>new stories in 3h</a><a class="rc" href="#latest"><b class="ok">${P.filter(x=>x.status==='live'&&now-new Date(x.date)<108e5).length}</b>posts live in 3h</a><a class="rc" href="#website" data-appr><b>${n('review')}</b>to approve</a><span><b>${n('draft')}</b>drafts on site</span><span><b class="ok">${n('live')}</b>published</span></div></div>`;
 const b=$('#h-tok');if(b)b.onclick=openSetup;const ns=$('#nsel');if(ns)ns.onchange=()=>setNewStatus(ns.value)}
async function liveRuns(){try{const j=store.get('gh_token')?await gh('/actions/runs?per_page=10'):await (await fetch('https://api.github.com/repos/'+DASH+'/actions/runs?per_page=10')).json();RUNS=j.workflow_runs||null;strip();if(RUNS.some(r=>r.status!=='completed'))setTimeout(liveRuns,20000)}catch{}}

/* ---- setup dialog ---- */
async function openSetup(){const d=$('#setup'),tok=store.get('gh_token');
 d.innerHTML=`<form method="dialog" class="sd"><div class="sdh"><h2>Setup</h2><button class="btn sm" value="x">Close</button></div>
 <h3>1 · GitHub token <span class="muted sm">(lets this page change post status and start runs)</span></h3>
 <p class="sm muted">It stays in <b>this browser only</b>. Create a <a target="_blank" href="https://github.com/settings/personal-access-tokens/new">fine-grained token</a>: repositories <code>AI-xplorekit-dashboard</code> and <code>AI-xplorekit</code>; permissions <b>Contents: read &amp; write</b> and <b>Actions: read &amp; write</b>.</p>
 <div class="row"><input id="tk" type="password" placeholder="${tok?'saved ('+'•'.repeat(8)+tok.slice(-4)+') — paste a new one to replace':'github_pat_…'}" autocomplete="off"><button type="button" class="btn pri" id="tksave">Save &amp; verify</button>${tok?'<button type="button" class="btn" id="tkdel">Remove</button>':''}</div><p id="tkmsg" class="sm muted"></p>
 <h3>2 · New articles arrive as</h3>
 <div class="row"><select id="ns"><option value="draft">Draft (hidden)</option><option value="review">Pending review (hidden, you approve)</option><option value="live">Live (published right away)</option></select><button type="button" class="btn pri" id="nssave">Save</button></div><p class="sm muted">Applies to posts the writer creates from now on. Change any single post from the Articles tab.</p>
 <h3>3 · Schedule</h3><p class="sm muted">Collection runs every 3 hours; the writer starts automatically after it. Later we can switch to twice a day.</p></form>`;
 d.showModal();
 $('#tksave').onclick=async()=>{const v=$('#tk').value.trim();if(!v){$('#tkmsg').textContent='Paste a token first.';return}
  try{const r=await fetch('https://api.github.com/user',{headers:{Authorization:'Bearer '+v}});if(!r.ok)throw new Error('GitHub says this token is not valid ('+r.status+').');const u=await r.json();store.set('gh_token',v);
   if(store.get('gh_token')!==v)throw new Error('This browser would not store it (private window or blocked site data).');
   await gh('/contents/config.json');const bad=await checkWrite();if(bad.length)throw new Error('Token saved is missing write access to: '+bad.join(', ')+'. Give it Contents: Read and write on both repositories');$('#tkmsg').innerHTML='<span class="ok">Saved. Connected as '+esc(u.login)+'. Write access OK on both repositories.</span>';strip();liveRuns();route()}catch(e){store.set('gh_token','');$('#tkmsg').innerHTML='<span class="bad">'+esc(e.message)+' (check repository access and Contents permission)</span>';strip()}};
 const del=$('#tkdel');if(del)del.onclick=()=>{store.set('gh_token','');strip();d.close();route()};
 $('#nssave').onclick=async()=>{try{const f=await gh('/contents/config.json');const c=JSON.parse(b64d(f.content));c.new_articles_status=$('#ns').value;
   await gh('/contents/config.json',{method:'PUT',body:JSON.stringify({message:'Dashboard: new articles arrive as '+c.new_articles_status,sha:f.sha,content:b64e(JSON.stringify(c,null,2)+'\n')})});say('Saved. New articles will arrive as: '+STL[c.new_articles_status]+'.')}catch(e){say('Could not save: '+e.message)}};
 if(tok)gh('/contents/config.json').then(f=>{try{$('#ns').value=JSON.parse(b64d(f.content)).new_articles_status||'draft'}catch{}}).catch(()=>{})}
$('#setupbtn').onclick=openSetup;
document.addEventListener('click',e=>{if(e.target.closest('[data-appr]'))AF.st='review'});
{const tb=$('#theme'),set=t=>{document.documentElement.dataset.theme=t;try{localStorage.setItem('theme',t)}catch(e){}tb.textContent=t==='dark'?'☀️':'🌙'};
set(document.documentElement.dataset.theme||'light');tb.onclick=()=>set(document.documentElement.dataset.theme==='dark'?'light':'dark')}
$('#run').onclick=async()=>{if(!store.get('gh_token')){openSetup();return}const b=$('#run');b.disabled=true;try{await gh('/actions/workflows/collect.yml/dispatches',{method:'POST',body:JSON.stringify({ref:'main'})});say('Run started: collect, then write (about 5 minutes). The strip above updates live.');setTimeout(liveRuns,4000)}catch(e){say('Could not start: '+e.message)}setTimeout(()=>b.disabled=false,10000)};

/* ---- Articles ---- */
const OV={};let AF={st:'all',q:'',cat:'',dlg:null,view:'cards'};
let SYNC=null;
function posts(){const base=(((D.posts_index&&D.posts_index.posts)||(D.pipeline&&D.pipeline.posts)||[])),have=new Set(base.map(p=>p.file));
 const extra=SYNC?Object.entries(SYNC).filter(([f])=>!have.has(f)).map(([f,x])=>({file:f,title:x.title||f,date:x.date,category:x.category,status:x.status,draft:x.status!=='live',account:'',image:x.image?{src:x.image,credit:x.credit||''}:null})):[];
 return base.concat(extra).map(p=>({...p,status:OV[p.file]||(SYNC&&SYNC[p.file]&&SYNC[p.file].status)||p.status||(p.draft===false?'live':'draft')}))}
/* Sync site: read the real front matter from the website repo so counts are never stale */
async function syncSite(quiet){quiet=quiet===true;const b=$('#sync');b.disabled=true;if(!quiet)b.textContent='Syncing…';
 try{const t=store.get('gh_token'),H={Accept:'application/vnd.github.raw'};if(t)H.Authorization='Bearer '+t;
  const api=p=>fetch('https://api.github.com/repos/'+WEBREPO()+p,{headers:{Accept:'application/vnd.github+json',...(t?{Authorization:'Bearer '+t}:{})}});
  const r=await api('/contents/content/posts');if(!r.ok)throw new Error('GitHub '+r.status+(r.status===403?' (rate limit - add a token in Setup)':''));
  const files=(await r.json()).filter(f=>f.name.endsWith('.md')),out={};
  await Promise.all(files.map(async f=>{const x=await fetch(f.download_url||('https://raw.githubusercontent.com/'+WEBREPO()+'/main/content/posts/'+f.name));if(!x.ok)return;const txt=await x.text(),m=txt.match(/^---\n([\s\S]*?)\n---/);if(!m)return;
   const g=k=>{const l=m[1].match(new RegExp('^'+k+':\\s*(.*)$','m'));return l?l[1].trim().replace(/^"(.*)"$/,'$1'):''};
   const st=g('status')||(g('draft')==='false'?'live':'draft');out[f.name]={status:st,title:g('title'),date:g('date'),category:g('category'),image:g('image'),credit:g('image_credit')}}));
  SYNC=out;for(const f of Object.keys(OV))if(out[f]&&out[f].status===OV[f])delete OV[f];const n=Object.values(out);if(!quiet)say('Synced with the website: '+n.filter(x=>x.status==='live').length+' live, '+n.filter(x=>x.status!=='live').length+' not live.');strip();route()}
 catch(e){if(!quiet)say('Could not sync: '+e.message)}b.disabled=false;b.textContent='Sync site'}
/* Pause / resume the schedule (disables the Collect workflow; Write Blog follows Collect, so it stops too) */
let PAUSED=null;
async function loadPause(){if(!store.get('gh_token'))return;try{const w=await gh('/actions/workflows/collect.yml');PAUSED=w.state!=='active';pauseBtn();strip()}catch{}}
function pauseBtn(){const b=$('#pause');if(!b)return;b.textContent=PAUSED?'Resume':'Pause'}
async function togglePause(){if(!store.get('gh_token')){openSetup();return}const b=$('#pause');b.disabled=true;
 try{await gh('/actions/workflows/collect.yml/'+(PAUSED?'enable':'disable'),{method:'PUT'});PAUSED=!PAUSED;pauseBtn();strip();say(PAUSED?'Paused: no more scheduled runs until you click Resume.':'Resumed: runs every 3 hours again.')}catch(e){say('Could not change the schedule: '+e.message)}b.disabled=false}
const SITE=()=>String((D.pipeline&&D.pipeline.site_url)||'').replace(/\/+$/,'');
function chipFor(x){let t=STL[x.status],c=x.status==='live'?'ok':x.status==='review'?'warn':'';if(x.status==='live'&&!x.live&&x.url){t+=' · publishing…';c='warn'}else if(x.status!=='live'&&x.live){t+=' · hiding…';c='warn'}return`<span class="chip2 ${c}">${t}</span>`}
function seoPanel(x){const q=x.seo;if(!q)return'<p class="muted sm">Not analysed yet. It is checked on the next writer run.</p>';
 return`<div><span class="sc2 ${q.score>=85?'ok':q.score>=60?'warn':'bad'}">SEO ${q.score}/100</span></div><div class="seog">${q.checks.map(c=>`<div class="${c.ok?'y':'n'}"><i>${c.ok?'✓':'✗'}</i><span>${esc(c.label)} <small>${esc(c.note||'')}</small></span></div>`).join('')}</div>`}
async function delRepoFile(path){try{const f=await gh('/contents/'+path,{},WEBREPO());await gh('/contents/'+path,{method:'DELETE',body:JSON.stringify({message:'Dashboard: remove old image',sha:f.sha})},WEBREPO())}catch{}}
function patchIdx(f,v){const p=(D.posts_index.posts||[]).find(z=>z.file===f);if(p)p.image=v}
const IMG={};  /* per-post image editor state: {pend:{url|cur,credit,license,page,auto}, crop, zoom, bm} */
const BM={};
const imgCredit=c=>'Image: '+[c.title?'“'+String(c.title).slice(0,80)+'”':'',c.author&&c.author!=='Unknown author'?c.author:'',c.license,c.provider?'via '+c.provider.split(' · ')[0]:''].filter(Boolean).join(', ');
const FR=1.7;
function drawCrop(cv,bm,crop,zoom){const W=cv.width,H=cv.height,[px,py]=crop.split(' ').map(v=>parseFloat(v)/100),s=Math.max(W/bm.width,H/bm.height)*zoom,ox=(W-bm.width*s)*px,oy=(H-bm.height*s)*py,g=cv.getContext('2d');g.clearRect(0,0,W,H);g.drawImage(bm,ox,oy,bm.width*s,bm.height*s)}
const ghRaw=async(path,repo)=>{const r=await fetch('https://api.github.com/repos/'+repo+path,{headers:{Authorization:'Bearer '+store.get('gh_token'),Accept:'application/vnd.github.raw'}});if(!r.ok)throw new Error('GitHub '+r.status);return r.blob()};
async function loadBM(f){const st=IMG[f];if(!st||!st.pend||st.bm||st.loading)return;st.loading=true;
 try{let blob;if(st.pend.cur){if(!store.get('gh_token')){openSetup();throw new Error('Add a GitHub token to re-crop the current image.')}blob=await ghRaw('/contents/public'+st.pend.cur,WEBREPO())}else{const r=await fetch(st.pend.url);if(!r.ok)throw new Error('HTTP '+r.status);blob=await r.blob()}
  st.bm=await createImageBitmap(blob)}catch(e){st.err=/Failed to fetch|NetworkError/.test(e.message)?'This picture host does not allow the dashboard to copy it. Open it, save it, and use "my own image" instead — or pick another candidate.':e.message}
 st.loading=false;if(location.hash.startsWith('#website')||location.hash.startsWith('#articles')||location.hash==='#blog')V.articles($('#app'))}
function imgPanel(x){const cur=x.image,st=IMG[x.file],C=(D.images&&D.images[x.file])||[],curSrc=cur?(cur.src.startsWith('/')?SITE()+cur.src:cur.src):'';
 const stage=st&&st.pend?`<div class="stage"><h4>Crop</h4>${st.err?`<p class="bad sm">${esc(st.err)}</p>`:st.bm?`<canvas class="cropc" id="cc-${esc(x.file)}" width="680" height="400"></canvas><div class="sm muted">Click the picture to choose the centre. Shape shown is exactly what the article uses.</div><label class="sm">Zoom <input type="range" min="1" max="2.5" step="0.05" value="${st.zoom}" data-zoom="${esc(x.file)}"></label>`:'<p class="muted sm">Downloading the picture…</p>'}
  <div class="ops"><button class="btn sm pri" data-bake="${esc(x.file)}" ${st.bm?'':'disabled'}>Save cropped copy to the website</button><button class="btn sm" data-cancel="${esc(x.file)}">Cancel</button></div><div class="sm muted">A cropped copy is stored in the website repo; no link to the original is kept, so it keeps working if the source removes the file.</div></div>`:'';
 return`<div class="imgp">${cur&&!(st&&st.pend)?`<div class="imgcur"><div class="crop"><img src="${esc(curSrc)}" alt=""></div><div class="sm muted">${esc(cur.credit||'')}</div><div class="ops"><button class="btn sm" data-recrop="${esc(x.file)}">Re-crop</button><button class="btn sm" data-noimg="${esc(x.file)}">Use drawn artwork instead</button></div></div>`:cur?'':'<div class="noimg">No image yet — the website shows its own drawn artwork.</div>'}${stage}
 <h4>Pick another picture <span class="muted sm">free sources; the credit line goes in the caption automatically</span></h4>
 <div class="cands">${C.length?C.map((c,i)=>`<div class="cand"><img loading="lazy" src="${esc(c.thumb)}" alt=""><div class="sm"><b>${esc(c.provider)}</b><br>${esc(c.license)}${c.auto?'':' <span class="bad">· permission needed</span>'}</div><button class="btn sm" data-usei="${i}" data-f="${esc(x.file)}">Use this</button></div>`).join(''):'<p class="muted sm">No candidates found for this story. Paste an image link below.</p>'}</div>
 <details class="own"><summary class="sm">Use my own image link</summary><div class="row"><input id="ou-${esc(x.file)}" placeholder="https://… .jpg (you must have the right to use it)"><input id="oc-${esc(x.file)}" placeholder="Credit, e.g. Photo: Name / Source, licence"><button class="btn sm" data-own="${esc(x.file)}">Next: crop</button></div></details></div>`}
function acard(x){const live=x.live&&x.url,sc=x.seo?x.seo.score:null,cur=x.image,src=cur?(cur.src.startsWith('/')?SITE()+cur.src:cur.src):'';
 const lbl={live:'Live',review:'Pending review',draft:'Draft'}[x.status]+(x.status==='live'&&!x.live?' · publishing…':'');
 return`<div class="ac"><div class="pic">${src?`<img loading="lazy" src="${esc(src)}" alt="">`:`<div class="ph">drawn artwork on the site</div>`}<span class="badge ${x.status}">${lbl}</span></div>
 <div class="bd"><div class="by"><b>${esc(x.category||'No category')}</b> · ${ago(x.date)} · ${esc(x.writer_name||'AI Xplorekit Team')}</div><h3>${live?`<a target="_blank" href="${esc(x.url)}">${esc(x.title)}</a>`:esc(x.title)}</h3>${x.description?`<div class="sm muted">${esc(x.description)}</div>`:''}</div>
 <div class="ft"><select data-f="${esc(x.file)}">${['draft','review','live'].map(v=>`<option value="${v}"${v===x.status?' selected':''}>${STL[v]}</option>`).join('')}</select>${sc==null?'':`<span class="sc2 ${sc>=85?'ok':sc>=60?'warn':'bad'}">SEO ${sc}</span>`}<button class="btn sm" data-open="${esc(x.file)}">Edit</button></div></div>`}
function dlg(x){const live=x.live&&x.url,blob=`https://github.com/${WEBREPO()}/blob/main/content/posts/${encodeURIComponent(x.file||'')}`;
 return`<dialog id="pd"><div class="dlg"><div class="rowf"><h2 style="flex:1">${esc(x.title)}</h2><button class="btn sm" data-close>Close</button></div>
 <div class="sm muted">${esc(x.category||'No category')} · ${esc(x.writer_name||'AI Xplorekit Team')} · ${(x.sources||[]).length} source(s): ${(x.sources||[]).map(esc).join(' · ')}${x.words?' · '+x.words+' words':''}</div>
 <div class="rowf">${live?`<a class="btn sm" target="_blank" href="${esc(x.url)}">View live ↗</a>`:''}<a class="btn sm" target="_blank" href="${blob}">Open file ↗</a>${x.url&&!live?`<span class="sm muted">Permalink when live: ${esc(x.url)}</span>`:''}</div>
 <h4>SEO · AEO · GEO checks</h4>${seoPanel(x)}<h4>Image</h4>${imgPanel(x)}</div></dialog>`}
V.articles=app=>{const P=posts(),n=s=>P.filter(x=>x.status===s).length,q=AF.q.toLowerCase(),cats=[...new Set(P.map(x=>x.category).filter(Boolean))];
 const list=P.filter(x=>(AF.st==='all'||x.status===AF.st)&&(!AF.cat||x.category===AF.cat)&&(!q||(x.title+' '+(x.category||'')).toLowerCase().includes(q))),open=AF.dlg&&P.find(x=>x.file===AF.dlg);
 const pend=P.filter(x=>x.status==='review'),why=x=>[...(x.flags||[]),...((x.seo&&x.seo.checks)||[]).filter(c=>!c.ok&&c.k!=='int_links').map(c=>'SEO: '+c.label)].join(' · ')||'Held by the auto-check';
 app.innerHTML=(pend.length?`<div class="card" style="padding:14px 16px;margin-bottom:12px;border-color:var(--warn)"><div class="sdh"><b>Waiting for your approval (${pend.length})</b><button class="btn pri sm" id="appall">Approve &amp; publish all</button></div>${pend.map(x=>`<div class="sdh" style="padding:8px 0;border-top:1px solid var(--line);gap:12px"><div><b>${esc(x.title)}</b><div class="sm muted">${esc(why(x))}</div></div><button class="btn sm" data-appr1="${esc(x.file)}">Approve &amp; publish</button></div>`).join('')}</div>`:'')+`<div class="chips">${[['all','All',P.length],['review','Pending review',n('review')],['draft','Drafts',n('draft')],['live','Live',n('live')]].map(([k,l,c])=>`<button class="chip ${AF.st===k?'on':''}" data-st="${k}">${l}<b>${c}</b></button>`).join('')}</div>
 <div class="chips">${cats.map(c=>`<button class="chip ${AF.cat===c?'on':''}" data-cat="${esc(c)}">${esc(c)}</button>`).join('')} <button class="chip ${AF.view==='cards'?'on':''}" data-view="cards" style="margin-left:auto">Cards</button><button class="chip ${AF.view==='list'?'on':''}" data-view="list">List</button><input class="q" id="aq" placeholder="Search headlines" value="${esc(AF.q)}" style="max-width:260px"></div>
 ${AF.view==='list'?`<div class="card"><table><tr><th>Post</th><th>Status</th><th>Category</th><th>SEO</th><th>Written</th><th></th></tr>${list.map(x=>`<tr><td>${esc(x.title)}</td><td>${chipFor(x)}${x.flags&&x.flags.length?`<div class="sm" style="color:#a15c00">${esc(x.flags.join(' · '))}</div>`:''}</td><td>${esc(x.category||'–')}</td><td>${x.seo?x.seo.score:'–'}</td><td class="sm">${ago(x.date)}</td><td><button class="btn sm" data-open="${esc(x.file)}">Edit</button></td></tr>`).join('')||'<tr><td class="muted">No posts here yet.</td></tr>'}</table></div>`:`<div class="cards">${list.length?list.map(acard).join(''):'<div class="card muted">No posts here yet.</div>'}</div>`}${open?dlg(open):''}`;
 app.querySelectorAll('[data-view]').forEach(b=>b.onclick=()=>{AF.view=b.dataset.view;V.articles(app)});
 app.querySelectorAll('[data-cat]').forEach(b=>b.onclick=()=>{AF.cat=AF.cat===b.dataset.cat?'':b.dataset.cat;V.articles(app)});
 app.querySelectorAll('[data-open]').forEach(b=>b.onclick=()=>{AF.dlg=b.dataset.open;V.articles(app)});
 const pd=$('#pd');if(pd){pd.showModal();pd.addEventListener('close',()=>{AF.dlg=null;delete IMG[open.file]});pd.querySelector('[data-close]').onclick=()=>pd.close()}
 app.querySelectorAll('[data-st]').forEach(b=>b.onclick=()=>{AF.st=b.dataset.st;V.articles(app)});
 const q$=$('#aq');q$.oninput=()=>{AF.q=q$.value;const pos=q$.selectionStart;V.articles(app);const e=$('#aq');e.focus();e.setSelectionRange(pos,pos)};
 const need=()=>{if(!store.get('gh_token')){openSetup();return false}return true};
 const begin=(f,pend)=>{IMG[f]={pend,crop:'50% 50%',zoom:1,bm:null};loadBM(f);V.articles(app)};
 app.querySelectorAll('canvas.cropc').forEach(cv=>{const f=cv.id.slice(3),st=IMG[f];drawCrop(cv,st.bm,st.crop,st.zoom);cv.onclick=e=>{const r=cv.getBoundingClientRect();st.crop=Math.round(100*(e.clientX-r.left)/r.width)+'% '+Math.round(100*(e.clientY-r.top)/r.height)+'%';drawCrop(cv,st.bm,st.crop,st.zoom)}});
 app.querySelectorAll('[data-zoom]').forEach(i=>i.oninput=()=>{const f=i.dataset.zoom,st=IMG[f];st.zoom=+i.value;drawCrop($('#cc-'+CSS.escape(f)),st.bm,st.crop,st.zoom)});
 app.querySelectorAll('[data-cancel]').forEach(b=>b.onclick=()=>{delete IMG[b.dataset.cancel];V.articles(app)});
 app.querySelectorAll('[data-recrop]').forEach(b=>{if(!need)return;b.onclick=()=>{if(!need())return;const p=posts().find(z=>z.file===b.dataset.recrop);if(!p.image.src.startsWith('/')){say('This image is linked from elsewhere. Pick a candidate or paste a link to make a cropped copy.');return}begin(p.file,{cur:p.image.src,credit:p.image.credit,keep:true})}});
 app.querySelectorAll('[data-usei]').forEach(b=>b.onclick=()=>{const f=b.dataset.f,c=D.images[f][+b.dataset.usei];
  if(!c.auto&&!confirm('This picture belongs to '+c.author+' and is NOT open-licence. Only continue if you have their permission. Use it?'))return;
  begin(f,{url:c.url,credit:imgCredit(c)+(c.auto?'':' (used with permission)'),license:c.license,page:c.page})});
 app.querySelectorAll('[data-own]').forEach(b=>b.onclick=()=>{const f=b.dataset.own,u=$('#ou-'+CSS.escape(f)).value.trim(),cr=$('#oc-'+CSS.escape(f)).value.trim();
  if(!/^https:\/\//.test(u)||!cr){say('Add an https image link and a credit line.');return}begin(f,{url:u,credit:cr,license:'Provided by editor',page:''})});
 app.querySelectorAll('[data-noimg]').forEach(b=>b.onclick=async()=>{if(!need())return;const f=b.dataset.noimg,p=posts().find(z=>z.file===f);try{await setPostFields(f,{image:''});if(p.image.src.startsWith('/'))await delRepoFile('public'+p.image.src);patchIdx(f,null);delete IMG[f];V.articles(app);say('Back to drawn artwork. Image file removed.')}catch(e){say('Could not save: '+e.message)}});
 app.querySelectorAll('[data-bake]').forEach(b=>b.onclick=async()=>{if(!need())return;const f=b.dataset.bake,st=IMG[f],p=posts().find(z=>z.file===f);b.disabled=true;
  try{const cv=document.createElement('canvas');cv.width=1360;cv.height=800;drawCrop(cv,st.bm,st.crop,st.zoom);
   const blob=await new Promise(r=>cv.toBlob(r,'image/jpeg',0.86)),stem=f.replace(/\.md$/,''),path='/img/posts/'+stem+'.jpg';
   const buf=new Uint8Array(await blob.arrayBuffer());let bin='';for(let i=0;i<buf.length;i+=8192)bin+=String.fromCharCode.apply(null,buf.subarray(i,i+8192));
   let sha;try{sha=(await gh('/contents/public'+path,{},WEBREPO())).sha}catch{}
   await gh('/contents/public'+path,{method:'PUT',body:JSON.stringify({message:'Dashboard: cropped image for '+f,content:btoa(bin),...(sha?{sha}:{})})},WEBREPO());
   const pe=st.pend;await setPostFields(f,{image:path,image_alt:(String(pe.title||'').replace(/\.(jpe?g|png|webp|gif)$/i,'').replace(/_/g,' ').replace(/\s*\(\d{6,}\)/,'').trim()||'Image')+' - illustration for: '+p.title,image_credit:pe.credit,image_license:pe.license||(p.image&&p.image.license)||'',image_source_url:pe.page||'',image_crop:'50% 50%',image_zoom:1});
   if(p.image&&p.image.src.startsWith('/')&&p.image.src!==path)await delRepoFile('public'+p.image.src);
   patchIdx(f,{src:path,credit:pe.credit,crop:'50% 50%',zoom:'1'});delete IMG[f];V.articles(app);say('Saved: the cropped copy is in the website repo and the original is not kept. Site rebuilds in 1–2 minutes.')}
  catch(e){b.disabled=false;say('Could not save: '+e.message)}});
 const approve=async fs=>{if(!need())return;for(const f of fs){OV[f]='live';try{await setPostStatus(f,'live')}catch(e){delete OV[f];say('Could not publish: '+e.message);break}}V.articles(app);strip();say('Published. The site rebuilds in 1–2 minutes.');syncSite(true)};
 app.querySelectorAll('[data-appr1]').forEach(b=>b.onclick=()=>{b.disabled=true;approve([b.dataset.appr1])});const aa=$('#appall');if(aa)aa.onclick=()=>{if(confirm('Publish all '+pend.length+' waiting posts?')){aa.disabled=true;approve(pend.map(x=>x.file))}};
 app.querySelectorAll('select[data-f]').forEach(sel=>sel.onchange=async()=>{const f=sel.dataset.f,v=sel.value;
  if(!store.get('gh_token')){sel.value=posts().find(x=>x.file===f).status;openSetup();return}
  try{OV[f]=v;V.articles(app);strip();await setPostStatus(f,v);say(`Saved: "${STL[v]}". The site rebuilds in 1–2 minutes.`);syncSite(true)}catch(e){delete OV[f];V.articles(app);strip();say('Could not save: '+e.message)}})};

/* ---- Usage (Claude tokens/cost per post, images) with a date range ---- */
let UR={p:'7d',from:'',to:''};
V.usage=app=>{const U=D.usage||{entries:[],images:[]},now=Date.now(),day=864e5;
 let from=0,to=now+day;if(UR.p==='24h')from=now-day;else if(UR.p==='7d')from=now-7*day;else if(UR.p==='30d')from=now-30*day;else if(UR.p==='custom'){from=UR.from?new Date(UR.from).getTime():0;to=UR.to?new Date(UR.to).getTime()+day:to}
 const E=(U.entries||[]).filter(e=>{const t=new Date(e.at).getTime();return t>=from&&t<to}),ok=E.filter(e=>e.ok),sum=k=>E.reduce((a,e)=>a+(+e[k]||0),0);
 const byAcc={},byDay={};E.forEach(e=>{const a=e.account||'(none)';(byAcc[a]??={n:0,cost:0,tok:0}).n++;byAcc[a].cost+=+e.cost_usd||0;byAcc[a].tok+=(+e.input_tokens||0)+(+e.output_tokens||0)+(+e.cache_read_tokens||0)+(+e.cache_creation_tokens||0);
  const d=String(e.at).slice(0,10);(byDay[d]??={n:0,tok:0,cost:0}).n+=e.ok?1:0;byDay[d].tok+=(+e.input_tokens||0)+(+e.output_tokens||0)+(+e.cache_read_tokens||0)+(+e.cache_creation_tokens||0);byDay[d].cost+=+e.cost_usd||0});
 const tok=sum('input_tokens')+sum('output_tokens')+sum('cache_read_tokens')+sum('cache_creation_tokens'),maxd=Math.max(1,...Object.values(byDay).map(x=>x.tok));
 const IM=(U.images||[]).filter(i=>{const t=new Date(i.at).getTime();return t>=from&&t<to});
 app.innerHTML=`<div class="chips">${[['24h','Last 24 hours'],['7d','Last 7 days'],['30d','Last 30 days'],['all','All time'],['custom','Custom']].map(([k,l])=>`<button class="chip ${UR.p===k?'on':''}" data-p="${k}">${l}</button>`).join('')}${UR.p==='custom'?`<input type="date" id="uf" value="${UR.from}"> to <input type="date" id="ut" value="${UR.to}">`:''}</div>
 <div class="stat"><div class="card"><div class="kpi">${ok.length}</div><div class="muted">articles written${E.length-ok.length?` · ${E.length-ok.length} failed`:''}</div></div><div class="card"><div class="kpi">${fmt(tok)}</div><div class="muted">tokens used (in + out + cache)</div></div><div class="card"><div class="kpi">$${sum('cost_usd').toFixed(2)}</div><div class="muted">API-equivalent cost estimate · your plan is a flat subscription, not billed per token</div></div><div class="card"><div class="kpi">${ok.length?dur(Math.round(sum('seconds')/ok.length)):'–'}</div><div class="muted">average time per article${ok.length?` · ${(sum('turns')/ok.length).toFixed(1)} turns`:''}</div></div></div>
 ${E.length?'':'<div class="card muted" style="margin-top:12px">Nothing recorded in this period yet. Usage is recorded on every writer run from now on.</div>'}
 <div class="grid g2" style="margin-top:14px"><div class="card"><h3>By writer account</h3>${Object.entries(byAcc).map(([a,v])=>`<div class="item"><b>${esc(a)}</b> <span class="muted sm">${v.n} call${v.n>1?'s':''} · ${fmt(v.tok)} tokens · $${v.cost.toFixed(2)}</span></div>`).join('')||'<p class="muted sm">–</p>'}</div>
 <div class="card"><h3>By day</h3>${Object.entries(byDay).sort().reverse().slice(0,14).map(([d,v])=>`<div class="item"><span class="sm">${d}</span> <span class="muted sm">${v.n} article${v.n===1?'':'s'} · ${fmt(v.tok)} tokens · $${v.cost.toFixed(2)}</span><div class="bar" style="width:${Math.max(2,Math.round(100*v.tok/maxd))}%"></div></div>`).join('')||'<p class="muted sm">–</p>'}</div></div>
 <h2>Images used <span class="muted sm">source and licence of every picture</span></h2><div class="card">${IM.length?`${IM.map(i=>`<div class="line2"><span>${esc(i.post||'')}</span><span>${esc(i.source||'')} · ${esc(i.license||'')} · ${ago(i.at)}</span></div>`).join('')}`:'<p class="muted">No images tracked yet. Posts currently use the site\'s built-in drawn artwork. Open-licence images will be listed here once that step is added.</p>'}</div>
 <h2>Recent calls <span class="muted sm">newest first</span></h2><div class="card">${E.length?`${[...E].reverse().slice(0,25).map(e=>`<div class="line2"><span>${esc(e.title)}${e.ok?'':' <b class="bad">failed</b>'}</span><span>${esc(e.account||'')} · ${e.seconds!=null?dur(Math.round(e.seconds)):'–'} · ${fmt((+e.input_tokens||0)+(+e.output_tokens||0)+(+e.cache_read_tokens||0)+(+e.cache_creation_tokens||0))} tokens · ${ago(e.at)}</span></div>`).join('')}`:'<p class="muted">–</p>'}</div>`;
 app.querySelectorAll('[data-p]').forEach(b=>b.onclick=()=>{UR.p=b.dataset.p;V.usage(app)});const uf=$('#uf'),ut=$('#ut');if(uf)uf.onchange=()=>{UR.from=uf.value;V.usage(app)};if(ut)ut.onchange=()=>{UR.to=ut.value;V.usage(app)}};

V.blog=app=>V.articles(app);
liveRuns();
loadCfg();
load();

/* ---- Sources hub: sources + every research view as sub-tabs ---- */
V.sources=app=>{if(!D.meta){app.innerHTML='<p>No data yet — run the <b>Collect</b> workflow.</p>';return}
 const q=new URLSearchParams(location.hash.split('?')[1]||''),v=SUB.some(x=>x[0]===q.get('v'))?q.get('v'):'sources';
 app.innerHTML=`<div class="chips">${SUB.map(([k,l])=>`<a class="chip ${v===k?'on':''}" href="#sources?v=${k}" style="text-decoration:none">${l}</a>`).join('')}</div><div id="subbody"></div>`;
 const body=$("#subbody");(v==='sources'?V.srclist:V[v])(body)};
V.website=app=>V.articles(app);
/* ---- Runs tab: add the batch each run produced ---- */
{const base=V.pipeline;V.pipeline=app=>{base(app);const p=D.pipeline||{},wr=[...(p.runs||[])].reverse().slice(0,12),cr=[...((D.meta&&D.meta.runs)||[])].reverse().slice(0,12);
 const batch=r=>r.batch&&r.batch.length?r.batch.map(b=>`<div class="sm">${esc(b.title)} <span class="muted">· ${esc(b.status)}</span></div>`).join(''):`<span class="muted sm">${r.written??0} written${r.failed?' · '+r.failed+' failed':''}</span>`;
 app.insertAdjacentHTML('beforeend',`<h2>Writer batches <span class="muted sm">· what each run published</span></h2><div class="card"><table><tr><th>Run</th><th>Time</th><th>Batch</th></tr>${wr.map(r=>`<tr><td class="sm">${ago(r.at)}</td><td class="sm">${dur(r.seconds)}</td><td>${batch(r)}</td></tr>`).join('')||'<tr><td class="muted sm">No runs yet.</td></tr>'}</table></div><h2>Collector runs <span class="muted sm">· data older than 48 hours is discarded</span></h2><div class="card"><table><tr><th>Run</th><th>Time</th><th>Stories kept</th><th>Sources OK</th></tr>${cr.map(r=>`<tr><td class="sm">${ago(r.at)}</td><td class="sm">${dur(r.seconds)}</td><td>${r.items}</td><td>${r.sources_ok}/${r.sources_total}</td></tr>`).join('')}</table></div>`)}}


/* ---- Latest: what arrived in the last 3h / 24h / 48h, all inside the dashboard ---- */
let LW=3;
V.latest=app=>{const now=Date.now(),H=LW*36e5,P=posts().filter(x=>x.date&&now-new Date(x.date)<H),S=(D.feed?.items||[]).filter(i=>now-new Date(i.published)<H).sort((a,b)=>b.published.localeCompare(a.published));
 const bySrc={};S.forEach(i=>bySrc[i.source]=(bySrc[i.source]||0)+1);
 const pr=x=>`<div class="item"><a class="t" ${x.status==='live'&&x.url?`href="${esc(x.url)}" target="_blank"`:`href="#website"`}>${esc(x.title)}</a><div class="meta">${chipFor(x)}<span>${esc(x.category||'')}</span><span>${ago(x.date)}</span></div>${x.flags&&x.flags.length?`<div class="sm" style="color:#a15c00">Held by auto-check: ${esc(x.flags.join(' · '))}</div>`:''}</div>`;
 app.innerHTML=`<div class="chips">${[3,24,48].map(h=>`<button class="chip ${LW===h?'on':''}" data-w="${h}">Last ${h}h</button>`).join('')}</div>
 <div class="grid g2"><div>${card(`Articles written <span class="muted sm">· ${P.length} · ${P.filter(x=>x.status==='live').length} live</span>`,P.map(pr).join('')||'<p class="muted sm">No articles in this window.</p>')}</div>
 <div>${card(`New stories <span class="muted sm">· ${S.length} from ${Object.keys(bySrc).length} sources</span>`,S.slice(0,80).map(item).join('')||'<p class="muted sm">Nothing new in this window.</p>')}</div></div>`;
 app.querySelectorAll('[data-w]').forEach(b=>b.onclick=()=>{LW=+b.dataset.w;V.latest(app)})};
$('#sync').onclick=()=>syncSite();setTimeout(()=>syncSite(true),1500);$('#pause').onclick=togglePause;loadPause();
