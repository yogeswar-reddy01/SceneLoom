import asyncio,base64,json,tempfile,unittest,os
from pathlib import Path
from unittest.mock import patch,Mock,AsyncMock
import eleven_voice as ev
import narrators,dub,pipeline
from catalog import publish

class VoiceChecks(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.cache=Path(self.temp.name)
        self.addCleanup(self.temp.cleanup)
        self.text='నీరు ఎలా'
        self.line=dict(te=self.text,en='How water',speaker=ev.IMPORT,mood='story',seconds=2)
        self.response=dict(audio_base64='YQ==',alignment=dict(characters=list(self.text),character_start_times_seconds=[i*.1 for i in range(len(self.text))],character_end_times_seconds=[(i+1)*.1 for i in range(len(self.text))]))
    def test_lock(self):
        with patch('socket.socket.connect',side_effect=AssertionError('network forbidden')):
            with self.assertRaisesRegex(ValueError,'locked'):ev.live('hello','en','x'*20)
            with self.assertRaisesRegex(ValueError,'locked'):pipeline.process(dict(voice='te',sub='te',speaker=ev.LIVE,free=True))
        for account in ({},{'tier':'starter'},dict(tier='free',status='active',character_count=9999,character_limit=10000),dict(tier='free',status='active',character_count=0,character_limit=10000)):
            api=Mock()
            api.subscription.return_value=account
            with self.assertRaises(ValueError):ev.live(self.text,'te','x'*20,transport=api)
            api.post_free_only.assert_not_called()
    def test_mock_timestamp_api(self):
        api=Mock()
        api.subscription.return_value=dict(tier='free',status='active',character_count=0,character_limit=10000,can_extend_character_limit=False,allowed_to_extend_character_limit=False)
        api.post_free_only.return_value=self.response
        with patch('eleven_voice.subprocess.run',return_value=Mock(stdout=bytes(48000))):
            _,marks=ev.live(self.text,'te','a'*20,transport=api)
        self.assertEqual(marks[1]['offset'],5000000)
        self.assertEqual(marks[1]['text'],'ఎలా')
        url,body=api.post_free_only.call_args.args
        self.assertIn('/with-timestamps',url)
        self.assertEqual(body['language_code'],'te')
    def test_bad_input(self):
        with self.assertRaises(ValueError):ev.decode(self.response,'other')
        self.response['alignment']['character_start_times_seconds'][0]=-1
        with self.assertRaises(ValueError):ev.decode(self.response,self.text)
        with self.assertRaises(ValueError):ev.bind([self.line],'te',[],self.cache)
    def test_fallback(self):
        with patch('dub.generate',new=AsyncMock(side_effect=ValueError())),patch('offline.english',return_value=('pcm','marks')):
            self.assertEqual(asyncio.run(dub.read([dict(self.line,speaker='Guy')],'en')),[('pcm','marks')])
            with self.assertRaises(ValueError):asyncio.run(dub.read([self.line],'te'))
    def test_existing_audio(self):
        src=next(p for p in (narrators.ROOT/'speech').glob('*.mp3') if p.with_suffix('.json').exists() and 10000<p.stat().st_size<45000)
        rows=[json.loads(r) for r in src.with_suffix('.json').read_text('utf8').splitlines()]
        length=(rows[-1]['offset']+rows[-1]['duration'])/1e7
        text=' '.join(r['text'] for r in rows)
        step=length/len(text)
        raw=dict(audio_base64=base64.b64encode(src.read_bytes()).decode(),alignment=dict(characters=list(text),character_start_times_seconds=[i*step for i in range(len(text))],character_end_times_seconds=[(i+1)*step for i in range(len(text))]))
        b=dict(self.line,te=text)
        path=self.cache/'eleven'
        path.mkdir()
        ev.bind([b],'te',[raw],path)
        pcm,marks=asyncio.run(narrators.generate(b,'te',self.cache,(0,0)))
        self.assertEqual([w['text'] for w in marks],text.split())
        self.assertGreater(len(pcm),10000)
        self.assertIn('elevenlabs.io',publish([b,b],'te','Test')['title'])
        with self.assertRaises(ValueError):ev.saved(dict(b,te='wrong'),'te',path)
        old=Path.cwd()
        try:
            os.chdir(self.cache)
            with patch('dub.ROOT',self.cache.parent),patch('dub.generate',new=AsyncMock(return_value=(pcm,marks))):
                pipeline.narrate([b],'te',preview=True)
                self.assertGreater(Path('preview.mp3').stat().st_size,1000)
        finally:os.chdir(old)
    def test_routing(self):
        with patch('narrators.speak',new=AsyncMock(return_value='edge')) as speak:
            self.assertEqual(asyncio.run(narrators.generate(dict(self.line,speaker='Mohan'),'te',self.cache,(0,0))),'edge')
            speak.assert_awaited_once()
        with patch('offline.english',return_value='offline'):
            self.assertEqual(asyncio.run(narrators.generate(dict(self.line,speaker='Lessac'),'en',self.cache,(0,0))),'offline')
        self.assertTrue(set(narrators.SEEDS).issubset(narrators.SPEAKERS['te']))
