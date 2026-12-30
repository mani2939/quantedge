import csv
import io
import json
from fastapi import Response
from market import samples, indicators
from ledger import submit
from research import compare, dataset
from contextlib import closing
from typing import Literal

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.trustedhost import TrustedHostMiddleware

from market import CATALOG, connect, dashboard, refresh, watch

app = FastAPI(title='QuantEdge', version='0.3')
app.add_middleware(TrustedHostMiddleware, allowed_hosts=['localhost','127.0.0.1','testserver'])


@app.get('/api/dashboard')
def state(source: Literal['demo','market']='demo', fast:int=10, slow:int=40, bps:int=5):
    with closing(connect()) as db:
        try:
            return dashboard(db,source,fast,slow,bps)
        except ValueError as e:
            raise HTTPException(422,str(e)) from e


@app.post('/api/{action}')
def mutate(action: Literal['add','remove','refresh','paper'], request: Request, symbol:str='', day:str='', stake:int=0):
    if request.headers.get('X-QuantEdge') != 'local':
        raise HTTPException(403,'Local dashboard required')
    with closing(connect()) as db:
        if action=='paper':
            try:
                submit(db,symbol,day,stake)
                return {}
            except ValueError as e:
                raise HTTPException(422,str(e)) from e
        if action=='refresh':
            if not watch(db):
                raise HTTPException(422,'Add a watchlist symbol first')
            return refresh(db,watch(db))
        if symbol not in CATALOG:
            raise HTTPException(422,'Unknown symbol')
        with db:
            if action=='add':
                db.execute('INSERT OR IGNORE INTO watch VALUES(?)',(symbol,))
            else:
                if db.execute('SELECT 1 FROM paper WHERE symbol=? AND settled IS NULL',(symbol,)).fetchone():
                    raise HTTPException(409,'Keep this symbol until the paper order settles')
                db.execute('DELETE FROM watch WHERE symbol=?',(symbol,))
        return {}


def universe(db, source):
    if source=='demo':
        return samples()
    return {s:json.loads(raw) for s,raw in db.execute(
        'SELECT symbol,payload FROM history JOIN watch USING(symbol)')}


@app.get('/api/compare')
def comparison(symbol:str, source:Literal['demo','market'], minimum:int=50, maximum:int=70,
               volume:float=1, weekly:bool=True, macd:bool=True, trend:bool=True, bps:int=5):
    with closing(connect()) as db:
        series = universe(db,source).get(symbol)
    if not series:
        raise HTTPException(404,'No series available')
    try:
        return compare(series,indicators(series['bars']),bps,minimum=minimum,maximum=maximum,
                       volume=volume,weekly=weekly,macd=macd,trend=trend)
    except ValueError as e:
        raise HTTPException(422,str(e)) from e


@app.get('/api/training.csv')
def export(source:Literal['demo','market']):
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(['symbol','as_of','label_end','rsi','macd_histogram','return20',
                     'atr_fraction','relative_volume','trend','weekly','score','net_return5'])
    with closing(connect()) as db:
        for symbol,series in universe(db,source).items():
            bars = series['bars']
            writer.writerows(dataset(symbol,bars,indicators(bars)))
    return Response(buf.getvalue(),media_type='text/csv',headers={
        'Content-Disposition':f'attachment; filename="quantedge-{source}.csv"',
        'Cache-Control':'no-store'})
