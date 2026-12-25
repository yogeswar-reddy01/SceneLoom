"""Fetch a pinned Hima CPU release into this project."""
from voice import Path,hashlib,json
from urllib.request import urlopen
from concurrent.futures import ThreadPoolExecutor

repo='Prahaladha/hima-tts-nano-te-ONNX'
revision='8fd92e3956163815892f6adcf7e3aae91e70272b'
base=Path(__file__).resolve().parent/'.hima'
files='requirements.txt README.md hima_onnx/__init__.py text/normalize.py text/indic_languages.py voices/voices.json config.yaml tokenizer.model voices/voices.safetensors prefix.safetensors onnx/voices/frame_int8.onnx onnx/voices/step_int8.onnx onnx/decoder_int8.onnx'.split()
def get(name):
    dst=base/name
    dst.parent.mkdir(exist_ok=True,parents=True)
    info=meta[name]
    if dst.exists() and dst.stat().st_size==info['size']:return
    tmp=dst.with_suffix(dst.suffix+'.part')
    with urlopen(f'https://huggingface.co/{repo}/resolve/{revision}/{name}',timeout=90) as f,tmp.open('wb') as out:
        while chunk:=f.read(1024*1024):out.write(chunk)
    if tmp.stat().st_size!=info['size']:raise ValueError(name)
    if 'lfs' in info:
        with tmp.open('rb') as f:
            if hashlib.file_digest(f,'sha256').hexdigest()!=info['lfs']['sha256']:raise ValueError(name)
    tmp.replace(dst)
    print(name,flush=True)
if __name__=='__main__':
    meta={x['rfilename']:x for x in json.load(urlopen(f'https://huggingface.co/api/models/{repo}/revision/{revision}?blobs=true',timeout=40))['siblings']}
    with ThreadPoolExecutor(4) as pool:list(pool.map(get,files))
