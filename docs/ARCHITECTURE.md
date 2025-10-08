# Architecture Documentation

## System Overview
Comprehensive serverless microservices architecture demonstrating advanced patterns including user management, order processing, Lambda layers, idempotency, structured logging, and custom metrics using AWS managed services.

## Architecture Diagram
```
                    USERS SERVICE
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
                   │ Users Table  │
                   └──────────────┘

                    ORDERS SERVICE
┌─────────────┐    ┌──────────────┐    ┌─────────────┐
│   Client    │───▶│ API Gateway  │───▶│   Cognito   │
└─────────────┘    └──────────────┘    │ Authorizer  │
                           │            └─────────────┘
                           ▼
                   ┌──────────────┐
                   │ Lambda Layer │
                   │   PyUtils    │
                   └──────────────┘
                           │
              ┌────────────┼────────────┐
              ▼            ▼            ▼
      ┌──────────┐ ┌──────────┐ ┌──────────┐
      │   Add    │ │   Get    │ │  Cancel  │
      │  Order   │ │  Order   │ │  Order   │
      └──────────┘ └──────────┘ └──────────┘
              │            │            │
              └────────────┼────────────┘
                           ▼
                   ┌──────────────┐
                   │  DynamoDB    │
                   │Orders+Idem   │
                   │   Tables     │
                   └──────────────┘

┌─────────────┐    ┌──────────────┐    ┌─────────────┐
│ CloudWatch  │◀───│ Powertools   │───▶│   X-Ray     │
│ Metrics/EMF │    │Logger/Metrics│    │  Tracing    │
└─────────────┘    └──────────────┘    └─────────────┘
```

## Components

### API Gateway
- **Type**: REST API
- **Stage**: Prod
- **Features**: 
  - Lambda Token Authorizer (Users)
  - Cognito JWT Authorizer (Orders)
  - CORS enabled
  - X-Ray tracing
  - CloudWatch logging

### Lambda Functions

#### Users Service Functions

##### Users Function
- **Runtime**: Python 3.10
- **Memory**: 128 MB
- **Timeout**: 100 seconds
- **Purpose**: CRUD operations for user data
- **Triggers**: API Gateway events

##### Authorizer Function
- **Runtime**: Python 3.10
- **Memory**: 128 MB
- **Timeout**: 100 seconds
- **Purpose**: JWT token validation and authorization
- **Triggers**: API Gateway authorizer

#### Orders Service Functions

##### AddOrderFunction
- **Runtime**: Python 3.10
- **Purpose**: Create orders with idempotency protection
- **Features**: Powertools integration, EMF metrics
- **Layers**: PyUtils

##### GetOrderFunction
- **Runtime**: Python 3.10
- **Purpose**: Retrieve individual orders
- **Layers**: PyUtils (shared get_order utility)

##### ListOrdersFunction
- **Runtime**: Python 3.10
- **Purpose**: List all orders for authenticated user
- **Features**: User isolation via partition key

##### EditOrderFunction
- **Runtime**: Python 3.10
- **Purpose**: Update orders with conditional checks
- **Business Rules**: PLACED status only
- **Layers**: PyUtils

##### CancelOrderFunction
- **Runtime**: Python 3.10
- **Purpose**: Cancel orders with business rule validation
- **Business Rules**: PLACED status + 10-minute window
- **Layers**: PyUtils

### Lambda Layers

#### PyUtils Layer
- **Runtime**: Python 3.10
- **Purpose**: Shared utilities for order operations
- **Functions**: get_order() for consistent data retrieval
- **Used By**: Get, Edit, Cancel order functions

### DynamoDB Tables

#### Users Table
- **Name**: `{StackName}-Users`
- **Partition Key**: `userid` (String)
- **Billing**: Pay-per-request
- **Features**: Point-in-time recovery available

#### Orders Table
- **Name**: `{StackName}-Orders`
- **Partition Key**: `userId` (String)
- **Sort Key**: `orderId` (String)
- **Billing**: Pay-per-request
- **Features**: Composite key for user isolation

#### Idempotency Table
- **Name**: `{StackName}-Idempotency`
- **Partition Key**: `id` (String)
- **TTL**: `expiration` attribute
- **Purpose**: Powertools idempotency tracking
- **Billing**: Pay-per-request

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

## Serverless Patterns

### 1. Lambda Layers
- **Code Reuse**: Shared utilities across multiple functions
- **Maintainability**: Single source of truth for common operations
- **Deployment**: Versioned layers with compatibility runtime

### 2. Idempotency
- **Implementation**: AWS Lambda Powertools
- **Storage**: DynamoDB with TTL
- **Key Strategy**: Based on request payload (orderId)
- **Benefits**: Duplicate request protection, retry safety

### 3. Structured Logging
- **Format**: JSON with Lambda context
- **Correlation**: X-Ray trace ID integration
- **Context**: Function name, memory, cold start detection
- **Business Data**: Order details for troubleshooting

### 4. Custom Metrics
- **Format**: CloudWatch Embedded Metric Format (EMF)
- **Metrics**: SuccessfulOrder count, OrderTotal sum
- **Namespace**: ServerlessWorkshop
- **Benefits**: Real-time dashboards and alerting

### 5. Business Rules Enforcement
- **Conditional Operations**: DynamoDB condition expressions
- **State Management**: Order lifecycle validation
- **Time Windows**: Business rule enforcement (10-minute cancellation)
- **Data Integrity**: Atomic operations

## Monitoring & Observability
- **X-Ray**: Distributed tracing enabled
- **CloudWatch**: Metrics and logs for all services
- **EMF Logs**: Custom business metrics
- **Structured Logs**: JSON format with context
- **API Gateway**: Request/response logging
- **Lambda**: Function execution metrics
- **Powertools**: Enhanced observability features