"""
Simplified image compression module for testing Lambda deployment.
This version doesn't use Pillow to test if the basic Lambda infrastructure works.
"""

import json
import base64
import io


def lambda_handler(event, context):
    """
    Simplified AWS Lambda handler for testing deployment.
    Returns a simple response to verify Lambda is working.
    """
    try:
        print(f"Received event: {event}")
        
        # Parse the event
        if isinstance(event.get('body'), str):
            try:
                body = json.loads(event['body'])
            except:
                body = event
        else:
            body = event.get('body', event)
        
        # Mock response to match web app expectations
        # Create a tiny 1x1 pixel transparent PNG as base64
        tiny_png_b64 = "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8/5+hHgAHggJ/PchI7wAAAABJRU5ErkJggg=="
        
        return {
            'statusCode': 200,
            'headers': {
                'Content-Type': 'application/json',
                'Access-Control-Allow-Origin': '*',
                'Access-Control-Allow-Headers': 'Content-Type',
                'Access-Control-Allow-Methods': 'POST, OPTIONS'
            },
            'body': json.dumps({
                'compressed_image': tiny_png_b64,
                'compression_info': {
                    'original_size_bytes': 1000,
                    'final_size_bytes': 100,
                    'original_size_mb': 0.001,
                    'final_size_mb': 0.0001,
                    'compression_ratio': 10.0,
                    'space_saved_percent': 90.0,
                    'quality_used': 'test',
                    'dimensions_changed': False,
                    'original_dimensions': [100, 100],
                    'final_dimensions': [100, 100]
                },
                'message': 'Test compression successful! (No real compression performed)'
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
    test_event = {
        "body": '{"test": "data"}',
        "httpMethod": "POST"
    }
    
    result = lambda_handler(test_event, None)
    print("Test result:", result)