"""Run with an ephemeral, terminal-only key. Never save it to disk."""
import argparse
import os
import sys
from getpass import getpass

from market import download


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--daily',action='store_true',help='Start the weekday scan process')
    parser.add_argument('--uk',action='store_true',help='Also check LSE coverage')
    args = parser.parse_args()
    if not os.getenv('TWELVE_DATA_API_KEY'):
        if not sys.stdin.isatty():
            raise SystemExit('Use an interactive terminal or set TWELVE_DATA_API_KEY')
        key = getpass('Twelve Data key (hidden, session only): ').strip()
        if not key or not key.isascii() or not key.isalnum():
            raise SystemExit('Expected an alphanumeric key')
        os.environ['TWELVE_DATA_API_KEY'] = key
    for symbol in (['NVDA','HSBA'] if args.uk else ['NVDA']):
        try:
            data = download(symbol)
            print(symbol,len(data['bars']),'completed bars through',data['bars'][-1][0])
        except (OSError,KeyError,ValueError,TypeError,AttributeError):
            print(symbol,'unverified. Check connectivity, API key, exchange access and quota.')
    if args.daily:
        import daily
        daily.main()
    else:
        import uvicorn
        uvicorn.run('api:app',host='127.0.0.1',port=8766)


if __name__=='__main__':
    main()
