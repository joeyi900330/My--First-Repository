"""Bundle simple classic-script HTML games, not ES modules or framework builds."""
import argparse,base64,json,mimetypes,re
from pathlib import Path
from urllib.parse import urlsplit,unquote
from common import load,inside

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--project',required=True);args=ap.parse_args();root,cfg=load(args.project)
    entry=inside(root,cfg['webEntry']);out=inside(root,cfg['webOutput']);html=entry.read_text('utf-8')
    def local(ref,base):
        parsed=urlsplit(ref)
        if parsed.scheme or parsed.netloc or parsed.query:raise ValueError('Not a supported local resource: '+ref)
        p=(base/unquote(parsed.path)).resolve()
        if not p.is_relative_to(root) or not p.is_file():raise ValueError('Missing or outside-project resource: '+ref)
        return p
    def data(p):
        return 'data:'+(mimetypes.guess_type(p.name)[0] or 'application/octet-stream')+';base64,'+base64.b64encode(p.read_bytes()).decode('ascii')
    def url_value(ref,base):
        if ref.startswith(('data:','#')):return ref
        return data(local(ref,base))
    def css(p):
        text=p.read_text('utf-8')
        if re.search(r'@import\b',text):raise ValueError('CSS @import requires a real bundler: '+str(p))
        return re.sub(r'url\(\s*([\'"]?)(.*?)\1\s*\)',lambda m:'url("'+url_value(m[2],p.parent)+'")',text,flags=re.S).replace('</style','<\\/style')
    def style_tag(m):
        tag=m[0]
        if not re.search(r'\brel=[\'"]stylesheet[\'"]',tag,re.I):return tag
        match=re.search(r'\bhref=[\'"]([^\'"]+)[\'"]',tag,re.I)
        if not match:raise ValueError('Stylesheet has no quoted href')
        return '<style>'+css(local(match[1],entry.parent))+'</style>'
    html=re.sub(r'<link\b[^>]*>',style_tag,html,flags=re.I)
    def script_tag(m):
        attrs=m[1];ref=re.search(r'\bsrc=[\'"]([^\'"]+)[\'"]',attrs,re.I)
        if not ref:return m[0]
        if re.search(r'\b(?:type|async|defer|integrity)\b',attrs,re.I):raise ValueError('Module/async/defer/integrity scripts require an appropriate build pipeline')
        p=local(ref[1],entry.parent);text=p.read_text('utf-8')
        if re.search(r'(?m)^\s*(?:import\s|export\s)|\bimport\s*\(',text):raise ValueError('JS imports require a real bundler: '+str(p))
        return '<script>'+text.replace('</script','<\\/script')+'</script>'
    html=re.sub(r'<script\b([^>]*)>\s*</script\s*>',script_tag,html,flags=re.I)
    html=re.sub(r'(<(?:img|source)\b[^>]*?\bsrc=)([\'"])(.*?)\2',lambda m:m[1]+m[2]+url_value(m[3],entry.parent)+m[2],html,flags=re.I)
    if re.search(r'\bsrcset\s*=',html,re.I):raise ValueError('Resolve srcset before making a single-file native build')
    assets={}
    for name in cfg.get('assets',[]):assets[name]=data(inside(root,name))
    if '<head>' not in html:raise ValueError('Use an explicit <head> element')
    if assets:html=html.replace('<head>','<head><script>globalThis.MiniGameAssets='+json.dumps(assets,ensure_ascii=False).replace('</','<\\/')+';</script>',1)
    if not re.search(r'http-equiv=[\'"]Content-Security-Policy[\'"]',html,re.I):
        policy="default-src 'none'; img-src data:; media-src data:; font-src data:; style-src 'unsafe-inline'; script-src 'unsafe-inline'; connect-src 'none'; object-src 'none'; base-uri 'none'; frame-src 'none'; form-action 'none'"
        html=html.replace('<head>','<head><meta http-equiv="Content-Security-Policy" content="'+policy+'">',1)
    out.parent.mkdir(parents=True,exist_ok=True);out.write_text(html,'utf-8');print('Bundled:',out)

if __name__=='__main__':main()
