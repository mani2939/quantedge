'use client'
import {Builder,Screener,Journal} from './Research'
import {useState,useEffect} from 'react'

const fmt=x=>x==null?'—':x.toLocaleString('en-GB',{maximumFractionDigits:2,minimumFractionDigits:2})
const pct=x=>(x>0?'+':'')+fmt(x*100)+'%'
const tone=x=>x<0?'red':'green'
const tabs=['Overview','Stocks','ETFs','Watchlist','Screener','Builder','Backtest','Journal','Paper','Scan log']

function Plot({asset,lab}){
  const [period,setPeriod]=useState(65)
  const [hover,setHover]=useState(null)
  const [bands,setBands]=useState(true)
  const rows=(lab?asset.points:asset.bars).slice(-period)
  const stats=asset.stats.slice(-period)
  const values=rows.flatMap((r,i)=>lab?[r[4],r[5]]:[r[2],r[3],...(bands?[stats[i].upper,stats[i].lower]:[])]).filter(v=>v!=null)
  const low=Math.min(...values),high=Math.max(...values)
  const peak=Math.max(1,...rows.map(r=>r[5]))
  const x=i=>8+710*i/(rows.length-1), y=v=>255-230*(v-low)/(high-low||1)
  const width=Math.max(1,440/rows.length)
  const path=fn=>rows.map((r,i)=>fn(r,i)==null?'':x(i)+','+y(fn(r,i))).join(' ')
  const index=Math.min(hover??rows.length-1,rows.length-1), bar=rows[index]
  return <>
    <div className="flex">
      <div>{lab?'Strategy  /  Gross benchmark':<label><input type="checkbox" checked={bands} onChange={()=>setBands(!bands)}/> Bollinger · 20, 2σ</label>}</div>
      <div>{[22,65,126,252].map((n,i)=><button key={n} className={period===n?'active':''} onClick={()=>{setPeriod(n);setHover(null)}}>{['1M','3M','6M','1Y'][i]}</button>)}</div>
    </div>
    <p className="quote">{bar[0]}　{lab?'Strategy '+fmt(bar[4])+'　Hold '+fmt(bar[5]):['O','H','L','C','Vol'].map((k,i)=>k+' '+fmt(bar[i+1])).join('　')}</p>
    <svg viewBox="0 0 830 345" role="img" aria-label={lab?'Portfolio and gross benchmark':'Daily candles and volume'}
      onPointerLeave={()=>setHover(null)} onPointerMove={e=>{
        const rect=e.currentTarget.getBoundingClientRect()
        setHover(Math.max(0,Math.round(((e.clientX-rect.left)*830/rect.width-8)/710*(rows.length-1))))
      }}>
      {[0,1,2,3,4].map(i=><g key={i}><path stroke="#253346" d={'M0 '+(25+i*57.5)+'h730'}/><text x="743" y={30+i*57.5}>{fmt(high-(high-low)*i/4)}</text></g>)}
      {(lab?[4,5]:bands?['upper','lower']:[]).map((k,i)=><polyline key={k} fill="none" stroke={lab&&!i?'#5ae2c0':'#8eaaff'} strokeWidth={lab?2:1.4} points={path((r,j)=>lab?r[k]:stats[j][k])}/>)}
      {!lab&&rows.map(([d,o,h,l,c,v],i)=><g key={d} fill={o>c?'#ff8292':'#52dfbc'}>
        <path stroke={o>c?'#ff8292':'#52dfbc'} d={'M'+x(i)+' '+y(h)+'V'+y(l)}/>
        <rect x={x(i)-width/2} width={width} y={y(Math.max(o,c))} height={Math.max(1,Math.abs(y(o)-y(c)))}/>
        <rect opacity=".42" x={x(i)-width/2} width={width} y={310-v/peak*40} height={v/peak*40}/>
      </g>)}
      {hover!=null&&<path stroke="#8ca1bc" strokeDasharray="4 4" d={'M'+x(index)+' 10V313'}/>}
      <text y="339">{rows[0][0]}</text><text x="625" y="339">{rows.at(-1)[0]}</text>
    </svg>
  </>
}

export default function Page(){
  const [tab,T]=useState('Overview'), [source,S]=useState('demo'), [symbol,P]=useState('NVDA')
  const [data,D]=useState(null), [busy,B]=useState(false), [error,E]=useState('')
  const [query,Q]=useState(''), [region,R]=useState('All')
  const [config,C]=useState({fast:10,slow:40,bps:5})
  async function load(next=source,c=config,action='',s='',params={}){
    B(true);E('')
    try{
      let warnings={}
      if(action){
        const res=await fetch('/api/'+action+'?'+new URLSearchParams({symbol:s,...params}),{method:'POST',headers:{'X-QuantEdge':'local'}})
        warnings=await res.json()
        if(!res.ok)throw Error(warnings.detail||'Update failed')
      }
      const res=await fetch('/api/dashboard?'+new URLSearchParams({...c,source:next}),{cache:'no-store'})
      const result=await res.json()
      if(!res.ok)throw Error(result.detail||'Scan failed')
      D(result);S(next);C(c)
      E(Object.entries(warnings).map(([s,v])=>s+' · '+v).join(' / '))
    }catch(e){E('Could not update. '+e.message)}
    finally{B(false)}
  }
  useEffect(()=>{load()},[])
  const {catalog={},assets={},watch=[],scans=[]}=data||{}
  const list=Object.keys(assets).filter(s=>!['Stocks','ETFs'].includes(tab)||catalog[s].kind===tab).sort((a,b)=>assets[b].change-assets[a].change)
  const selected=list.includes(symbol)?symbol:list[0], a=assets[selected], st=a?.stats.at(-1)
  const lab=tab==='Backtest', end=a?.points.at(-1)
  const groups={}
  for(const s of list)(groups[catalog[s].sector]??=[]).push(assets[s].change)
  const star=s=><button disabled={busy} aria-label={(watch.includes(s)?'Remove ':'Watch ')+s} className="star" onClick={()=>load(source,config,watch.includes(s)?'remove':'add',s)}>{watch.includes(s)?'★':'☆'}</button>
  return <main>
    <header className="flex"><strong><span>◩</span> Quant<span>Edge</span></strong>
      <div><button disabled={busy} className={source==='demo'?'active':''} onClick={()=>load('demo')}>Synthetic demo</button>
      <button disabled={busy} className={source==='market'?'active':''} onClick={()=>load('market')}>Saved market data</button>
      <button disabled={busy} className="primary" onClick={()=>load('market',config,'refresh')}>{busy?'Loading…':'↻ Refresh watchlist'}</button></div>
    </header>
    <nav>{tabs.map(t=><button key={t} className={t===tab?'current':''} onClick={()=>T(t)}>{t}</button>)}</nav>
    {error&&<p role="alert">{error}</p>}
    <div className="flex"><h1>{tab==='Overview'?'Market overview':tab}</h1>
      <small>{source==='demo'?'SIMULATED PRICES & VOLUME':'CACHED DAILY BARS · CHECK DATES'}　 /　RESEARCH ONLY</small></div>
    {tab==='Journal'||tab==='Paper'?<Journal data={data||{}} busy={busy} paper={tab==='Paper'} submit={(v,stake)=>load(source,config,'paper',v.symbol,{day:v.day,stake})}/>:
    tab==='Screener'&&data?<Screener key={source} data={data} source={source} open={s=>{P(s);T('Overview')}}/>:
    tab==='Builder'&&a?<Builder key={source+Object.keys(assets).join(',')} data={data} source={source} initial={selected}/>:
    tab==='Watchlist'?<section>
      <h2>Discover instruments · {watch.length} starred</h2>
      <p>Star a symbol to include it in the next provider refresh. Removing it keeps its local history.</p>
      <input type="search" value={query} onChange={e=>Q(e.target.value)} placeholder="Symbol, sector or name"/>
      {['All','US','UK'].map(r=><button key={r} className={region===r?'active':''} onClick={()=>R(r)}>{r}</button>)}
      {Object.entries(catalog).filter(([s,v])=>(region==='All'||v.region===region)&&[s,...Object.values(v)].join(' ').toLowerCase().includes(query.toLowerCase())).map(([s,v])=><div key={s} className="flex line"><div>{star(s)} <b>{s}</b>　{v.name}</div><small>{v.region} · {v.kind} · {v.sector}</small></div>)}
    </section>:tab==='Scan log'?<section><h2>Market refreshes · SMA 10 / 40</h2><p>First result per symbol and session, latest 60 records. Select saved market data to see logged signals.</p>
      {scans.map(([s,d,t,r])=><div className="flex line" key={s+d}>{d} <b>{s}</b> RSI {fmt(r)} <span>{t}</span></div>)}
    </section>:!a?<section>{busy?'Loading series…':'No cached series here. Add symbols in Watchlist and refresh, or switch to Synthetic demo.'}</section>:<>
      {lab&&<form onSubmit={e=>{e.preventDefault();load(source,Object.fromEntries(new FormData(e.currentTarget)))}}>
        {Object.entries(config).map(([k,v])=><label key={k}>{k==='bps'?'Cost per side (bps)':k+' SMA'} <input name={k} required type="number" defaultValue={v}/></label>)}
        <button className="primary" disabled={busy}>Run backtest</button>
        <p>Showing SMA {config.fast} / {config.slow} · {config.bps} bps per side · 10,000 initial units · next-open fills · full series metrics</p></form>}
      <div className="metrics">{(lab?[['Net return',pct(end[4]/10000-1)],['Gross buy & hold',pct(end[5]/10000-1)],['Max drawdown',pct(a.drawdown)],['Entries',a.trades.length]]:[['RSI · 14',fmt(st.rsi)],['MACD · 12 / 26',fmt(st.macd)],['Signal · 9',fmt(st.signal)],['ATR · 14',fmt(st.atr)]]).map(([k,v])=><article key={k}><small>{k}</small><strong>{v}</strong></article>)}</div>
      <div className="split"><section>
        <div className="flex"><h2>{selected}　{catalog[selected].name} {star(selected)}</h2><b>{fmt(end[1])} {a.currency}　<span className={tone(a.change)}>{pct(a.change)}</span></b></div>
        <p>Through {a.day} · SMA {config.fast}/{config.slow} target at next open　<b>{a.signal}</b></p>
        <Plot asset={a} lab={lab}/>
        {!lab&&<p>20-day support {fmt(a.setup.support)}　/　Resistance {fmt(a.setup.resistance)}　·　{a.setup.patterns.join(' · ')||'No pattern'}</p>}
      </section><section><h2>Daily movers</h2><p>Last available session per symbol</p>
        {list.map(s=><button className={'flex asset '+(selected===s?'active':'')} key={s} onClick={()=>P(s)}><b>{s}</b><small>{assets[s].day}</small><span className={tone(assets[s].change)}>{pct(assets[s].change)}</span></button>)}
      </section></div>
      {lab?<section><h2>Trade log</h2>{a.trades.map(([d,o,t,c])=><div className="flex line" key={d}>Entry {d} · {fmt(o)} <b>{t==='Open'?t:'Exit '+t+' · '+fmt(c)}</b></div>)}</section>:
      <section><h2>Sector heatmap</h2><p>Equal-weight daily moves for displayed symbols only. Dates can differ across markets.</p><div className="heat">{Object.entries(groups).map(([k,v])=>{
        const avg=v.reduce((x,y)=>x+y,0)/v.length
        return <article key={k} style={{background:'rgba('+(avg<0?'212,63,93':'14,177,145')+','+Math.min(.65,.12+Math.abs(avg)*16)+')'}}>{k} · {v.length}<strong>{pct(avg)}</strong></article>
      })}</div></section>}
    </>}
  </main>
}
