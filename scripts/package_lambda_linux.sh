#!/bin/bash

# Script to package AWS Lambda function with Linux-compatible dependencies (no Docker)
echo "🚀 Starting Linux-compatible Lambda deployment package creation..."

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

# Install dependencies with platform-specific targeting
echo "📚 Installing Linux-compatible dependencies..."
pip install \
    --platform linux_x86_64 \
    --target "$TEMP_DIR" \
    --implementation cp \
    --python-version 3.9 \
    --only-binary=:all: \
    --upgrade \
    Pillow

if [ $? -ne 0 ]; then
    echo "❌ Error installing dependencies"
    echo "💡 This might happen if pip doesn't have pre-built Linux wheels"
    echo "   Try the Docker approach instead:"
    echo "   ./scripts/package_lambda_docker.sh"
    exit 1
fi

# Create deployment package
echo "📦 Creating deployment ZIP..."
cd "$TEMP_DIR"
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
echo "🎉 Linux-compatible deployment package is ready!"
echo "📋 This package contains Linux x86_64 compatible libraries"
echo ""
echo "Next steps:"
echo "1. Go to AWS Lambda Console"
echo "2. Upload this new ZIP file: $BUILD_DIR/image-compressor-lambda.zip"
echo "3. Make sure handler is set to: image_compressor.lambda_handler"
echo "4. Test the function"
echo ""