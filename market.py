"""End-of-day research. All timestamps on bars are exchange-local dates."""
import ledger
from research import features
import json
import math
import os
import sqlite3
from contextlib import closing
from datetime import date, datetime, timezone
from pathlib import Path
from statistics import fmean, pstdev
from urllib.parse import urlencode
from urllib.request import Request, urlopen
from zoneinfo import ZoneInfo

from engine import demo, simulate

CATALOG = {}
for line in """NVDA|Nvidia|Technology|US|Stocks
AAPL|Apple|Technology|US|Stocks
MSFT|Microsoft|Technology|US|Stocks
JPM|JPMorgan Chase|Financials|US|Stocks
XOM|Exxon Mobil|Energy|US|Stocks
LLY|Eli Lilly|Healthcare|US|Stocks
SPY|SPDR S&P 500|Broad market|US|ETFs
XLK|Technology Select Sector|Technology|US|ETFs
XLE|Energy Select Sector|Energy|US|ETFs
XLF|Financial Select Sector|Financials|US|ETFs
HSBA|HSBC|Financials|UK|Stocks
SHEL|Shell|Energy|UK|Stocks
AZN|AstraZeneca|Healthcare|UK|Stocks
ULVR|Unilever|Consumer staples|UK|Stocks
ISF|iShares Core FTSE 100|Broad market|UK|ETFs
VUSA|Vanguard S&P 500|Broad market|UK|ETFs
VWRL|Vanguard FTSE All-World|Broad market|UK|ETFs""".splitlines():
    symbol, name, sector, region, kind = line.split('|')
    CATALOG[symbol] = dict(name=name, sector=sector, region=region, kind=kind)


def indicators(bars):
    prices, output = [], []
    gain = loss = atr = signal = 0
    diffs = []
    for i, (_, opening, high, low, close, volume) in enumerate(bars):
        previous = prices[-1] if i else close
        prices.append(close)
        change = close - previous
        up, down = max(change, 0), max(-change, 0)
        tr = max(high, previous) - min(low, previous)
        if i <= 14:
            gain += up / 14
            loss += down / 14
            if i:
                atr += tr / 14
        else:
            gain = (13*gain + up)/14
            loss = (13*loss + down)/14
            atr = (13*atr + tr)/14
        if i == 11:
            fast = fmean(prices)
        elif i > 11:
            fast += (close-fast)*2/13
        if i == 25:
            slow = fmean(prices)
        elif i > 25:
            slow += (close-slow)*2/27
        if i >= 25:
            diffs.append(fast-slow)
            if i == 33:
                signal = fmean(diffs)
            elif i > 33:
                signal += (diffs[-1]-signal)/5
        if i >= 19:
            mid, width = fmean(prices[-20:]), 2*pstdev(prices[-20:])
        output.append(dict(
            rsi=(100*gain/(gain+loss) if gain+loss else 50) if i>=14 else None,
            atr=atr if i>=14 else None, macd=diffs[-1] if diffs else None,
            signal=signal if i>=33 else None,
            upper=mid+width if i>=19 else None, lower=mid-width if i>=19 else None))
    return output


def decode(symbol, payload, today):
    meta = payload.get('meta', {})
    uk = CATALOG[symbol]['region']=='UK'
    if meta.get('symbol') != symbol or meta.get('interval') != '1day':
        raise ValueError('No matching daily series. Check key, plan and rate limit.')
    if meta.get('exchange') not in (('LSE','London Stock Exchange') if uk else ('NYSE','NASDAQ','NYSE Arca','NYSEARCA','NYSE ARCA','CBOE','BATS')):
        raise ValueError('Unexpected exchange')
    rows = []
    seen = set()
    for item in payload['values']:
        day = date.fromisoformat(item['datetime'])
        if day >= today:
            continue
        o,h,l,c,v = [float(item[k]) for k in ('open','high','low','close','volume')]
        if (not all(math.isfinite(x) for x in (o,h,l,c,v)) or day in seen
                or not 0 < l <= min(o,c) <= max(o,c) <= h or v < 0):
            raise ValueError('Invalid or duplicate bar')
        seen.add(day)
        rows.append([day.isoformat(),o,h,l,c,v])
    if len(rows)<41:
        raise ValueError('Insufficient completed sessions')
    if not isinstance(meta.get('currency'),str):
        raise ValueError('Missing quote currency')
    return dict(bars=sorted(rows), currency=meta['currency'])


def download(symbol):
    key = os.getenv('TWELVE_DATA_API_KEY')
    if not key:
        raise ValueError('Set TWELVE_DATA_API_KEY on the Python server')
    uk = CATALOG[symbol]['region']=='UK'
    query = urlencode(dict(symbol=symbol+(':LSE' if uk else ''), interval='1day',
                           outputsize=1250, adjust='splits'))
    req = Request('https://api.twelvedata.com/time_series?'+query,
                  headers={'Authorization':'apikey '+key})
    with urlopen(req, timeout=15) as response:
        payload = json.load(response)
    today = datetime.now(ZoneInfo('Europe/London' if uk else 'America/New_York')).date()
    return decode(symbol,payload,today)


def research(series, fast=10, slow=40, bps=5):
    bars = series['bars']
    result = simulate([[r[0],r[1],r[4]] for r in bars],fast,slow,bps)
    stats = indicators(bars)
    return dict(**result, setup=features(bars,stats)[-1], currency=series['currency'], bars=bars[-252:],
                stats=stats[-252:], day=bars[-1][0])


def samples():
    # Synthetic ranges and volumes are only used in the demo workspace.
    return {s:dict(currency='DEMO',bars=[
        [d,o,max(o,c)*1.006,min(o,c)*.994,c,1000000+int(c*10000)]
        for d,o,c in rows]) for s,(_,_,rows) in demo().items()}


def connect():
    path = Path(os.getenv('QE_DB', Path.home()/'.quantedge'/'market.sqlite'))
    path.parent.mkdir(exist_ok=True, parents=True)
    db = sqlite3.connect(path, timeout=10)
    db.executescript("""
    CREATE TABLE IF NOT EXISTS watch(symbol TEXT PRIMARY KEY);
    CREATE TABLE IF NOT EXISTS history(symbol TEXT PRIMARY KEY, payload TEXT, updated TEXT);
    CREATE TABLE IF NOT EXISTS scans(symbol TEXT, day TEXT, signal TEXT, rsi REAL,
        scanned TEXT, PRIMARY KEY(symbol,day));
    """)
    db.executescript(ledger.SCHEMA)
    return db


def watch(db):
    return [r[0] for r in db.execute('SELECT symbol FROM watch ORDER BY symbol')]


def refresh(db, symbols):
    errors = {}
    for symbol in symbols:
        try:
            series = download(symbol)
            result = research(series)
            stamp = datetime.now(timezone.utc).isoformat()
            with db:
                old = db.execute('SELECT payload FROM history WHERE symbol=?',(symbol,)).fetchone()
                if old and json.loads(old[0])['bars'][-1][0] > result['day']:
                    raise ValueError('Older data received. Cached series retained.')
                ledger.record(db,symbol,series,result['setup'],stamp)
                db.execute('INSERT OR REPLACE INTO history VALUES(?,?,?)',
                           (symbol,json.dumps(series),stamp))
                db.execute('INSERT OR IGNORE INTO scans VALUES(?,?,?,?,?)',
                           (symbol,result['day'],result['signal'],result['stats'][-1]['rsi'],stamp))
        except (OSError,ValueError,KeyError,TypeError,AttributeError) as exc:
            errors[symbol] = str(exc) if type(exc) is ValueError else 'Provider unavailable or invalid response'
    return errors


def dashboard(db, source, fast, slow, bps):
    series = samples() if source=='demo' else {
        s:json.loads(p) for s,p in db.execute('SELECT symbol,payload FROM history JOIN watch USING(symbol)')}
    scans = db.execute('SELECT symbol,day,signal,rsi FROM scans JOIN watch USING(symbol) ORDER BY day DESC,symbol LIMIT 60')
    return dict(account=ledger.journal(db) if source=='market' else None, catalog=CATALOG, watch=watch(db), scans=list(scans) if source!='demo' else [],
                assets={s:research(v,fast,slow,bps) for s,v in series.items()})


if __name__ == '__main__':
    with closing(connect()) as db:
        symbols = watch(db)
        if not symbols:
            raise SystemExit('Add symbols to the watchlist before scanning')
        errors = refresh(db,symbols)
        print(datetime.now(timezone.utc),len(symbols)-len(errors),'updated',errors)
        raise SystemExit(int(bool(errors)))
