# User Management API Documentation

## Overview
REST API for user management with JWT authentication using AWS Cognito.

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