# Deployment Guide

## Prerequisites
- AWS CLI configured
- SAM CLI installed
- Python 3.10+

## Services Deployment Order

### 1. Users Service
```bash
cd users
sam build
sam deploy --guided
```

**Configuration Parameters:**
- **UserPoolAdminGroupName**: Admin group name (default: `apiAdmins`)

**Outputs to Save:**
- UserPool ID
- UserPoolClient ID
- APIEndpoint

### 2. Orders Service
```bash
cd ../orders
sam build
sam deploy --guided
```

**Configuration Parameters:**
- **UserPool**: User Pool ID from Users service

### 3. UserProfile Service
```bash
cd ../userprofile
sam build
sam deploy --parameter-overrides UserPool=<user-pool-id>
```

**Configuration Parameters:**
- **UserPool**: User Pool ID from Users service (required)

## Post-Deployment Setup

### 1. Create Admin User
```bash
aws cognito-idp admin-create-user \
  --user-pool-id <USER_POOL_ID> \
  --username admin@example.com \
  --user-attributes Name=email,Value=admin@example.com \
  --temporary-password TempPass123! \
  --message-action SUPPRESS
```

### 2. Add User to Admin Group
```bash
aws cognito-idp admin-add-user-to-group \
  --user-pool-id <USER_POOL_ID> \
  --username admin@example.com \
  --group-name apiAdmins
```

### 3. Set Permanent Password
```bash
aws cognito-idp admin-set-user-password \
  --user-pool-id <USER_POOL_ID> \
  --username admin@example.com \
  --password SecurePass123! \
  --permanent
```

## Testing Authentication

### Get JWT Token
```bash
aws cognito-idp initiate-auth \
  --auth-flow USER_PASSWORD_AUTH \
  --client-id <CLIENT_ID> \
  --auth-parameters USERNAME=admin@example.com,PASSWORD=SecurePass123! \
  --query 'AuthenticationResult.IdToken' \
  --output text
```

### Test API Call
```bash
# Users Service
curl -H "Authorization: Bearer <JWT_TOKEN>" \
  https://<API_ID>.execute-api.<REGION>.amazonaws.com/Prod/users

# Orders Service
curl -H "Authorization: Bearer <JWT_TOKEN>" \
  https://<ORDERS_API_ID>.execute-api.<REGION>.amazonaws.com/Prod/orders

# UserProfile Service - Add Address
curl -X POST -H "Authorization: Bearer <JWT_TOKEN>" \
  -H "Content-Type: application/json" \
  -d '{"street":"123 Main St","city":"SF","state":"CA","zipCode":"94102","country":"USA"}' \
  https://<USERPROFILE_API_ID>.execute-api.<REGION>.amazonaws.com/Prod/address

# UserProfile Service - List Addresses (wait 1-2 seconds after POST)
curl -H "Authorization: Bearer <JWT_TOKEN>" \
  https://<USERPROFILE_API_ID>.execute-api.<REGION>.amazonaws.com/Prod/address
```

## Environment Variables

### Users Service
- `USERS_TABLE`: DynamoDB table name
- `USER_POOL_ID`: Cognito User Pool ID
- `APPLICATION_CLIENT_ID`: Cognito Client ID
- `ADMIN_GROUP_NAME`: Admin group name

### Orders Service
- `ORDERS_TABLE`: DynamoDB orders table name
- `IDEMPOTENCY_TABLE`: DynamoDB idempotency table name
- `POWERTOOLS_SERVICE_NAME`: Service name for logging
- `POWERTOOLS_METRICS_NAMESPACE`: CloudWatch metrics namespace

### UserProfile Service
- `USER_ADDRESSES_TABLE`: DynamoDB addresses table name
- `FAVORITES_TABLE`: DynamoDB favorites table name
- `ADDRESS_BUS_NAME`: EventBridge bus name
- `FAVORITES_QUEUE_URL`: SQS queue URL

## Testing Deployment

### Set Environment Variables
```bash
# Windows
set USERS_STACK_NAME=ws-serverless-patterns-users
set ORDERS_STACK_NAME=ws-serverless-patterns-orders
set USERPROFILE_STACK_NAME=ws-serverless-patterns-userprofile

# Linux/Mac
export USERS_STACK_NAME=ws-serverless-patterns-users
export ORDERS_STACK_NAME=ws-serverless-patterns-orders
export USERPROFILE_STACK_NAME=ws-serverless-patterns-userprofile
```

### Run Integration Tests
```bash
# Orders Service
cd orders
pip install -r tests/requirements.txt
pytest tests/integration -v

# UserProfile Service
cd ../userprofile
pip install -r tests/requirements.txt
pytest tests/integration -v
```

## Monitoring
- CloudWatch Logs: `/aws/lambda/<function-name>`
- X-Ray Tracing: Enabled for all functions
- API Gateway Logs: CloudWatch Logs
- EventBridge Events: CloudWatch Events
- SQS Metrics: Queue depth, messages processed

## Troubleshooting

### UserProfile Service Issues

**EventBridge events not processing:**
- Check EventBridge rules are enabled
- Verify Lambda function permissions
- Check CloudWatch Logs for Lambda errors

**SQS messages not processing:**
- Verify queue visibility timeout (30s)
- Check Lambda function event source mapping
- Monitor dead-letter queue if configured

**Async processing delays:**
- Normal delay: 1-2 seconds for EventBridge/SQS
- Check Lambda concurrency limits
- Monitor CloudWatch metrics for throttling