#!/bin/bash

# Upload existing Docker image to AWS ECR
echo "🐳 Uploading your Docker image to AWS ECR..."
echo ""

# Configuration
DOCKER_PATH="/Applications/Docker.app/Contents/Resources/bin/docker"
AWS_REGION="us-east-2"
REPOSITORY_NAME="image-compressor-web"

# Check if the local image exists
echo "🔍 Checking for existing Docker image..."
if ! "$DOCKER_PATH" images | grep -q "image-compressor-web"; then
    echo "❌ Docker image 'image-compressor-web' not found!"
    echo "Run this first: ./scripts/docker_build_and_run.sh"
    exit 1
fi

echo "✅ Found Docker image: image-compressor-web"
"$DOCKER_PATH" images | grep "image-compressor-web"

# Check prerequisites
echo ""
echo "🔧 Checking AWS setup..."

if ! command -v aws &> /dev/null; then
    echo "❌ AWS CLI not installed. Install with:"
    echo "   brew install awscli"
    echo "   aws configure"
    exit 1
fi

if ! aws sts get-caller-identity > /dev/null 2>&1; then
    echo "❌ AWS not configured. Run: aws configure"
    exit 1
fi

ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)
echo "✅ AWS Account: $ACCOUNT_ID"

# Create ECR repository if needed
echo ""
echo "📦 Setting up ECR repository..."
aws ecr describe-repositories --repository-names $REPOSITORY_NAME --region $AWS_REGION > /dev/null 2>&1
if [ $? -ne 0 ]; then
    echo "Creating new ECR repository..."
    aws ecr create-repository --repository-name $REPOSITORY_NAME --region $AWS_REGION > /dev/null
    echo "✅ Repository created"
else
    echo "✅ Repository exists"
fi

# Login to ECR
echo ""
echo "🔐 Logging into ECR..."
aws ecr get-login-password --region $AWS_REGION | \
    "$DOCKER_PATH" login --username AWS --password-stdin $ACCOUNT_ID.dkr.ecr.$AWS_REGION.amazonaws.com

if [ $? -ne 0 ]; then
    echo "❌ ECR login failed"
    exit 1
fi
echo "✅ Logged into ECR"

# Tag the image for ECR
echo ""
echo "🏷️  Tagging image for AWS..."
IMAGE_URI="$ACCOUNT_ID.dkr.ecr.$AWS_REGION.amazonaws.com/$REPOSITORY_NAME:latest"
"$DOCKER_PATH" tag image-compressor-web:latest $IMAGE_URI
echo "✅ Tagged: $IMAGE_URI"

# Push to ECR
echo ""
echo "⬆️  Uploading to AWS (this takes 2-3 minutes)..."
"$DOCKER_PATH" push $IMAGE_URI

if [ $? -ne 0 ]; then
    echo "❌ Upload failed"
    exit 1
fi

echo ""
echo "🎉 SUCCESS! Docker image uploaded to AWS!"
echo ""
echo "📋 Image Details:"
echo "   Name: $REPOSITORY_NAME"
echo "   URI: $IMAGE_URI"
echo "   Size: $("$DOCKER_PATH" images image-compressor-web:latest --format "{{.Size}}")"
echo ""
echo "🌐 Next Step: Create App Runner service"
echo ""
echo "Go to AWS Console and use these exact settings:"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""
echo "1. Open: https://console.aws.amazon.com/apprunner/"
echo "2. Click: 'Create an App Runner service'"
echo ""
echo "📋 SOURCE:"
echo "   • Source type: Container registry"
echo "   • Provider: Amazon ECR"  
echo "   • Image URI: $IMAGE_URI"
echo "   • Deployment: Manual"
echo ""
echo "⚙️  SERVICE:"
echo "   • Name: image-compressor-docker"
echo "   • CPU: 0.25 vCPU"
echo "   • Memory: 0.5 GB"
echo "   • Port: 8080"
echo ""
echo "🔐 SECURITY:"
echo "   • Instance role: Create new service role"
echo ""
echo "Then click 'Create & deploy' and wait 3-5 minutes!"
echo "You'll get a URL like: https://xyz123.us-east-2.awsapprunner.com"