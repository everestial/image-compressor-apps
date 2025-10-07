#!/bin/bash

# Script to package AWS Lambda function with Docker for correct platform compatibility
echo "🚀 Starting Docker-based Lambda deployment package creation..."

# Get directories
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="$(dirname "$SCRIPT_DIR")"
LAMBDA_DIR="$PROJECT_DIR/lambda-function"
BUILD_DIR="$PROJECT_DIR/build"

# Clean and create build directory
echo "🧹 Cleaning previous build..."
rm -rf "$BUILD_DIR"
mkdir -p "$BUILD_DIR"

# Check if Docker is running
if ! docker info > /dev/null 2>&1; then
    echo "❌ Docker is not running. Please start Docker first."
    echo "   You can start Docker Desktop from Applications"
    exit 1
fi

echo "🐳 Using Docker to build Lambda package with correct platform..."

# Create temporary directory for building
TEMP_DIR="$BUILD_DIR/lambda-package"
mkdir -p "$TEMP_DIR"

# Copy Lambda function code
echo "📦 Copying Lambda function code..."
cp "$LAMBDA_DIR/image_compressor.py" "$TEMP_DIR/"
cp "$LAMBDA_DIR/requirements.txt" "$TEMP_DIR/"

# Use Docker to install dependencies with correct platform
echo "📚 Installing dependencies with Docker (Linux x86_64)..."
docker run --rm \
    --platform linux/amd64 \
    -v "$TEMP_DIR":/var/task \
    -w /var/task \
    public.ecr.aws/lambda/python:3.9 \
    bash -c "pip install -r requirements.txt -t . && rm requirements.txt"

if [ $? -ne 0 ]; then
    echo "❌ Error installing dependencies with Docker"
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
echo "🎉 Docker-based deployment package is ready!"
echo "📋 This package is built for AWS Lambda's Linux x86_64 environment"
echo ""
echo "Next steps:"
echo "1. Go to AWS Lambda Console"
echo "2. Upload this new ZIP file: $BUILD_DIR/image-compressor-lambda.zip"
echo "3. Make sure handler is set to: image_compressor.lambda_handler"
echo "4. Test the function"
echo ""