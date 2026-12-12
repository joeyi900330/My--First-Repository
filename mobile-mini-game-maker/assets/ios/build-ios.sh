#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
if [[ "$(uname -s)" != "Darwin" ]] || ! command -v xcodebuild >/dev/null; then
  echo "This iOS build requires a Mac with Xcode. No installable IPA was generated." >&2; exit 1
fi
mode="${1:-simulator}"
mkdir -p build
case "$mode" in
  simulator)
    xcodebuild -project MiniGame.xcodeproj -scheme MiniGame -configuration Debug \
      -sdk iphonesimulator -destination 'generic/platform=iOS Simulator' \
      -derivedDataPath build/DerivedData CODE_SIGNING_ALLOWED=NO build
    ;;
  archive)
    : "${DEVELOPMENT_TEAM:?Set DEVELOPMENT_TEAM to your Apple Developer Team ID}"
    xcodebuild -project MiniGame.xcodeproj -scheme MiniGame -configuration Release \
      -destination 'generic/platform=iOS' -archivePath build/MiniGame.xcarchive \
      "DEVELOPMENT_TEAM=$DEVELOPMENT_TEAM" archive
    ;;
  export)
    : "${EXPORT_OPTIONS_PLIST:?Set EXPORT_OPTIONS_PLIST to the path of your signing/export options}"
    xcodebuild -exportArchive -archivePath build/MiniGame.xcarchive \
      -exportOptionsPlist "$EXPORT_OPTIONS_PLIST" -exportPath build/Export
    ;;
  *) echo "Usage: bash tools/build-ios.sh simulator|archive|export" >&2; exit 2 ;;
esac
