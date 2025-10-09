# Serverless APIs Documentation

## Overview
Comprehensive REST APIs for user management, order processing, and user profiles with JWT authentication using AWS Cognito.

## Services
1. **Users Service**: User management and authentication
2. **Orders Service**: Order processing with advanced serverless patterns
3. **UserProfile Service**: Asynchronous address and favorites management

## Base URL
```
https://{api-id}.execute-api.{region}.amazonaws.com/Prod
```

## Authentication
All endpoints require JWT token in Authorization header:
```
Authorization: Bearer <jwt-token>
```

## Endpoints

### GET /users
List all users (admin only)

**Response:**
```json
[
  {
    "userid": "123e4567-e89b-12d3-a456-426614174000",
    "name": "John Doe",
    "email": "john@example.com",
    "timestamp": "2024-01-01T12:00:00"
  }
]
```

### GET /users/{userid}
Get specific user

**Parameters:**
- `userid` (path): User ID

**Response:**
```json
{
  "userid": "123e4567-e89b-12d3-a456-426614174000",
  "name": "John Doe",
  "email": "john@example.com",
  "timestamp": "2024-01-01T12:00:00"
}
```

### POST /users
Create new user (admin only)

**Request Body:**
```json
{
  "name": "Jane Doe",
  "email": "jane@example.com"
}
```

**Response:**
```json
{
  "userid": "456e7890-e89b-12d3-a456-426614174001",
  "name": "Jane Doe",
  "email": "jane@example.com",
  "timestamp": "2024-01-01T12:00:00"
}
```

### PUT /users/{userid}
Update user

**Parameters:**
- `userid` (path): User ID

**Request Body:**
```json
{
  "name": "Updated Name",
  "email": "updated@example.com"
}
```

### DELETE /users/{userid}
Delete user

**Parameters:**
- `userid` (path): User ID

**Response:** Empty body with 200 status

## Error Responses

### 400 Bad Request
```json
{
  "Error:": "Error message"
}
```

### 401 Unauthorized
```json
{
  "message": "Unauthorized"
}
```

## Authorization Rules

### Regular Users
- Can access their own user data: `/users/{their-userid}`
- Can modify their own data: PUT/DELETE `/users/{their-userid}`

### Admin Users (apiAdmins group)
- Full access to all endpoints
- Can list all users
- Can create new users
- Can modify any user data

## Rate Limits
Standard AWS API Gateway limits apply.

## CORS
API supports CORS with `Access-Control-Allow-Origin: *`

---

# Orders Service API

## Base URL
```
https://{orders-api-id}.execute-api.{region}.amazonaws.com/Prod
```

## Authentication
All endpoints require JWT token from Cognito:
```
Authorization: Bearer <jwt-token>
```

## Endpoints

### POST /orders
Create new order with idempotency protection

**Request Body:**
```json
{
  "restaurantId": 1,
  "orderId": "550e8400-e29b-41d4-a716-446655440000",
  "orderItems": [
    {
      "id": 1,
      "name": "Spaghetti",
      "price": 9.99,
      "quantity": 1
    }
  ],
  "totalAmount": 9.99
}
```

**Response:**
```json
{
  "orderId": "550e8400-e29b-41d4-a716-446655440000",
  "restaurantId": 1,
  "orderItems": [...],
  "totalAmount": 9.99,
  "status": "PLACED",
  "orderTime": "2024-01-01T12:00:00Z"
}
```

**Features:**
- **Idempotency**: Duplicate requests with same `orderId` return cached result
- **Validation**: Business rule enforcement
- **Metrics**: Automatic SuccessfulOrder and OrderTotal metrics

### GET /orders
List all orders for authenticated user

**Response:**
```json
{
  "orders": [
    {
      "orderId": "550e8400-e29b-41d4-a716-446655440000",
      "restaurantId": 1,
      "orderItems": [...],
      "totalAmount": 9.99,
      "status": "PLACED",
      "orderTime": "2024-01-01T12:00:00Z"
    }
  ]
}
```

### GET /orders/{orderId}
Get specific order

**Parameters:**
- `orderId` (path): Order ID

**Response:**
```json
{
  "orderId": "550e8400-e29b-41d4-a716-446655440000",
  "restaurantId": 1,
  "orderItems": [...],
  "totalAmount": 9.99,
  "status": "PLACED",
  "orderTime": "2024-01-01T12:00:00Z"
}
```

**Authorization**: User can only access their own orders

### PUT /orders/{orderId}
Update existing order

**Parameters:**
- `orderId` (path): Order ID

**Request Body:**
```json
{
  "restaurantId": 1,
  "orderItems": [
    {
      "id": 1,
      "name": "Spaghetti",
      "price": 9.99,
      "quantity": 2
    }
  ],
  "totalAmount": 19.98,
  "status": "PLACED",
  "orderTime": "2024-01-01T12:00:00Z"
}
```

**Business Rules:**
- Only orders with status "PLACED" can be modified
- Order must belong to authenticated user

### DELETE /orders/{orderId}
Cancel order

**Parameters:**
- `orderId` (path): Order ID

**Response:**
```json
{
  "orderId": "550e8400-e29b-41d4-a716-446655440000",
  "status": "CANCELED",
  ...
}
```

**Business Rules:**
- Only orders with status "PLACED" can be cancelled
- Order must be created within last 10 minutes
- Order must belong to authenticated user

## Order Status Lifecycle

```
PLACED ──────┐
  │          │
  │          ▼
  │      CANCELED
  │
  ▼
ACKNOWLEDGED
```

- **PLACED**: Initial state, can be edited or cancelled
- **ACKNOWLEDGED**: Restaurant confirmed, no modifications allowed
- **CANCELED**: Customer cancelled within time window

## Error Responses

### 400 Bad Request - Business Rule Violation
```json
{
  "statusCode": 400,
  "body": "Order 123 cannot be cancelled. Make sure the status of this order is PLACED and it was created less than 10 minutes ago."
}
```

### 403 Forbidden - Authorization Error
```json
{
  "message": "Forbidden"
}
```

### 404 Not Found - Order Not Found
```json
{
  "Error": "Order not found"
}
```

## Idempotency

### How It Works
1. Client sends request with `orderId` in body
2. System calculates idempotency key from `orderId`
3. If key exists: Returns cached result
4. If key doesn't exist: Processes request and caches result
5. TTL: 1 hour automatic cleanup

### Benefits
- **Retry Safety**: Safe to retry failed requests
- **Duplicate Protection**: Prevents duplicate orders
- **Performance**: Cached responses for duplicates

## Observability Features

### Structured Logging
- **Format**: JSON with Lambda context
- **Correlation**: X-Ray trace ID
- **Business Data**: Order details for debugging

### Custom Metrics
- **SuccessfulOrder**: Count of completed orders
- **OrderTotal**: Sum of order values
- **Namespace**: ServerlessWorkshop
- **Format**: CloudWatch EMF

### Example Log Entry
```json
{
  "level": "INFO",
  "location": "add_order:28",
  "message": {
    "operation": "add_order",
    "order_details": {
      "orderId": "550e8400-e29b-41d4-a716-446655440000",
      "totalAmount": 9.99
    }
  },
  "timestamp": "2024-01-01T12:00:00Z",
  "service": "orders",
  "xray_trace_id": "1-6439bb1c-76fac8201f182251609e6e90"
}
```

## Rate Limits
Standard AWS API Gateway limits apply.

## Security
- **Authentication**: Cognito JWT tokens
- **Authorization**: User isolation via partition keys
- **Validation**: Input validation and business rules
- **Least Privilege**: Minimal IAM permissions

---

# UserProfile Service API

## Base URL
```
https://{userprofile-api-id}.execute-api.{region}.amazonaws.com/Prod
```

## Authentication
All endpoints require JWT token from Cognito:
```
Authorization: Bearer <jwt-token>
```

## Address Management Endpoints

### POST /address
Add new address (EventBridge async pattern)

**Request Body:**
```json
{
  "street": "123 Main St",
  "city": "San Francisco",
  "state": "CA",
  "zipCode": "94102",
  "country": "USA"
}
```

**Response:**
```json
{}
```

**Features:**
- **Asynchronous**: Direct API Gateway to EventBridge integration
- **Event-Driven**: Publishes `address.added` event
- **VTL Template**: Request transformation without Lambda proxy
- **User Context**: Automatically includes userId from JWT

### GET /address
List all addresses for authenticated user

**Response:**
```json
{
  "addresses": [
    {
      "address_id": "550e8400-e29b-41d4-a716-446655440000",
      "user_id": "user-123",
      "street": "123 Main St",
      "city": "San Francisco",
      "state": "CA",
      "zipCode": "94102",
      "country": "USA"
    }
  ]
}
```

**Features:**
- **Synchronous**: Lambda function query
- **User Isolation**: Only returns addresses for authenticated user

### PUT /address/{addressId}
Update existing address (EventBridge async pattern)

**Parameters:**
- `addressId` (path): Address ID

**Request Body:**
```json
{
  "street": "456 Oak Ave",
  "city": "Los Angeles",
  "state": "CA",
  "zipCode": "90001",
  "country": "USA"
}
```

**Response:**
```json
{}
```

**Features:**
- **Asynchronous**: Direct API Gateway to EventBridge integration
- **Event-Driven**: Publishes `address.updated` event
- **Dynamic Updates**: Only updates provided fields

### DELETE /address/{addressId}
Delete address (EventBridge async pattern)

**Parameters:**
- `addressId` (path): Address ID

**Response:**
```json
{}
```

**Features:**
- **Asynchronous**: Direct API Gateway to EventBridge integration
- **Event-Driven**: Publishes `address.deleted` event

## Favorites Management Endpoints

### POST /favorite
Add favorite restaurant (SQS async pattern)

**Request Body:**
```json
{
  "restaurantId": "rest-123"
}
```

**Response:**
```json
{}
```

**Features:**
- **Asynchronous**: Direct API Gateway to SQS integration
- **Queue-Based**: Command sent to SQS queue
- **VTL Template**: Form-encoded message with attributes
- **Message Attributes**: CommandName=AddFavorite, UserId from JWT

### GET /favorite
List all favorite restaurants for authenticated user

**Response:**
```json
{
  "favorites": [
    {
      "restaurant_id": "rest-123",
      "user_id": "user-123"
    }
  ]
}
```

**Features:**
- **Synchronous**: Lambda function query
- **User Isolation**: Only returns favorites for authenticated user

### DELETE /favorite/{restaurantId}
Remove favorite restaurant (SQS async pattern)

**Parameters:**
- `restaurantId` (path): Restaurant ID

**Response:**
```json
{}
```

**Features:**
- **Asynchronous**: Direct API Gateway to SQS integration
- **Queue-Based**: Command sent to SQS queue
- **Message Attributes**: CommandName=DeleteFavorite, UserId from JWT

## Asynchronous Patterns

### EventBridge Pattern (Addresses)
- **Integration**: API Gateway → EventBridge → Lambda
- **Event Bus**: Custom AddressBus
- **Event Types**: address.added, address.updated, address.deleted
- **Benefits**: Event-driven, multiple subscribers, event sourcing

### SQS Pattern (Favorites)
- **Integration**: API Gateway → SQS → Lambda
- **Queue**: FavoriteRestaurantsQueue
- **Commands**: AddFavorite, DeleteFavorite
- **Benefits**: Decoupling, buffering, retry logic

## VTL Templates

### EventBridge Template Example
```velocity
#set($context.requestOverride.header.X-Amz-Target = "AWSEvents.PutEvents")
#set($context.requestOverride.header.Content-Type = "application/x-amz-json-1.1")
#set($inputRoot = $input.path("$"))
{ "Entries": [{
  "Detail": "{...fields..., \"userId\": \"$context.authorizer.claims.sub\"}",
  "DetailType": "address.added",
  "EventBusName": "AddressBus",
  "Source": "customer-profile"
}]}
```

### SQS Template Example
```velocity
Action=SendMessage&MessageBody=$inputRoot.get('restaurantId')&MessageAttributes.1.Name=CommandName&MessageAttributes.1.Value.StringValue=AddFavorite&MessageAttributes.2.Name=UserId&MessageAttributes.2.Value.StringValue=$context.authorizer.claims.sub
```

## Error Responses

### 400 Bad Request - Validation Error
```json
{
  "message": "Invalid request body"
}
```

### 401 Unauthorized
```json
{
  "message": "Unauthorized"
}
```

## Processing Time
- **Synchronous (GET)**: Immediate response
- **Asynchronous (POST/PUT/DELETE)**: 1-2 seconds processing delay

## Rate Limits
Standard AWS API Gateway limits apply.

## Security
- **Authentication**: Cognito JWT tokens
- **Authorization**: User isolation via userId from JWT claims
- **Validation**: API Gateway request validation
- **IAM Roles**: Direct integrations use service roles