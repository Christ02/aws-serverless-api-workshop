# Deployment Guide

## Prerequisites
- AWS CLI configured
- SAM CLI installed
- Python 3.10+

## Quick Deploy
```bash
sam build
sam deploy --guided
```

## Configuration Parameters
- **UserPoolAdminGroupName**: Admin group name (default: `apiAdmins`)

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
curl -H "Authorization: Bearer <JWT_TOKEN>" \
  https://<API_ID>.execute-api.<REGION>.amazonaws.com/Prod/users
```

## Environment Variables
- `USERS_TABLE`: DynamoDB table name
- `USER_POOL_ID`: Cognito User Pool ID
- `APPLICATION_CLIENT_ID`: Cognito Client ID
- `ADMIN_GROUP_NAME`: Admin group name

## Monitoring
- CloudWatch Logs: `/aws/lambda/<function-name>`
- X-Ray Tracing: Enabled for all functions
- API Gateway Logs: CloudWatch Logs