#!/usr/bin/env python3
"""
Comprehensive pytest tests for the unified image compressor module.

This test suite covers:
- ImageCompressor class functionality
- All compression methods and formats  
- Resize modes and parameters
- Lambda handler function
- CLI functionality
- Error handling and edge cases
"""

import pytest
import json
import base64
import os
import sys
import tempfile
from io import BytesIO
from PIL import Image

# Add the lambda function path to sys.path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'aws-lambda-app', 'lambda-function'))

from image_compressor import ImageCompressor, lambda_handler


class TestImageCompressor:
    """Test the core ImageCompressor class functionality."""
    
    @pytest.fixture
    def compressor(self):
        """Create a fresh ImageCompressor instance for each test."""
        return ImageCompressor()
    
    @pytest.fixture
    def sample_image_data(self):
        """Create a small test image in memory."""
        # Create a small 100x100 RGB image
        img = Image.new('RGB', (100, 100), color='red')
        buffer = BytesIO()
        img.save(buffer, format='JPEG', quality=85)
        return buffer.getvalue()
    
    @pytest.fixture
    def large_image_data(self):
        """Create a larger test image for compression testing."""
        # Create a 1000x1000 RGB image with gradient
        img = Image.new('RGB', (1000, 1000))
        pixels = img.load()
        for x in range(1000):
            for y in range(1000):
                pixels[x, y] = (x % 256, y % 256, (x + y) % 256)
        
        buffer = BytesIO()
        img.save(buffer, format='JPEG', quality=95)
        return buffer.getvalue()
    
    def test_compressor_initialization(self, compressor):
        """Test that ImageCompressor initializes with correct defaults."""
        assert compressor.target_size_mb == 1.0
        assert compressor.target_size_bytes == 1024 * 1024
        assert compressor.min_quality == 10
        assert compressor.max_quality == 95
        assert compressor.max_dimension == 2048
        
        # Check supported formats
        expected_formats = {'JPEG', 'PNG', 'WEBP', 'TIFF'}
        assert set(compressor.supported_formats.keys()) == expected_formats
        
        # Check resize modes
        expected_modes = {'percentage', 'max_dimension', 'fixed_width', 'fixed_height', 'exact'}
        assert set(compressor.resize_modes.keys()) == expected_modes
    
    def test_get_file_size(self, compressor, sample_image_data):
        """Test file size calculation methods."""
        # Test with bytes
        size = compressor.get_file_size(sample_image_data)
        assert size == len(sample_image_data)
        
        # Test with BytesIO
        buffer = BytesIO(sample_image_data)
        size = compressor.get_file_size(buffer)
        assert size == len(sample_image_data)
    
    def test_resize_modes(self, compressor):
        """Test all resize modes with a test image."""
        # Create a test image
        test_img = Image.new('RGB', (800, 600), color='blue')
        
        # Test percentage resize
        resized = compressor.resize_image(test_img, 'percentage', resize_value=50)
        assert resized.size == (400, 300)
        
        # Test max_dimension resize
        resized = compressor.resize_image(test_img, 'max_dimension', resize_value=400)
        assert max(resized.size) == 400
        assert resized.size == (400, 300)  # Aspect ratio maintained
        
        # Test fixed_width resize
        resized = compressor.resize_image(test_img, 'fixed_width', resize_width=600)
        assert resized.size == (600, 450)  # Aspect ratio maintained
        
        # Test fixed_height resize
        resized = compressor.resize_image(test_img, 'fixed_height', resize_height=400)
        assert resized.size == (533, 400)  # Aspect ratio maintained (rounded)
        
        # Test exact resize
        resized = compressor.resize_image(test_img, 'exact', resize_width=500, resize_height=300)
        assert resized.size == (500, 300)
        
        # Test no resize (invalid parameters)
        resized = compressor.resize_image(test_img, 'invalid_mode')
        assert resized.size == test_img.size  # No change
    
    def test_format_compression(self, compressor):
        """Test compression with different formats."""
        # Create a test image
        test_img = Image.new('RGB', (200, 200), color='green')
        
        # Test JPEG compression
        jpeg_data = compressor.compress_with_format_and_quality(test_img, 'JPEG', 85)
        assert len(jpeg_data) > 0
        
        # Test PNG compression
        png_data = compressor.compress_with_format_and_quality(test_img, 'PNG')
        assert len(png_data) > 0
        
        # Test WEBP compression
        webp_data = compressor.compress_with_format_and_quality(test_img, 'WEBP', 85)
        assert len(webp_data) > 0
        
        # Test TIFF compression
        tiff_data = compressor.compress_with_format_and_quality(test_img, 'TIFF', 85)
        assert len(tiff_data) > 0
    
    def test_compress_image_basic(self, compressor, large_image_data):
        """Test basic image compression functionality."""
        result = compressor.compress_image(large_image_data, target_size_bytes=500000)
        
        # Check result structure
        required_keys = {
            'compressed_data', 'original_size', 'final_size', 'compression_ratio',
            'quality_used', 'dimensions_changed', 'original_dimensions', 
            'final_dimensions', 'output_format', 'resize_mode', 'resize_value',
            'resize_width', 'resize_height'
        }
        assert set(result.keys()) == required_keys
        
        # Check result values
        assert isinstance(result['compressed_data'], bytes)
        assert result['final_size'] <= 500000  # Should meet target
        assert result['compression_ratio'] > 1.0
        assert result['output_format'] == 'JPEG'
    
    def test_compress_image_formats(self, compressor, sample_image_data):
        """Test compression with different output formats."""
        formats_to_test = ['JPEG', 'PNG', 'WEBP', 'TIFF']
        
        for fmt in formats_to_test:
            result = compressor.compress_image(
                sample_image_data, 
                output_format=fmt,
                target_size_bytes=50000
            )
            assert result['output_format'] == fmt
            assert len(result['compressed_data']) > 0
    
    def test_compress_image_resize_modes(self, compressor, large_image_data):
        """Test compression with different resize modes."""
        # Test percentage resize
        result = compressor.compress_image(
            large_image_data,
            resize_mode='percentage',
            resize_value=50,
            target_size_bytes=200000
        )
        assert result['resize_mode'] == 'percentage'
        assert result['resize_value'] == 50
        assert result['dimensions_changed'] == True
        
        # Test fixed width resize
        result = compressor.compress_image(
            large_image_data,
            resize_mode='fixed_width',
            resize_width=500,
            target_size_bytes=200000
        )
        assert result['resize_mode'] == 'fixed_width'
        assert result['resize_width'] == 500
        assert result['final_dimensions'][0] == 500
    
    def test_error_handling(self, compressor):
        """Test error handling for invalid inputs."""
        # Test with invalid image data
        with pytest.raises(Exception):
            compressor.compress_image(b"not an image")
        
        # Test with unsupported format
        test_img = Image.new('RGB', (100, 100))
        with pytest.raises(ValueError):
            compressor.compress_with_format_and_quality(test_img, 'INVALID_FORMAT')


class TestLambdaHandler:
    """Test the AWS Lambda handler functionality."""
    
    @pytest.fixture
    def sample_image_base64(self):
        """Create a base64-encoded test image."""
        img = Image.new('RGB', (200, 200), color='red')
        buffer = BytesIO()
        img.save(buffer, format='JPEG', quality=85)
        return base64.b64encode(buffer.getvalue()).decode('utf-8')
    
    def test_lambda_handler_success(self, sample_image_base64):
        """Test successful lambda handler execution."""
        event = {
            'body': {
                'image_data': sample_image_base64,
                'target_size_mb': 0.1,
                'output_format': 'WEBP',
                'resize_mode': 'percentage',
                'resize_value': 75
            }
        }
        
        result = lambda_handler(event, None)
        
        # Check response structure
        assert result['statusCode'] == 200
        assert 'headers' in result
        assert result['headers']['Access-Control-Allow-Origin'] == '*'
        
        # Check response body
        body = json.loads(result['body'])
        assert 'compressed_image' in body
        assert 'compression_info' in body
        assert 'message' in body
        
        # Check compression info
        info = body['compression_info']
        required_info_keys = {
            'original_size_bytes', 'final_size_bytes', 'original_size_mb', 
            'final_size_mb', 'compression_ratio', 'space_saved_percent',
            'quality_used', 'dimensions_changed', 'original_dimensions',
            'final_dimensions', 'output_format', 'resize_mode', 'resize_value',
            'resize_width', 'resize_height'
        }
        assert set(info.keys()) == required_info_keys
        assert info['output_format'] == 'WEBP'
    
    def test_lambda_handler_json_body(self, sample_image_base64):
        """Test lambda handler with JSON string body."""
        event = {
            'body': json.dumps({
                'image_data': sample_image_base64,
                'target_size_mb': 0.5,
                'output_format': 'PNG'
            })
        }
        
        result = lambda_handler(event, None)
        assert result['statusCode'] == 200
        
        body = json.loads(result['body'])
        assert body['compression_info']['output_format'] == 'PNG'
    
    def test_lambda_handler_legacy_resize_value2(self, sample_image_base64):
        """Test backward compatibility with resize_value2 parameter."""
        event = {
            'body': {
                'image_data': sample_image_base64,
                'resize_mode': 'exact',
                'resize_value': 100,
                'resize_value2': 150  # Legacy parameter
            }
        }
        
        result = lambda_handler(event, None)
        assert result['statusCode'] == 200
        
        body = json.loads(result['body'])
        info = body['compression_info']
        assert info['resize_height'] == 150  # Should use resize_value2 as height
    
    def test_lambda_handler_error_no_image(self):
        """Test lambda handler error handling for missing image data."""
        event = {'body': {'target_size_mb': 1.0}}
        
        result = lambda_handler(event, None)
        assert result['statusCode'] == 400
        
        body = json.loads(result['body'])
        assert 'error' in body
    
    def test_lambda_handler_error_invalid_base64(self):
        """Test lambda handler error handling for invalid base64 data."""
        event = {
            'body': {
                'image_data': 'not-valid-base64-data!'
            }
        }
        
        result = lambda_handler(event, None)
        assert result['statusCode'] == 400
        
        body = json.loads(result['body'])
        assert 'error' in body
    
    def test_lambda_handler_error_invalid_image(self):
        """Test lambda handler error handling for invalid image data."""
        # Valid base64 but not an image
        invalid_data = base64.b64encode(b"not an image").decode('utf-8')
        event = {
            'body': {
                'image_data': invalid_data
            }
        }
        
        result = lambda_handler(event, None)
        assert result['statusCode'] == 500
        
        body = json.loads(result['body'])
        assert 'error' in body


class TestIntegration:
    """Integration tests using real sample images if available."""
    
    @pytest.fixture
    def sample_image_path(self):
        """Get path to sample image if it exists."""
        sample_path = os.path.join(
            os.path.dirname(__file__), 
            'sample_images', 
            'pexels-senuscape-728360-1658967.jpg'
        )
        if os.path.exists(sample_path):
            return sample_path
        pytest.skip("Sample image not available")
    
    def test_real_image_compression(self, sample_image_path):
        """Test compression with real sample image."""
        with open(sample_image_path, 'rb') as f:
            image_data = f.read()
        
        compressor = ImageCompressor()
        result = compressor.compress_image(
            image_data,
            target_size_bytes=1024 * 1024,  # 1MB
            output_format='WEBP',
            resize_mode='max_dimension',
            resize_value=1200
        )
        
        # Should successfully compress large image
        assert result['final_size'] <= 1024 * 1024
        assert result['compression_ratio'] > 1.0
        assert result['output_format'] == 'WEBP'
        
        # Should preserve image quality
        compressed_img = Image.open(BytesIO(result['compressed_data']))
        assert compressed_img.format == 'WEBP'
        assert max(compressed_img.size) <= 1200


# Pytest configuration and test discovery
def pytest_configure(config):
    """Configure pytest with custom markers."""
    config.addinivalue_line(
        "markers", "slow: marks tests as slow (may skip in quick test runs)"
    )
    config.addinivalue_line(
        "markers", "integration: marks tests as integration tests"
    )


if __name__ == "__main__":
    # Run tests directly if script is executed
    pytest.main([__file__, "-v", "--tb=short"])