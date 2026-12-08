#!/bin/bash
set -e

PROJECT_PATH="ios/Vrenum/Vrenum.xcodeproj"
SCHEME="Vrenum"
BUILD_DIR="build"
ARCHIVE_PATH="$BUILD_DIR/Vrenum.xcarchive"
EXPORT_PATH="$BUILD_DIR"
EXPORT_OPTIONS="ios/ExportOptions.plist"

echo "🔨 Building Vrenum IPA..."

# Create build directory
mkdir -p "$BUILD_DIR"

# Archive
echo "📦 Creating archive..."
xcodebuild archive \
  -project "$PROJECT_PATH" \
  -scheme "$SCHEME" \
  -configuration Release \
  -archivePath "$ARCHIVE_PATH" \
  CODE_SIGN_IDENTITY="" \
  CODE_SIGNING_REQUIRED=NO

# Export unsigned IPA
echo "📤 Exporting IPA..."
xcodebuild -exportArchive \
  -archivePath "$ARCHIVE_PATH" \
  -exportPath "$EXPORT_PATH" \
  -exportOptionsPlist "$EXPORT_OPTIONS"

# Get IPA size
IPA_PATH="$EXPORT_PATH/Vrenum.ipa"
IPA_SIZE=$(du -h "$IPA_PATH" | cut -f1)

echo "✅ Build complete!"
echo "📍 IPA: $IPA_PATH ($IPA_SIZE)"
