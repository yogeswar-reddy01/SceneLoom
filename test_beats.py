import os,tempfile,unittest
from pathlib import Path
import json
import beats
from mix import captions
from motion import compact_transcript,apply_direction

class TimingChecks(unittest.TestCase):
    def test_generated_controls(self):
        parts=[['arm','steel',0,0,0,1,1,1,2,'joint',3,0,0]]
        shots=[['arm','45',1,{'joint':0},{'joint':1}],
               ['arm','115',5,'still','tilted'],
               ['arm',30,93,{'joint':'bad'}, {'joint':'0.5'}]]
        lines=[dict(self.b) for _ in shots]
        apply_direction(lines,dict(parts=parts,shots=shots))
        self.assertEqual(lines[1]['design']['shot'],['arm',115,1,{'joint':1},{'joint':1}])
        self.assertEqual(lines[2]['design']['shot'][2:],[2,{'joint':1},{'joint':.5}])
        self.assertEqual(shots[1][3],'still')
        self.assertTrue(Path('motion-warnings.json').exists())

    def setUp(self):
        self.original=Path.cwd()
        self.tmp=tempfile.TemporaryDirectory()
        os.chdir(self.tmp.name)
        self.b=dict(te='ఒక రెండు మూడు నాలుగు',en='Four short spoken words',object='generated',
                    prompt='Four short spoken words',seconds=3,start=1,end=4,
                    words=[dict(text=w,start=t,end=t+.25) for w,t in zip('ఒక రెండు మూడు నాలుగు'.split(),[1.1,1.42,2.6,3.2])],
                    design=dict(shot=['gate',30,2,{'pressure':0},{'pressure':1}]),
                    blocking=dict(subject='gate',environment='pipe',cause='rising pressure',action='open',effect='water exits'))
    def tearDown(self):
        os.chdir(self.original)
        self.tmp.cleanup()
    def test_directed(self):
        beats.plan([self.b],'te')
        plan=self.b['beat']
        self.assertEqual(plan['effect'],'water exits')
        self.assertAlmostEqual(plan['cue'],1.725)
        self.assertEqual(plan['camera'],'detail')
        self.assertEqual(plan['word'],'మూడు')
        self.assertEqual(len(plan['pauses']),2)
    def test_pause(self):
        captions([self.b],'te','te')
        s=Path('te-te.srt').read_text('utf-8-sig')
        self.assertIn('00:00:01,790',s)
        self.assertIn('00:00:02,600',s)
        self.assertNotIn('రెండు మూడు',s)
    def test_compact(self):
        prompt=compact_transcript([self.b])
        self.assertEqual(len(prompt[0]),2)
        self.assertEqual(prompt[0][1][2],'మూడు')
        self.b['prompt']='Enter the chamber'
        self.assertEqual(compact_transcript([self.b])[0][2],self.b['prompt'])
    def test_action_timing(self):
        b=self.b
        b['object']='collapse'
        b['words'][2]['text']='కుప్పకూలి'
        beats.plan([b],'te')
        self.assertAlmostEqual(beats.motion_at(b,1.725)[1],.55)
        b['words'][2]['start']+=.2
        beats.plan([b],'te')
        self.assertAlmostEqual(beats.motion_at(b,1.825)[1],.55)
