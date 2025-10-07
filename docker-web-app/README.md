# Docker Web App - Image Compressor

A containerized Flask web application that provides the same image compression functionality as the Lambda version, but runs as a persistent web service.

## 🏗️ Architecture

This Docker application wraps the same compression logic in a Flask web server, allowing it to run:
- **Locally** for development and testing
- **AWS ECS Fargate** for production deployment
- **Any container platform** (Docker, Kubernetes, etc.)

## 🚀 Quick Start

### Prerequisites
- Docker Desktop installed
- AWS CLI configured (for cloud deployment)
- 8GB+ available disk space

### Run Locally
```bash
# Build and run with our automated script
./scripts/docker_build_and_run.sh

# OR build manually
docker build -f ../Dockerfile.docker-app -t image-compressor-web .
docker run -p 8080:8080 image-compressor-web
```

Access locally at: http://localhost:8080

### Deploy to AWS ECS Fargate
```bash
# Deploy to production
./scripts/deploy_to_ecs.sh

# Get service URL
./scripts/get_ecs_url.sh

# Pause service (stop charges)
aws ecs update-service --cluster image-compressor-cluster --service image-compressor-service --desired-count 0 --region us-east-2

# Resume service
aws ecs update-service --cluster image-compressor-cluster --service image-compressor-service --desired-count 1 --region us-east-2
```

## 📁 Project Structure

```
docker-web-app/
├── docker-app/
│   ├── app.py              # Flask web application
│   ├── index.html          # Web interface
│   └── requirements.txt    # Python dependencies
├── Dockerfile              # Container build configuration (in root)
└── README.md              # This documentation
```

## 🔧 Development

### Local Development Setup
```bash
# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r docker-app/requirements.txt

# Run development server
cd docker-app
python app.py
```

### Testing the Application
```bash
# Health check
curl http://localhost:8080/health

# Service information
curl http://localhost:8080/info

# Test compression (with base64 encoded image)
curl -X POST http://localhost:8080/compress \
  -H "Content-Type: application/json" \
  -d '{"image_data":"your-base64-image","target_size_mb":1.0}'
```

## 🌐 API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/` | GET | Web interface |
| `/health` | GET | Health check |
| `/info` | GET | Service information |
| `/compress` | POST | Image compression API |
| `/ping` | GET | Simple ping response |

### Compression API Usage
```json
POST /compress
{
  "image_data": "base64-encoded-image-data",
  "target_size_mb": 1.0
}
```

**Response:**
```json
{
  "compressed_image": "base64-encoded-compressed-image",
  "compression_info": {
    "original_size_mb": 2.5,
    "final_size_mb": 0.8,
    "compression_ratio": 3.1,
    "space_saved_percent": 68.0,
    "quality_used": 75
  }
}
```

## 🐳 Docker Configuration

### Build for Different Platforms
```bash
# For local development (current platform)
docker build -f ../Dockerfile.docker-app -t image-compressor-web .

# For AWS deployment (Linux AMD64)
docker build --platform linux/amd64 -f ../Dockerfile.docker-app -t image-compressor-web .

# Multi-platform build
docker buildx build --platform linux/amd64,linux/arm64 -f ../Dockerfile.docker-app -t image-compressor-web .
```

### Container Configuration
- **Base Image**: python:3.9-slim
- **Port**: 8080
- **Health Check**: curl http://localhost:8080/health
- **Resources**: 256 CPU, 512MB Memory (configurable)

## ☁️ AWS Deployment

### ECS Fargate Deployment
The application runs on AWS ECS Fargate with:
- **Auto-scaling**: Configurable (default: 1 instance)
- **Health checks**: Built-in container health monitoring
- **Logging**: CloudWatch integration
- **Networking**: Public IP with security groups

### Cost Management
```bash
# Check current status
./scripts/get_ecs_url.sh

# Pause service (no compute charges)
aws ecs update-service --desired-count 0

# Resume when needed
aws ecs update-service --desired-count 1
```

**Cost Breakdown:**
- **Running**: ~$0.05/hour (~$36/month)
- **Paused**: ~$0.11/month (storage only)
- **Per-use**: Consider Lambda version for occasional use

### Monitoring and Logs
- **CloudWatch Logs**: `/ecs/image-compressor`
- **ECS Console**: https://console.aws.amazon.com/ecs/home?region=us-east-2
- **Health Status**: Built-in ECS health checks

## 🔄 vs Lambda Version

| Feature | Docker Web App | Lambda Version |
|---------|----------------|----------------|
| **Cold Start** | None (always warm) | 1-3 seconds |
| **Cost Model** | Pay-per-hour | Pay-per-request |
| **Scaling** | Manual/Auto | Automatic |
| **Best For** | Consistent traffic | Occasional use |
| **Development** | Full local environment | CLI testing only |

## 🛠️ Troubleshooting

### Common Issues

**Container won't start:**
```bash
# Check logs
docker logs <container-name>

# Verify image platform
docker inspect image-compressor-web | grep Architecture
```

**Port conflicts:**
```bash
# Use different port
docker run -p 8081:8080 image-compressor-web
```

**ECS deployment fails:**
```bash
# Check service events
aws ecs describe-services --cluster image-compressor-cluster --services image-compressor-service

# Check task logs
# See CloudWatch logs URL from ./scripts/get_ecs_url.sh
```

**Image compression fails:**
```bash
# Verify image data is base64 encoded
# Check CloudWatch logs for detailed error messages
# Ensure target_size_mb is reasonable (0.1 to 10.0)
```

### Platform Issues
- **Apple Silicon Macs**: Use `--platform linux/amd64` for AWS deployment
- **Memory limits**: Increase ECS task memory if processing large images
- **Network timeouts**: Check security group rules for port 8080

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Test locally with Docker
4. Submit pull request

## 📄 Related Documentation

- [Main Project README](../README.md)
- [AWS Lambda Version](../aws-lambda-app/README.md) 
- [Development Guide](../docs/DEVELOPMENT.md)
- [AWS Setup Guide](../docs/aws-setup/AWS_SETUP_GUIDE.md)

## 🔗 External Links

- [Docker Documentation](https://docs.docker.com/)
- [Flask Documentation](https://flask.palletsprojects.com/)
- [AWS ECS Documentation](https://docs.aws.amazon.com/ecs/)
- [AWS Fargate Pricing](https://aws.amazon.com/fargate/pricing/)

---

**🎯 This Docker version provides the same compression quality as the Lambda version, but with consistent response times and the flexibility of containerized deployment.**