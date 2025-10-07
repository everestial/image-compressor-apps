# Image Compressor Apps

A comprehensive image compression solution with multiple deployment options using AWS services. This project demonstrates modern cloud architecture patterns with serverless functions and containerized applications.

## 🏗️ Architecture Overview

This monorepo contains two complete applications that share the same core image compression logic:

- **AWS Lambda App**: Serverless image compression with S3 integration
- **Docker Web App**: Containerized Flask application for local development or cloud deployment

Both applications provide the same functionality but demonstrate different deployment and scaling strategies.

### 🎯 Smart Architecture Design
- **Single Source of Truth**: `aws-lambda-app/lambda-function/image_compressor.py` contains both the core `ImageCompressor` class and the `lambda_handler` function
- **Code Reuse**: Docker app imports and calls the Lambda function directly through Flask wrapper
- **Zero Duplication**: Both apps use identical compression logic - change once, deploy everywhere
- **Easy Testing**: Use the local CLI to test compression logic before deploying to either platform

## 📁 Project Structure

```
image-compressor-apps/
├── aws-lambda-app/             # Serverless AWS Lambda application
│   ├── lambda-function/        # Lambda function code (shared by both apps)
│   │   ├── image_compressor.py # Core compression logic + Lambda handler
│   │   ├── image_compressor_local_cli.py # Local testing CLI
│   │   └── requirements.txt    # Lambda dependencies (Pillow)
│   ├── web-frontend/           # Simple HTML frontend for Lambda
│   └── README.md               # Lambda-specific documentation
├── docker-web-app/             # Docker containerized web application
│   ├── docker-app/             # Flask app files
│   │   ├── app.py              # Flask wrapper (calls Lambda function)
│   │   ├── index.html          # Web interface
│   │   └── requirements.txt    # Docker dependencies (Flask + Pillow)
│   └── README.md               # Docker app documentation
├── tests/                      # Shared test suite
├── scripts/                    # Build and deployment scripts
│   ├── docker_build_and_run.sh # Build and run Docker container
│   ├── upload_to_ecr.sh        # Push Docker image to AWS ECR
│   └── build_clean_lambda.sh   # Build Lambda deployment package
├── docs/                       # Additional documentation
│   └── aws-setup/              # AWS configuration guides
├── archive/                    # Development history and test files
├── Dockerfile.docker-app       # Docker build configuration (root context)
└── .github/workflows/          # CI/CD automation (planned)
```

## 🚀 Quick Start

### Prerequisites
- AWS CLI configured with appropriate permissions
- Docker Desktop (for containerized app)
- Python 3.9+
- AWS SAM CLI (for Lambda deployment)

### AWS Lambda App
```bash
cd aws-lambda-app
# See aws-lambda-app/README.md for detailed setup
```

### Docker Web App
```bash
# Build and run locally
./scripts/docker_build_and_run.sh

# Or build manually from root directory
docker build -f Dockerfile.docker-app -t image-compressor-web .
docker run -p 8080:8080 image-compressor-web

# See docker-web-app/README.md for detailed setup
```

## ✨ Features

### Image Processing Capabilities
- **Intelligent Compression**: Automatically optimizes image size while maintaining quality
- **Format Conversion**: Supports JPEG, PNG, WebP formats
- **Metadata Preservation**: Maintains EXIF data when beneficial
- **Quality Control**: Configurable compression levels
- **Size Optimization**: Target file size or compression ratio settings

### AWS Lambda App Features
- **Serverless Architecture**: Pay-per-use with automatic scaling
- **S3 Integration**: Direct upload/download from AWS S3
- **API Gateway**: RESTful API with CORS support
- **Cost Effective**: No server maintenance, minimal operational costs
- **Auto-scaling**: Handles varying loads automatically

### Docker Web App Features
- **Local Development**: Run entirely on your machine
- **Container Deployment**: Deploy to any container platform
- **AWS App Runner**: One-click deployment to AWS
- **Development Workflow**: Easy testing and iteration
- **Portable**: Runs consistently across environments

## 🛠️ Technology Stack

### Core Technologies
- **Python 3.9**: Primary programming language
- **Pillow (PIL)**: Image processing library
- **boto3**: AWS SDK for Python

### AWS Lambda Stack
- **AWS Lambda**: Serverless compute
- **Amazon S3**: Object storage
- **API Gateway**: HTTP API management
- **CloudWatch**: Monitoring and logging
- **SAM CLI**: Serverless Application Model

### Docker Stack
- **Flask**: Web framework
- **Docker**: Containerization
- **AWS ECR**: Container registry
- **AWS App Runner**: Container hosting service

## 📖 Documentation

- **[AWS Lambda App Guide](aws-lambda-app/README.md)**: Complete setup and deployment guide
- **[Docker Web App Guide](docker-web-app/README.md)**: Docker development and deployment
- **[AWS Setup Guide](docs/aws-setup/AWS_SETUP_GUIDE.md)**: AWS account and service configuration
- **[Development Guide](docs/DEVELOPMENT.md)**: Contributing and extending the applications

## 🚀 Build & Deployment

### Docker Build Process
The Docker build uses a **root directory context** to access files from both apps:
```bash
# Dockerfile is in root as Dockerfile.docker-app
docker build -f Dockerfile.docker-app -t image-compressor-web .

# Build copies:
# • aws-lambda-app/lambda-function/image_compressor.py (core logic)
# • docker-web-app/docker-app/app.py (Flask wrapper)  
# • docker-web-app/docker-app/index.html (web interface)
```

### Deployment Options
- **Local Development**: `./scripts/docker_build_and_run.sh`
- **AWS App Runner**: `./scripts/upload_to_ecr.sh` then create App Runner service
- **AWS Lambda**: Use SAM CLI or deployment scripts in `scripts/`

## 🔄 CI/CD Pipeline

Automated workflows using GitHub Actions:
- **Testing**: Automated unit and integration tests
- **Building**: Package creation for both deployment types
- **Deployment**: Automated deployment to AWS services
- **Quality**: Code quality checks and security scanning

## 📊 Comparison: Lambda vs Docker

| Feature | AWS Lambda | Docker Web App |
|---------|------------|----------------|
| **Deployment** | SAM CLI, automated | Docker build, ECR push |
| **Scaling** | Automatic, instant | Manual or auto-scaling |
| **Cost** | Pay-per-request | Pay for running time |
| **Cold Start** | ~1-3 seconds | Always warm |
| **Development** | Local CLI testing | Full local environment |
| **Complexity** | AWS-specific | Standard containerization |

## 🎯 Use Cases

### Choose AWS Lambda When:
- Processing images occasionally or with variable traffic
- Want minimal operational overhead
- Need automatic scaling without configuration
- Prefer pay-per-use pricing model
- Integrating with other AWS services

### Choose Docker Web App When:
- Need consistent response times (no cold starts)
- Want full control over the runtime environment
- Developing and testing frequently
- Planning to deploy on non-AWS platforms
- Need custom web interface or additional features

## 🚦 Getting Started

1. **Clone the repository**
   ```bash
   git clone <your-repo-url>
   cd image-compressor-apps
   ```

2. **Choose your deployment method**
   - For serverless: Follow `aws-lambda-app/README.md`
   - For containers: Follow `docker-web-app/README.md`

3. **Set up AWS credentials**
   ```bash
   aws configure
   ```

4. **Install dependencies and deploy**
   - Each app has its own setup instructions

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make changes and add tests
4. Submit a pull request

See [DEVELOPMENT.md](docs/DEVELOPMENT.md) for detailed contribution guidelines.

## 📄 License

This project is licensed under the MIT License - see the LICENSE file for details.

## 🔧 Troubleshooting

### Docker Build Issues
- **Path not found errors**: Ensure you're building from the root directory with `-f Dockerfile.docker-app`
- **Docker daemon not running**: Start Docker Desktop before building
- **Permission denied**: Make sure scripts have execute permissions (`chmod +x scripts/*.sh`)

### AWS App Runner Issues  
- **Health check failed**: Container must bind to `0.0.0.0:8080`, not `localhost:8080`
- **Image not found**: Verify the ECR image URI is correct and image was pushed successfully
- **Service role issues**: Let App Runner create the service role automatically

### Lambda Deployment Issues
- **Package too large**: Use the clean build script that excludes unnecessary files
- **Import errors**: Ensure all dependencies are in the deployment package
- **Memory/timeout**: Increase Lambda memory and timeout for large images

## 🆘 Support

- **Issues**: Create GitHub issues for bugs or feature requests
- **Documentation**: Check the docs/ directory for detailed guides
- **AWS Costs**: Monitor your AWS usage to avoid unexpected charges

## 🔗 Related Links

- [AWS Lambda Documentation](https://docs.aws.amazon.com/lambda/)
- [Docker Documentation](https://docs.docker.com/)
- [AWS SAM Documentation](https://docs.aws.amazon.com/serverless-application-model/)
- [Pillow Documentation](https://pillow.readthedocs.io/)

---

**⚡ Pro Tip**: Start with the Docker web app for development and testing, then deploy the Lambda version for production workloads to optimize costs and performance.