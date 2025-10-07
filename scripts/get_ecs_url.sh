#!/bin/bash

# Get the public URL for ECS service
echo "🔍 Finding your ECS service URL..."

CLUSTER_NAME="image-compressor-cluster"
SERVICE_NAME="image-compressor-service" 
REGION="us-east-2"

# Get task ARN
TASK_ARN=$(aws ecs list-tasks \
    --cluster $CLUSTER_NAME \
    --service-name $SERVICE_NAME \
    --region $REGION \
    --query 'taskArns[0]' \
    --output text)

if [ "$TASK_ARN" = "None" ] || [ -z "$TASK_ARN" ]; then
    echo "❌ No running tasks found. Service might still be starting..."
    echo ""
    echo "🔍 Check service status:"
    echo "   aws ecs describe-services --cluster $CLUSTER_NAME --services $SERVICE_NAME --region $REGION"
    exit 1
fi

# Get network interface ID
ENI_ID=$(aws ecs describe-tasks \
    --cluster $CLUSTER_NAME \
    --tasks $TASK_ARN \
    --region $REGION \
    --query 'tasks[0].attachments[0].details[?name==`networkInterfaceId`].value' \
    --output text)

# Get public IP
PUBLIC_IP=$(aws ec2 describe-network-interfaces \
    --network-interface-ids $ENI_ID \
    --region $REGION \
    --query 'NetworkInterfaces[0].Association.PublicIp' \
    --output text)

if [ "$PUBLIC_IP" = "None" ] || [ -z "$PUBLIC_IP" ]; then
    echo "❌ No public IP found. Service might still be starting..."
    exit 1
fi

echo "🎉 Service is running!"
echo ""
echo "📍 Public URL: http://$PUBLIC_IP:8080"
echo "💊 Health Check: http://$PUBLIC_IP:8080/health"
echo "🔗 API Endpoint: http://$PUBLIC_IP:8080/compress"
echo ""
echo "🧪 Test the service:"
echo "   curl http://$PUBLIC_IP:8080/health"
echo ""
echo "📊 View logs:"
echo "   https://console.aws.amazon.com/cloudwatch/home?region=$REGION#logsV2:log-groups/log-group/%2Fecs%2Fimage-compressor"