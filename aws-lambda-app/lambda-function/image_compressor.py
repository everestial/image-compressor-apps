"""
Image compression module to reduce image file sizes below 1MB.
This module will be used in AWS Lambda to compress uploaded images.
"""

from PIL import Image
import io
import json
import base64
import math


class ImageCompressor:
    """Class to handle image compression with multiple formats and resize options."""
    
    def __init__(self):
        self.target_size_mb = 1.0  # Target size in MB
        self.target_size_bytes = int(self.target_size_mb * 1024 * 1024)  # 1MB in bytes
        self.min_quality = 10  # Minimum quality
        self.max_quality = 95  # Maximum quality
        self.max_dimension = 2048  # Maximum width or height
        
        # Supported output formats and their settings
        self.supported_formats = {
            'JPEG': {'extension': '.jpg', 'supports_quality': True, 'supports_transparency': False},
            'PNG': {'extension': '.png', 'supports_quality': False, 'supports_transparency': True},
            'WEBP': {'extension': '.webp', 'supports_quality': True, 'supports_transparency': True},
            'TIFF': {'extension': '.tiff', 'supports_quality': True, 'supports_transparency': True}
        }
        
        # Resize modes
        self.resize_modes = {
            'percentage': 'Resize by percentage of original',
            'max_dimension': 'Resize keeping aspect ratio with max dimension',
            'fixed_width': 'Resize to fixed width, maintain aspect ratio',
            'fixed_height': 'Resize to fixed height, maintain aspect ratio',
            'exact': 'Resize to exact dimensions (may distort)'
        }
    
    def get_file_size(self, image_data):
        """Get the size of image data in bytes."""
        if isinstance(image_data, bytes):
            return len(image_data)
        elif hasattr(image_data, 'getvalue'):
            return len(image_data.getvalue())
        else:
            return 0
    
    def resize_image(self, img, resize_mode='max_dimension', resize_value=None, resize_width=None, resize_height=None):
        """Resize image based on the specified mode and values."""
        width, height = img.size
        
        if resize_mode == 'percentage' and resize_value:
            # Resize by percentage
            scale_factor = resize_value / 100.0
            new_width = int(width * scale_factor)
            new_height = int(height * scale_factor)
            
        elif resize_mode == 'max_dimension':
            # Resize keeping aspect ratio with max dimension
            max_dim = resize_value if resize_value else self.max_dimension
            if width <= max_dim and height <= max_dim:
                return img  # No resizing needed
            scale_factor = min(max_dim / width, max_dim / height)
            new_width = int(width * scale_factor)
            new_height = int(height * scale_factor)
            
        elif resize_mode == 'fixed_width' and resize_width:
            # Resize to fixed width, maintain aspect ratio
            scale_factor = resize_width / width
            new_width = resize_width
            new_height = int(height * scale_factor)
            
        elif resize_mode == 'fixed_height' and resize_height:
            # Resize to fixed height, maintain aspect ratio
            scale_factor = resize_height / height
            new_width = int(width * scale_factor)
            new_height = resize_height
            
        elif resize_mode == 'exact' and resize_width and resize_height:
            # Resize to exact dimensions (may distort)
            new_width = resize_width
            new_height = resize_height
            
        else:
            # Default behavior - no resizing
            return img
            
        # Resize the image
        return img.resize((new_width, new_height), Image.LANCZOS)
    
    def compress_with_format_and_quality(self, image, output_format='JPEG', quality=85):
        """Compress image with specified format and quality.
        
        Args:
            image: PIL Image object
            output_format: 'JPEG', 'PNG', 'WEBP', 'TIFF'
            quality: Quality setting (1-100, only applicable to formats that support it)
        """
        output_buffer = io.BytesIO()
        
        if output_format not in self.supported_formats:
            raise ValueError(f"Unsupported format: {output_format}. Supported: {list(self.supported_formats.keys())}")
        
        format_info = self.supported_formats[output_format]
        save_image = image.copy()
        
        # Handle transparency based on format support
        if not format_info['supports_transparency'] and image.mode in ('RGBA', 'LA'):
            # Create a white background for formats that don't support transparency
            background = Image.new('RGB', image.size, (255, 255, 255))
            if 'transparency' in image.info:
                background.paste(image, mask=image.split()[-1])  # Use alpha channel as mask
            else:
                background.paste(image)
            save_image = background
        elif output_format == 'JPEG' and image.mode in ('RGBA', 'LA', 'P'):
            # JPEG specific handling
            background = Image.new('RGB', image.size, (255, 255, 255))
            if image.mode == 'P':
                image = image.convert('RGBA')
            if 'transparency' in image.info:
                background.paste(image, mask=image.split()[-1])
            else:
                background.paste(image)
            save_image = background
        
        # Save with appropriate settings
        save_kwargs = {'format': output_format, 'optimize': True}
        
        if format_info['supports_quality']:
            save_kwargs['quality'] = quality
            
        # Format-specific optimizations
        if output_format == 'PNG':
            save_kwargs['compress_level'] = 9  # Max PNG compression
        elif output_format == 'WEBP':
            save_kwargs['method'] = 6  # Best WebP compression method
            
        save_image.save(output_buffer, **save_kwargs)
        return output_buffer.getvalue()
    
    def compress_with_quality(self, image, quality):
        """Legacy method for backward compatibility - JPEG only."""
        return self.compress_with_format_and_quality(image, 'JPEG', quality)
    
    def compress_image(self, image_data, target_size_bytes=None, output_format='JPEG', 
                         resize_mode='max_dimension', resize_value=None, resize_width=None, resize_height=None):
        """
        Compress image to be under the target size with specified format and resize options.
        
        Args:
            image_data: Binary image data
            target_size_bytes: Target size in bytes (default: 1MB)
            output_format: Output format ('JPEG', 'PNG', 'WEBP', 'TIFF')
            resize_mode: Resize mode ('percentage', 'max_dimension', 'fixed_width', 'fixed_height', 'exact')
            resize_value: Value for percentage or max_dimension modes
            resize_width: Fixed width for fixed_width or exact modes
            resize_height: Fixed height for fixed_height or exact modes
        
        Returns:
            Compressed image as binary data and compression info
        """
        if target_size_bytes is None:
            target_size_bytes = self.target_size_bytes
        
        # Validate output format
        if output_format not in self.supported_formats:
            raise ValueError(f"Unsupported format: {output_format}. Supported: {list(self.supported_formats.keys())}")
            
        try:
            # Load the image
            image = Image.open(io.BytesIO(image_data))
            original_size = len(image_data)
            original_dimensions = image.size
            
            print(f"Original image: {original_dimensions[0]}x{original_dimensions[1]}, Size: {original_size} bytes")
            print(f"Target format: {output_format}")
            
            # Apply resize if requested
            current_image = image.copy()
            dimensions_changed = False
            
            if resize_mode != 'max_dimension' or resize_value or resize_width or resize_height:
                # Custom resize requested
                current_image = self.resize_image(current_image, resize_mode, resize_value, resize_width, resize_height)
                dimensions_changed = (current_image.size != original_dimensions)
                if dimensions_changed:
                    print(f"Resized to: {current_image.size} using {resize_mode} mode")
            elif max(original_dimensions) > self.max_dimension:
                # Default resize for oversized images
                current_image = self.resize_image(current_image, 'max_dimension', self.max_dimension)
                dimensions_changed = True
                print(f"Auto-resized to: {current_image.size}")
            
            # Check if we need compression or if current size is acceptable
            test_compressed = self.compress_with_format_and_quality(current_image, output_format, self.max_quality)
            test_size = len(test_compressed)
            
            # If already under target size with high quality, use it
            if test_size <= target_size_bytes:
                print(f"Image fits target size with high quality ({output_format})")
                best_result = {
                    'compressed_data': test_compressed,
                    'quality_used': self.max_quality,
                    'final_size': test_size
                }
            else:
                # Need to optimize quality (for formats that support it)
                format_info = self.supported_formats[output_format]
                best_result = None
                
                if format_info['supports_quality']:
                    # Binary search for optimal quality
                    low_quality = self.min_quality
                    high_quality = self.max_quality
                    
                    while low_quality <= high_quality:
                        mid_quality = (low_quality + high_quality) // 2
                        compressed_data = self.compress_with_format_and_quality(current_image, output_format, mid_quality)
                        compressed_size = len(compressed_data)
                        
                        print(f"Trying {output_format} quality {mid_quality}: {compressed_size} bytes")
                        
                        if compressed_size <= target_size_bytes:
                            # This quality works, try to see if we can use higher quality
                            best_result = {
                                'compressed_data': compressed_data,
                                'quality_used': mid_quality,
                                'final_size': compressed_size
                            }
                            low_quality = mid_quality + 1
                        else:
                            # Quality too high, try lower
                            high_quality = mid_quality - 1
                else:
                    # Format doesn't support quality, use default compression
                    compressed_data = self.compress_with_format_and_quality(current_image, output_format)
                    best_result = {
                        'compressed_data': compressed_data,
                        'quality_used': 'default',
                        'final_size': len(compressed_data)
                    }
            
            # If no quality worked, try further reducing dimensions
            if best_result is None:
                print("No quality/compression setting worked, reducing dimensions further...")
                # Try reducing dimensions more aggressively
                test_compress = self.compress_with_format_and_quality(current_image, output_format, self.min_quality if self.supported_formats[output_format]['supports_quality'] else 85)
                scale_factor = math.sqrt(target_size_bytes / len(test_compress))
                new_dimension = int(min(current_image.size) * scale_factor * 0.8)  # 20% buffer
                
                current_image = self.resize_image(current_image, 'max_dimension', max(new_dimension, 200))  # Minimum 200px
                dimensions_changed = True
                print(f"Further reduced to: {current_image.size}")
                
                # Try compression again with appropriate quality
                quality_to_use = self.min_quality if self.supported_formats[output_format]['supports_quality'] else 85
                compressed_data = self.compress_with_format_and_quality(current_image, output_format, quality_to_use)
                best_result = {
                    'compressed_data': compressed_data,
                    'quality_used': quality_to_use,
                    'final_size': len(compressed_data)
                }
            
            compression_ratio = original_size / best_result['final_size']
            
            return {
                'compressed_data': best_result['compressed_data'],
                'original_size': original_size,
                'final_size': best_result['final_size'],
                'compression_ratio': compression_ratio,
                'quality_used': best_result['quality_used'],
                'dimensions_changed': dimensions_changed,
                'original_dimensions': original_dimensions,
                'final_dimensions': current_image.size,
                'output_format': output_format,
                'resize_mode': resize_mode if dimensions_changed else 'none',
                'resize_value': resize_value,
                'resize_width': resize_width,
                'resize_height': resize_height
            }
            
        except Exception as e:
            raise Exception(f"Error compressing image: {str(e)}")


def lambda_handler(event, context):
    """
    AWS Lambda handler function for image compression with multiple format and resize options.
    
    Expected event structure:
    {
        "body": "base64-encoded-image-data",
        "target_size_mb": 1.0,  // Optional, defaults to 1MB
        "output_format": "JPEG",  // Optional: JPEG, PNG, WEBP, TIFF
        "resize_mode": "max_dimension",  // Optional: percentage, max_dimension, fixed_width, fixed_height, exact
        "resize_value": 2048,  // Optional: for percentage or max_dimension modes
        "resize_width": 800,  // Optional: for fixed_width or exact modes
        "resize_height": 600,  // Optional: for fixed_height or exact modes
        "resize_value2": null  // Optional: legacy parameter, use resize_height instead
    }
    """
    try:
        # Parse the event
        if isinstance(event.get('body'), str):
            # If body is a string, it might be JSON
            try:
                body = json.loads(event['body'])
            except:
                body = event
        else:
            body = event.get('body', event)
        
        # Get parameters with defaults
        target_size_mb = body.get('target_size_mb', 1.0)
        target_size_bytes = int(target_size_mb * 1024 * 1024)
        output_format = body.get('output_format', 'JPEG').upper()
        resize_mode = body.get('resize_mode', 'max_dimension')
        resize_value = body.get('resize_value')
        resize_width = body.get('resize_width')
        resize_height = body.get('resize_height')
        
        # Support legacy resize_value2 parameter for backward compatibility
        if body.get('resize_value2') and resize_mode == 'exact' and not resize_height:
            resize_height = body.get('resize_value2')
        
        # Get image data
        if 'image_data' in body:
            # Direct base64 image data
            image_base64 = body['image_data']
        elif 'body' in event and event['body']:
            # Image data in body
            image_base64 = event['body']
        else:
            return {
                'statusCode': 400,
                'body': json.dumps({'error': 'No image data provided'})
            }
        
        # Decode base64 image
        try:
            image_data = base64.b64decode(image_base64)
        except Exception as e:
            return {
                'statusCode': 400,
                'body': json.dumps({'error': f'Invalid base64 image data: {str(e)}'})
            }
        
        # Compress the image with new options
        compressor = ImageCompressor()
        result = compressor.compress_image(
            image_data=image_data,
            target_size_bytes=target_size_bytes,
            output_format=output_format,
            resize_mode=resize_mode,
            resize_value=resize_value,
            resize_width=resize_width,
            resize_height=resize_height
        )
        
        # Encode compressed image back to base64
        compressed_base64 = base64.b64encode(result['compressed_data']).decode('utf-8')
        
        # Return the compressed image with compression info
        return {
            'statusCode': 200,
            'headers': {
                'Content-Type': 'application/json',
                'Access-Control-Allow-Origin': '*',
                'Access-Control-Allow-Headers': 'Content-Type',
                'Access-Control-Allow-Methods': 'POST, OPTIONS'
            },
            'body': json.dumps({
                'compressed_image': compressed_base64,
                'compression_info': {
                    'original_size_bytes': result['original_size'],
                    'final_size_bytes': result['final_size'],
                    'original_size_mb': round(result['original_size'] / (1024 * 1024), 2),
                    'final_size_mb': round(result['final_size'] / (1024 * 1024), 2),
                    'compression_ratio': round(result['compression_ratio'], 2),
                    'space_saved_percent': round((1 - 1/result['compression_ratio']) * 100, 1),
                    'quality_used': result['quality_used'],
                    'dimensions_changed': result['dimensions_changed'],
                    'original_dimensions': result['original_dimensions'],
                    'final_dimensions': result['final_dimensions'],
                    'output_format': result['output_format'],
                    'resize_mode': result['resize_mode'],
                    'resize_value': result['resize_value'],
                    'resize_width': result['resize_width'],
                    'resize_height': result['resize_height']
                },
                'message': f'Image compressed successfully to {result["output_format"]} format'
            })
        }
        
    except Exception as e:
        print(f"Error: {str(e)}")
        return {
            'statusCode': 500,
            'headers': {
                'Content-Type': 'application/json',
                'Access-Control-Allow-Origin': '*'
            },
            'body': json.dumps({'error': f'Internal server error: {str(e)}'})
        }


# For local testing
if __name__ == "__main__":
    # Test the image compressor locally
    print("Image compressor module loaded successfully!")
    compressor = ImageCompressor()
    print(f"Target size: {compressor.target_size_mb}MB ({compressor.target_size_bytes} bytes)")
    print(f"Quality range: {compressor.min_quality} - {compressor.max_quality}")
    print(f"Max dimension: {compressor.max_dimension}px")