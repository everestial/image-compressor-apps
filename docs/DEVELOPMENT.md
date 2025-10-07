# Development Guide

This guide covers development setup, testing, contribution guidelines, and extending the Image Compressor applications.

## 🏗️ Project Architecture

### Core Components
```
image-compressor-apps/
├── aws-lambda-app/lambda-function/image_compressor.py  # 🎯 Core Logic
├── docker-web-app/docker-app/app.py                   # Flask Wrapper
├── scripts/                                           # Build & Deploy
└── tests/                                            # Test Suite
```

### 🎯 **Single Source of Truth**
The entire compression algorithm lives in **one file**:
`aws-lambda-app/lambda-function/image_compressor.py`

**Why this design?**
- ✅ **Zero duplication** - one algorithm, multiple deployment methods
- ✅ **Consistency** - Lambda and Docker produce identical results
- ✅ **Easy maintenance** - fix bugs or add features in one place
- ✅ **Testing** - test the core logic once, works everywhere

## 🛠️ Development Setup

### Prerequisites
```bash
# Required tools
- Python 3.9+
- Docker Desktop
- AWS CLI configured
- Git
- VS Code (recommended)
```

### Local Development Environment
```bash
# Clone and setup
git clone <your-repo-url>
cd image-compressor-apps

# Create isolated environment for testing
cd aws-lambda-app/lambda-function
python -m venv test-env
source test-env/bin/activate  # Windows: test-env\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Test the core compression logic
python image_compressor_local_cli.py sample-image.jpg
```

### VS Code Setup
**Recommended extensions:**
- Python
- Docker
- AWS Toolkit
- GitLens
- YAML

**Workspace settings** (`.vscode/settings.json`):
```json
{
  "python.defaultInterpreterPath": "./aws-lambda-app/lambda-function/test-env/bin/python",
  "python.linting.enabled": true,
  "python.linting.flake8Enabled": true,
  "docker.defaultRegistryPath": "435711879014.dkr.ecr.us-east-2.amazonaws.com"
}
```

## 🧪 Testing Strategy

### 1. **Core Logic Testing** (Primary)
```bash
# Test compression algorithm directly
cd aws-lambda-app/lambda-function
python image_compressor_local_cli.py test-image.jpg

# Expected output:
# ✅ Original: 2.5MB → Compressed: 0.8MB (68% savings)
```

### 2. **Lambda Function Testing**
```bash
# Test Lambda handler locally
python -c "
import image_compressor
event = {'body': '{\"image_data\":\"base64-data\"}'}
result = image_compressor.lambda_handler(event, None)
print(result['statusCode'])  # Should be 200
"
```

### 3. **Docker Application Testing**
```bash
# Build and test container
docker build -f Dockerfile.docker-app -t test-image .
docker run -d -p 8080:8080 test-image

# Test endpoints
curl http://localhost:8080/health        # Should return 200
curl http://localhost:8080/info          # Should return service info
```

### 4. **Integration Testing**
```bash
# Test full workflow
./scripts/docker_build_and_run.sh
curl -X POST http://localhost:8080/compress -d '{"image_data":"..."}'
```

### Test Images
Place test images in `tests/images/`:
```bash
tests/images/
├── small.jpg           # < 1MB (should pass through)
├── medium.jpg          # 1-5MB (moderate compression)
├── large.jpg           # > 5MB (heavy compression)  
├── transparent.png     # Test PNG with transparency
└── high-res.jpg        # Test dimension reduction
```

## 🔧 Core Algorithm

### ImageCompressor Class
**Location**: `aws-lambda-app/lambda-function/image_compressor.py`

**Key methods:**
```python
class ImageCompressor:
    def __init__(self):
        self.target_size_mb = 1.0        # Target file size
        self.min_quality = 10            # Minimum JPEG quality
        self.max_quality = 95            # Maximum JPEG quality  
        self.max_dimension = 2048        # Maximum width/height

    def compress_image(self, image_data, target_size_bytes=None):
        # Main compression logic - binary search for optimal quality
        
    def resize_image(self, image, target_dimension=None):
        # Intelligent resizing while maintaining aspect ratio
        
    def compress_with_quality(self, image, quality):
        # JPEG compression with format conversion
```

### Compression Strategy
1. **Check if compression needed** (already < target size)
2. **Resize if too large** (> max_dimension)  
3. **Binary search for optimal JPEG quality**
4. **Fallback: reduce dimensions further if needed**

### Key Features
- **Format conversion**: PNG/WebP → JPEG for better compression
- **Transparency handling**: White background for transparent images
- **Metadata preservation**: Maintains EXIF when beneficial
- **Quality optimization**: Finds highest quality under size limit
- **Dimension scaling**: Reduces resolution when needed

## 🚀 Adding New Features

### Example: Add WebP Output Support
```python
# In compress_with_quality method
def compress_with_quality(self, image, quality, format='JPEG'):
    output_buffer = io.BytesIO()
    
    if format == 'WEBP':
        image.save(output_buffer, format='WEBP', quality=quality)
    else:
        # Existing JPEG logic
        image.save(output_buffer, format='JPEG', quality=quality, optimize=True)
        
    return output_buffer.getvalue()
```

### Example: Add Image Format Detection
```python
def detect_format(self, image_data):
    """Detect original image format"""
    if image_data.startswith(b'\xff\xd8'):
        return 'JPEG'
    elif image_data.startswith(b'\x89PNG'):
        return 'PNG'
    elif image_data.startswith(b'WEBP', 8):
        return 'WEBP'
    return 'UNKNOWN'
```

## 📦 Building and Deployment

### Local Testing
```bash
# Test compression logic only
cd aws-lambda-app/lambda-function
python image_compressor_local_cli.py test-image.jpg

# Test full Docker app
./scripts/docker_build_and_run.sh
```

### AWS Lambda Deployment
```bash
# Option 1: SAM CLI (recommended)
sam build --use-container
sam deploy --guided

# Option 2: Manual packaging
./scripts/build_clean_lambda.sh
# Upload resulting ZIP to Lambda console
```

### AWS ECS Deployment
```bash
# Build for Linux platform
docker build --platform linux/amd64 -f Dockerfile.docker-app -t image-compressor-web .

# Deploy to ECS
./scripts/deploy_to_ecs.sh

# Monitor deployment
./scripts/get_ecs_url.sh
```

## 🐛 Debugging

### Common Issues

**1. Pillow Import Errors**
```bash
# Symptoms: ModuleNotFoundError: No module named 'PIL'
# Solution: Ensure correct platform build
docker build --platform linux/amd64 -f Dockerfile.docker-app .
```

**2. Memory Errors on Large Images**
```bash
# Symptoms: MemoryError or process killed
# Solution: Increase memory allocation or pre-resize images
self.max_dimension = 1024  # Reduce from 2048
```

**3. Quality Too Low**
```bash
# Symptoms: Over-compressed, poor quality images
# Solution: Adjust minimum quality threshold
self.min_quality = 20  # Increase from 10
```

**4. Size Target Not Met**
```bash
# Symptoms: Output still larger than target
# Debug: Add logging to see compression attempts
print(f"Trying quality {quality}: {compressed_size} bytes")
```

### Debugging Tools
```python
# Add debug logging
import logging
logging.basicConfig(level=logging.DEBUG)

# Profile performance
import time
start = time.time()
result = compressor.compress_image(image_data)
print(f"Compression took: {time.time() - start:.2f}s")

# Analyze compression results
print(f"Original: {result['original_size']:,} bytes")
print(f"Final: {result['final_size']:,} bytes") 
print(f"Ratio: {result['compression_ratio']:.2f}x")
print(f"Quality used: {result['quality_used']}")
```

## 🤝 Contributing

### Pull Request Process
1. **Fork** the repository
2. **Create** feature branch: `git checkout -b feature/new-compression-algorithm`
3. **Test** your changes thoroughly:
   ```bash
   # Test core logic
   python image_compressor_local_cli.py test-image.jpg
   
   # Test Docker version
   docker build -f Dockerfile.docker-app -t test .
   docker run -p 8080:8080 test
   curl http://localhost:8080/health
   ```
4. **Document** changes in README files
5. **Submit** pull request with clear description

### Code Standards
- **PEP 8** Python style guide
- **Type hints** for new functions
- **Docstrings** for public methods
- **Error handling** with meaningful messages
- **Logging** instead of print statements for debugging

### Testing Requirements
Before submitting PR:
- ✅ Core compression works with test images
- ✅ Lambda handler returns proper JSON
- ✅ Docker container starts and responds to health checks
- ✅ No regression in compression quality or performance

## 📊 Performance Considerations

### Optimization Tips
```python
# Use appropriate image resampling
Image.Resampling.LANCZOS    # High quality, slower
Image.Resampling.BILINEAR   # Good quality, faster

# Optimize memory usage
image.thumbnail((2048, 2048), Image.Resampling.LANCZOS)  # In-place resize

# Cache expensive operations
@functools.lru_cache(maxsize=128)
def get_optimal_quality(self, target_size):
    # Cache quality calculations
```

### Monitoring Performance
```python
import psutil
import time

def monitor_compression(func):
    def wrapper(*args, **kwargs):
        start_memory = psutil.Process().memory_info().rss
        start_time = time.time()
        
        result = func(*args, **kwargs)
        
        end_memory = psutil.Process().memory_info().rss
        end_time = time.time()
        
        print(f"Time: {end_time - start_time:.2f}s")
        print(f"Memory: {(end_memory - start_memory) / 1024 / 1024:.1f}MB")
        return result
    return wrapper
```

## 🔮 Future Enhancements

### Planned Features
- **Format auto-detection** (JPEG, PNG, WebP input)
- **WebP output option** (better compression for modern browsers)
- **Batch processing** (multiple images at once)
- **Advanced algorithms** (perceptual quality metrics)
- **Progressive JPEG** (faster loading for web)

### Architecture Improvements
- **Async processing** for large images
- **Caching layer** for repeated compressions
- **Metrics collection** (compression ratios, processing times)
- **A/B testing framework** for algorithm improvements

## 📚 Resources

### Image Processing
- [Pillow Documentation](https://pillow.readthedocs.io/)
- [Image Optimization Best Practices](https://developers.google.com/speed/docs/insights/OptimizeImages)
- [JPEG Quality Settings Guide](https://photo.stackexchange.com/questions/30958/what-jpeg-quality-level-is-best)

### AWS Development
- [Lambda Python Runtime](https://docs.aws.amazon.com/lambda/latest/dg/python-programming-model.html)
- [ECS Task Definitions](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/task_definitions.html)
- [CloudWatch Logs](https://docs.aws.amazon.com/AmazonCloudWatch/latest/logs/)

### Docker & Containers
- [Multi-stage Builds](https://docs.docker.com/develop/dev-best-practices/)
- [Health Checks](https://docs.docker.com/engine/reference/builder/#healthcheck)
- [Platform-specific Builds](https://docs.docker.com/buildx/working-with-buildx/)

---

**🎯 Remember: The core compression logic in `image_compressor.py` is the heart of both applications. All changes should maintain backward compatibility and be thoroughly tested with various image types and sizes.**