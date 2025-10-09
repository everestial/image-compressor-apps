#!/usr/bin/env python3
"""
Unified Image Compression Module
This module provides both AWS Lambda handler and CLI functionality for image compression.

Usage:
    # As AWS Lambda function
    - Deploy to AWS Lambda and use lambda_handler(event, context)

    # As CLI tool
    python image_compressor.py input_image.jpg [output_image.jpg] [options]

    # Local testing
    python image_compressor.py --help
"""

import argparse
import base64
import io
import json
import math
import os
import sys

from PIL import Image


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
            "JPEG": {
                "extension": ".jpg",
                "supports_quality": True,
                "supports_transparency": False,
            },
            "PNG": {
                "extension": ".png",
                "supports_quality": False,
                "supports_transparency": True,
            },
            "WEBP": {
                "extension": ".webp",
                "supports_quality": True,
                "supports_transparency": True,
            },
            "TIFF": {
                "extension": ".tiff",
                "supports_quality": True,
                "supports_transparency": True,
            },
        }

        # Resize modes
        self.resize_modes = {
            "percentage": "Resize by percentage of original",
            "max_dimension": "Resize keeping aspect ratio with max dimension",
            "fixed_width": "Resize to fixed width, maintain aspect ratio",
            "fixed_height": "Resize to fixed height, maintain aspect ratio",
            "exact": "Resize to exact dimensions (may distort)",
        }

    def get_file_size(self, image_data):
        """Get the size of image data in bytes."""
        if isinstance(image_data, bytes):
            return len(image_data)
        elif hasattr(image_data, "getvalue"):
            return len(image_data.getvalue())
        else:
            return 0

    def resize_image(
        self,
        img,
        resize_mode="max_dimension",
        resize_value=None,
        resize_width=None,
        resize_height=None,
    ):
        """Resize image based on the specified mode and values."""
        width, height = img.size

        if resize_mode == "percentage" and resize_value:
            # Resize by percentage
            scale_factor = resize_value / 100.0
            new_width = int(width * scale_factor)
            new_height = int(height * scale_factor)

        elif resize_mode == "max_dimension":
            # Resize keeping aspect ratio with max dimension
            max_dim = resize_value if resize_value else self.max_dimension
            if width <= max_dim and height <= max_dim:
                return img  # No resizing needed
            scale_factor = min(max_dim / width, max_dim / height)
            new_width = int(width * scale_factor)
            new_height = int(height * scale_factor)

        elif resize_mode == "fixed_width" and resize_width:
            # Resize to fixed width, maintain aspect ratio
            scale_factor = resize_width / width
            new_width = resize_width
            new_height = int(height * scale_factor)

        elif resize_mode == "fixed_height" and resize_height:
            # Resize to fixed height, maintain aspect ratio
            scale_factor = resize_height / height
            new_width = int(width * scale_factor)
            new_height = resize_height

        elif resize_mode == "exact" and resize_width and resize_height:
            # Resize to exact dimensions (may distort)
            new_width = resize_width
            new_height = resize_height

        else:
            # Default behavior - no resizing
            return img

        # Resize the image
        return img.resize((new_width, new_height), Image.LANCZOS)

    def compress_with_format_and_quality(self, image, output_format="JPEG", quality=85):
        """Compress image with specified format and quality."""
        output_buffer = io.BytesIO()

        if output_format not in self.supported_formats:
            raise ValueError(
                f"Unsupported format: {output_format}. Supported: {list(self.supported_formats.keys())}"
            )

        format_info = self.supported_formats[output_format]
        save_image = image.copy()

        # Handle transparency based on format support
        if not format_info["supports_transparency"] and image.mode in ("RGBA", "LA"):
            # Create a white background for formats that don't support transparency
            background = Image.new("RGB", image.size, (255, 255, 255))
            if "transparency" in image.info:
                background.paste(
                    image, mask=image.split()[-1]
                )  # Use alpha channel as mask
            else:
                background.paste(image)
            save_image = background
        elif output_format == "JPEG" and image.mode in ("RGBA", "LA", "P"):
            # JPEG specific handling
            background = Image.new("RGB", image.size, (255, 255, 255))
            if image.mode == "P":
                image = image.convert("RGBA")
            if "transparency" in image.info:
                background.paste(image, mask=image.split()[-1])
            else:
                background.paste(image)
            save_image = background

        # Save with appropriate settings
        save_kwargs = {"format": output_format, "optimize": True}

        if format_info["supports_quality"]:
            save_kwargs["quality"] = quality

        # Format-specific optimizations
        if output_format == "PNG":
            save_kwargs["compress_level"] = 9  # Max PNG compression
        elif output_format == "WEBP":
            save_kwargs["method"] = 6  # Best WebP compression method

        save_image.save(output_buffer, **save_kwargs)
        return output_buffer.getvalue()

    def compress_with_quality(self, image, quality):
        """Legacy method for backward compatibility - JPEG only."""
        return self.compress_with_format_and_quality(image, "JPEG", quality)

    def compress_image(
        self,
        image_data,
        target_size_bytes=None,
        output_format="JPEG",
        resize_mode="max_dimension",
        resize_value=None,
        resize_width=None,
        resize_height=None,
    ):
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
        output_format = output_format.upper()
        if output_format not in self.supported_formats:
            output_format = "JPEG"

        format_info = self.supported_formats[output_format]

        try:
            # Load the image
            image = Image.open(io.BytesIO(image_data))
            original_size = len(image_data)
            original_dimensions = image.size

            print(
                f"📸 Original image: {original_dimensions[0]}x{original_dimensions[1]}, Size: {original_size:,} bytes ({original_size / 1024 / 1024:.2f} MB)"
            )
            print(f"🎯 Target format: {output_format}")

            # Apply resize if requested (even if under target size)
            current_image = image.copy()
            dimensions_changed = False

            if (
                resize_mode != "max_dimension"
                or resize_value
                or resize_width
                or resize_height
            ):
                resized_image = self.resize_image(
                    current_image,
                    resize_mode,
                    resize_value,
                    resize_width,
                    resize_height,
                )
                if resized_image.size != current_image.size:
                    current_image = resized_image
                    dimensions_changed = True
                    print(f"🔄 Resized to: {current_image.size}")

            # Check if we still need compression after resize
            test_compressed = self.compress_with_format_and_quality(
                current_image,
                output_format,
                95 if format_info["supports_quality"] else None,
            )

            if len(test_compressed) <= target_size_bytes:
                # Already under target size, use high quality
                return {
                    "compressed_data": test_compressed,
                    "original_size": original_size,
                    "final_size": len(test_compressed),
                    "compression_ratio": original_size / len(test_compressed),
                    "quality_used": 95 if format_info["supports_quality"] else "max",
                    "dimensions_changed": dimensions_changed,
                    "original_dimensions": original_dimensions,
                    "final_dimensions": current_image.size,
                    "output_format": output_format,
                    "resize_mode": resize_mode,
                    "resize_value": resize_value,
                    "resize_width": resize_width,
                    "resize_height": resize_height,
                }

            # If format doesn't support quality, try fallback dimension reduction
            if not format_info["supports_quality"]:
                print(
                    "⚡ Format doesn't support quality adjustment, reducing dimensions..."
                )

                # Calculate scale factor needed
                scale_factor = math.sqrt(target_size_bytes / len(test_compressed))
                new_dimension = int(
                    min(current_image.size) * scale_factor * 0.8
                )  # 20% buffer

                current_image = self.resize_image(
                    current_image, "max_dimension", max(new_dimension, 200)
                )
                dimensions_changed = True
                print(f"🔄 Further resized to: {current_image.size}")

                compressed_data = self.compress_with_format_and_quality(
                    current_image, output_format
                )
                best_result = {
                    "compressed_data": compressed_data,
                    "quality_used": "max",
                    "final_size": len(compressed_data),
                }
            else:
                # Binary search for optimal quality (for formats that support quality)
                low_quality = self.min_quality
                high_quality = self.max_quality
                best_result = None

                print("🔍 Finding optimal compression quality...")
                while low_quality <= high_quality:
                    mid_quality = (low_quality + high_quality) // 2
                    compressed_data = self.compress_with_format_and_quality(
                        current_image, output_format, mid_quality
                    )
                    compressed_size = len(compressed_data)

                    print(
                        f"   Quality {mid_quality}: {compressed_size:,} bytes ({compressed_size / 1024 / 1024:.2f} MB)"
                    )

                    if compressed_size <= target_size_bytes:
                        # This quality works, try to see if we can use higher quality
                        best_result = {
                            "compressed_data": compressed_data,
                            "quality_used": mid_quality,
                            "final_size": compressed_size,
                        }
                        low_quality = mid_quality + 1
                    else:
                        # Quality too high, try lower
                        high_quality = mid_quality - 1

                # If no quality worked, try further reducing dimensions
                if best_result is None:
                    print(
                        "⚡ No quality setting worked, reducing dimensions further..."
                    )
                    # Try reducing dimensions more aggressively
                    scale_factor = math.sqrt(
                        target_size_bytes
                        / len(
                            self.compress_with_format_and_quality(
                                current_image, output_format, self.min_quality
                            )
                        )
                    )
                    new_dimension = int(
                        min(current_image.size) * scale_factor * 0.8
                    )  # 20% buffer

                    current_image = self.resize_image(
                        current_image, "max_dimension", max(new_dimension, 200)
                    )
                    dimensions_changed = True
                    print(f"🔄 Further resized to: {current_image.size}")

                    # Try compression again with minimum quality
                    compressed_data = self.compress_with_format_and_quality(
                        current_image, output_format, self.min_quality
                    )
                    best_result = {
                        "compressed_data": compressed_data,
                        "quality_used": self.min_quality,
                        "final_size": len(compressed_data),
                    }

            compression_ratio = original_size / best_result["final_size"]

            return {
                "compressed_data": best_result["compressed_data"],
                "original_size": original_size,
                "final_size": best_result["final_size"],
                "compression_ratio": compression_ratio,
                "quality_used": best_result["quality_used"],
                "dimensions_changed": dimensions_changed,
                "original_dimensions": original_dimensions,
                "final_dimensions": current_image.size,
                "output_format": output_format,
                "resize_mode": resize_mode,
                "resize_value": resize_value,
                "resize_width": resize_width,
                "resize_height": resize_height,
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
        if isinstance(event.get("body"), str):
            # If body is a string, it might be JSON
            try:
                body = json.loads(event["body"])
            except (json.JSONDecodeError, TypeError, KeyError):
                body = event
        else:
            body = event.get("body", event)

        # Get parameters with defaults
        target_size_mb = body.get("target_size_mb", 1.0)
        target_size_bytes = int(target_size_mb * 1024 * 1024)
        output_format = body.get("output_format", "JPEG").upper()
        resize_mode = body.get("resize_mode", "max_dimension")
        resize_value = body.get("resize_value")
        resize_width = body.get("resize_width")
        resize_height = body.get("resize_height")

        # Support legacy resize_value2 parameter for backward compatibility
        if body.get("resize_value2") and resize_mode == "exact" and not resize_height:
            resize_height = body.get("resize_value2")

        # Get image data
        if "image_data" in body:
            # Direct base64 image data
            image_base64 = body["image_data"]
        elif "body" in event and event["body"]:
            # Image data in body
            image_base64 = event["body"]
        else:
            return {
                "statusCode": 400,
                "body": json.dumps({"error": "No image data provided"}),
            }

        # Decode base64 image
        try:
            image_data = base64.b64decode(image_base64)
        except Exception as e:
            return {
                "statusCode": 400,
                "body": json.dumps({"error": f"Invalid base64 image data: {str(e)}"}),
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
            resize_height=resize_height,
        )

        # Encode compressed image back to base64
        compressed_base64 = base64.b64encode(result["compressed_data"]).decode("utf-8")

        # Return the compressed image with compression info
        return {
            "statusCode": 200,
            "headers": {
                "Content-Type": "application/json",
                "Access-Control-Allow-Origin": "*",
                "Access-Control-Allow-Headers": "Content-Type",
                "Access-Control-Allow-Methods": "POST, OPTIONS",
            },
            "body": json.dumps(
                {
                    "compressed_image": compressed_base64,
                    "compression_info": {
                        "original_size_bytes": result["original_size"],
                        "final_size_bytes": result["final_size"],
                        "original_size_mb": round(
                            result["original_size"] / (1024 * 1024), 2
                        ),
                        "final_size_mb": round(result["final_size"] / (1024 * 1024), 2),
                        "compression_ratio": round(result["compression_ratio"], 2),
                        "space_saved_percent": round(
                            (1 - 1 / result["compression_ratio"]) * 100, 1
                        ),
                        "quality_used": result["quality_used"],
                        "dimensions_changed": result["dimensions_changed"],
                        "original_dimensions": result["original_dimensions"],
                        "final_dimensions": result["final_dimensions"],
                        "output_format": result["output_format"],
                        "resize_mode": result["resize_mode"],
                        "resize_value": result["resize_value"],
                        "resize_width": result["resize_width"],
                        "resize_height": result["resize_height"],
                    },
                    "message": f'Image compressed successfully to {result["output_format"]} format',
                }
            ),
        }

    except Exception as e:
        print(f"Error: {str(e)}")
        return {
            "statusCode": 500,
            "headers": {
                "Content-Type": "application/json",
                "Access-Control-Allow-Origin": "*",
            },
            "body": json.dumps({"error": f"Internal server error: {str(e)}"}),
        }


def format_bytes(bytes_size):
    """Format bytes to human readable format."""
    if bytes_size >= 1024 * 1024:
        return f"{bytes_size / (1024 * 1024):.2f} MB"
    elif bytes_size >= 1024:
        return f"{bytes_size / 1024:.1f} KB"
    else:
        return f"{bytes_size} bytes"


def main():
    """CLI main function."""
    parser = argparse.ArgumentParser(
        description="Compress images with multiple formats and resize options",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
    python image_compressor.py photo.jpg
    python image_compressor.py photo.png compressed_photo.jpg --format WEBP
    python image_compressor.py large_image.jpg --target-size-mb 0.5 --resize-mode percentage --resize-value 75
    python image_compressor.py image.png output.jpg --resize-mode fixed_width --resize-width 800
    python image_compressor.py image.jpg --format WEBP --resize-mode max_dimension --resize-value 1200
        """,
    )

    parser.add_argument("input_image", help="Input image file path")
    parser.add_argument(
        "output_image",
        nargs="?",
        help='Output image file path (default: adds "_compressed" to input name)',
    )
    parser.add_argument(
        "--target-size-mb",
        type=float,
        default=1.0,
        help="Target file size in MB (default: 1.0)",
    )

    # Format options
    parser.add_argument(
        "--format",
        choices=["JPEG", "PNG", "WEBP", "TIFF"],
        default="JPEG",
        help="Output format (default: JPEG)",
    )

    # Resize options
    parser.add_argument(
        "--resize-mode",
        choices=["percentage", "max_dimension", "fixed_width", "fixed_height", "exact"],
        default="max_dimension",
        help="Resize mode (default: max_dimension)",
    )
    parser.add_argument(
        "--resize-value", type=int, help="Value for percentage or max_dimension modes"
    )
    parser.add_argument(
        "--resize-width", type=int, help="Width for fixed_width or exact modes"
    )
    parser.add_argument(
        "--resize-height", type=int, help="Height for fixed_height or exact modes"
    )

    args = parser.parse_args()

    # Validate input file
    if not os.path.exists(args.input_image):
        print(f"❌ Error: Input file '{args.input_image}' not found")
        sys.exit(1)

    # Get format extension from compressor class
    compressor = ImageCompressor()
    format_extension = compressor.supported_formats[args.format]["extension"]

    # Generate output filename if not provided
    if args.output_image is None:
        input_path = os.path.splitext(args.input_image)
        args.output_image = f"{input_path[0]}_compressed{format_extension}"

    # Update extension if it doesn't match the chosen format
    current_ext = os.path.splitext(args.output_image)[1].lower()
    if current_ext != format_extension.lower():
        print(f"ℹ️  Note: Output will be saved as {args.format} format")
        args.output_image = os.path.splitext(args.output_image)[0] + format_extension

    try:
        # Read input image
        print(f"🔄 Processing: {args.input_image}")
        with open(args.input_image, "rb") as f:
            image_data = f.read()

        # Compress image
        compressor.target_size_mb = args.target_size_mb
        compressor.target_size_bytes = int(args.target_size_mb * 1024 * 1024)

        print(f"🎯 Target size: {format_bytes(compressor.target_size_bytes)}")
        print()

        result = compressor.compress_image(
            image_data,
            target_size_bytes=compressor.target_size_bytes,
            output_format=args.format,
            resize_mode=args.resize_mode,
            resize_value=args.resize_value,
            resize_width=args.resize_width,
            resize_height=args.resize_height,
        )

        # Save compressed image
        with open(args.output_image, "wb") as f:
            f.write(result["compressed_data"])

        # Print results
        print()
        print("✅ Compression complete!")
        print(f"📁 Output saved as: {args.output_image}")
        print()
        print("📁 Compression Summary:")
        print(f"   Original size: {format_bytes(result['original_size'])}")
        print(f"   Final size: {format_bytes(result['final_size'])}")
        print(
            f"   Space saved: {format_bytes(result['original_size'] - result['final_size'])} ({((result['original_size'] - result['final_size']) / result['original_size'] * 100):.1f}%)"
        )
        print(f"   Compression ratio: {result['compression_ratio']:.1f}x")
        print(f"   Output format: {result.get('output_format', args.format)}")
        print(f"   Quality used: {result['quality_used']}")

        if result.get("resize_mode") and result["resize_mode"] != "max_dimension":
            print(f"   Resize mode: {result['resize_mode']}")
            if result.get("resize_value"):
                print(f"   Resize value: {result['resize_value']}")
            if result.get("resize_width"):
                print(f"   Resize width: {result['resize_width']}")
            if result.get("resize_height"):
                print(f"   Resize height: {result['resize_height']}")

        if result["dimensions_changed"]:
            print(
                f"   Original dimensions: {result['original_dimensions'][0]}×{result['original_dimensions'][1]}"
            )
            print(
                f"   Final dimensions: {result['final_dimensions'][0]}×{result['final_dimensions'][1]}"
            )
        else:
            print(
                f"   Dimensions: {result['final_dimensions'][0]}×{result['final_dimensions'][1]} (unchanged)"
            )

        print()
        print("🎉 Image compression successful!")

    except Exception as e:
        print(f"❌ Error: {str(e)}")
        sys.exit(1)


# Entry point handler
if __name__ == "__main__":
    # Check if running with command line arguments (CLI mode)
    if len(sys.argv) > 1:
        # CLI mode
        main()
    else:
        # Default testing mode
        print("🚀 Unified Image Compressor Module")
        print("=" * 50)
        print("📦 Module loaded successfully!")
        print()

        compressor = ImageCompressor()
        print("🔧 Configuration:")
        print(
            f"   Target size: {compressor.target_size_mb}MB ({compressor.target_size_bytes:,} bytes)"
        )
        print(f"   Quality range: {compressor.min_quality} - {compressor.max_quality}")
        print(f"   Max dimension: {compressor.max_dimension}px")
        print()

        print("🎨 Supported formats:")
        for fmt, info in compressor.supported_formats.items():
            quality_support = "✅" if info["supports_quality"] else "❌"
            transparency_support = "✅" if info["supports_transparency"] else "❌"
            print(
                f"   {fmt:<6} | Quality: {quality_support} | Transparency: {transparency_support} | Ext: {info['extension']}"
            )
        print()

        print("📏 Resize modes:")
        for mode, desc in compressor.resize_modes.items():
            print(f"   {mode:<15} - {desc}")
        print()

        print("💡 Usage:")
        print("   CLI: python image_compressor.py input.jpg --help")
        print("   Lambda: Deploy to AWS and use lambda_handler(event, context)")
        print("   Module: from image_compressor import ImageCompressor")
