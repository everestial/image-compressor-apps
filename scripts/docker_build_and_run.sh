#!/bin/bash

# Docker build and run script for image compression web app
echo "🐳 Building and running Docker-based Image Compressor..."

# Docker path for macOS Docker Desktop
DOCKER_PATH="/Applications/Docker.app/Contents/Resources/bin/docker"

# Check if Docker binary exists
if [ ! -f "$DOCKER_PATH" ]; then
    echo "❌ Docker Desktop not found. Please install from https://www.docker.com/products/docker-desktop/"
    exit 1
fi

# Get directories
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="$(dirname "$SCRIPT_DIR")"

# Check if Docker daemon is running
echo "🔍 Checking Docker daemon..."
if ! "$DOCKER_PATH" info > /dev/null 2>&1; then
    echo "🚀 Starting Docker Desktop (this may take a moment)..."
    open -a Docker
    
    # Wait for Docker to start (up to 60 seconds)
    for i in {1..12}; do
        if "$DOCKER_PATH" info > /dev/null 2>&1; then
            echo "✅ Docker is ready!"
            break
        fi
        echo "⏳ Waiting for Docker to start... ($i/12)"
        sleep 5
    done
    
    # Final check
    if ! "$DOCKER_PATH" info > /dev/null 2>&1; then
        echo "❌ Docker failed to start. Please:"
        echo "   1. Open Docker Desktop manually"
        echo "   2. Wait for it to fully start"
        echo "   3. Run this script again"
        exit 1
    fi
fi

cd "$PROJECT_DIR"

echo "📦 Building Docker image (this may take a few minutes)..."
"$DOCKER_PATH" build -f Dockerfile.docker-app -t image-compressor-web:latest .

if [ $? -ne 0 ]; then
    echo "❌ Docker build failed"
    exit 1
fi

echo "🛑 Stopping any existing container..."
"$DOCKER_PATH" stop image-compressor-app 2>/dev/null || true
"$DOCKER_PATH" rm image-compressor-app 2>/dev/null || true

echo "🚀 Starting new container..."
"$DOCKER_PATH" run -d \
    --name image-compressor-app \
    -p 8080:8080 \
    image-compressor-web:latest

if [ $? -eq 0 ]; then
    echo ""
    echo "✅ Docker container started successfully!"
    echo ""
    echo "🌐 Your Docker-based app is running at:"
    echo "   http://localhost:8080"
    echo ""
    echo "🔧 Useful commands:"
    echo "   $DOCKER_PATH ps                                       # List running containers"
    echo "   $DOCKER_PATH logs image-compressor-app                # View app logs"
    echo "   $DOCKER_PATH stop image-compressor-app                # Stop the container"
    echo "   curl http://localhost:8080/health                     # Health check"
    echo "   curl http://localhost:8080/info                       # Service info"
    echo ""
    echo "🎯 Features:"
    echo "   • Same compression logic as AWS Lambda"
    echo "   • Web interface at http://localhost:8080"
    echo "   • API endpoint at http://localhost:8080/compress"
    echo "   • Health monitoring at http://localhost:8080/health"
    echo ""
    echo "📝 Testing the service..."
    sleep 3
    curl -s http://localhost:8080/health | head -1
    
    echo ""
    echo "🎉 Docker-based Image Compressor is ready!"
    echo "   Open http://localhost:8080 in your browser"
else
    echo "❌ Failed to start container"
    exit 1
fi