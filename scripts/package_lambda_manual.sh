#!/bin/bash

# Manual script to package AWS Lambda function using downloadable Linux wheels
echo "🚀 Starting manual Lambda deployment package creation..."

# Get directories
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="$(dirname "$SCRIPT_DIR")"
LAMBDA_DIR="$PROJECT_DIR/lambda-function"
BUILD_DIR="$PROJECT_DIR/build"

# Clean and create build directory
echo "🧹 Cleaning previous build..."
rm -rf "$BUILD_DIR"
mkdir -p "$BUILD_DIR"

# Create temporary directory for building
TEMP_DIR="$BUILD_DIR/lambda-package"
mkdir -p "$TEMP_DIR"

# Copy Lambda function code
echo "📦 Copying Lambda function code..."
cp "$LAMBDA_DIR/image_compressor.py" "$TEMP_DIR/"

# Download Linux-compatible Pillow wheel
echo "📚 Downloading Linux-compatible Pillow wheel..."
PILLOW_URL="https://files.pythonhosted.org/packages/cd/e5/4def97b13bb28914b212032b6e42dd4e0fc6f0bdc4bf4b6962b20ab25e7e5/pillow-11.0.0-cp39-cp39-manylinux_2_28_x86_64.whl"
PILLOW_FILE="$BUILD_DIR/pillow.whl"

# Download the wheel file
if command -v curl > /dev/null 2>&1; then
    curl -L "$PILLOW_URL" -o "$PILLOW_FILE"
elif command -v wget > /dev/null 2>&1; then
    wget "$PILLOW_URL" -O "$PILLOW_FILE"
else
    echo "❌ Neither curl nor wget found. Please install one of them."
    exit 1
fi

if [ ! -f "$PILLOW_FILE" ]; then
    echo "❌ Failed to download Pillow wheel"
    exit 1
fi

echo "📦 Extracting Pillow wheel..."
cd "$TEMP_DIR"
python -m zipfile -e "$PILLOW_FILE" .

# Clean up wheel file
rm "$PILLOW_FILE"

# Remove unnecessary files
rm -rf *.dist-info/
find . -name "*.pyc" -delete
find . -name "__pycache__" -type d -exec rm -rf {} + 2>/dev/null || true

# Create deployment package
echo "📦 Creating deployment ZIP..."
zip -r "$BUILD_DIR/image-compressor-lambda.zip" . -x "*.pyc" "*/__pycache__/*"

if [ $? -eq 0 ]; then
    echo "✅ Lambda deployment package created successfully!"
    echo "📁 Package location: $BUILD_DIR/image-compressor-lambda.zip"
    echo "📏 Package size: $(du -h "$BUILD_DIR/image-compressor-lambda.zip" | cut -f1)"
else
    echo "❌ Error creating deployment package"
    exit 1
fi

# Clean up temporary directory
rm -rf "$TEMP_DIR"

echo ""
echo "🎉 Manual deployment package is ready!"
echo "📋 This package contains Linux x86_64 compatible libraries"
echo ""
echo "Next steps:"
echo "1. Go to AWS Lambda Console"
echo "2. Upload this new ZIP file: $BUILD_DIR/image-compressor-lambda.zip"
echo "3. Make sure handler is set to: image_compressor.lambda_handler"
echo "4. Test the function"
echo ""