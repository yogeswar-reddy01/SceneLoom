import json, hashlib, urllib.request as http
from pathlib import Path

repo = 'unsloth/Qwen3-4B-Instruct-2507-GGUF'
name = 'Qwen3-4B-Instruct-2507-Q4_K_M.gguf'
path = Path(__file__).with_name(name)

def fetch():
    if path.exists():
        return path
    print("Downloading the free local Qwen model (~2.5 GB)...", flush=True)
    meta = json.load(http.urlopen(f'https://huggingface.co/api/models/{repo}?blobs=true',timeout=45))
    digest = next(x['lfs']['sha256'] for x in meta['siblings'] if x['rfilename']==name)
    tmp = path.with_suffix('.part')
    offset = tmp.stat().st_size if tmp.exists() else 0
    req = http.Request(f'https://huggingface.co/{repo}/resolve/main/{name}',headers={'Range':f'bytes={offset}-'})
    with http.urlopen(req,timeout=120) as response, tmp.open('ab' if response.status==206 else 'wb') as out:
        while data := response.read(1024*1024):
            out.write(data)
    with tmp.open('rb') as f:
        if hashlib.file_digest(f,'sha256').hexdigest()!=digest:
            raise ValueError('Incomplete model. Retry download or remove the .part file.')
    tmp.replace(path)
    return path

if __name__=='__main__':
    import truststore
    truststore.inject_into_ssl()
    print(fetch())
