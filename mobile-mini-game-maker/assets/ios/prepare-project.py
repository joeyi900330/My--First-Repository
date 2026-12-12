"""Create plist/Xcode project metadata with shared assets, without requiring an Apple account."""
from pathlib import Path
import hashlib,json,plistlib,re,subprocess,sys
ROOT=Path(__file__).resolve().parents[1]
cfg=json.loads((ROOT/'project.settings.json').read_text('utf-8'))
APP=ROOT/'MiniGame';APP.mkdir(exist_ok=True)
def plist(path,value):path.write_bytes(plistlib.dumps(value,fmt=plistlib.FMT_XML,sort_keys=False))
plist(APP/'Info.plist',{
 'CFBundleDevelopmentRegion':'zh_CN','CFBundleDisplayName':cfg['name'],'CFBundleExecutable':'$(EXECUTABLE_NAME)',
 'CFBundleIdentifier':'$(PRODUCT_BUNDLE_IDENTIFIER)','CFBundleInfoDictionaryVersion':'6.0','CFBundleName':'$(PRODUCT_NAME)',
 'CFBundlePackageType':'APPL','CFBundleShortVersionString':'$(MARKETING_VERSION)','CFBundleVersion':'$(CURRENT_PROJECT_VERSION)',
 'LSRequiresIPhoneOS':True,'UIUserInterfaceStyle':'Light','UILaunchScreen':{},'UIStatusBarHidden':True,
 'UIApplicationSceneManifest':{'UIApplicationSupportsMultipleScenes':False,'UISceneConfigurations':{'UIWindowSceneSessionRoleApplication':[{'UISceneConfigurationName':'Main','UISceneDelegateClassName':'$(PRODUCT_MODULE_NAME).SceneDelegate'}]}},
 'UISupportedInterfaceOrientations':['UIInterfaceOrientationPortrait','UIInterfaceOrientationLandscapeLeft','UIInterfaceOrientationLandscapeRight'],
 'UISupportedInterfaceOrientations~ipad':['UIInterfaceOrientationPortrait','UIInterfaceOrientationPortraitUpsideDown','UIInterfaceOrientationLandscapeLeft','UIInterfaceOrientationLandscapeRight']})
plist(APP/'PrivacyInfo.xcprivacy',{'NSPrivacyTracking':False,'NSPrivacyTrackingDomains':[],'NSPrivacyCollectedDataTypes':[],
 'NSPrivacyAccessedAPITypes':[{'NSPrivacyAccessedAPIType':'NSPrivacyAccessedAPICategoryUserDefaults','NSPrivacyAccessedAPITypeReasons':['CA92.1']}]})
plist(ROOT/'ExportOptions.example.plist',{'method':'app-store-connect','destination':'export','signingStyle':'automatic','teamID':'REPLACE_WITH_YOUR_TEAM_ID'})
assets=APP/'Assets.xcassets';icons=assets/'AppIcon.appiconset';icons.mkdir(parents=True,exist_ok=True)
(assets/'Contents.json').write_text(json.dumps({'info':{'author':'xcode','version':1}},indent=2),'utf-8')
(icons/'Contents.json').write_text(json.dumps({'images':[{'filename':'AppIcon.png','idiom':'universal','platform':'ios','size':'1024x1024'}],'info':{'author':'xcode','version':1}},indent=2),'utf-8')
# Code-native placeholder icon: replace for the final game's visual identity.
import struct,zlib
pixels=bytearray()
for y in range(1024):
 row=bytearray()
 for x in range(1024):
  color=(33,108,101)
  if 220<x<804 and 220<y<804:color=(252,244,216)
  if any((x-cx)**2+(y-cy)**2<46**2 for cx,cy in [(360,360),(664,360),(512,512),(360,664),(664,664)]):color=(33,108,101)
  row.extend(color)
 pixels.extend(b'\0'+row)
def chunk(kind,data):return struct.pack('>I',len(data))+kind+data+struct.pack('>I',zlib.crc32(kind+data)&0xffffffff)
(icons/'AppIcon.png').write_bytes(b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',1024,1024,8,2,0,0,0))+chunk(b'IDAT',zlib.compress(pixels))+chunk(b'IEND',b''))
objects={}
def ident(name):return hashlib.sha1(name.encode()).hexdigest()[:24].upper()
def add(key,isa,**fields):i=ident(key);objects[i]={'isa':isa,**fields};return i
refs={}
for file,kind in [('AppDelegate.swift','sourcecode.swift'),('GameViewController.swift','sourcecode.swift'),('Info.plist','text.plist.xml'),('PrivacyInfo.xcprivacy','text.xml'),('Assets.xcassets','folder.assetcatalog'),('Web','folder')]:
 refs[file]=add('ref:'+file,'PBXFileReference',lastKnownFileType=kind,path=file,sourceTree='<group>')
product=add('product','PBXFileReference',explicitFileType='wrapper.application',path='MiniGame.app',sourceTree='BUILT_PRODUCTS_DIR',includeInIndex=0)
group=add('sourcegroup','PBXGroup',children=list(refs.values()),path='MiniGame',sourceTree='<group>')
products=add('products','PBXGroup',children=[product],name='Products',sourceTree='<group>')
main=add('main','PBXGroup',children=[group,products],sourceTree='<group>')
sources=add('sources','PBXSourcesBuildPhase',buildActionMask=2147483647,files=[add('build:'+f,'PBXBuildFile',fileRef=refs[f]) for f in ['AppDelegate.swift','GameViewController.swift']],runOnlyForDeploymentPostprocessing=0)
resources=add('resources','PBXResourcesBuildPhase',buildActionMask=2147483647,files=[add('build:'+f,'PBXBuildFile',fileRef=refs[f]) for f in ['PrivacyInfo.xcprivacy','Assets.xcassets','Web']],runOnlyForDeploymentPostprocessing=0)
frameworks=add('frameworks','PBXFrameworksBuildPhase',buildActionMask=2147483647,files=[],runOnlyForDeploymentPostprocessing=0)
project_configs=[];target_configs=[]
for config in ['Debug','Release']:
 project_configs.append(add('project:'+config,'XCBuildConfiguration',name=config,buildSettings={'CLANG_ENABLE_MODULES':'YES','IPHONEOS_DEPLOYMENT_TARGET':'16.0','SDKROOT':'iphoneos','SWIFT_VERSION':'5.0'}))
 settings={'ASSETCATALOG_COMPILER_APPICON_NAME':'AppIcon','CODE_SIGN_STYLE':'Automatic','DEVELOPMENT_TEAM':'','CURRENT_PROJECT_VERSION':str(cfg['versionCode']),'MARKETING_VERSION':cfg['version'],'GENERATE_INFOPLIST_FILE':'NO','INFOPLIST_FILE':'MiniGame/Info.plist','IPHONEOS_DEPLOYMENT_TARGET':'16.0','PRODUCT_BUNDLE_IDENTIFIER':cfg['appId'],'PRODUCT_NAME':'$(TARGET_NAME)','SWIFT_VERSION':'5.0','SUPPORTED_PLATFORMS':'iphoneos iphonesimulator','TARGETED_DEVICE_FAMILY':'1,2','SWIFT_OPTIMIZATION_LEVEL':'-Onone' if config=='Debug' else '-O','SWIFT_STRICT_CONCURRENCY':'minimal'}
 if config=='Release':settings['SWIFT_COMPILATION_MODE']='wholemodule'
 target_configs.append(add('target:'+config,'XCBuildConfiguration',name=config,buildSettings=settings))
pc=add('projectconfigs','XCConfigurationList',buildConfigurations=project_configs,defaultConfigurationIsVisible=0,defaultConfigurationName='Release')
tc=add('targetconfigs','XCConfigurationList',buildConfigurations=target_configs,defaultConfigurationIsVisible=0,defaultConfigurationName='Release')
target=add('target','PBXNativeTarget',buildConfigurationList=tc,buildPhases=[sources,frameworks,resources],buildRules=[],dependencies=[],name='MiniGame',productName='MiniGame',productReference=product,productType='com.apple.product-type.application')
project=add('project','PBXProject',attributes={'LastUpgradeCheck':'1600','TargetAttributes':{target:{'CreatedOnToolsVersion':'16.0','ProvisioningStyle':'Automatic'}}},buildConfigurationList=pc,compatibilityVersion='Xcode 14.0',developmentRegion='zh_CN',hasScannedForEncodings=0,knownRegions=['zh_CN','en','Base'],mainGroup=main,productRefGroup=products,projectDirPath='',projectRoot='',targets=[target])
def token(value):
 return value if re.fullmatch(r'[A-Za-z0-9_./]+',value) else json.dumps(value,ensure_ascii=False)
def encode(value,depth=0):
 pad='\t'*depth
 if isinstance(value,dict):return '{\n'+''.join('\t'*(depth+1)+token(str(k))+' = '+encode(v,depth+1)+';\n' for k,v in value.items())+pad+'}'
 if isinstance(value,list):return '('+''.join(encode(v,depth)+', ' for v in value)+')'
 if isinstance(value,int):return str(value)
 return token(value)
xp=ROOT/'MiniGame.xcodeproj';xp.mkdir(exist_ok=True)
(xp/'project.pbxproj').write_text('// !$*UTF8*$!\n'+encode({'archiveVersion':1,'classes':{},'objectVersion':56,'objects':objects,'rootObject':project})+'\n','utf-8')
scheme=xp/'xcshareddata/xcschemes';scheme.mkdir(parents=True,exist_ok=True)
(scheme/'MiniGame.xcscheme').write_text(f'''<?xml version="1.0" encoding="UTF-8"?>
<Scheme LastUpgradeVersion="1600" version="1.3"><BuildAction parallelizeBuildables="YES" buildImplicitDependencies="YES"><BuildActionEntries><BuildActionEntry buildForTesting="YES" buildForRunning="YES" buildForProfiling="YES" buildForArchiving="YES" buildForAnalyzing="YES"><BuildableReference BuildableIdentifier="primary" BlueprintIdentifier="{target}" BuildableName="MiniGame.app" BlueprintName="MiniGame" ReferencedContainer="container:MiniGame.xcodeproj"/></BuildActionEntry></BuildActionEntries></BuildAction><TestAction buildConfiguration="Debug"/><LaunchAction buildConfiguration="Debug" launchStyle="0" useCustomWorkingDirectory="NO" ignoresPersistentStateOnLaunch="NO" debugDocumentVersioning="YES" debugServiceExtension="internal"><BuildableProductRunnable runnableDebuggingMode="0"><BuildableReference BuildableIdentifier="primary" BlueprintIdentifier="{target}" BuildableName="MiniGame.app" BlueprintName="MiniGame" ReferencedContainer="container:MiniGame.xcodeproj"/></BuildableProductRunnable></LaunchAction><ProfileAction buildConfiguration="Release"/><AnalyzeAction buildConfiguration="Debug"/><ArchiveAction buildConfiguration="Release" revealArchiveInOrganizer="YES"/></Scheme>
''','utf-8')

print('iOS source project prepared; no Xcode build, signing, IPA or device testing has occurred.')
