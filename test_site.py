from test_app import *
from unittest.mock import patch
from catalog import gold_story
from story import create
import gemini,io
class StudioTests(unittest.TestCase):
    def test_gold(self):
        for seconds in (30,60,90):
            lines=gold_story(seconds)
            self.assertEqual(len(set(b['object'] for b in lines)),len(lines))
            self.assertEqual(round(sum(b['seconds'] for b in lines),2),seconds)
            self.assertLessEqual(lines[0]['seconds'],2)
        for lang in ('te','en'):
            for code in ('te','hi','en'):
                s=(ROOT/f'showcase/{lang}-{code}.srt').read_text('utf-8-sig')
                for card in s.strip().split('\n\n'):
                    self.assertIn(len(card.splitlines()[2].split()),(2,3,4))
    def test_generate(self):
        with tempfile.TemporaryDirectory(dir=ROOT) as tmp:
            try:
                os.chdir(tmp)
                process(dict(topic='Gold ela, ekkada thayyaraithundhi?',action='auto',voice='en',sub='off',duration=60))
                self.assertAlmostEqual(float(probe('en-off.mp4')[0]['duration']),60)
                self.assertTrue(Path('en-hi.srt').exists())
            finally:os.chdir(ROOT)
    def test_google_transport(self):
        with patch('urllib.request.build_opener') as stub:
            stub.return_value.open.return_value=io.BytesIO(json.dumps({'candidates':[{'content':{'parts':[{'text':'{"ready":true}'}]}}]}).encode())
            result=gemini.request(gemini.MODELS[0],'mock-key','script')
            req=stub.return_value.open.call_args.args[0]
            self.assertTrue(result['ready'])
            self.assertNotIn('mock-key',req.full_url)
            self.assertNotIn(b'mock-key',req.data)
            self.assertRaises(ValueError,gemini.request,'not-listed','mock-key','test')
    def test_provider(self):
        with ThreadingHTTPServer(('127.0.0.1',0),App) as server:
            main.origin='http://127.0.0.1:'+str(server.server_port)
            threading.Thread(target=server.serve_forever,daemon=True).start()
            try:
                def post(body):
                    return json.load(urlopen(Request(main.origin+'/provider',data=json.dumps(body).encode(),headers={'Content-Type':'application/json','Origin':main.origin})))
                with patch.object(gemini,'request',return_value={'ready':True}) as fake:
                    self.assertIn('error',post(dict(token='dummy-credential',model=gemini.MODELS[0],free=False)))
                    fake.assert_not_called()
                    self.assertTrue(post(dict(token='dummy-credential',model=gemini.MODELS[0],free=True))['enabled'])
                    self.assertNotIn(b'dummy-credential',urlopen(main.origin+'/provider').read())
                    self.assertFalse(post({'clear':True})['enabled'])
                self.assertTrue(json.load(urlopen(main.origin+'/library'))['cards'])
            finally:server.shutdown()
if __name__=='__main__':unittest.main()
