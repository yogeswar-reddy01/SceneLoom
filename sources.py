"""Input adapters for public articles, uploaded documents and scripts."""
import base64,io,ipaddress,socket,urllib.request,urllib.parse,re
from pathlib import Path

def document(body):
    mode=body.get('mode','topic')
    if mode=='pdf':
        from pypdf import PdfReader
        raw=base64.b64decode(body['pdf'],validate=True)
        reader=PdfReader(io.BytesIO(raw))
        text=' '.join(page.extract_text() or '' for page in reader.pages[:12])
    elif mode=='url':
        from bs4 import BeautifulSoup
        link=body['topic'].strip()
        url=urllib.parse.urlsplit(link)
        if url.scheme!='https' or not url.hostname or url.port not in (443,None) or url.username:
            raise ValueError('Use a public HTTPS article.')
        for addr in socket.getaddrinfo(url.hostname,443):
            if not ipaddress.ip_address(addr[4][0]).is_global:raise ValueError('Only public articles can be read.')
        class Direct(urllib.request.HTTPRedirectHandler):
            def redirect_request(self,*args):return None
        req=urllib.request.Request(link,headers={'User-Agent':'SceneLoomReels/3.0 (personal article reader)'})
        with urllib.request.build_opener(Direct).open(req,timeout=20) as r:
            soup=BeautifulSoup(r.read(2500000),'html.parser')
        text=' '.join(x.get_text(' ',strip=True) for x in soup.select('p'))
    elif mode=='script':
        return body.get('script','').strip()[:6000]
    else:return ''
    text=re.sub(r'\s+',' ',text).strip()
    if len(text)<100:raise ValueError('No readable article text found. Paste the text under Script.')
    return text[:5200]
