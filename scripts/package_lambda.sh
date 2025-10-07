#!/bin/bash

# Script to package AWS Lambda function with dependencies
echo "🚀 Starting Lambda deployment package creation..."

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

# Install dependencies
echo "📚 Installing dependencies..."
if [ -f "$LAMBDA_DIR/requirements.txt" ]; then
    pip install -r "$LAMBDA_DIR/requirements.txt" -t "$TEMP_DIR"
    
    if [ $? -ne 0 ]; then
        echo "❌ Error installing dependencies"
        exit 1
    fi
else
    echo "⚠️  No requirements.txt found"
fi

# Create deployment package
echo "📦 Creating deployment ZIP..."
cd "$TEMP_DIR"
zip -r "$BUILD_DIR/image-compressor-lambda.zip" .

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
echo "🎉 Deployment package is ready!"
echo ""
echo "Next steps:"
echo "1. Upload this ZIP file to AWS Lambda"
echo "2. Set the handler to: image_compressor.lambda_handler"
echo "3. Set timeout to 30 seconds"
echo "4. Set memory to 512MB or higher"
echo ""