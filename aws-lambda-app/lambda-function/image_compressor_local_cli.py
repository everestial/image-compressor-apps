#!/usr/bin/env python3
"""
Local CLI version of the image compression module for testing.
This version uses the same compression logic as the Lambda function.

Usage:
    python image_compressor_local_cli.py input_image.jpg [output_image.jpg] [--target-size-mb 1.0]
"""

from PIL import Image
import io
import json
import base64
import math
import argparse
import os
import sys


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
            
            print(f"📸 Original image: {original_dimensions[0]}x{original_dimensions[1]}, Size: {original_size:,} bytes ({original_size/1024/1024:.2f} MB)")
            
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
                print(f"🔄 Resized to: {current_image.size}")
            
            # Binary search for optimal quality
            low_quality = self.min_quality
            high_quality = self.max_quality
            best_result = None
            
            print("🔍 Finding optimal compression quality...")
            while low_quality <= high_quality:
                mid_quality = (low_quality + high_quality) // 2
                compressed_data = self.compress_with_quality(current_image, mid_quality)
                compressed_size = len(compressed_data)
                
                print(f"   Quality {mid_quality}: {compressed_size:,} bytes ({compressed_size/1024/1024:.2f} MB)")
                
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
                print("⚡ No quality setting worked, reducing dimensions further...")
                # Try reducing dimensions more aggressively
                scale_factor = math.sqrt(target_size_bytes / len(self.compress_with_quality(current_image, self.min_quality)))
                new_dimension = int(min(current_image.size) * scale_factor * 0.8)  # 20% buffer
                
                current_image = self.resize_image(current_image, max(new_dimension, 200))  # Minimum 200px
                dimensions_changed = True
                print(f"🔄 Further resized to: {current_image.size}")
                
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


def format_bytes(bytes_size):
    """Format bytes to human readable format."""
    if bytes_size >= 1024 * 1024:
        return f"{bytes_size / (1024 * 1024):.2f} MB"
    elif bytes_size >= 1024:
        return f"{bytes_size / 1024:.1f} KB"
    else:
        return f"{bytes_size} bytes"


def main():
    parser = argparse.ArgumentParser(
        description="Compress images to reduce file size below target size",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
    python image_compressor_local_cli.py photo.jpg
    python image_compressor_local_cli.py photo.png compressed_photo.jpg
    python image_compressor_local_cli.py large_image.jpg --target-size-mb 0.5
    python image_compressor_local_cli.py image.png output.jpg --target-size-mb 2.0
        """
    )
    
    parser.add_argument('input_image', help='Input image file path')
    parser.add_argument('output_image', nargs='?', help='Output image file path (default: adds "_compressed" to input name)')
    parser.add_argument('--target-size-mb', type=float, default=1.0, help='Target file size in MB (default: 1.0)')
    
    args = parser.parse_args()
    
    # Validate input file
    if not os.path.exists(args.input_image):
        print(f"❌ Error: Input file '{args.input_image}' not found")
        sys.exit(1)
    
    # Generate output filename if not provided
    if args.output_image is None:
        input_path = os.path.splitext(args.input_image)
        args.output_image = f"{input_path[0]}_compressed.jpg"
    
    # Ensure output has .jpg extension for consistency
    if not args.output_image.lower().endswith(('.jpg', '.jpeg')):
        print("ℹ️  Note: Output will be saved as JPEG format")
        args.output_image = os.path.splitext(args.output_image)[0] + '.jpg'
    
    try:
        # Read input image
        print(f"🔄 Processing: {args.input_image}")
        with open(args.input_image, 'rb') as f:
            image_data = f.read()
        
        # Compress image
        compressor = ImageCompressor()
        compressor.target_size_mb = args.target_size_mb
        compressor.target_size_bytes = int(args.target_size_mb * 1024 * 1024)
        
        print(f"🎯 Target size: {format_bytes(compressor.target_size_bytes)}")
        print()
        
        result = compressor.compress_image(image_data)
        
        # Save compressed image
        with open(args.output_image, 'wb') as f:
            f.write(result['compressed_data'])
        
        # Print results
        print()
        print("✅ Compression complete!")
        print(f"📁 Output saved as: {args.output_image}")
        print()
        print("📊 Compression Summary:")
        print(f"   Original size: {format_bytes(result['original_size'])}")
        print(f"   Final size: {format_bytes(result['final_size'])}")
        print(f"   Space saved: {format_bytes(result['original_size'] - result['final_size'])} ({((result['original_size'] - result['final_size']) / result['original_size'] * 100):.1f}%)")
        print(f"   Compression ratio: {result['compression_ratio']:.1f}x")
        print(f"   Quality used: {result['quality_used']}")
        
        if result['dimensions_changed']:
            print(f"   Original dimensions: {result['original_dimensions'][0]}×{result['original_dimensions'][1]}")
            print(f"   Final dimensions: {result['final_dimensions'][0]}×{result['final_dimensions'][1]}")
        else:
            print(f"   Dimensions: {result['final_dimensions'][0]}×{result['final_dimensions'][1]} (unchanged)")
            
        print()
        print("🎉 Image compression successful!")
        
    except Exception as e:
        print(f"❌ Error: {str(e)}")
        sys.exit(1)


if __name__ == "__main__":
    main()