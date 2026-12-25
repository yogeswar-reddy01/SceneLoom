import unittest
from unittest.mock import Mock
import dynamic_scene as ds

def fixture(dx):
    return dict(image='a heavy rain shower over a city',placement='before',
                blocking=['rain','falls','city','gravity','wet road'],
                parts=[[str(i),'cyan',x,22,0,x+dx,-24,0,.6,'water',0,0,1]
                       for i,x in enumerate(range(-14,15,4))],
                shot=['3',52,1,{'water':0},{'water':1}])

class DynamicTest(unittest.TestCase):
    def setUp(self):
        self.row=dict(en='Rain falls',te='వర్షం వస్తుంది',prompt='storm',take=0,
                      words=[dict(text='Rain'),dict(text='falls')],seconds=3,beat=dict(cue=1.1))

    def test_design(self):
        a,b=self.row,self.row.copy()
        b['prompt']='strong wind'
        ask=Mock(side_effect=[dict(scenes=[fixture(1),fixture(1)]),dict(scenes=[fixture(1),fixture(10)])])
        ds.plan([a,b],ask,'How does rain fall?',[0,1])
        self.assertEqual(ask.call_count,2)
        self.assertNotEqual(a['design'],b['design'])
        self.assertTrue(ds.photo_frame(a,.2))
        self.assertFalse(ds.photo_frame(a,1.1))
        for k in ['en','prompt','te','take']:
            self.assertNotEqual(a['dynamic']['source'],ds.fingerprint({**a,k:'new'}))

    def test_static(self):
        s=fixture(1)
        for p in s['parts']:p[-1]=0
        with self.assertRaisesRegex(ValueError,'moving'):
            ds.compile_batch([self.row],dict(scenes=[s]),set())
