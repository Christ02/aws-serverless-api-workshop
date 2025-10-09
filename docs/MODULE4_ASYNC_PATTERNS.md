# Module 4: Asynchronous Invocation Patterns

## Overview

Module 4 demonstrates two key asynchronous patterns in serverless architectures:
1. **EventBridge Pattern** - Event-driven architecture for address management
2. **SQS Pattern** - Queue-based processing for favorite restaurants

## Architecture

### Address Service (EventBridge)

```
API Gateway → EventBridge → Lambda Functions → DynamoDB
     ↓
  VTL Template
     ↓
  Event Bus → Rules → Subscribers
```

**Components:**
- Custom EventBridge bus: `Address-{StackName}`
- 3 Event rules for different operations
- 4 Lambda functions (Add, Edit, Delete, List)
- DynamoDB table for address storage

**Event Types:**
- `address.added` - New address creation
- `address.updated` - Address modification
- `address.deleted` - Address removal

### Favorites Service (SQS)

```
API Gateway → SQS Queue → Lambda Function → DynamoDB
     ↓
  VTL Template
     ↓
  Message + Attributes
```

**Components:**
- SQS Queue: `FavoriteRestaurants-{StackName}`
- Lambda function for queue processing
- 2 Lambda functions for queries (List, Get)
- DynamoDB table for favorites storage

**Command Types:**
- `AddFavorite` - Add restaurant to favorites
- `DeleteFavorite` - Remove restaurant from favorites

## Key Patterns

### 1. Direct API Gateway Integration

Both services use **direct integration** without Lambda proxy:
- API Gateway transforms requests using VTL templates
- No Lambda function needed for API handling
- Reduced latency and cost
- Synchronous response to client

### 2. VTL (Velocity Template Language)

**EventBridge Template Example:**
```velocity
#set($inputRoot = $input.path("$"))
{
  "Entries": [{
    "Detail": "{...\"userId\": \"$context.authorizer.claims.sub\"}",
    "DetailType": "address.added",
    "EventBusName": "${AddressBus.Name}",
    "Source": "customer-profile"
  }]
}
```

**SQS Template Example:**
```velocity
Action=SendMessage&
MessageBody=$inputRoot.get('restaurantId')&
MessageAttributes.1.Name=CommandName&
MessageAttributes.1.Value.StringValue=AddFavorite&
MessageAttributes.2.Name=UserId&
MessageAttributes.2.Value.StringValue=$context.authorizer.claims.sub
```

### 3. Event-Driven Architecture

**Benefits:**
- Loose coupling between components
- Multiple subscribers per event
- Easy to add new features
- Audit trail of all changes

**EventBridge Advantages:**
- Schema registry support
- Event filtering
- Multiple targets per rule
- Cross-account event routing

### 4. Queue-Based Processing

**Benefits:**
- Decoupling of API and processing
- Automatic retry with DLQ support
- Rate limiting and throttling
- Batch processing capability

**SQS Advantages:**
- Message persistence
- Visibility timeout
- Dead letter queues
- FIFO ordering (optional)

## API Endpoints

### Address Service

| Method | Path | Integration | Async |
|--------|------|-------------|-------|
| POST | `/address` | EventBridge | Yes |
| GET | `/address` | Lambda | No |
| PUT | `/address/{id}` | EventBridge | Yes |
| DELETE | `/address/{id}` | EventBridge | Yes |

### Favorites Service

| Method | Path | Integration | Async |
|--------|------|-------------|-------|
| POST | `/favorite` | SQS | Yes |
| GET | `/favorite` | Lambda | No |
| DELETE | `/favorite/{id}` | SQS | Yes |

## Data Models

### Address
```json
{
  "user_id": "string",
  "address_id": "uuid",
  "line1": "string",
  "line2": "string",
  "city": "string",
  "stateProvince": "string",
  "postal": "string"
}
```

### Favorite
```json
{
  "user_id": "string",
  "restaurant_id": "uuid"
}
```

## Deployment

### Prerequisites
- Users service deployed (for Cognito User Pool)
- AWS CLI configured
- SAM CLI installed

### Steps

1. **Build the application:**
```bash
cd userprofile
sam build
```

2. **Deploy with parameters:**
```bash
sam deploy --parameter-overrides UserPool=<user-pool-id>
```

3. **Get outputs:**
```bash
aws cloudformation describe-stacks \
  --stack-name ws-serverless-patterns-userprofile \
  --query "Stacks[0].Outputs"
```

## Testing

### Setup Environment
```bash
export USERS_STACK_NAME=ws-serverless-patterns-users
export USERPROFILE_STACK_NAME=ws-serverless-patterns-userprofile
```

### Run Integration Tests
```bash
cd userprofile
pytest tests/integration -v
```

### Expected Results
- 7 tests should pass
- 4 tests for address service
- 3 tests for favorites service

### Test Scenarios

**Address Service:**
1. Invalid field validation
2. Add address (async via EventBridge)
3. Update address (async via EventBridge)
4. Delete address (async via EventBridge)

**Favorites Service:**
1. Unauthorized access
2. Add favorite (async via SQS)
3. Delete favorite (async via SQS)

## Monitoring

### CloudWatch Logs

**Lambda Functions:**
- `/aws/lambda/{StackName}-AddUserAddressFunction-*`
- `/aws/lambda/{StackName}-ProcessFavoriteRestaurantsQueueFunction-*`

**API Gateway:**
- API Gateway execution logs in CloudWatch

### Metrics

**EventBridge:**
- Invocations
- Failed invocations
- Throttled rules

**SQS:**
- Messages sent
- Messages received
- Messages deleted
- Approximate age of oldest message

**Lambda:**
- Invocations
- Errors
- Duration
- Concurrent executions

## Troubleshooting

### EventBridge Issues

**Problem:** Events not triggering Lambda
- Check event pattern matches
- Verify IAM permissions
- Check CloudWatch Logs for errors

**Problem:** Lambda not receiving events
- Verify EventBridge rule is enabled
- Check Lambda function permissions
- Review event pattern syntax

### SQS Issues

**Problem:** Messages not being processed
- Check Lambda trigger configuration
- Verify SQS queue permissions
- Check message visibility timeout

**Problem:** Messages in DLQ
- Review Lambda function errors
- Check message format
- Verify DynamoDB permissions

## Best Practices

### EventBridge
1. Use descriptive event types
2. Include correlation IDs
3. Version your event schemas
4. Monitor failed invocations
5. Use input transformers when possible

### SQS
1. Set appropriate visibility timeout
2. Configure dead letter queues
3. Use message attributes for metadata
4. Implement idempotency
5. Monitor queue depth

### VTL Templates
1. Keep templates simple
2. Validate input data
3. Handle errors gracefully
4. Use CloudWatch for debugging
5. Test with various inputs

## Cost Optimization

### EventBridge
- Pay per event published
- No charge for rules
- Free tier: 1M events/month

### SQS
- Pay per request
- No charge for idle queues
- Free tier: 1M requests/month

### Lambda
- Pay per invocation and duration
- No charge when not running
- Free tier: 1M requests/month

## Security

### IAM Roles
- API Gateway role for EventBridge
- API Gateway role for SQS
- Lambda execution roles
- Least privilege principle

### Cognito Integration
- JWT token validation
- User ID extraction from claims
- Request authorization

### Data Isolation
- User-specific data access
- DynamoDB partition keys
- API Gateway authorizers

## References

- [EventBridge Documentation](https://docs.aws.amazon.com/eventbridge/)
- [SQS Documentation](https://docs.aws.amazon.com/sqs/)
- [VTL Reference](https://velocity.apache.org/engine/devel/vtl-reference.html)
- [API Gateway Integrations](https://docs.aws.amazon.com/apigateway/latest/developerguide/api-gateway-api-integration-types.html)
