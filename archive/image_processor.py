"""
Image processing module with various filters and color transformations.
This module will be used in AWS Lambda to process uploaded images.
"""

from PIL import Image, ImageEnhance, ImageFilter, ImageOps
import io
import json
import base64


class ImageProcessor:
    """Class to handle various image processing operations."""
    
    def __init__(self):
        self.supported_formats = ['JPEG', 'PNG', 'WEBP']
        self.max_size = (2048, 2048)  # Maximum dimensions to prevent memory issues
    
    def apply_vintage_filter(self, image):
        """Apply a vintage/sepia filter to the image."""
        # Convert to grayscale first
        grayscale = ImageOps.grayscale(image)
        # Convert back to RGB
        grayscale = grayscale.convert('RGB')
        
        # Apply sepia tone
        width, height = grayscale.size
        pixels = grayscale.load()
        
        for py in range(height):
            for px in range(width):
                r, g, b = pixels[px, py]
                
                # Sepia formula
                tr = int(0.393 * r + 0.769 * g + 0.189 * b)
                tg = int(0.349 * r + 0.686 * g + 0.168 * b)
                tb = int(0.272 * r + 0.534 * g + 0.131 * b)
                
                # Ensure values don't exceed 255
                pixels[px, py] = (min(255, tr), min(255, tg), min(255, tb))
        
        return grayscale
    
    def apply_cool_filter(self, image):
        """Apply a cool blue filter to the image."""
        # Enhance the blue channel
        pixels = image.load()
        width, height = image.size
        
        for py in range(height):
            for px in range(width):
                r, g, b = pixels[px, py]
                
                # Cool filter: reduce red, slightly reduce green, enhance blue
                new_r = int(r * 0.7)
                new_g = int(g * 0.8)
                new_b = min(255, int(b * 1.3))
                
                pixels[px, py] = (new_r, new_g, new_b)
        
        return image
    
    def apply_warm_filter(self, image):
        """Apply a warm orange/yellow filter to the image."""
        pixels = image.load()
        width, height = image.size
        
        for py in range(height):
            for px in range(width):
                r, g, b = pixels[px, py]
                
                # Warm filter: enhance red and green, reduce blue
                new_r = min(255, int(r * 1.2))
                new_g = min(255, int(g * 1.1))
                new_b = int(b * 0.8)
                
                pixels[px, py] = (new_r, new_g, new_b)
        
        return image
    
    def apply_dramatic_filter(self, image):
        """Apply a dramatic high-contrast filter."""
        # Increase contrast
        enhancer = ImageEnhance.Contrast(image)
        image = enhancer.enhance(1.5)
        
        # Slightly reduce saturation for dramatic effect
        enhancer = ImageEnhance.Color(image)
        image = enhancer.enhance(0.8)
        
        return image
    
    def apply_bright_filter(self, image):
        """Apply a bright, vibrant filter."""
        # Increase brightness
        enhancer = ImageEnhance.Brightness(image)
        image = enhancer.enhance(1.2)
        
        # Increase saturation
        enhancer = ImageEnhance.Color(image)
        image = enhancer.enhance(1.3)
        
        return image
    
    def resize_image(self, image, max_size=None):
        """Resize image while maintaining aspect ratio."""
        if max_size is None:
            max_size = self.max_size
        
        image.thumbnail(max_size, Image.Resampling.LANCZOS)
        return image
    
    def process_image(self, image_data, filter_type='vintage', output_format='JPEG'):
        """
        Main processing function that applies the specified filter.
        
        Args:
            image_data: Binary image data or PIL Image object
            filter_type: Type of filter to apply ('vintage', 'cool', 'warm', 'dramatic', 'bright')
            output_format: Output format ('JPEG', 'PNG', 'WEBP')
        
        Returns:
            Processed image as binary data
        """
        try:
            # Load image
            if isinstance(image_data, bytes):
                image = Image.open(io.BytesIO(image_data))
            else:
                image = image_data
            
            # Convert to RGB if necessary
            if image.mode in ('RGBA', 'LA', 'P'):
                image = image.convert('RGB')
            
            # Resize if too large
            image = self.resize_image(image)
            
            # Apply the selected filter
            filter_functions = {
                'vintage': self.apply_vintage_filter,
                'cool': self.apply_cool_filter,
                'warm': self.apply_warm_filter,
                'dramatic': self.apply_dramatic_filter,
                'bright': self.apply_bright_filter
            }
            
            if filter_type in filter_functions:
                image = filter_functions[filter_type](image)
            else:
                # Default to vintage if unknown filter
                image = self.apply_vintage_filter(image)
            
            # Convert to output format
            output_buffer = io.BytesIO()
            
            # Set quality for JPEG
            if output_format.upper() == 'JPEG':
                image.save(output_buffer, format=output_format, quality=85, optimize=True)
            else:
                image.save(output_buffer, format=output_format, optimize=True)
            
            return output_buffer.getvalue()
            
        except Exception as e:
            raise Exception(f"Error processing image: {str(e)}")


def lambda_handler(event, context):
    """
    AWS Lambda handler function.
    
    Expected event structure:
    {
        "body": "base64-encoded-image-data",
        "filter": "vintage|cool|warm|dramatic|bright",
        "format": "JPEG|PNG|WEBP"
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
        filter_type = body.get('filter', 'vintage')
        output_format = body.get('format', 'JPEG')
        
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
        
        # Process the image
        processor = ImageProcessor()
        processed_image = processor.process_image(image_data, filter_type, output_format)
        
        # Encode processed image back to base64
        processed_base64 = base64.b64encode(processed_image).decode('utf-8')
        
        # Return the processed image
        return {
            'statusCode': 200,
            'headers': {
                'Content-Type': 'application/json',
                'Access-Control-Allow-Origin': '*',
                'Access-Control-Allow-Headers': 'Content-Type',
                'Access-Control-Allow-Methods': 'POST, OPTIONS'
            },
            'body': json.dumps({
                'processed_image': processed_base64,
                'filter_applied': filter_type,
                'format': output_format,
                'message': 'Image processed successfully'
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
    # Test the image processor locally
    print("Image processor module loaded successfully!")
    processor = ImageProcessor()
    print(f"Supported formats: {processor.supported_formats}")
    print(f"Max size: {processor.max_size}")