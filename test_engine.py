import unittest
from engine import parse,simulate,demo


class Tests(unittest.TestCase):
    rows = [['a',1,1],['b',2,2],['c',3,3],['d',4,1],['e',5,1],['f',6,1]]

    def test_next_open(self):
        r = simulate(self.rows,2,3,0)
        self.assertEqual(r['trades'],[['d',4,'e',5]])
        self.assertEqual(r['points'][-1][4],12500)
        self.assertEqual(r['drawdown'],-.75)

    def test_costs(self):
        self.assertAlmostEqual(simulate(self.rows,2,3,100)['points'][-1][4],12500*.99/1.01)

    def test_no_future(self):
        self.assertEqual(simulate(self.rows[:4],2,3)['points'],simulate(self.rows,2,3)['points'][:2])

    def test_csv(self):
        h='Date,Symbol,Type,Sector,Open,Close\n'
        a='2025-01-02,ABC,Stocks,Energy,10,11\n'
        self.assertRaises(ValueError,parse,h+a+a)
        self.assertRaises(ValueError,parse,h+a+a.replace('02,','03,').replace('11','nan'))
        self.assertEqual(len(parse(h+a+a.replace('02,','03,'))['ABC'][2]),2)

    def test_demo(self):
        for _,_,rows in demo().values():
            self.assertEqual(len(simulate(rows)['points'][-1]),7)
