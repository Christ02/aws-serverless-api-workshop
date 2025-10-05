# Architecture Documentation

## System Overview
Serverless user management API with JWT authentication using AWS managed services.

## Architecture Diagram
```
┌─────────────┐    ┌──────────────┐    ┌─────────────┐
│   Client    │───▶│ API Gateway  │───▶│  Authorizer │
└─────────────┘    └──────────────┘    │  Function   │
                           │            └─────────────┘
                           ▼                   │
                   ┌──────────────┐           │
                   │    Users     │◀──────────┘
                   │   Function   │
                   └──────────────┘
                           │
                           ▼
                   ┌──────────────┐
                   │  DynamoDB    │
                   │    Table     │
                   └──────────────┘

┌─────────────┐
│   Cognito   │
│ User Pool   │
└─────────────┘
```

## Components

### API Gateway
- **Type**: REST API
- **Stage**: Prod
- **Features**: 
  - Lambda Token Authorizer
  - CORS enabled
  - X-Ray tracing
  - CloudWatch logging

### Lambda Functions

#### Users Function
- **Runtime**: Python 3.10
- **Memory**: 128 MB
- **Timeout**: 100 seconds
- **Purpose**: CRUD operations for user data
- **Triggers**: API Gateway events

#### Authorizer Function
- **Runtime**: Python 3.10
- **Memory**: 128 MB
- **Timeout**: 100 seconds
- **Purpose**: JWT token validation and authorization
- **Triggers**: API Gateway authorizer

### DynamoDB Table
- **Name**: `{StackName}-Users`
- **Partition Key**: `userid` (String)
- **Billing**: Pay-per-request
- **Features**: Point-in-time recovery available

### Cognito User Pool
- **Authentication**: Email-based usernames
- **Features**:
  - Self-registration disabled
  - Email verification
  - Custom attributes support
  - Admin group management

## Security Model

### Authentication Flow
1. User authenticates with Cognito
2. Cognito returns JWT token
3. Client includes token in API requests
4. Authorizer validates JWT signature
5. Authorizer checks token expiration
6. Authorizer verifies audience claim

### Authorization Matrix
| Role | GET /users | GET /users/{id} | POST /users | PUT /users/{id} | DELETE /users/{id} |
|------|------------|-----------------|-------------|-----------------|-------------------|
| Regular User | ❌ | Own ID only | ❌ | Own ID only | Own ID only |
| Admin | ✅ | ✅ | ✅ | ✅ | ✅ |

## Data Flow

### User Creation (Admin)
1. Admin sends POST /users with JWT
2. Authorizer validates admin permissions
3. Users function generates UUID
4. Data stored in DynamoDB with timestamp
5. Response returns created user data

### User Retrieval
1. Client sends GET request with JWT
2. Authorizer validates token and permissions
3. Users function queries DynamoDB
4. Response returns user data or empty object

## Scalability Considerations
- **Lambda**: Auto-scaling based on demand
- **DynamoDB**: On-demand billing scales automatically
- **API Gateway**: Handles up to 10,000 RPS by default
- **Cognito**: Scales to millions of users

## Monitoring & Observability
- **X-Ray**: Distributed tracing enabled
- **CloudWatch**: Metrics and logs for all services
- **API Gateway**: Request/response logging
- **Lambda**: Function execution metrics