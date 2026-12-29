"""Daily, single-asset, long/cash research engine."""
import csv
import io
import math
import random
import re
from datetime import date, timedelta
from statistics import mean


def demo():
    universe = {}
    for seed, (ticker, kind, sector) in enumerate([
        ('NVDA','Stocks','Technology'), ('JPM','Stocks','Financials'),
        ('XOM','Stocks','Energy'), ('LLY','Stocks','Healthcare'),
        ('SPY','ETFs','Broad market'), ('XLK','ETFs','Technology'),
        ('XLF','ETFs','Financials'), ('XLE','ETFs','Energy')]):
        rng = random.Random(seed)
        d, p, rows = date(2024,1,1), 150, []
        while len(rows) < 500:
            d += timedelta(days=1)
            if d.weekday() < 5:
                opening = p * math.exp(rng.gauss(0,.005))
                p = opening * math.exp(rng.gauss(.0006,.016))
                rows.append([d.isoformat(),round(opening,2),round(p,2)])
        universe[ticker] = [kind,sector,rows]
    return universe


def parse(source):
    result = {}
    for i, row in enumerate(csv.DictReader(io.StringIO(source.lstrip('\ufeff'))),2):
        name, kind, sector = (row[k].strip() for k in ('Symbol','Type','Sector'))
        if not re.fullmatch(r'[A-Z0-9.\-]{1,16}',name) or kind not in ('Stocks','ETFs') or not sector:
            raise ValueError(f'Check symbol, type or sector on line {i}')
        values = [float(row[k]) for k in ('Open','Close')]
        if not all(.000001 <= v <= 1e10 for v in values):
            raise ValueError(f'Invalid price on line {i}')
        item = result.setdefault(name,[kind,sector,[]])
        if item[:2] != [kind,sector]:
            raise ValueError(f'Inconsistent classification for {name}')
        item[2].append([date.fromisoformat(row['Date']).isoformat(),*values])
    if not result:
        raise ValueError('No rows found')
    for name, (_,_,rows) in result.items():
        rows.sort()
        if len(rows)<2 or len(set(r[0] for r in rows)) != len(rows):
            raise ValueError(f'Check dates for {name}')
    return result


def simulate(rows, fast=10, slow=40, bps=5):
    if not 2 <= fast < slow <= 250 or not 0 <= bps <= 500:
        raise ValueError('Use 2 ≤ fast < slow ≤ 250 and 0–500 bps')
    if len(rows)<=slow:
        raise ValueError(f'Provide at least {slow+1} sessions per symbol')
    cost = bps/10000
    closes = [r[2] for r in rows]
    cash, units, peak, dd, target = 10000, 0, 10000, 0, False
    points, trades = [], []
    benchmark = rows[slow][1]
    for i in range(slow-1,len(rows)):
        day, opening, close = rows[i]
        # Yesterday's instruction is executed before today's close is observed.
        if target and not units:
            units, cash = cash/(opening*(1+cost)), 0
            trades.append([day,opening,'Open',None])
        elif not target and units:
            cash, units = units*opening*(1-cost), 0
            trades[-1][2:] = [day,opening]
        short = mean(closes[i-fast+1:i+1])
        long = mean(closes[i-slow+1:i+1])
        target = short > long
        nav = cash + units*close
        peak = max(peak,nav)
        dd = min(dd,nav/peak-1)
        points.append([day,close,short,long,nav,10000 if i<slow else 10000*close/benchmark,opening])
    return dict(points=points,trades=trades,drawdown=dd,signal='Long' if target else 'Cash',
                change=close/closes[-2]-1)
