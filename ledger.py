"""Local market-only signal history and capped, USD paper account."""
import json
from datetime import date, datetime, timezone
from research import outcome

SCHEMA = """
CREATE TABLE IF NOT EXISTS ideas(
 symbol TEXT, day TEXT, snapshot TEXT NOT NULL, recorded TEXT NOT NULL,
 PRIMARY KEY(symbol,day));
CREATE TABLE IF NOT EXISTS outcomes(
 symbol TEXT, day TEXT, exit_day TEXT, net REAL, PRIMARY KEY(symbol,day));
CREATE TABLE IF NOT EXISTS paper(
 symbol TEXT, day TEXT, stake INTEGER, submitted TEXT, entry_day TEXT, entry_price REAL, settled TEXT, profit REAL, PRIMARY KEY(symbol,day));
"""


def record(db, symbol, series, feature, stamp):
    bars = series['bars']
    day = bars[-1][0]
    frozen = dict(**feature, currency=series['currency'], price=bars[-1][4], version='six-v1')
    db.execute('INSERT OR IGNORE INTO ideas VALUES(?,?,?,?)',
               (symbol,day,json.dumps(frozen),stamp))
    by_day = {r[0]:i for i,r in enumerate(bars)}
    pending = db.execute("""SELECT day,snapshot FROM ideas LEFT JOIN outcomes USING(symbol,day)
        WHERE symbol=? AND net IS NULL""",(symbol,)).fetchall()
    for signal,snapshot in pending:
        idx = by_day.get(signal)
        if idx is None or idx+5>=len(bars):
            continue
        snap = json.loads(snapshot)
        if snap['price']!=bars[idx][4] or snap['currency']!=series['currency']:
            continue
        db.execute('INSERT OR IGNORE INTO outcomes VALUES(?,?,?,?)',
                   (symbol,signal,bars[idx+5][0],outcome(bars,idx)))


    # Only bars strictly after submission are eligible, even for a late scan.
    for signal,submitted,entry_day,price in db.execute(
            'SELECT day,submitted,entry_day,entry_price FROM paper WHERE symbol=? AND settled IS NULL',
            (symbol,)).fetchall():
        future = [r for r in bars if r[0]>submitted]
        if not future or series['currency']!='USD':
            continue
        if entry_day and (future[0][0]!=entry_day or future[0][1]!=price):
            continue
        db.execute('UPDATE paper SET entry_day=?,entry_price=? WHERE symbol=? AND day=?',
                   (future[0][0],future[0][1],symbol,signal))
        if len(future)>=5:
            db.execute('UPDATE paper SET settled=?,profit=? WHERE symbol=? AND day=?',
                       (future[4][0],future[4][4]*.9995/(future[0][1]*1.0005)-1,symbol,signal))


def journal(db):
    rows = db.execute("""SELECT symbol,day,snapshot,recorded,exit_day,net,stake,submitted,entry_day,entry_price,settled,profit FROM ideas
        LEFT JOIN outcomes USING(symbol,day) LEFT JOIN paper USING(symbol,day)
        ORDER BY day DESC, symbol""")
    entries, orders = [], []
    free, equity = 10000., 10000.
    for s, day, raw, recorded, exit_day, net, stake, submitted, fill, price, settled, profit in rows:
        snap = json.loads(raw)
        if snap['score']<4:
            continue
        entry = dict(symbol=s, **snap, recorded=recorded, exit=exit_day, net=net, stake=stake)
        if len(entries)<150:
            entries.append(entry)
        if not stake:
            continue
        orders.append(dict(entry,submitted=submitted,fill=fill,opening=price,exit=settled,net=profit))
        if profit is None:
            free -= stake
        else:
            free += stake*profit
            equity += stake*profit
    return dict(ideas=entries, orders=orders, cash=free, equity=equity)


def submit(db, symbol, day, stake, today=None):
    today = today or datetime.now(timezone.utc).date()
    if not 1<=stake<=1000:
        raise ValueError('Allocate $1–1,000')
    with db:
        db.execute('BEGIN IMMEDIATE')
        row = db.execute("""SELECT snapshot,payload FROM ideas JOIN history USING(symbol)
                         JOIN watch USING(symbol) WHERE symbol=? AND day=?""",(symbol,day)).fetchone()
        if not row:
            raise ValueError('Refresh your watchlist first')
        snap, series = map(json.loads,row)
        if (snap['score']<4 or snap['currency']!='USD' or series['currency']!='USD'
                or series['bars'][-1][0]!=day or snap['price']!=series['bars'][-1][4]
                or not 0<=(today-date.fromisoformat(day)).days<=4):
            raise ValueError('Requires a recent qualifying USD signal from the latest bar')
        account = journal(db)
        if any(o['symbol']==symbol and o['net'] is None for o in account['orders']):
            raise ValueError('Existing paper allocation for this symbol')
        if account['cash']<stake:
            raise ValueError('Insufficient paper cash')
        db.execute('INSERT INTO paper(symbol,day,stake,submitted) VALUES(?,?,?,?)',
                   (symbol,day,stake,today.isoformat()))
