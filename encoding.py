"""Select an actually usable encoder once per worker. Never change drivers."""
import functools,os,subprocess
from pathlib import Path

@functools.lru_cache(None)
def hardware():
    if os.getenv('ASTRA_CPU')=='1':return None
    root=Path(__file__).resolve().parent
    candidates=list((root/'.video-deps/imageio_ffmpeg/binaries').glob('ffmpeg*.exe'))+['ffmpeg']
    for exe in candidates:
        try:
            probe=subprocess.run([str(exe),'-v','error','-f','lavfi','-i','color=size=1080x1920','-frames:v','3','-c:v','h264_nvenc','-preset','p4','-rc','constqp','-qp','15','-f','null','-'],timeout=60,capture_output=True)
            if probe.returncode==0:return str(exe)
        except (OSError,subprocess.TimeoutExpired):pass
    return None

def options(q):
    if hardware():
        return ['-c:v','h264_nvenc','-preset','p4','-rc','constqp','-qp',str(q),'-forced-idr','1','-bf','0']
    return ['-preset','veryfast','-crf',str(q),'-c:v','libx264']

