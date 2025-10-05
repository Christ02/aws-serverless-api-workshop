# Serverless User Management API with JWT Authorization

A production-ready serverless API for user management operations using AWS Lambda, API Gateway, DynamoDB, and Cognito for JWT-based authentication and authorization.

## Architecture

- **API Gateway**: REST API with Lambda Token Authorizer and CloudWatch logging
- **Lambda Functions**: User operations and JWT authorization with X-Ray tracing
- **DynamoDB**: User data storage with pay-per-request billing
- **Cognito User Pool**: Authentication and user management
- **CloudWatch**: Comprehensive monitoring with alarms and dashboard
- **SNS**: Alert notifications for system issues

## Resources

### Core Services
- **UsersTable**: DynamoDB table with `userid` partition key
- **UsersFunction**: CRUD operations handler (Python 3.10)
- **AuthorizerFunction**: JWT validation and policy generation
- **RestAPI**: API Gateway with token authorizer
- **UserPool**: Cognito authentication with email-based usernames

### Monitoring & Observability
- **CloudWatch Alarms**: Error and throttling detection
- **SNS Topic**: Alert notifications
- **Dashboard**: Real-time metrics visualization
- **Access Logs**: API Gateway request logging (30-day retention)

## API Endpoints

| Method | Path | Description | Authorization |
|--------|------|-------------|---------------|
| GET | `/users` | List all users | Admin only |
| POST | `/users` | Create new user | Admin only |
| GET | `/users/{userid}` | Get specific user | Owner or Admin |
| PUT | `/users/{userid}` | Update user | Owner or Admin |
| DELETE | `/users/{userid}` | Delete user | Owner or Admin |

## Parameters

| Parameter | Description | Default |
|-----------|-------------|---------|
| `UserPoolAdminGroupName` | User pool group name for API administrators | `apiAdmins` |

## Quick Start

### 1. Deploy
```bash
sam build
sam deploy --guided
```

### 2. Create Admin User
```bash
# Get outputs from deployment
USER_POOL_ID=$(aws cloudformation describe-stacks --stack-name <stack-name> --query 'Stacks[0].Outputs[?OutputKey==`UserPool`].OutputValue' --output text)
CLIENT_ID=$(aws cloudformation describe-stacks --stack-name <stack-name> --query 'Stacks[0].Outputs[?OutputKey==`UserPoolClient`].OutputValue' --output text)

# Create admin user
aws cognito-idp admin-create-user \
  --user-pool-id $USER_POOL_ID \
  --username admin@example.com \
  --user-attributes Name=email,Value=admin@example.com \
  --temporary-password TempPass123! \
  --message-action SUPPRESS

# Add to admin group
aws cognito-idp admin-add-user-to-group \
  --user-pool-id $USER_POOL_ID \
  --username admin@example.com \
  --group-name apiAdmins

# Set permanent password
aws cognito-idp admin-set-user-password \
  --user-pool-id $USER_POOL_ID \
  --username admin@example.com \
  --password SecurePass123! \
  --permanent
```

### 3. Test API
```bash
# Get JWT token
TOKEN=$(aws cognito-idp initiate-auth \
  --auth-flow USER_PASSWORD_AUTH \
  --client-id $CLIENT_ID \
  --auth-parameters USERNAME=admin@example.com,PASSWORD=SecurePass123! \
  --query 'AuthenticationResult.IdToken' \
  --output text)

# Test API call
API_URL=$(aws cloudformation describe-stacks --stack-name <stack-name> --query 'Stacks[0].Outputs[?OutputKey==`APIEndpoint`].OutputValue' --output text)
curl -H "Authorization: Bearer $TOKEN" $API_URL/users
```

## Outputs

- **APIEndpoint**: API Gateway URL
- **UserPool**: Cognito User Pool ID
- **UserPoolClient**: Cognito Client ID
- **CognitoLoginURL**: Hosted UI login URL
- **CognitoAuthCommand**: CLI authentication command
- **AlarmsTopic**: SNS topic for alerts
- **DashboardURL**: CloudWatch dashboard URL

## Security Features

- JWT signature validation with Cognito JWKS
- Role-based access control (regular users vs admins)
- Token expiration and audience validation
- API Gateway request validation
- Lambda function isolation with least privilege IAM

## Monitoring & Alerts

### CloudWatch Alarms
- API Gateway 5XX errors
- Lambda function errors and throttling
- Automatic SNS notifications

### Dashboard Metrics
- API Gateway: Request count, latency, errors
- Lambda: Invocations, duration, concurrent executions
- Real-time performance monitoring

## Documentation

Detailed documentation available in `/docs`:
- [API Documentation](docs/API_DOCUMENTATION.md)
- [Deployment Guide](docs/DEPLOYMENT_GUIDE.md)
- [Architecture Overview](docs/ARCHITECTURE.md)
- [Testing Guide](docs/TESTING_GUIDE.md)

## Testing

```bash
# Install test dependencies
pip install -r tests/requirements.txt

# Run unit tests
pytest tests/unit/ -v

# Run integration tests
pytest tests/integration/ -v
```