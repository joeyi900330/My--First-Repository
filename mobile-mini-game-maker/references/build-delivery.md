# 离线网页、Android与iOS交付

## 选择路线

已有游戏保留原引擎和构建方式，不重新生成覆盖。以下工具适合普通HTML/CSS/传统JS组成、资源可内嵌的小型离线游戏。ES模块、React/Vite、游戏引擎导出先用原构建工具产出相应可加载资源；当前单HTML容器不能直接接收一个含外部资源目录的构建包。

脚本使用Python标准库；Android构建需要本机已有官方JDK和Android build-tools/platform，Windows版构建脚本调用aapt2.exe、zipalign.exe。目标API/商店要求、Apple签名和隐私规则会变化，在真正发布时查官方文档并匹配项目需要，不将案例SDK版本写成永远的默认要求。准备iOS工程不需要Mac，编译Swift/模拟器/签名归档需要Mac/Xcode。

## 配置与单HTML

在项目根目录创建`mini-game.json`，例如：

```json
{
  "name": "我的手机小游戏",
  "appId": "com.example.minigame",
  "version": "0.1.0",
  "versionCode": 1,
  "webEntry": "web/index.html",
  "webOutput": "dist/index.html",
  "targetSdk": 36,
  "minSdk": 26,
  "storageKeys": ["mygame-save-v1", "mygame-records-v1"],
  "assets": ["web/assets/hero.webp"]
}
```

36是已验证案例的API示例值，构建时选择本机SDK并核对当前发布要求。将appId换成自己的应用标识；升级时不能更换。storageKeys必须覆盖实际保存的对局与战绩键，避免只迁移存档而丢累计积分。资产列表只声明JS动态使用的资源；HTML的图片和CSS url由打包工具内嵌。

把`assets/web/native-bridge.js`复制至项目的web目录，在游戏脚本前加载。游戏通过`MiniGameNative.storage()`取本机存储，通过`MiniGameNative.asset('web/assets/hero.webp')`取声明的资源。HTML/CSS使用的资源无需这个函数。

游戏设置`MiniGameNative.onImport = async raw => { /* 校验schema和状态，确认后恢复 */ }`。导出调用`MiniGameNative.exportSave(JSON.stringify(save))`，导入调用`MiniGameNative.chooseSave()`。bridge只检查JSON对象和大小；业务合法性必须由规则层验证。将`MiniGameMobile.onLayout`绑定到纯几何布局函数，禁止在回调里执行行动。

运行：

```text
python <skill>/scripts/bundle_web.py --project <game>
python <skill>/scripts/prepare_mobile.py --project <game>
python <skill>/scripts/verify_delivery.py --project <game>
```

准备工具拒绝覆盖已有原生目录，防止覆盖原生修改。后续迭代在原工程修改，重新打包网页，把同一份HTML更新到`mobile/android/assets/index.html`和`mobile/ios/MiniGame/Web/index.html`，同步两端版本/配置；不要重新生成来规避冲突。

网页通过正式浏览器检查启动、资源、操作、尺寸、导入导出。单文件静态检查不能发现所有动态JS请求或证明玩法正确。

没有已有CSP时，打包脚本加入仅允许内嵌脚本/样式和data媒体的策略，禁止联网请求。若游戏需要WebWorker、音频特殊来源或在线玩法，应按真实需求调整构建与容器，不能直接删掉全部限制。

## Android安装包

`tools.json`仅描述工具路径，不含密码：

```json
{
  "java": "C:/path/to/jdk/bin/java.exe",
  "javac": "C:/path/to/jdk/bin/javac.exe",
  "keytool": "C:/path/to/jdk/bin/keytool.exe",
  "build_tools": "C:/path/to/android/build-tools/36.0.0",
  "android_jar": "C:/path/to/android/platforms/android-36/android.jar"
}
```

优先发现并复用现有工具；缺少时从官方来源取得并验证，不把下载工具链和访问令牌塞进分享包。本机已有游戏项目的工具路径可以作为输入，不能复制其签名目录或改用其应用标识。

```text
python <skill>/scripts/build_android.py --project <game> --tools <tools.json>
python <skill>/scripts/verify_delivery.py --project <game>
```

APK与构建报告在`deliverables`。首次创建该项目自己的`.signing/release.p12`和私有凭据，后续沿用，妥善备份；禁止放进可分发ZIP或提交仓库。已有正式应用应沿用其既有签名流程，不能为升级重新生成密钥。脚本在发现上次构建记录时要求递增versionCode，并校验签名一致。

容器以固定HTTPS本地来源加载内嵌HTML，保留DOM存储；默认无INTERNET权限、禁止外部导航，不给JS任意原生执行能力。旋转时同一个WebView只调整布局。外部功能、联网或更多文件类型需要单独实现与权限审查，不通过开放所有来源解决。

aapt2/zipalign在Windows对部分中文路径不可靠，脚本使用ASCII临时构建目录并在完成后清理。私钥口令只经环境变量交给签名工具，不打印。

APK签名、zipalign、包名、入口、内嵌字节一致等检查通过后，还要在实际Android设备测试安装、覆盖升级、首次启动、方向锁、动画中旋转、系统文件选择器、后台恢复和存储。

## iOS工程与IPA

`mobile/ios/MiniGame.xcodeproj`包含WKWebView容器、横竖屏与安全区、本地资源scheme、消息来源检查、系统文档选择器与按配置键保存的UserDefaults。默认图标为代码生成的占位骰子，正式发行需确认美术与图标。

Mac上打开工程或运行：

```text
bash mobile/ios/tools/build-ios.sh simulator
DEVELOPMENT_TEAM=<team> bash mobile/ios/tools/build-ios.sh archive
EXPORT_OPTIONS_PLIST=<plist> bash mobile/ios/tools/build-ios.sh export
```

签名方式和分发渠道按实际账号/设备确定。没有Mac、Xcode、证书或适当账号条件时交付工程ZIP，写明未编译、未签名、未真机测试；不得声称交付可安装IPA。静态plist/工程结构检查不能证明Swift编译或签名成功。

iOS采用原生键值存储适配器，游戏所有相关读写必须经过adapter，不能部分读localStorage、部分写UserDefaults。配置键白名单同时覆盖对局和积分。原生桥只接受本地页面的主frame消息，导入传参使用WKContentWorld.page，不拼接原始JSON为可执行JS。

## 分享与验证边界

用白名单打包实际产物与必要源码；排除`.signing`、`.toolchain`、`.git`、node_modules、账号文件、令牌、真实存档与本机玩家资料。静态扫描只检查已知文件形态，不能保证任意文件内容不含秘密。

网页托管沿用用户指定的平台、项目与访问受众；发布前用对应技能完成准确源版本和资源打包，不能把本技能当公开发布授权。交付时说明：版本、可运行入口、APK/工程区别、已做检查、未做检查、升级保留数据的方式。
