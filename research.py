"""Causal features, daily long/cash strategies and rolling validation."""
from datetime import date
from math import sqrt
from statistics import fmean, stdev

RULES = ('Trend', 'Momentum', 'Breakout', 'Custom')


def features(bars, stats):
    """Prior 20-session channel and trend of completed weekly closes."""
    weeks, result = [], []
    for i, (day, opening, high, low, close, volume) in enumerate(bars):
        if i and date.fromisoformat(day).isocalendar()[:2] != date.fromisoformat(bars[i-1][0]).isocalendar()[:2]:
            weeks.append(bars[i-1][4])
        if i < 39:
            result.append(None)
            continue
        prior = bars[i-20:i]
        support = min(r[3] for r in prior)
        resistance = max(r[2] for r in prior)
        avg = fmean(r[5] for r in prior)
        rv = volume / avg if avg else None
        trend = fmean(r[4] for r in bars[i-9:i+1]) > fmean(r[4] for r in bars[i-39:i+1])
        weekly = weeks[-1] > fmean(weeks[-4:]) if len(weeks)>=4 else None
        prev_open, prev_close = bars[i-1][1], bars[i-1][4]
        patterns = []
        if close > resistance:
            patterns.append('Breakout')
        if close < support:
            patterns.append('Breakdown')
        if close >= prev_open > prev_close >= opening:
            patterns.append('Bullish engulfing')
        if close <= prev_open < prev_close <= opening:
            patterns.append('Bearish engulfing')
        if high > low and abs(close-opening) <= .1*(high-low):
            patterns.append('Doji')
        rsi = stats[i]['rsi']
        spread = stats[i]['macd'] - stats[i]['signal']
        flags = {'Trend':trend, 'Weekly':weekly is True, 'MACD':spread>0,
                 'RSI 50–70':50<=rsi<=70, 'Volume':rv is not None and rv>=1.2,
                 'Breakout':close>resistance}
        result.append(dict(day=day, support=support, resistance=resistance, weekly=weekly,
                           trend=trend, relative=rv, rsi=rsi, spread=spread, patterns=patterns,
                           score=sum(flags.values()), reasons=[k for k,v in flags.items() if v],
                           atr_pct=stats[i]['atr']/close, momentum=close/prior[0][4]-1))
    return result


def targets(rows, minimum=50, maximum=70, volume=1.0, weekly=True, macd=True, trend=True):
    if not 0<=minimum<=maximum<=100 or not 0<=volume<=100:
        raise ValueError('Check RSI range and minimum relative volume')
    rules = {name:[] for name in RULES}
    for f in rows:
        if not f:
            continue
        rules['Trend'].append(f['trend'])
        rules['Momentum'].append(f['spread']>0 and f['rsi']>=50)
        rules['Breakout'].append('Breakout' in f['patterns'])
        rules['Custom'].append(bool(minimum<=f['rsi']<=maximum and (f['relative'] or 0)>=volume
                                   and (not weekly or f['weekly']) and (not macd or f['spread']>0)
                                   and (not trend or f['trend'])))
    return rules


def evaluate(bars, instructions, bps):
    """Each decision precedes its execution bar. Close all risk at sample end."""
    if not 0<=bps<=500 or not instructions or len(bars)!=len(instructions):
        raise ValueError('Invalid evaluation window or cost')
    cost = bps/10000
    nav = peak = cash = 1.
    qty = drawdown = 0.
    pnl, returns = [], []
    for i, (row, long) in enumerate(zip(bars,instructions)):
        opening, close = row[1], row[4]
        if long and not qty:
            basis = cash
            qty, cash = cash/(opening*(1+cost)), 0
        elif not long and qty:
            cash, qty = qty*opening*(1-cost), 0
            pnl.append(cash-basis)
        if i==len(bars)-1 and qty:
            cash, qty = qty*close*(1-cost), 0
            pnl.append(cash-basis)
        value = cash + qty*close
        returns.append(value/nav-1)
        nav, peak = value, max(value,peak)
        drawdown = min(drawdown,value/peak-1)
    avg = fmean(returns)
    sd = stdev(returns) if len(returns)>1 else 0
    down = sqrt(fmean(min(x,0)**2 for x in returns))
    losses = -sum(x for x in pnl if x<0)
    return dict(net=nav-1, drawdown=drawdown, trades=len(pnl),
                sharpe=sqrt(252)*avg/sd if sd else None,
                sortino=sqrt(252)*avg/down if down else None,
                factor=sum(x for x in pnl if x>0)/losses if losses else None)


def compare(series, stats, bps=5, **options):
    bars = series['bars']
    rules = targets(features(bars,stats), **options)
    # Signal index 39 trades at bar 40. The last decision has no fill yet.
    fills = bars[40:]
    records = {name:evaluate(fills,values[:-1],bps) for name,values in rules.items()}
    folds, decisions = [], []
    for start in range(126,len(fills)-41,42):
        train = slice(start-126,start)
        test = slice(start,start+42)
        best = max(rules,key=lambda k:evaluate(fills[train],rules[k][train],bps)['net'])
        chosen = rules[best][test]
        decisions.extend(chosen)
        folds.append(dict(start=fills[start][0], end=fills[start+41][0], rule=best,
                          **evaluate(fills[test],chosen,bps)))
    return dict(records=records, folds=folds, start=fills[0][0], end=fills[-1][0],
                rolling=evaluate(fills[126:126+len(decisions)], decisions,bps) if decisions else None)


def outcome(bars, index):
    opening, close = bars[index+1][1], bars[index+5][4]
    return close*.9995/(opening*1.0005)-1


def dataset(symbol, bars, stats):
    for i, f in enumerate(features(bars,stats)[:-5]):
        if f is None:
            continue
        yield [symbol,f['day'],bars[i+5][0],f['rsi'],f['spread'],f['momentum'],f['atr_pct'],
               f['relative'],int(f['trend']),int(f['weekly']) if f['weekly'] is not None else None,
               f['score'],outcome(bars,i)]
