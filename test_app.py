from main import *
import tempfile,unittest
import main
from urllib.request import Request,urlopen

def probe(p):
    return json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-of','json',str(p)]))['streams']

class Test(unittest.TestCase):
    def test_tracks(self):
        for lang,sub in [('en','en'),('te','te'),('te','hi')]:
            v,a=probe(ROOT/f'showcase/{lang}-{sub}.mp4')
            self.assertEqual((v['width'],v['height'],v['codec_name']),(1080,1920,'h264'))
            self.assertAlmostEqual(float(v['duration']),60.0)
            self.assertLess(abs(float(a['duration'])-60.0),.1)
            for suffix in ['srt','ass']:
                for code in langs:
                    self.assertGreater((ROOT/f'showcase/{lang}-{code}.{suffix}').stat().st_size,1000)
            self.assertEqual(len(probe(ROOT/f'showcase/{lang}-multi.mp4')),5)

    def test_server(self):
        with ThreadingHTTPServer(('127.0.0.1',0),App) as server:
            main.origin='http://127.0.0.1:'+str(server.server_port)
            threading.Thread(target=server.serve_forever,daemon=True).start()
            try:
                plan=json.load(urlopen(main.origin+'/showcase/plan'))
                self.assertEqual(len(plan['lines']),17)
                with urlopen(Request(main.origin+'/showcase/te-te.mp4',headers={'Range':'bytes=0-100'})) as f:
                    self.assertEqual(len(f.read()),101)
                self.assertIn(b'Voice language',urlopen(main.origin+'/').read())
            finally:server.shutdown()

    def test_edit(self):
        with tempfile.TemporaryDirectory(dir=ROOT) as tmp:
            try:
                os.chdir(tmp)
                from catalog import gold_story; lines=gold_story(60)
                lines[7]['seconds']=2.8
                body=dict(topic='gold',base='showcase',lines=lines,index=7,action='redo',voice='te',sub='hi')
                process(body)
                for i in range(17):
                    path=f'shot{i}.mp4'
                    self.assertEqual(Path(path).read_bytes()==(ROOT/'showcase'/path).read_bytes(),i!=7)
                self.assertAlmostEqual(float(probe('shot7.mp4')[0]['duration']),2.8)
                body['action']='preview'
                process(body)
                self.assertLess(abs(float(probe('preview.mp3')[0]['duration'])-5),.1)
            finally:os.chdir(ROOT)

if __name__=='__main__':unittest.main()

