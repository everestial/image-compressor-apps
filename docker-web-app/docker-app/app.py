#!/usr/bin/env python3
"""
Flask web application wrapper for the image compression Lambda function.
This allows the same compression logic to run as a web service in Docker.
"""

from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
import json
import os
import sys

# Add current directory to Python path to import image_compressor
sys.path.append('/app')
from image_compressor import lambda_handler

app = Flask(__name__)
CORS(app)  # Enable CORS for all routes

@app.route('/')
def index():
    """Serve the main web interface or simple OK for health checks."""
    # If request is from a health check (simple HTTP GET), return OK
    user_agent = request.headers.get('User-Agent', '')
    if 'HealthCheck' in user_agent or 'ELB-HealthChecker' in user_agent:
        return 'OK', 200
    # Otherwise serve the web interface
    return send_from_directory('/app/static', 'index.html')

@app.route('/compress', methods=['POST', 'OPTIONS'])
def compress_image():
    """Image compression endpoint - same as Lambda function."""
    if request.method == 'OPTIONS':
        # Handle CORS preflight request
        return jsonify({'status': 'ok'}), 200
    
    try:
        # Get JSON data from request
        data = request.get_json()
        
        if not data:
            return jsonify({'error': 'No JSON data provided'}), 400
        
        # Create Lambda-compatible event structure
        event = {
            'body': json.dumps(data),
            'httpMethod': 'POST',
            'headers': dict(request.headers),
            'requestContext': {
                'requestId': 'docker-app-request',
                'stage': 'prod'
            }
        }
        
        # Call the same Lambda handler function
        response = lambda_handler(event, None)
        
        # Return the response
        if response['statusCode'] == 200:
            return jsonify(json.loads(response['body'])), 200
        else:
            return jsonify(json.loads(response['body'])), response['statusCode']
            
    except Exception as e:
        print(f"Error in compress endpoint: {str(e)}")
        return jsonify({'error': f'Internal server error: {str(e)}'}), 500

@app.route('/health')
@app.route('/health/')
@app.route('/healthcheck')
@app.route('/ping')
def health_check():
    """Health check endpoint - multiple paths for App Runner compatibility."""
    return jsonify({
        'status': 'healthy',
        'service': 'image-compressor',
        'version': '1.0.0'
    }), 200

@app.route('/health/check')
def health_detailed():
    """Detailed health check for App Runner."""
    return 'OK', 200

# Additional health check paths that App Runner might try
@app.route('/status')
@app.route('/_health')
@app.route('/readiness')
@app.route('/liveness')
def simple_health():
    """Simple health check - just return OK."""
    return 'OK'

@app.route('/info')
def info():
    """Service information endpoint."""
    return jsonify({
        'service': 'Image Compressor Web Service',
        'description': 'Docker-based image compression service',
        'endpoints': {
            '/': 'Main web interface',
            '/compress': 'Image compression API (POST)',
            '/health': 'Health check',
            '/info': 'Service information'
        },
        'features': [
            'Smart image compression to <1MB',
            'Multiple format support (JPEG, PNG, WebP)',
            'Automatic resizing',
            'Quality optimization',
            'Same logic as AWS Lambda version'
        ]
    }), 200

if __name__ == '__main__':
    # Get port from environment variable (useful for cloud deployment)
    port = int(os.environ.get('PORT', 8080))
    
    print(f"🚀 Starting Image Compressor Web Service on port {port}")
    print(f"📝 Web interface: http://0.0.0.0:{port}")
    print(f"🔗 API endpoint: http://0.0.0.0:{port}/compress")
    print(f"💊 Health check: http://0.0.0.0:{port}/health")
    print(f"🔧 Environment: {os.environ.get('AWS_EXECUTION_ENV', 'local')}")
    print(f"🌐 Host binding: 0.0.0.0:{port}")
    
    # Import test
    try:
        from image_compressor import lambda_handler
        print("✅ Successfully imported image_compressor")
    except Exception as e:
        print(f"❌ Import error: {e}")
    
    # Run Flask development server with more permissive settings
    print("🎯 Starting Flask server...")
    app.run(
        host='0.0.0.0', 
        port=port, 
        debug=False, 
        threaded=True,
        use_reloader=False
    )
