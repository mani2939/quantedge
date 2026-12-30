'use client'
import {useState} from 'react'

const fmt = v => v==null?'—':v.toFixed(2)
const pct = v => v==null?'—':fmt(v*100)+'%'
const change = v => <b className={v<0?'red':'green'}>{pct(v)}</b>
const direction = v => v==null?'—':v?'Up':'Down'

export function Screener({data,source,open}) {
  const {assets,catalog}=data
  const [filter,set]=useState({sector:'All',score:4,volume:0,lo:0,hi:100,weekly:false,macd:false,pattern:'All'})
  const field=k=>({value:filter[k],onChange:e=>set({...filter,[k]:e.target.value})})
  const sectors=[...new Set(Object.keys(assets).map(s=>catalog[s].sector))]
  const list=Object.keys(assets).filter(s=>{
    const a=assets[s].setup
    return (filter.sector==='All'||catalog[s].sector===filter.sector)&&a.score>=filter.score&&
      (a.relative??0)>=filter.volume&&a.rsi>=filter.lo&&a.rsi<=filter.hi&&(!filter.weekly||a.weekly)&&
      (!filter.macd||a.spread>0)&&(filter.pattern==='All'||a.patterns.includes(filter.pattern))
  }).sort((a,b)=>assets[b].setup.score-assets[a].setup.score||assets[b].setup.momentum-assets[a].setup.momentum)
  const stale=s=>source==='market'&&Date.now()-Date.parse(assets[s].day)>5*86400000
  return <>
    <section className="controls">
      <label>Sector<select {...field('sector')}>{['All',...sectors].map(k=><option key={k}>{k}</option>)}</select></label>
      <label>Pattern<select {...field('pattern')}>{['All','Breakout','Breakdown','Bullish engulfing','Bearish engulfing','Doji'].map(k=><option key={k}>{k}</option>)}</select></label>
      {Object.entries({score:'Min score',lo:'RSI min',hi:'RSI max',volume:'Min RVOL'}).map(([k,title])=><label key={k}>{title}<input type="number" min="0" max={k==='score'?6:100} step={k==='volume'?.1:1} {...field(k)}/></label>)}
      {['weekly','macd'].map(k=><label key={k}><input type="checkbox" checked={filter[k]} onChange={()=>set({...filter,[k]:!filter[k]})}/> {k==='weekly'?'Weekly up':'MACD positive'}</label>)}
    </section>
    <div className="flex"><h2>{list.length} matching setups</h2><a href={'/api/training.csv?source='+source}>↓ Training CSV · all {source} symbols</a></div>
    <p>One point each for SMA 10 above 40, weekly uptrend, positive MACD histogram, RSI 50–70, relative volume ≥1.2× and a 20-day breakout. Ties use 20-session returns. Scores are rule counts, not probabilities.</p>
    {!list.length&&<section>No matches. Check your source or lower the minimum score.</section>}
    <div className="cards">{list.map(s=>{
      const f=assets[s].setup
      return <section key={s}>
        <div className="flex"><div><strong>{s}</strong><small>{catalog[s].sector} · {f.day}</small></div>
          <div className="gauge" style={{'--score':f.score*60+'deg'}}><b>{f.score}/6</b></div></div>
        {stale(s)&&<p className="red">Older snapshot · refresh before use</p>}
        <p>{f.patterns.join(' · ')||'No pattern detected'}</p>
        <div className="facts">{Object.entries({'RSI':fmt(f.rsi),'RVOL':fmt(f.relative),'Weekly':direction(f.weekly),'20 days':pct(f.momentum),'Support':fmt(f.support),'Resistance':fmt(f.resistance)}).map(([k,v])=><div key={k}><small>{k}</small><b>{v}</b></div>)}</div>
        <p>{f.reasons.join('  ·  ')||'No positive conditions'}</p>
        <button className="active" onClick={()=>open(s)}>Inspect chart ↗</button>
      </section>
    })}</div>
  </>
}

function Metrics({items}){
  return <div className="scroll"><table><thead><tr>{['Strategy','Net','Drawdown','Sharpe','Sortino','Profit factor','Trades'].map(t=><th key={t}>{t}</th>)}</tr></thead>
    <tbody>{Object.entries(items).map(([name,v])=><tr key={name}><td>{name}</td><td>{change(v.net)}</td><td>{pct(v.drawdown)}</td><td>{fmt(v.sharpe)}</td><td>{fmt(v.sortino)}</td><td>{fmt(v.factor)}</td><td>{v.trades}</td></tr>)}</tbody></table></div>
}

export function Builder({data,source,initial}){
  const [result,set]=useState(null),[busy,B]=useState(false),[error,E]=useState('')
  const [presets,save]=useState([])
  const [rules,R]=useState({symbol:initial,minimum:50,maximum:70,volume:1,bps:5,weekly:true,trend:true,macd:true})
  function edit(k,v){R({...rules,[k]:v});set(null)}
  async function run(e){
    e.preventDefault();B(true);E('');set(null)
    try{
      const res=await fetch('/api/compare?'+new URLSearchParams({...rules,source}),{cache:'no-store'})
      const out=await res.json()
      if(!res.ok)throw Error(typeof out.detail==='string'?out.detail:'Check parameters')
      set(out)
    }catch(err){E(err.message)}finally{B(false)}
  }
  return <>
    <section><h2>Build a daily strategy</h2>
      <p>Hold while every enabled condition holds. Switch at the next open. Both sides incur costs.</p>
      <form onSubmit={run}><fieldset disabled={busy} className="controls">
        <label>Instrument<select value={rules.symbol} onChange={e=>edit('symbol',e.target.value)}>{Object.keys(data.assets).map(s=><option key={s}>{s}</option>)}</select></label>
        {Object.entries({minimum:'Min RSI',maximum:'Max RSI',volume:'Min RVOL',bps:'Cost (bps)'}).map(([k,v])=><label key={k}>{v}<input type="number" required min="0" max={k==='bps'?500:100} step={k==='volume'?.1:1} value={rules[k]} onChange={e=>edit(k,e.target.value)}/></label>)}
        {Object.entries({trend:'SMA 10 > 40',weekly:'Weekly up',macd:'MACD > signal'}).map(([k,v])=><label key={k}><input type="checkbox" checked={rules[k]} onChange={()=>edit(k,!rules[k])}/>{v}</label>)}
        <button className="primary">{busy?'Testing…':'Compare strategies'}</button>
        <button type="button" onClick={()=>{const history=JSON.parse(localStorage.getItem('qe-rules-v1')||'[]');const list=[rules,...history].slice(0,10);localStorage.setItem('qe-rules-v1',JSON.stringify(list));save(list)}}>Save revision</button>
        <button type="button" onClick={()=>save(JSON.parse(localStorage.getItem('qe-rules-v1')||'[]'))}>Load revisions</button>
      </fieldset></form>
      {presets.map((v,i)=><button key={i} disabled={busy||!data.assets[v.symbol]} onClick={()=>{R(v);set(null)}}>#{i+1} · {v.symbol} RSI {v.minimum}–{v.maximum}</button>)}
      {error&&<p role="alert">{error}</p>}
    </section>
    {result&&<>
      <section className="block"><h2>{rules.symbol} · {result.start} to {result.end}</h2>
        <Metrics items={result.records}/>
        <p>Trend uses SMA 10/40. Momentum requires a positive MACD histogram and RSI ≥50. Breakout requires a close above the prior 20 highs. Each test exits at the final close. Undefined ratios appear as —.</p>
      </section>
      <section className="block"><h2>Walk-forward validation</h2>
        <p>Select the strongest net strategy over 126 sessions, then test it on the next 42. Rolling results carry positions across folds. Each row below starts flat.</p>
        {result.rolling?<><Metrics items={{Rolling:result.rolling}}/>
          {result.folds.map(f=><div className="flex line" key={f.start}><small>{f.start} → {f.end}</small><b>{f.rule}</b>{change(f.net)}</div>)}</>:<p>At least 208 completed bars required.</p>}
      </section></>}
  </>
}

export function Journal({data,paper,submit,busy}){
  const account=data.account
  const [amount,set]=useState(500)
  if(!account)return <section>Switch to Saved market data and refresh your watchlist. Simulated demo prices are excluded from the journal and paper account.</section>
  const rows=paper?account.orders:account.ideas
  const done=rows.filter(x=>x.net!=null)
  return <>
    <div className="metrics">{(paper?[['Settled equity','$'+fmt(account.equity)],['Available','$'+fmt(account.cash)]]:[['Signals',rows.length],['Pending',rows.length-done.length]]).concat([['Evaluated',done.length],['Positive',done.length?pct(done.filter(x=>x.net>0).length/done.length):'—']]).map(([k,v])=><article key={k}><small>{k}</small><strong>{v}</strong></article>)}</div>
    <section>
      <h2>{paper?'Virtual account · USD':'Recorded setups · 4+ points'}</h2>
      <p>{paper?'$10,000 initial cash. Orders reserve funds until settlement. Entry at the first available open after the submission date (UTC), exit at the fifth close.':'Latest 150 qualifying signals, including skipped trades. Returns use the next available open after the signal date and the fifth close. Paper allocations use a separate entry clock.'} 5 bps per side. Keep symbols on the watchlist and refresh to update.</p>
      {!paper&&<label>Paper allocation ($) <input type="number" min="1" max="1000" value={amount} onChange={e=>set(e.target.value)}/></label>}
      {!rows.length&&<p>No records yet.</p>}
      {rows.map(v=><div key={v.symbol+v.day} className="flex line">
        <div><b>{v.symbol} · {v.score}/6</b><br/><small>{v.day} · {v.currency}</small></div>
        <small>{paper?'$'+v.stake+' · '+(v.fill?'Filled '+v.fill+' @ '+fmt(v.opening):'Awaiting open'):v.reasons.join(' · ')}</small>
        {v.net==null?<span>Pending</span>:<div>{change(v.net)}　{v.exit}</div>}
        {!paper&&v.currency==='USD'&&!v.stake&&data.assets[v.symbol]?.day===v.day&&
          <button className="active" disabled={busy||!(amount>0&&amount<=1000)} onClick={()=>submit(v,amount)}>Queue paper order</button>}
      </div>)}
    </section>
  </>
}
