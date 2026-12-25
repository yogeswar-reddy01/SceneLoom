"""Offline Cartesia contract and audio-to-frame tests. No provider credentials."""
import unittest,io,tempfile,json,base64,os,subprocess,wave
from unittest.mock import patch
from pathlib import Path
import pipeline as app
import cartesia_voice as c

def fixture(b,pcm):
    def event(**kw):
        return b'data: '+json.dumps(kw).encode()+b'\n\n'
    return (event(type='chunk',data=base64.b64encode(pcm).decode())+
            event(type='timestamps',word_timestamps=dict(words=[w['text'] for w in b['words']],
              start=[w['start']-b['start'] for w in b['words']],end=[w['end']-b['start'] for w in b['words']]))+
            event(type='done',done=True))

class CartesiaTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(dir=app.ROOT)
        self.addCleanup(self.tmp.cleanup)
        cwd=Path.cwd()
        os.chdir(self.tmp.name)
        self.addCleanup(os.chdir,cwd)
        self.lines=json.loads((app.ROOT/'showcase/te-scenes.json').read_text('utf8'))[:2]
        self.recordings=[]
        with wave.open(str(app.ROOT/'showcase/te.wav'),'rb') as f:
            for b in self.lines:
                self.recordings.append(fixture(b,f.readframes(round(b['seconds']*24000))))
        self.voice=json.dumps(dict(id=c.VOICE,status='active',name='Sindhu',language='te')).encode()
    def test_fail_closed(self):
        with patch.dict(os.environ,{'ASTRA_CARTESIA_MODE':'','ASTRA_CARTESIA_FREE_KEY':''}),patch.object(c,'request') as send:
            with self.assertRaises(ValueError):c.narrate_all(self.lines,Path.cwd())
            with patch.object(app,'narrate') as speak:
                app.process(dict(action='preview',voice='te',sub='te',lines=self.lines))
                self.assertEqual([b['speaker'] for b in speak.call_args.args[0]],['Shruti','Shruti'])
            send.assert_not_called()
    def test_voice_check(self):
        with patch.object(c,'enabled',return_value=True),patch.object(c,'request',return_value=io.BytesIO(b'{}')) as transport:
            with self.assertRaises(ValueError):c.narrate_all(self.lines,Path.cwd())
            self.assertEqual(transport.call_count,1)
    def test_errors(self):
        for response in (b'data: {"type":"error"}',self.recordings[0].splitlines()[0],self.recordings[1]):
            with self.assertRaises(ValueError):c.parse(response.splitlines(),self.lines[0]['te'])
    def test_render(self):
        def stream(path,payload=None):
            if payload is None:return io.BytesIO(self.voice)
            self.assertEqual(path,'/tts/sse')
            self.assertEqual(payload['voice'],c.VOICE)
            self.assertTrue(payload['add_timestamps'])
            self.assertEqual(payload['model_id'],'sonic-3.6')
            return io.BytesIO(self.recordings[[b['te'] for b in self.lines].index(payload['transcript'])])
        original=c.narrate_all
        root=Path.cwd()
        with patch.object(c,'enabled',return_value=True),patch.object(c,'request',side_effect=stream) as calls,patch.object(c,'narrate_all',side_effect=lambda lines,cache:original(lines,root)),patch('urllib.request.build_opener',side_effect=AssertionError('no network')),patch.object(app,'is_gold',return_value=False),patch('pipeline.ROOT',root):
            app.process(dict(action='export',base='abcdef000000',voice='te',sub='te',topic='Test',lines=self.lines,music=False))
            original(self.lines,root)
            self.assertEqual(calls.call_count,3)
        plan=json.loads(Path('plan.json').read_text('utf8'))
        self.assertEqual(plan[0]['speaker'],'Sindhu')
        self.assertEqual(plan[1]['beat']['insert'],'cosmic')
        self.assertLess(abs(plan[1]['beat']['cut']-1.41),.08)
        self.assertTrue(Path('te-te.ass').is_file())
        probe=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_entries','stream=codec_type,nb_frames,duration,width,height','-of','json','te-te.mp4']))['streams']
        print(probe)
        self.assertEqual(int(probe[0]['nb_frames']),134)
        self.assertLess(abs(float(probe[1]['duration'])-5.36),.002)


