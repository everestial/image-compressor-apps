#!/bin/bash

# Clean build script for AWS Lambda deployment package
echo "🚀 Creating clean Lambda deployment package..."

# Get directories
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="$(dirname "$SCRIPT_DIR")"
BUILD_DIR="$PROJECT_DIR/build"
CLEAN_DIR="$BUILD_DIR/lambda-clean"

# Check if SAM build exists
SAM_BUILD_DIR="$PROJECT_DIR/.aws-sam/build/ImageCompressorFunction"
if [ ! -d "$SAM_BUILD_DIR" ]; then
    echo "📦 SAM build not found. Running sam build first..."
    cd "$PROJECT_DIR"
    sam build
    if [ $? -ne 0 ]; then
        echo "❌ SAM build failed"
        exit 1
    fi
fi

# Clean and create build directory
echo "🧹 Cleaning previous build..."
rm -rf "$CLEAN_DIR"
mkdir -p "$CLEAN_DIR"

echo "📋 Copying essential files..."

# Copy only necessary files
cd "$SAM_BUILD_DIR"

# Copy main Lambda function
cp image_compressor.py "$CLEAN_DIR/"

# Copy PIL (Pillow) - required for image processing
cp -r PIL "$CLEAN_DIR/"
cp -r pillow.libs "$CLEAN_DIR/"
cp -r pillow-*.dist-info "$CLEAN_DIR/"

echo "📦 Creating deployment package..."
cd "$CLEAN_DIR"
zip -r ../image-compressor-lambda-clean.zip . -x "*.pyc" "*/__pycache__/*"

if [ $? -eq 0 ]; then
    echo "✅ Clean Lambda package created successfully!"
    echo "📁 Package location: $BUILD_DIR/image-compressor-lambda-clean.zip"
    echo "📏 Package size: $(du -h "$BUILD_DIR/image-compressor-lambda-clean.zip" | cut -f1)"
    
    # Show what was included
    echo ""
    echo "📋 Package contents:"
    echo "   ✅ image_compressor.py (main function)"
    echo "   ✅ PIL/ (Pillow image library)"
    echo "   ✅ pillow.libs/ (Linux shared libraries)"
    echo "   ✅ pillow-*.dist-info/ (package metadata)"
    echo ""
    echo "❌ Excluded unnecessary files:"
    echo "   ❌ Test images"
    echo "   ❌ Other Python files"
    echo "   ❌ requirements.txt"
    echo "   ❌ Development files"
else
    echo "❌ Error creating package"
    exit 1
fi

# Clean up temporary directory
rm -rf "$CLEAN_DIR"

echo ""
echo "🎉 Clean deployment package ready!"
echo ""
echo "Upload: $BUILD_DIR/image-compressor-lambda-clean.zip"
echo ""