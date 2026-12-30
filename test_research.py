import os
import tempfile
import unittest
from datetime import date,timedelta
from unittest.mock import patch

import ledger
import market
import research


class ResearchTests(unittest.TestCase):
    def setUp(self):
        self.bars=market.samples()['JPM']['bars']
        self.stats=market.indicators(self.bars)

    def test_prefix_and_prior_channel(self):
        rows=research.features(self.bars,self.stats)
        self.assertEqual(rows[:130],research.features(self.bars[:130],self.stats[:130]))
        self.assertEqual(rows[130]['resistance'],max(r[2] for r in self.bars[110:130]))
        last=self.bars[129][:]
        last[4]=last[2]=10000
        changed=self.bars[:129]+[last]
        f=research.features(changed,market.indicators(changed))[-1]
        self.assertIn('Breakout',f['patterns'])
        self.assertEqual(f['weekly'],rows[129]['weekly'])

    def test_forward_labels(self):
        rows=list(research.dataset('JPM',self.bars,self.stats))
        self.assertEqual(len(rows),len(self.bars)-44)
        self.assertEqual(rows[-1][2],self.bars[-1][0])
        self.assertAlmostEqual(rows[0][-1],self.bars[44][4]*.9995/(self.bars[40][1]*1.0005)-1)

    def test_rolling_prefix(self):
        short=research.compare({'bars':self.bars[:208]},self.stats[:208])
        full=research.compare({'bars':self.bars},self.stats)
        self.assertEqual(short['folds'],full['folds'][:1])
        self.assertEqual(short['folds'][0]['start'],self.bars[166][0])
        self.assertEqual(short['rolling']['net'],short['folds'][0]['net'])
        self.assertRaises(ValueError,research.compare,{'bars':self.bars},self.stats,minimum=71,maximum=50)

    def test_round_trip(self):
        result=research.evaluate([['a',100,101,98,99,1],['b',105,110,104,105,1]],[True,False],5)
        self.assertAlmostEqual(result['net'],105*.9995/(100*1.0005)-1)
        self.assertIsNone(result['factor'])
        self.assertEqual(result['trades'],1)


class AccountTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        env=patch.dict(os.environ,QE_DB=tmp.name+'/ledger.sqlite')
        env.start()
        self.addCleanup(env.stop)
        self.db=market.connect()
        self.addCleanup(self.db.close)
        with self.db:
            self.db.execute("INSERT INTO watch VALUES('JPM')")
        self.bars=market.samples()['JPM']['bars']
        self.day=self.bars[-1][0]
        self.today=date.fromisoformat(self.day)+timedelta(days=1)
        self.refresh()

    def refresh(self):
        with patch('market.download',return_value={'bars':self.bars,'currency':'USD'}):
            self.assertEqual(market.refresh(self.db,['JPM']),{})

    def test_paper_clock_and_idempotence(self):
        ledger.submit(self.db,'JPM',self.day,500,self.today)
        self.assertRaises(ValueError,ledger.submit,self.db,'JPM',self.day,500,self.today)
        for i in range(5):
            self.bars.append([str(self.today+timedelta(days=i)),100+i,110,90,101+i,500])
        self.refresh()
        account=ledger.journal(self.db)
        self.assertEqual(account['cash'],9500)
        self.assertIsNone(account['orders'][0]['net'])
        self.assertEqual(account['orders'][0]['opening'],101)
        idea=next(x for x in account['ideas'] if x['day']==self.day)
        self.assertAlmostEqual(idea['net'],105*.9995/(100*1.0005)-1)
        self.bars.append([str(self.today+timedelta(days=5)),105,110,90,106,500])
        self.refresh()
        self.refresh()
        account=ledger.journal(self.db)
        self.assertEqual(len(account['orders']),1)
        self.assertAlmostEqual(account['cash'],10000+500*(106*.9995/(101*1.0005)-1))
        self.assertEqual(account['cash'],account['equity'])

    def test_reject_stale_and_oversize(self):
        self.assertRaises(ValueError,ledger.submit,self.db,'JPM',self.day,1001,self.today)
        self.assertRaises(ValueError,ledger.submit,self.db,'JPM',self.day,100,self.today+timedelta(days=6))

    def test_endpoints(self):
        try:
            from fastapi.testclient import TestClient
        except ImportError:
            self.skipTest('Install requirements.txt for HTTP tests')
        from api import app
        with TestClient(app) as client:
            r=client.get('/api/compare?source=market&symbol=JPM')
            self.assertEqual(r.status_code,200)
            self.assertEqual(len(r.json()['records']),4)
            r=client.get('/api/training.csv?source=market')
            self.assertTrue(r.text.startswith('symbol,as_of,label_end'))
            self.assertEqual(client.post('/api/paper?symbol=JPM').status_code,403)
            self.assertEqual(client.get('/api/dashboard').json()['account'],None)
