"""Shared, local-only configuration and path validation (Python standard library)."""
from pathlib import Path
import json,re

def inside(root,relative):
    p=(root/relative).resolve()
    if not p.is_relative_to(root.resolve()):raise ValueError('Path escapes project: '+str(relative))
    return p

def load(project):
    root=Path(project).resolve();cfg=json.loads((root/'mini-game.json').read_text('utf-8'))
    for field in ['name','appId','version','versionCode','webEntry','webOutput','targetSdk','storageKeys']:
        if field not in cfg:raise ValueError('Missing mini-game.json field: '+field)
    if not isinstance(cfg['name'],str) or not 1<=len(cfg['name'])<=40 or any(ord(c)<32 for c in cfg['name']):raise ValueError('Invalid game name')
    if not re.fullmatch(r'[a-z][a-z0-9_]*(?:\.[a-z][a-z0-9_]*){2,}',cfg['appId']):raise ValueError('Use a lowercase reverse-domain appId with at least three segments')
    if not re.fullmatch(r'\d+\.\d+\.\d+',cfg['version']):raise ValueError('version must be major.minor.patch')
    if type(cfg['versionCode']) is not int or not 1<=cfg['versionCode']<=2100000000:raise ValueError('Invalid versionCode')
    if type(cfg['targetSdk']) is not int or cfg['targetSdk']<33:raise ValueError('This Android shell requires compile/target SDK >=33; verify store requirements separately')
    if type(cfg.get('minSdk',26)) is not int or not 26<=cfg.get('minSdk',26)<=cfg['targetSdk']:raise ValueError('This shell requires minSdk >=26')
    keys=cfg['storageKeys']
    if not isinstance(keys,list) or not keys or len(set(keys))!=len(keys) or any(not isinstance(k,str) or not re.fullmatch(r'[a-zA-Z0-9_.-]{1,80}',k) for k in keys):raise ValueError('storageKeys must be unique simple names')
    if inside(root,cfg['webEntry'])==inside(root,cfg['webOutput']):raise ValueError('webOutput must differ from webEntry')
    return root,cfg

def dump(path,value):
    path.parent.mkdir(parents=True,exist_ok=True);path.write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n','utf-8')
