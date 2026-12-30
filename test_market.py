import os
import tempfile
import unittest
from datetime import date,timedelta
from unittest.mock import patch

import market


def fixture():
    return {'meta':dict(symbol='NVDA',interval='1day',exchange='NASDAQ',currency='USD'),
            'values':[dict(datetime=str(date(2025,1,1)+timedelta(days=i)),
                           open=i+10, high=i+11, low=i+9, close=i+10, volume=123)
                      for i in range(61)]}


class MarketTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        env=patch.dict(os.environ,QE_DB=self.tmp.name+'/test.sqlite')
        env.start()
        self.addCleanup(env.stop)
        self.today=date(2025,3,2)
        self.series=market.decode('NVDA',fixture(),self.today)

    def test_indicators(self):
        bars=self.series['bars']
        output=market.indicators(bars)
        self.assertEqual(len(bars),60)
        self.assertEqual(output[:40],market.indicators(bars[:40]))
        self.assertIsNone(output[13]['rsi'])
        self.assertIsNone(output[32]['signal'])
        for k,v in dict(rsi=100,atr=2,macd=7,signal=7,upper=59.5+2*33.25**.5).items():
            self.assertAlmostEqual(output[-1][k],v)
        flat=market.indicators([['d',2,2,2,2,0]]*45)[-1]
        self.assertEqual(flat['rsi'],50)
        self.assertEqual(flat['atr'],0)

    def test_bad_feed(self):
        for change in [dict(high=1),dict(volume='nan'),dict(datetime='2025-01-02')]:
            payload=fixture()
            payload['values'][0].update(change)
            self.assertRaises(ValueError,market.decode,'NVDA',payload,self.today)
        self.assertRaises(ValueError,market.decode,'AZN',fixture(),self.today)

    def test_storage(self):
        db=market.connect()
        with db:
            db.execute("INSERT INTO watch VALUES('NVDA')")
        db.close()
        db=market.connect()
        self.addCleanup(db.close)
        self.assertEqual(market.watch(db),['NVDA'])
        with patch('market.download',return_value=self.series):
            for _ in range(2):
                self.assertEqual(market.refresh(db,['NVDA']),{})
        with patch('market.download',side_effect=OSError()):
            self.assertIn('NVDA',market.refresh(db,['NVDA']))
        data=market.dashboard(db,'market',10,40,5)
        self.assertEqual(len(data['scans']),1)
        self.assertEqual(data['assets']['NVDA']['signal'],'Long')

    def test_api(self):
        try:
            import fastapi
        except ImportError:
            self.skipTest('Install requirements.txt for HTTP tests')
        from fastapi.testclient import TestClient
        from api import app
        client=TestClient(app)
        self.assertEqual(client.get('/api/dashboard').status_code,200)
        self.assertEqual(client.post('/api/add?symbol=NVDA').status_code,403)
        client.headers.update({'X-QuantEdge':'local'})
        self.assertEqual(client.post('/api/add?symbol=NVDA').status_code,200)
        with patch('market.download',return_value=self.series):
            self.assertEqual(client.post('/api/refresh').json(),{})
        self.assertIn('NVDA',client.get('/api/dashboard?source=market').json()['assets'])
        self.assertEqual(client.post('/api/remove?symbol=NVDA').status_code,200)

    def test_schedule(self):
        from datetime import datetime
        from daily import due
        monday=datetime(2026,12,28,5)
        self.assertTrue(due(monday,None))
        self.assertFalse(due(monday,monday.date()))
        self.assertFalse(due(monday-timedelta(minutes=1),None))
        self.assertFalse(due(monday-timedelta(days=1),None))
