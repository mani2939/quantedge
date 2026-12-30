"""Opt-in local scanner. Run one copy while the computer is awake."""
import os
import time
from contextlib import closing
from datetime import datetime
from zoneinfo import ZoneInfo

from market import connect, refresh, watch


def due(now, previous):
    return now.weekday() < 5 and now.hour >= 5 and now.date() != previous


def main():
    if not os.getenv('TWELVE_DATA_API_KEY'):
        raise SystemExit('Export TWELVE_DATA_API_KEY before starting the scanner')
    previous = None
    while True:
        now = datetime.now(ZoneInfo('Europe/London'))
        if due(now, previous):
            with closing(connect()) as db:
                symbols = watch(db)
                errors = refresh(db, symbols)
                print(now.isoformat(), len(symbols)-len(errors), 'updated', errors, flush=True)
            previous = now.date()
        time.sleep(60)


if __name__ == '__main__':
    main()
