"""Build/sign an offline APK using existing official tools. Never prints key passwords."""
from pathlib import Path
import argparse,hashlib,json,os,re,secrets,shutil,subprocess,tempfile,zipfile
from common import load,dump,inside

def run(args,env=None,cwd=None):
    result=subprocess.run([str(x) for x in args],cwd=cwd,env=env,capture_output=True,text=True,encoding='utf-8',errors='replace')
    if result.returncode:raise RuntimeError(Path(str(args[0])).name+' failed\n'+result.stdout+'\n'+result.stderr)
    return result.stdout+result.stderr

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--project',required=True);ap.add_argument('--tools',required=True);args=ap.parse_args();root,cfg=load(args.project)
    toolfile=Path(args.tools).resolve();tools=json.loads(toolfile.read_text('utf-8'));bt=Path(tools['build_tools']);native=root/'mobile/android';dist=root/'deliverables';sign=root/'.signing'
    for key in ['java','javac','keytool','android_jar']:
        if not Path(tools[key]).is_file():raise ValueError('Missing official tool: '+key)
    if not (bt/'aapt2.exe').is_file():raise ValueError('This builder targets Windows Android tools. Use the existing platform build system on other hosts.')
    html=inside(root,cfg['webOutput']).read_bytes()
    if (native/'assets/index.html').read_bytes()!=html:raise ValueError('Refresh native HTML from the tested webOutput before building')
    dist.mkdir(exist_ok=True);sign.mkdir(exist_ok=True)
    signing=sign/'signing.json';keystore=sign/'release.p12'
    if not signing.exists():
        if keystore.exists():raise ValueError('Signing metadata missing; recover original credentials rather than replacing the key')
        dump(signing,{'appId':cfg['appId'],'alias':'game','password':secrets.token_urlsafe(32)})
    credentials=json.loads(signing.read_text('utf-8'))
    if credentials['appId']!=cfg['appId']:raise ValueError('Signing identity belongs to another app')
    env=os.environ.copy();env['MINIGAME_SIGN_PASSWORD']=credentials['password']
    if not keystore.exists():run([tools['keytool'],'-genkeypair','-keystore',keystore,'-storetype','PKCS12','-alias',credentials['alias'],'-keyalg','RSA','-keysize','3072','-validity','10000','-dname','CN=Mini Game, O=Local Game, C=CN','-storepass:env','MINIGAME_SIGN_PASSWORD','-keypass:env','MINIGAME_SIGN_PASSWORD'],env=env)
    previous=dist/'android-build.json'
    if previous.exists():
        old=json.loads(previous.read_text('utf-8'))
        if old['appId']!=cfg['appId'] or cfg['versionCode']<=old['versionCode']:raise ValueError('Increment versionCode for the same application before rebuilding an update')
    # aapt2/zipalign on Windows are unreliable with Unicode input paths.
    with tempfile.TemporaryDirectory(prefix='MiniGameAndroid_') as temp:
        stage=Path(temp);shutil.copytree(native,stage/'app');app=stage/'app';framework=stage/'android.jar';shutil.copyfile(tools['android_jar'],framework)
        run([bt/'aapt2.exe','compile','--dir',app/'res','-o',stage/'resources.zip'])
        run([bt/'aapt2.exe','link','-o',stage/'unsigned.apk','-I',framework,'--manifest',app/'AndroidManifest.xml','--min-sdk-version',cfg.get('minSdk',26),'--target-sdk-version',cfg['targetSdk'],'--version-code',cfg['versionCode'],'--version-name',cfg['version'],'-A',app/'assets',stage/'resources.zip'])
        classes=stage/'classes';classes.mkdir();sources=sorted((app/'src').rglob('*.java'))
        run([tools['javac'],'-encoding','UTF-8','-source','8','-target','8','-classpath',framework,'-d',classes,*sources])
        with zipfile.ZipFile(stage/'classes.jar','w',zipfile.ZIP_DEFLATED) as z:
            for p in classes.rglob('*.class'):z.write(p,p.relative_to(classes).as_posix())
        dex=stage/'dex';dex.mkdir();run([tools['java'],'-cp',bt/'lib/d8.jar','com.android.tools.r8.D8','--min-api',cfg.get('minSdk',26),'--lib',framework,'--output',dex,stage/'classes.jar'])
        with zipfile.ZipFile(stage/'unsigned.apk','a',zipfile.ZIP_DEFLATED) as z:
            for p in dex.glob('*.dex'):z.write(p,p.name)
        run([bt/'zipalign.exe','-f','-P','16','4',stage/'unsigned.apk',stage/'aligned.apk'])
        signer=[tools['java'],'-jar',bt/'lib/apksigner.jar']
        run([*signer,'sign','--ks',keystore,'--ks-key-alias',credentials['alias'],'--ks-pass','env:MINIGAME_SIGN_PASSWORD','--v1-signing-enabled','true','--v2-signing-enabled','true','--v3-signing-enabled','true','--v4-signing-enabled','false','--out',stage/'signed.apk',stage/'aligned.apk'],env=env)
        cert=run([*signer,'verify','--verbose','--print-certs',stage/'signed.apk'])
        assert 'Verified using v2 scheme (APK Signature Scheme v2): true' in cert
        assert 'Verified using v3 scheme (APK Signature Scheme v3): true' in cert
        run([bt/'zipalign.exe','-c','-P','16','4',stage/'signed.apk'])
        badging=run([bt/'aapt2.exe','dump','badging',stage/'signed.apk']);permissions=run([bt/'aapt2.exe','dump','permissions',stage/'signed.apk'])
        assert "package: name='"+cfg['appId']+"'" in badging and 'uses-permission' not in permissions
        with zipfile.ZipFile(stage/'signed.apk') as z:assert z.read('assets/index.html')==html
        certificate=re.search(r'Signer #1 certificate SHA-256 digest: (\w+)',cert).group(1)
        if previous.exists() and json.loads(previous.read_text('utf-8'))['certificate_sha256']!=certificate:raise ValueError('Signer changed; do not distribute this APK as an update')
        apk=dist/(cfg['appId']+'-'+cfg['version']+'.apk');shutil.copyfile(stage/'signed.apk',apk)
    (dist/'android-signature.txt').write_text(cert+'\n'+badging+'\n'+permissions,'utf-8')
    report={'appId':cfg['appId'],'version':cfg['version'],'versionCode':cfg['versionCode'],'apk':apk.name,'apk_sha256':hashlib.sha256(apk.read_bytes()).hexdigest(),'html_sha256':hashlib.sha256(html).hexdigest(),'certificate_sha256':certificate,'signature_verified':True,'alignment_verified':True,'no_permissions':True,'native_device_tested':False}
    dump(previous,report);print(json.dumps(report,ensure_ascii=False,indent=2))

if __name__=='__main__':main()
