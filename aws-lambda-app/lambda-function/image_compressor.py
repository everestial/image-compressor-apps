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
    """Class to handle image compression to reduce file size below 1MB."""
    
    def __init__(self):
        self.target_size_mb = 1.0  # Target size in MB
        self.target_size_bytes = int(self.target_size_mb * 1024 * 1024)  # 1MB in bytes
        self.min_quality = 10  # Minimum JPEG quality
        self.max_quality = 95  # Maximum JPEG quality
        self.max_dimension = 2048  # Maximum width or height
    
    def get_file_size(self, image_data):
        """Get the size of image data in bytes."""
        if isinstance(image_data, bytes):
            return len(image_data)
        elif hasattr(image_data, 'getvalue'):
            return len(image_data.getvalue())
        else:
            return 0
    
    def resize_image(self, image, target_dimension=None):
        """Resize image while maintaining aspect ratio."""
        if target_dimension is None:
            target_dimension = self.max_dimension
        
        width, height = image.size
        
        # If image is already smaller than target, return as-is
        if width <= target_dimension and height <= target_dimension:
            return image
        
        # Calculate new dimensions maintaining aspect ratio
        if width > height:
            new_width = target_dimension
            new_height = int((height * target_dimension) / width)
        else:
            new_height = target_dimension
            new_width = int((width * target_dimension) / height)
        
        # Resize using high-quality resampling
        resized_image = image.resize((new_width, new_height), Image.Resampling.LANCZOS)
        return resized_image
    
    def compress_with_quality(self, image, quality):
        """Compress image with specified JPEG quality."""
        output_buffer = io.BytesIO()
        
        # Convert to RGB if necessary (JPEG doesn't support transparency)
        if image.mode in ('RGBA', 'LA', 'P'):
            # Create a white background for transparent images
            background = Image.new('RGB', image.size, (255, 255, 255))
            if image.mode == 'P':
                image = image.convert('RGBA')
            if 'transparency' in image.info:
                background.paste(image, mask=image.split()[-1])  # Use alpha channel as mask
            else:
                background.paste(image)
            image = background
        
        image.save(output_buffer, format='JPEG', quality=quality, optimize=True)
        return output_buffer.getvalue()
    
    def compress_image(self, image_data, target_size_bytes=None):
        """
        Compress image to be under the target size.
        
        Args:
            image_data: Binary image data
            target_size_bytes: Target size in bytes (default: 1MB)
        
        Returns:
            Compressed image as binary data and compression info
        """
        if target_size_bytes is None:
            target_size_bytes = self.target_size_bytes
        
        try:
            # Load the image
            image = Image.open(io.BytesIO(image_data))
            original_size = len(image_data)
            original_dimensions = image.size
            
            print(f"Original image: {original_dimensions[0]}x{original_dimensions[1]}, Size: {original_size} bytes")
            
            # If already under target size and not too large in dimensions, return as-is
            if original_size <= target_size_bytes and max(original_dimensions) <= self.max_dimension:
                return {
                    'compressed_data': image_data,
                    'original_size': original_size,
                    'final_size': original_size,
                    'compression_ratio': 1.0,
                    'quality_used': 'original',
                    'dimensions_changed': False,
                    'final_dimensions': original_dimensions
                }
            
            # Start with resizing if image is too large
            current_image = image.copy()
            dimensions_changed = False
            
            # Resize if dimensions are too large
            if max(original_dimensions) > self.max_dimension:
                current_image = self.resize_image(current_image, self.max_dimension)
                dimensions_changed = True
                print(f"Resized to: {current_image.size}")
            
            # Binary search for optimal quality
            low_quality = self.min_quality
            high_quality = self.max_quality
            best_result = None
            
            while low_quality <= high_quality:
                mid_quality = (low_quality + high_quality) // 2
                compressed_data = self.compress_with_quality(current_image, mid_quality)
                compressed_size = len(compressed_data)
                
                print(f"Trying quality {mid_quality}: {compressed_size} bytes")
                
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
            
            # If no quality worked, try further reducing dimensions
            if best_result is None:
                print("No quality setting worked, reducing dimensions further...")
                # Try reducing dimensions more aggressively
                scale_factor = math.sqrt(target_size_bytes / len(self.compress_with_quality(current_image, self.min_quality)))
                new_dimension = int(min(current_image.size) * scale_factor * 0.8)  # 20% buffer
                
                current_image = self.resize_image(current_image, max(new_dimension, 200))  # Minimum 200px
                dimensions_changed = True
                
                # Try compression again with minimum quality
                compressed_data = self.compress_with_quality(current_image, self.min_quality)
                best_result = {
                    'compressed_data': compressed_data,
                    'quality_used': self.min_quality,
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
                'final_dimensions': current_image.size
            }
            
        except Exception as e:
            raise Exception(f"Error compressing image: {str(e)}")


def lambda_handler(event, context):
    """
    AWS Lambda handler function for image compression.
    
    Expected event structure:
    {
        "body": "base64-encoded-image-data",
        "target_size_mb": 1.0  // Optional, defaults to 1MB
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
        
        # Get parameters
        target_size_mb = body.get('target_size_mb', 1.0)
        target_size_bytes = int(target_size_mb * 1024 * 1024)
        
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
        
        # Compress the image
        compressor = ImageCompressor()
        result = compressor.compress_image(image_data, target_size_bytes)
        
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
                    'final_dimensions': result['final_dimensions']
                },
                'message': 'Image compressed successfully'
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