from contextlib import closing
from typing import Literal

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.trustedhost import TrustedHostMiddleware

from market import CATALOG, connect, dashboard, refresh, watch

app = FastAPI(title='QuantEdge', version='0.2')
app.add_middleware(TrustedHostMiddleware, allowed_hosts=['localhost','127.0.0.1','testserver'])


@app.get('/api/dashboard')
def state(source: Literal['demo','market']='demo', fast:int=10, slow:int=40, bps:int=5):
    with closing(connect()) as db:
        try:
            return dashboard(db,source,fast,slow,bps)
        except ValueError as e:
            raise HTTPException(422,str(e)) from e


@app.post('/api/{action}')
def mutate(action: Literal['add','remove','refresh'], request: Request, symbol:str=''):
    if request.headers.get('X-QuantEdge') != 'local':
        raise HTTPException(403,'Local dashboard required')
    with closing(connect()) as db:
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
                db.execute('DELETE FROM watch WHERE symbol=?',(symbol,))
        return {}
