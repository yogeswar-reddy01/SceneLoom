import argparse,threading,uuid,shutil,webbrowser
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from mix import *
from pipeline import *
from catalog import STYLES
import gemini
key=os.environ.pop('GEMINI_API_KEY','') or os.environ.pop('GOOGLE_API_KEY','')
os.environ.pop('GOOGLE_API_KEY',None)
enabled=False
voice_key=os.environ.pop('ASTRA_CARTESIA_FREE_KEY','') if '--worker' not in sys.argv and cartesia.enabled() else ''

state=dict(busy=False,message='Ready',uid='v2',action='open')
lock=threading.Lock()
def local_key(name):
    for filename in ('.env','.env.txt'):
        try:
            rows=(ROOT/filename).read_text(encoding='utf-8-sig').splitlines()
        except (OSError,UnicodeError):
            continue
        for row in rows:
            field,_,value=row.partition('=')
            value=value.strip().strip('"').strip("'")
            if field.strip()==name and value:
                return value
    return ''

def run(body):
    uid=uuid.uuid4().hex[:12]
    out=folder(uid)
    try:
        out.mkdir()
        save(out/'request.json',body)
        save(out/'status.json',dict(status='Rendering'))
        env={**os.environ,'PYTHONUTF8':'1'}
        if voice_key and body.get('voice')=='te' and body.get('speaker','Sindhu')=='Sindhu':
            env.update(ASTRA_CARTESIA_FREE_KEY=voice_key,ASTRA_CARTESIA_MODE=cartesia.CONFIRM)
        if body.get('engine','local') in gemini.MODELS and enabled and (not body.get('lines') or body.get('dynamic')) and body['action']!='preview':
            env['ASTRA_JOB_GEMINI']=key
        with subprocess.Popen([sys.executable,'-u',str(ROOT/'main.py'),'--worker'],cwd=out,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,encoding='utf8',errors='replace',env=env) as proc,(out/'run.log').open('w',encoding='utf8') as log:
            for line in proc.stdout:
                if line.strip():state['message']=line.strip()[:230]
                log.write(line)
                log.flush()
            if proc.wait():raise ValueError(state['message'])
        save(out/'status.json',dict(status='Draft' if body['action'] in ('draft','save','redo') else 'Ready'))
        state.update(uid=uid,action=body['action'],message='Ready')
    except Exception as e:
        save(out/'status.json',dict(status='Failed'))
        state.update(message='Error - '+str(e))
    finally:
        state['busy']=False
        lock.release()

media=r'(?:cover\.jpg|shot\d+\.mp4|preview\.mp3|(?:te|en)-(?:off|multi|hi|te|en)\.(?:mp4|srt|ass))'
class App(BaseHTTPRequestHandler):
    def log_message(self,*args):pass
    def send(self,data,status=200,mime='application/json'):
        if not isinstance(data,bytes):data=json.dumps(data).encode()
        self.send_response(status)
        self.send_header('Content-Type',mime)
        self.send_header('Cache-Control','no-store')
        self.send_header('Content-Length',str(len(data)))
        self.end_headers()
        self.wfile.write(data)
    def do_POST(self):
        global key,enabled,voice_key
        if self.path not in ('/run','/trash','/provider','/cartesia') or self.headers.get('Origin')!=origin or self.headers['Host']!=origin[7:] or self.headers.get('Content-Type')!='application/json':return self.send({},403)
        body=json.loads(self.rfile.read(min(12000000,int(self.headers['Content-Length']))))
        if self.path=='/cartesia':
            if body.get('clear'):
                voice_key=''
                return self.send(dict(sindhu=False))
            candidate=local_key('CARTESIA_API_KEY')
            if body.get('free') is not True or not re.fullmatch('sk_car_(?!admin_)[A-Za-z0-9_-]{12,300}',candidate):
                return self.send(dict(error='Confirm the Free workspace and use a regular Cartesia API key.'))
            try:cartesia.check_voice(candidate)
            except Exception:return self.send(dict(error='Could not verify Sindhu. Check the key, voice access and internet connection.'))
            voice_key=candidate
            return self.send(dict(sindhu=True))
        if self.path=='/run' and any(k.lower() in ('apikey','api_key','elevenlabs_api_key','xi-api-key','authorization','token','cartesia_api_key','astra_cartesia_free_key','astra_cartesia_mode') for k in body):
            return self.send(dict(error='Credentials are not accepted in jobs.'),400)
        if self.path=='/provider':
            if body.get('clear'):
                key='';enabled=False
                return self.send(dict(enabled=False))
            candidate=local_key('GOOGLE_API_KEY') or key
            if not body.get('free') or not re.fullmatch('[A-Za-z0-9_.-]{15,300}',candidate):
                return self.send(dict(error='Provide a Free Tier key and confirm billing is off.'))
            try:
                gemini.request(body.get('model'),candidate,'Return {"ready":true}',1024)
            except ValueError as exc:return self.send(dict(error=str(exc)))
            key=candidate;enabled=True
            return self.send(dict(enabled=True))
        if 'token' in body:return self.send({},400)
        if self.path=='/trash':
            d=folder(body['uid'])
            if not (d/'plan.json').is_file():return self.send({},404)
            marker=d/'.deleted'
            if body.get('restore'):marker.unlink(missing_ok=True)
            else:marker.touch()
            return self.send(dict(ok=True))
        if not lock.acquire(False):return self.send(state,409)
        state.update(busy=True,message='Starting...')
        threading.Thread(target=run,args=(body,),daemon=True).start()
        self.send(state)
    def do_GET(self):
        if self.headers['Host']!=origin[7:]:return self.send({},403)
        if self.path=='/':return self.send((ROOT/'home.html').read_bytes(),mime='text/html; charset=utf-8')
        if self.path=='/state':return self.send(state)
        if self.path=='/provider':return self.send(dict(enabled=enabled,configured=bool(key or local_key('GOOGLE_API_KEY')),cartConfigured=bool(voice_key or local_key('CARTESIA_API_KEY')),models=gemini.MODELS,sindhu=bool(voice_key)))
        if self.path=='/library':return self.send(dict(cards=listing(),templates=TEMPLATES,styles=STYLES))
        if self.path in ('/studio.css','/studio.js'):
            return self.send((ROOT/self.path[1:]).read_bytes(),mime='text/css' if self.path.endswith('css') else 'text/javascript; charset=utf-8')
        if self.path=='/list':
            result=[]
            for f in sorted(jobs.glob('*/settings.json'),key=lambda f:f.stat().st_mtime,reverse=True):
                if (f.parent/'preview.mp3').exists():continue
                try:result.append([f.parent.name,json.loads(f.read_text('utf8'))['topic']])
                except Exception:pass
            return self.send(result)
        m=re.fullmatch('/(showcase|v2|[a-f0-9]{12})/(plan|'+media+')',self.path)
        if not m:return self.send({},404)
        d=folder(m[1])
        if m[2]=='plan':
            settings=d/'settings.json'
            lines=read_json(d/'plan.json',[])
            if not lines:return self.send({},404)
            conf=read_json(settings,dict(topic='Gold',voice='te',sub='te',music=True))
            return self.send(dict(lines=lines,objects=objects,files=[p.name for p in d.iterdir() if re.fullmatch(media,p.name)],settings=conf,post=publish(lines,conf['voice'],conf['topic'] or 'Story'),sources=read_json(d/'research.json',[])))
        path=d/m[2]
        if not path.is_file():return self.send({},404)
        total=path.stat().st_size
        start,end=0,total-1
        r=re.fullmatch(r'bytes=(\d+)-(\d*)',self.headers.get('Range',''))
        if r:
            start=int(r[1])
            if r[2]:end=min(end,int(r[2]))
        if start>end:return self.send({},416)
        self.send_response(206 if r else 200)
        if r:self.send_header('Content-Range',f'bytes {start}-{end}/{total}')
        self.send_header('Content-Type',{'.jpg':'image/jpeg','.mp4':'video/mp4','.mp3':'audio/mpeg'}.get(path.suffix,'application/octet-stream'))
        self.send_header('Accept-Ranges','bytes')
        self.send_header('Content-Length',str(end-start+1))
        self.end_headers()
        with path.open('rb') as f:
            f.seek(start)
            try:
                while start<=end:
                    data=f.read(min(65536,end-start+1))
                    if not data:break
                    self.wfile.write(data)
                    start+=len(data)
            except OSError:pass

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--worker',action='store_true')
    p.add_argument('--studio',action='store_true')
    p.add_argument('topic',nargs='?')
    p.add_argument('--voice',default='te')
    p.add_argument('--sub',default='te')
    p.add_argument('--duration',type=int,default=60)
    p.add_argument('--draft',action='store_true')
    p.add_argument('--port',type=int,default=7865)
    args=p.parse_args()
    if args.worker:
        job=json.loads(Path('request.json').read_text('utf8'))
        if 'elevenImports' in job:
            save('request.json',{k:v for k,v in job.items() if k!='elevenImports'})
        process(job)
    elif args.topic:
        dest=folder(uuid.uuid4().hex[:12])
        dest.mkdir()
        print(dest,flush=True)
        os.chdir(dest)
        process(dict(duration=args.duration,topic=args.topic,voice=args.voice,sub=args.sub,action='draft' if args.draft else 'auto'))
    else:
        try:server=ThreadingHTTPServer(('127.0.0.1',args.port),App)
        except OSError:server=ThreadingHTTPServer(('127.0.0.1',0),App)
        origin='http://127.0.0.1:'+str(server.server_port)
        print(origin,flush=True)
        webbrowser.open(origin)
        server.serve_forever()


