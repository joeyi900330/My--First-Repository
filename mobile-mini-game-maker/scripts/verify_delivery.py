"""Check local deliverables. Does not execute UI, compile Swift, or verify gameplay."""
import argparse,hashlib,json,plistlib,re,zipfile
from html.parser import HTMLParser
from pathlib import Path
from xml.etree import ElementTree as ET
from common import load,inside,dump

class OfflineHTML(HTMLParser):
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if tag=='script' and a.get('src'):raise ValueError('Unbundled script')
        if tag=='link' and a.get('rel')=='stylesheet':raise ValueError('Unbundled stylesheet')
        if tag in ['img','source','audio','video'] and a.get('src') and not a['src'].startswith('data:'):raise ValueError('Unbundled media '+a['src'])
        if tag=='iframe':raise ValueError('Offline shell does not include iframe resources')

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--project',required=True);args=ap.parse_args();root,cfg=load(args.project);html=inside(root,cfg['webOutput']).read_bytes();OfflineHTML().feed(html.decode('utf-8'))
    digest=hashlib.sha256(html).hexdigest();mobile=root/'mobile'
    for p in [mobile/'android/assets/index.html',mobile/'ios/MiniGame/Web/index.html']:
        if p.read_bytes()!=html:raise ValueError('Native HTML differs: '+str(p))
    manifest=ET.parse(mobile/'android/AndroidManifest.xml').getroot();ns='{http://schemas.android.com/apk/res/android}'
    if manifest.attrib['package']!=cfg['appId']:raise ValueError('Wrong appId')
    if manifest.get(ns+'versionName')!=cfg['version'] or manifest.get(ns+'versionCode')!=str(cfg['versionCode']):raise ValueError('Update native manifest version before distribution')
    if manifest.findall('uses-permission'):raise ValueError('Review unexpected permissions')
    activity=manifest.find('application/activity')
    if activity.get(ns+'screenOrientation')!='user':raise ValueError('Unexpected orientation lock')
    info=plistlib.loads((mobile/'ios/MiniGame/Info.plist').read_bytes())
    for key in ['UIInterfaceOrientationPortrait','UIInterfaceOrientationLandscapeLeft','UIInterfaceOrientationLandscapeRight']:
        if key not in info['UISupportedInterfaceOrientations']:raise ValueError('Missing iOS orientation')
    dist=root/'deliverables';dist.mkdir(exist_ok=True)
    blocked={'.p12','.jks','.keystore','.pem','.mobileprovision'};folders={'.signing','.git','.toolchain','node_modules'}
    def safe(name):
        p=Path(name)
        if p.suffix.lower() in blocked or folders.intersection(p.parts) or p.name in ['signing.json','.env']:raise ValueError('Private/build material in sharing folder: '+name)
    for p in dist.rglob('*'):
        if not p.is_file():continue
        safe(str(p.relative_to(dist)))
        if p.suffix.lower() in ['.zip','.apk']:
            with zipfile.ZipFile(p) as z:
                for name in z.namelist():safe(name)
                if p.name==cfg['appId']+'-'+cfg['version']+'.apk' and z.read('assets/index.html')!=html:raise ValueError('Current APK HTML differs from tested bundle')
    build=dist/'android-build.json';verified=False
    if build.exists():
        report=json.loads(build.read_text('utf-8'));apk=dist/report['apk']
        if report['html_sha256']!=digest or report['apk_sha256']!=hashlib.sha256(apk.read_bytes()).hexdigest():raise ValueError('Build verification report is stale')
        verified=bool(report.get('signature_verified') and report.get('alignment_verified'))
    result={'appId':cfg['appId'],'version':cfg['version'],'html_sha256':digest,'native_html_matches':True,'orientation_declarations_checked':True,'sharing_folder_checked':True,'android_build_verified_by_builder':verified,'browser_visual_qa':False,'android_device_tested':False,'xcode_compiled':False,'apple_signed':False,'ios_device_tested':False}
    dump(dist/'delivery-check.json',result);print(json.dumps(result,ensure_ascii=False,indent=2))

if __name__=='__main__':main()
