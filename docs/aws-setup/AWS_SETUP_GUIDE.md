# 🚀 AWS Setup Guide for Image Compressor

This guide will walk you through setting up the complete AWS infrastructure for your image compression service. Follow these steps in order.

## Overview of What We'll Build

1. **S3 Bucket for Web Hosting** - Host our simple web interface
2. **S3 Bucket for Processed Images** - Store compressed images  
3. **Lambda Function** - Process/compress images
4. **API Gateway** - Provide HTTP endpoint for the web interface
5. **IAM Roles** - Secure permissions

---

## Step 1: Create S3 Buckets

### 1.1 Create Bucket for Web Hosting

1. Go to **AWS Console** → **S3**
2. Click **"Create bucket"**
3. **Bucket settings:**
   - **Bucket name**: `image-compressor-web-[your-name]` (must be globally unique)
   - **Region**: Choose closest to you (e.g., us-east-1)
   - **Uncheck** "Block all public access" 
   - **Check** the acknowledgment box
4. Click **"Create bucket"**

5. **Configure for static website hosting:**
   - Click on your bucket name
   - Go to **Properties** tab
   - Scroll down to **"Static website hosting"**
   - Click **"Edit"**
   - Select **"Enable"**
   - **Index document**: `index.html`
   - Click **"Save changes"**

6. **Add bucket policy for public access:**
   - Go to **Permissions** tab
   - Click **"Bucket Policy"** → **"Edit"**
   - Paste this policy (replace `YOUR-BUCKET-NAME` with your actual bucket name):
   
   ```json
   {
       "Version": "2012-10-17",
       "Statement": [
           {
               "Sid": "PublicReadGetObject",
               "Effect": "Allow",
               "Principal": "*",
               "Action": "s3:GetObject",
               "Resource": "arn:aws:s3:::YOUR-BUCKET-NAME/*"
           }
       ]
   }
   ```
   - Click **"Save changes"**

### 1.2 Create Bucket for Processed Images

1. Create another bucket: `image-compressor-output-[your-name]`
2. Keep default settings (can remain private)
3. Click **"Create bucket"**

---

## Step 2: Create IAM Role for Lambda

1. Go to **AWS Console** → **IAM**
2. Click **"Roles"** → **"Create role"**
3. **Trusted entity**: **AWS Service**
4. **Use case**: **Lambda**
5. Click **"Next"**

6. **Add permissions policies:**
   - Search and select: **`AWSLambdaBasicExecutionRole`**
   - Search and select: **`AmazonS3FullAccess`** (for simplicity - in production, use more restrictive policy)
7. Click **"Next"**

8. **Role details:**
   - **Role name**: `ImageCompressorLambdaRole`
   - **Description**: Role for image compression Lambda function
9. Click **"Create role"**

---

## Step 3: Create and Deploy Lambda Function

### 3.1 Package the Lambda Function

First, let's create the deployment package. Run this from your project directory:

```bash
./scripts/package_lambda.sh
```

This creates: `build/image-compressor-lambda.zip`

### 3.2 Create Lambda Function in AWS

1. Go to **AWS Console** → **Lambda**
2. Click **"Create function"**
3. Choose **"Author from scratch"**
4. **Function settings:**
   - **Function name**: `image-compressor`
   - **Runtime**: **Python 3.9** (or latest available)
   - **Architecture**: **x86_64**
   - **Execution role**: **Use an existing role**
   - **Existing role**: Select `ImageCompressorLambdaRole`
5. Click **"Create function"**

### 3.3 Upload Your Code

1. In the Lambda function page, scroll to **"Code"** section
2. Click **"Upload from"** → **".zip file"**
3. Click **"Upload"** and select `build/image-compressor-lambda.zip`
4. Click **"Save"**

### 3.4 Configure Lambda Settings

1. Go to **"Configuration"** tab
2. **General configuration** → **"Edit"**:
   - **Timeout**: `30 seconds`
   - **Memory**: `512 MB` (or higher for large images)
3. Click **"Save"**

4. **Runtime settings** → **"Edit"**:
   - **Handler**: `image_compressor.lambda_handler`
5. Click **"Save"**

---

## Step 4: Create API Gateway

### 4.1 Create REST API

1. Go to **AWS Console** → **API Gateway**
2. Click **"Create API"**
3. Choose **"REST API"** (not private)
4. Click **"Build"**
5. **API details:**
   - **API name**: `image-compressor-api`
   - **Description**: API for image compression service
   - **Endpoint Type**: **Regional**
6. Click **"Create API"**

### 4.2 Create Resource and Method

1. **Create Resource:**
   - Click **"Actions"** → **"Create Resource"**
   - **Resource Name**: `compress`
   - **Resource Path**: `/compress`
   - **Enable API Gateway CORS**: ✅ **Check this**
   - Click **"Create Resource"**

2. **Create POST Method:**
   - Select your `/compress` resource
   - Click **"Actions"** → **"Create Method"**
   - Choose **POST** from dropdown
   - Click the ✅ checkmark
   
   **Setup:**
   - **Integration type**: **Lambda Function**
   - **Use Lambda Proxy integration**: ✅ **Check this**
   - **Lambda Region**: Same as your Lambda function
   - **Lambda Function**: Start typing `image-compressor` and select it
   - Click **"Save"**
   - Click **"OK"** to give API Gateway permission to invoke Lambda

### 4.3 Enable CORS (Important!)

1. Select your `/compress` resource
2. Click **"Actions"** → **"Enable CORS"**
3. **Settings:**
   - **Access-Control-Allow-Origin**: `*`
   - **Access-Control-Allow-Headers**: `Content-Type,X-Amz-Date,Authorization,X-Api-Key,X-Amz-Security-Token`
   - **Access-Control-Allow-Methods**: **POST, OPTIONS**
4. Click **"Enable CORS and replace existing CORS headers"**
5. Click **"Yes, replace existing values"**

### 4.4 Deploy API

1. Click **"Actions"** → **"Deploy API"**
2. **Deployment stage**: **[New Stage]**
3. **Stage name**: `prod`
4. Click **"Deploy"**

5. **📝 IMPORTANT**: Copy the **Invoke URL**! 
   - It looks like: `https://abc123def4.execute-api.us-east-1.amazonaws.com/prod`
   - You'll need this for the web interface

---

## Step 5: Update and Upload Web Interface

### 5.1 Update API Endpoint in HTML

1. Open `web-frontend/index.html`
2. Find line 240: `const API_ENDPOINT = 'YOUR_API_GATEWAY_URL_HERE';`
3. Replace with your API Gateway URL + `/compress`:
   ```javascript
   const API_ENDPOINT = 'https://your-api-id.execute-api.region.amazonaws.com/prod/compress';
   ```

### 5.2 Upload Web Interface to S3

1. Go to **S3** → Your web hosting bucket
2. Click **"Upload"**
3. **Add files** → Select `web-frontend/index.html`
4. Click **"Upload"**

### 5.3 Get Your Website URL

1. In your web bucket, go to **Properties** tab
2. Scroll to **"Static website hosting"**
3. Copy the **Bucket website endpoint**
4. **🎉 Your app is now live at this URL!**

---

## Step 6: Test Everything

### 6.1 Test Lambda Function Directly

1. In Lambda console, go to your function
2. Click **"Test"** → **"Create new test event"**
3. **Template**: `hello-world`
4. Replace with this test data:
   ```json
   {
     "body": "{\"image_data\":\"base64-encoded-image-data-here\",\"target_size_mb\":1.0}",
     "httpMethod": "POST"
   }
   ```
5. Click **"Test"** (might fail due to invalid image data, but should show function runs)

### 6.2 Test Complete Flow

1. Open your website URL
2. Upload a test image (>1MB works best to see compression)
3. Check if compression works and download link functions

---

## 🎯 Summary

**You now have:**
- ✅ Web interface hosted on S3
- ✅ Lambda function compressing images  
- ✅ API Gateway providing HTTP endpoint
- ✅ Complete image compression service

**Your URLs:**
- **Website**: `http://image-compressor-web-lambda-kiran.s3-website.us-east-2.amazonaws.com/`
- **API**: `https://313kxeur0a.execute-api.us-east-2.amazonaws.com/prod/compress`

---

## 🚀 Next Steps (Optional)

1. **Custom Domain**: Use Route 53 to add a custom domain
2. **CloudFront**: Add CDN for better performance
3. **Monitoring**: Set up CloudWatch alarms
4. **Security**: Implement API authentication
5. **Optimization**: Add image format detection and optimization

---

## 🛠️ Troubleshooting

**Common Issues:**

1. **CORS Errors**: Make sure CORS is enabled on API Gateway
2. **Lambda Timeout**: Increase timeout and memory
3. **Large Images**: Consider adding file size limits
4. **Permissions**: Ensure IAM roles have correct permissions

**Check CloudWatch Logs** for detailed error messages:
- AWS Console → CloudWatch → Log groups → `/aws/lambda/image-compressor`