"""Create NEW Android/iOS containers for a self-contained offline HTML game."""
from pathlib import Path
import argparse,json,shutil,subprocess,sys
from xml.sax.saxutils import escape
from common import load,inside,dump

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--project',required=True);args=ap.parse_args();root,cfg=load(args.project)
    html=inside(root,cfg['webOutput']);data=html.read_bytes()
    if not data:raise ValueError('Bundle the game before preparing mobile projects')
    mobile=root/'mobile'
    if any((mobile/name).exists() for name in ['android','ios']):raise ValueError('Native project already exists. Update it in place; do not regenerate over existing native changes.')
    gitignore=root/'.gitignore';ignored=gitignore.read_text('utf-8') if gitignore.exists() else ''
    additions=[line for line in ['/.signing/','/.toolchain/','**/*.mobileprovision'] if line not in ignored.splitlines()]
    if additions:gitignore.write_text(ignored+('' if not ignored or ignored.endswith('\n') else '\n')+'\n'.join(additions)+'\n','utf-8')
    templates=Path(__file__).resolve().parents[1]/'assets';android=mobile/'android';ios=mobile/'ios'
    src=android/'src'/Path(*cfg['appId'].split('.'));src.mkdir(parents=True)
    java=(templates/'android/MainActivity.java.in').read_text('utf-8').replace('__APP_ID__',cfg['appId']).replace('__MIN_WEBVIEW__',str(int(cfg.get('minWebView',0))))
    (src/'MainActivity.java').write_text(java,'utf-8')
    (android/'assets').mkdir();(android/'assets/index.html').write_bytes(data)
    values=android/'res/values';values.mkdir(parents=True);shutil.copyfile(templates/'android/styles.xml',values/'styles.xml')
    (values/'strings.xml').write_text('<resources><string name="app_name">'+escape(cfg['name']).replace("'","\\'")+'</string></resources>','utf-8')
    drawable=android/'res/drawable';drawable.mkdir()
    (drawable/'ic_launcher.xml').write_text('''<vector xmlns:android="http://schemas.android.com/apk/res/android" android:width="108dp" android:height="108dp" android:viewportWidth="108" android:viewportHeight="108"><path android:fillColor="#216C65" android:pathData="M0,0h108v108h-108z"/><path android:fillColor="#FCF4D8" android:pathData="M24,24h60v60h-60z"/><path android:fillColor="#216C65" android:pathData="M34,34h10v10h-10zM64,34h10v10h-10zM49,49h10v10h-10zM34,64h10v10h-10zM64,64h10v10h-10z"/></vector>''','utf-8')
    manifest=f'''<?xml version="1.0" encoding="utf-8"?>
<manifest xmlns:android="http://schemas.android.com/apk/res/android" package="{cfg['appId']}" android:versionCode="{cfg['versionCode']}" android:versionName="{cfg['version']}">
<uses-sdk android:minSdkVersion="{cfg.get('minSdk',26)}" android:targetSdkVersion="{cfg['targetSdk']}"/>
<application android:label="@string/app_name" android:icon="@drawable/ic_launcher" android:theme="@style/AppTheme" android:allowBackup="false" android:usesCleartextTraffic="false" android:hardwareAccelerated="true">
<activity android:name=".MainActivity" android:exported="true" android:screenOrientation="user" android:resizeableActivity="true" android:windowSoftInputMode="adjustResize" android:configChanges="orientation|screenSize|smallestScreenSize|screenLayout|keyboard|keyboardHidden|density" android:enableOnBackInvokedCallback="true"><intent-filter><action android:name="android.intent.action.MAIN"/><category android:name="android.intent.category.LAUNCHER"/></intent-filter></activity>
</application></manifest>'''
    (android/'AndroidManifest.xml').write_text(manifest,'utf-8')
    app=ios/'MiniGame';(app/'Web').mkdir(parents=True);(app/'Web/index.html').write_bytes(data)
    shutil.copyfile(templates/'ios/AppDelegate.swift',app/'AppDelegate.swift')
    swift=(templates/'ios/GameViewController.swift.in').read_text('utf-8').replace('__GAME_NAME__',json.dumps(cfg['name'],ensure_ascii=False)[1:-1]).replace('__STORAGE_KEYS__',json.dumps(cfg['storageKeys'],ensure_ascii=False))
    (app/'GameViewController.swift').write_text(swift,'utf-8');(ios/'tools').mkdir()
    for name in ['prepare-project.py','build-ios.sh']:shutil.copyfile(templates/'ios'/name,ios/'tools'/name)
    dump(ios/'project.settings.json',cfg)
    subprocess.run([sys.executable,str(ios/'tools/prepare-project.py')],check=True)
    (mobile/'.gitignore').write_text('**/build/\n**/.signing/\n**/*.mobileprovision\n**/DerivedData/\n','utf-8')
    print('Prepared offline Android and Xcode source projects. No IPA, Apple signing or device verification.')

if __name__=='__main__':main()
