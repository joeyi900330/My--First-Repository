/* Add before the game's app script. This adapter never applies game rules. */
(function(root){
 'use strict';
 const maximum=5*1024*1024;
 const check=raw=>{if(typeof raw!=='string'||new TextEncoder().encode(raw).length>maximum)throw Error('存档超过5MB');const value=JSON.parse(raw);if(!value||typeof value!=='object'||Array.isArray(value))throw Error('存档须为JSON对象');return raw;};
 const api={onImport:null,storage:()=>root.MiniGameStorage||root.localStorage,asset:path=>root.MiniGameAssets?.[path]||path};
 api.importSave=async raw=>{check(raw);if(typeof api.onImport!=='function')throw Error('游戏尚未设置存档校验与恢复函数');await api.onImport(raw);};
 api.exportSave=raw=>{check(raw);if(root.AndroidGame?.saveGame)return root.AndroidGame.saveGame(raw,'game-save.json');if(root.webkit?.messageHandlers?.exportSave)return root.webkit.messageHandlers.exportSave.postMessage({json:raw});const blob=new Blob([raw],{type:'application/json'}),url=URL.createObjectURL(blob),a=document.createElement('a');a.href=url;a.download='game-save.json';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);};
 api.chooseSave=()=>{if(root.webkit?.messageHandlers?.importSave){root.webkit.messageHandlers.importSave.postMessage({});return;}const input=document.createElement('input');input.type='file';input.accept='.json,application/json';input.onchange=async()=>{try{const file=input.files[0];if(!file)return;if(file.size>maximum)throw Error('存档超过5MB');await api.importSave(await file.text());}catch(error){root.alert(error.message);}};input.click();};
 root.MiniGameNative=api;
 let frame=null;
 const refresh=()=>{if(frame!==null)return;frame=requestAnimationFrame(()=>{frame=null;const h=root.visualViewport?.height||root.innerHeight;document.documentElement.style.setProperty('--app-height',Math.round(h)+'px');root.MiniGameMobile.onLayout?.();});};
 root.MiniGameMobile={refresh,onLayout:null};root.addEventListener('resize',refresh);root.visualViewport?.addEventListener('resize',refresh);root.screen?.orientation?.addEventListener('change',refresh);refresh();
})(globalThis);
