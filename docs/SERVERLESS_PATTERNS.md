# Serverless Patterns Documentation

This document details the advanced serverless patterns implemented across the microservices, demonstrating production-ready practices for building resilient, observable, and maintainable serverless applications.

## 1. Asynchronous Invocation Patterns

### Overview
Asynchronous patterns decouple API requests from backend processing, enabling scalable, resilient, and event-driven architectures without Lambda proxy integration.

### EventBridge Pattern (Address Management)

#### Implementation
- **Service**: UserProfile - Address Management
- **Flow**: API Gateway → EventBridge → Lambda → DynamoDB
- **Integration**: Direct API Gateway to EventBridge (no Lambda proxy)
- **Event Bus**: Custom AddressBus
- **Event Types**: address.added, address.updated, address.deleted

#### VTL Template Configuration
```velocity
#set($context.requestOverride.header.X-Amz-Target = "AWSEvents.PutEvents")
#set($context.requestOverride.header.Content-Type = "application/x-amz-json-1.1")
#set($inputRoot = $input.path("$"))
{ "Entries": [{
  "Detail": "{#foreach($paramName in $inputRoot.keySet())\"$paramName\" : \"$util.escapeJavaScript($inputRoot.get($paramName))\" #if($foreach.hasNext),#end #end,\"userId\": \"$context.authorizer.claims.sub\"}",
  "DetailType": "address.added",
  "EventBusName": "${AddressBus.Name}",
  "Source": "customer-profile"
}]}
```

#### Event Structure
```json
{
  "version": "0",
  "id": "event-id",
  "detail-type": "address.added",
  "source": "customer-profile",
  "detail": {
    "street": "123 Main St",
    "city": "San Francisco",
    "state": "CA",
    "zipCode": "94102",
    "country": "USA",
    "userId": "user-123"
  }
}
```

#### Lambda Event Processing
```python
def lambda_handler(event, context):
    detail = event['detail']  # Access event data
    user_id = detail['userId']
    address_id = str(uuid.uuid4())
    
    table.put_item(Item={
        'user_id': user_id,
        'address_id': address_id,
        'street': detail['street'],
        'city': detail['city'],
        # ... other fields
    })
```

#### Benefits
- **Event-Driven**: Multiple subscribers can process same event
- **Decoupling**: API and processing logic separated
- **Event Sourcing**: Events stored for audit and replay
- **Scalability**: EventBridge handles high throughput
- **No Lambda Proxy**: Reduced latency and cost

### SQS Pattern (Favorites Management)

#### Implementation
- **Service**: UserProfile - Favorites Management
- **Flow**: API Gateway → SQS → Lambda → DynamoDB
- **Integration**: Direct API Gateway to SQS (no Lambda proxy)
- **Queue**: FavoriteRestaurantsQueue
- **Commands**: AddFavorite, DeleteFavorite

#### VTL Template Configuration
```velocity
Action=SendMessage&MessageBody=$inputRoot.get('restaurantId')&MessageAttributes.1.Name=CommandName&MessageAttributes.1.Value.StringValue=AddFavorite&MessageAttributes.1.Value.DataType=String&MessageAttributes.2.Name=UserId&MessageAttributes.2.Value.StringValue=$context.authorizer.claims.sub&MessageAttributes.2.Value.DataType=String&Version=2012-11-05
```

#### Message Structure
```json
{
  "Body": "rest-123",
  "MessageAttributes": {
    "CommandName": {
      "StringValue": "AddFavorite",
      "DataType": "String"
    },
    "UserId": {
      "StringValue": "user-123",
      "DataType": "String"
    }
  }
}
```

#### Lambda Message Processing
```python
def lambda_handler(event, context):
    for record in event['Records']:
        restaurant_id = record['body']
        attributes = record['messageAttributes']
        user_id = attributes['UserId']['stringValue']
        command = attributes['CommandName']['stringValue']
        
        if command == 'AddFavorite':
            table.put_item(Item={
                'user_id': user_id,
                'restaurant_id': restaurant_id
            })
        elif command == 'DeleteFavorite':
            table.delete_item(Key={
                'user_id': user_id,
                'restaurant_id': restaurant_id
            })
```

#### Benefits
- **Buffering**: Queue absorbs traffic spikes
- **Retry Logic**: Automatic retries on failure
- **Dead Letter Queue**: Failed messages for analysis
- **Batch Processing**: Process multiple messages together
- **Decoupling**: API and processing separated
- **No Lambda Proxy**: Direct integration reduces cost

### Comparison: EventBridge vs SQS

| Feature | EventBridge | SQS |
|---------|-------------|-----|
| **Use Case** | Event-driven, multiple subscribers | Command queue, single processor |
| **Routing** | Rule-based routing | Direct queue delivery |
| **Subscribers** | Multiple (fan-out) | Single consumer |
| **Event History** | Event archive available | Messages deleted after processing |
| **Filtering** | Content-based filtering | No built-in filtering |
| **Ordering** | No guaranteed order | FIFO queues available |
| **Cost** | Pay per event | Pay per request + storage |

### VTL Template Patterns

#### Request Transformation
- **Purpose**: Transform API requests without Lambda
- **Language**: Apache Velocity Template Language
- **Context**: Access to $input, $context, $util
- **Benefits**: Reduced latency, lower cost

#### Common VTL Variables
```velocity
$input.path("$")                    # Request body as JSON
$input.params().get('path')         # Path parameters
$context.authorizer.claims.sub      # JWT user ID
$util.escapeJavaScript(string)      # Escape special characters
```

## 2. Lambda Layers Pattern

### Overview
Lambda Layers provide a way to share code and dependencies across multiple Lambda functions, promoting code reuse and reducing deployment package sizes.

### Implementation
- **Layer Name**: PyUtils
- **Runtime**: Python 3.10
- **Content**: Shared utilities for order operations
- **Functions Using Layer**: GetOrderFunction, EditOrderFunction, CancelOrderFunction

### Benefits
- **Code Reuse**: Single implementation of `get_order()` function
- **Consistency**: Uniform data retrieval across operations
- **Maintainability**: Updates to shared code affect all consumers
- **Deployment Efficiency**: Smaller function packages

### Code Structure
```
src/layers/
└── utils.py          # Shared utilities
    └── get_order()    # Common order retrieval function
```

### Usage Example
```python
from utils import get_order

def lambda_handler(event, context):
    user_id = event['requestContext']['authorizer']['claims']['sub']
    order_id = event['pathParameters']['orderId']
    
    order = get_order(user_id, order_id)
    return order
```

## 3. Idempotency Pattern

### Overview
Idempotency ensures that duplicate requests produce the same result, making operations safe to retry without side effects.

### Implementation
- **Library**: AWS Lambda Powertools for Python
- **Storage**: DynamoDB table with TTL
- **Key Strategy**: Based on `orderId` from request body
- **TTL**: 1 hour (3600 seconds)

### Configuration
```python
from aws_lambda_powertools.utilities.idempotency import (
    IdempotencyConfig, DynamoDBPersistenceLayer, idempotent_function
)

persistence_layer = DynamoDBPersistenceLayer(table_name=idempotency_table)
idempotency_config = IdempotencyConfig(event_key_jmespath="powertools_json(body).orderId")

@idempotent_function(data_keyword_argument="event", config=idempotency_config, persistence_store=persistence_layer)
def add_order(event: dict):
    # Function implementation
```

### Benefits
- **Duplicate Protection**: Prevents duplicate order creation
- **Retry Safety**: Safe to retry failed requests
- **Automatic Cleanup**: TTL removes old records
- **Performance**: Cached results for duplicate requests

### Flow
1. Calculate idempotency key from request
2. Check if key exists in DynamoDB
3. If exists: Return cached result
4. If not exists: Execute function and cache result

## 4. Structured Logging Pattern

### Overview
Structured logging provides consistent, searchable, and contextual log entries in JSON format for better observability.

### Implementation
- **Library**: AWS Lambda Powertools Logger
- **Format**: JSON with Lambda context
- **Features**: Automatic correlation IDs, cold start detection

### Configuration
```python
from aws_lambda_powertools import Logger

logger = Logger()

@logger.inject_lambda_context
def lambda_handler(event, context):
    logger.info("Adding a new order")
    logger.info({"operation": "add_order", "order_details": detail})
```

### Log Structure
```json
{
  "level": "INFO",
  "location": "add_order:28",
  "message": "Adding a new order",
  "timestamp": "2023-09-11 20:44:13,638+0000",
  "service": "orders",
  "cold_start": true,
  "function_name": "AddOrderFunction-ABCDEF12345",
  "function_memory_size": "128",
  "function_request_id": "f1763161-d13f-4f1e-bba2-b42ab05152b0",
  "xray_trace_id": "1-6439bb1c-76fac8201f182251609e6e90"
}
```

### Benefits
- **Searchability**: JSON format enables complex queries
- **Correlation**: X-Ray trace ID links related logs
- **Context**: Automatic Lambda runtime information
- **Debugging**: Detailed operation context

## 5. Custom Metrics Pattern

### Overview
Custom metrics provide business-specific observability using CloudWatch Embedded Metric Format (EMF) for real-time monitoring and alerting.

### Implementation
- **Library**: AWS Lambda Powertools Metrics
- **Format**: CloudWatch EMF
- **Namespace**: ServerlessWorkshop
- **Metrics**: SuccessfulOrder (count), OrderTotal (sum)

### Configuration
```python
from aws_lambda_powertools import Metrics
from aws_lambda_powertools.metrics import MetricUnit

metrics = Metrics()

@metrics.log_metrics
def lambda_handler(event, context):
    # Function implementation
    metrics.add_metric(name="SuccessfulOrder", unit=MetricUnit.Count, value=1)
    metrics.add_metric(name="OrderTotal", unit=MetricUnit.Count, value=total_amount)
```

### EMF Log Example
```json
{
    "_aws": {
        "Timestamp": 1681763692151,
        "CloudWatchMetrics": [{
            "Namespace": "ServerlessWorkshop",
            "Dimensions": [["service"]],
            "Metrics": [
                {"Name": "SuccessfulOrder", "Unit": "Count"},
                {"Name": "OrderTotal", "Unit": "Count"}
            ]
        }]
    },
    "service": "orders",
    "SuccessfulOrder": [1],
    "OrderTotal": [14.99]
}
```

### Benefits
- **Real-time Metrics**: Automatic CloudWatch integration
- **Business KPIs**: Track orders and revenue
- **Dashboards**: Visual monitoring capabilities
- **Alerting**: Custom alarms on business metrics

## 6. Business Rules Enforcement Pattern

### Overview
Implement business logic constraints using database-level conditions and application-level validation for data integrity.

### Implementation Strategies

#### Conditional DynamoDB Operations
```python
# Order cancellation with business rules
table.update_item(
    Key={'userId': user_id, 'orderId': order_id},
    UpdateExpression="set #data.#status = :new_status",
    ConditionExpression="(#data.#status = :current_status) AND (#data.orderTime > :minOrderTime)",
    ExpressionAttributeNames={"#data": "data", "#status": "status"},
    ExpressionAttributeValues={
        ":current_status": "PLACED",
        ":minOrderTime": str(current_time - 600),  # 10 minutes ago
        ":new_status": "CANCELED"
    }
)
```

#### Order Lifecycle Management
- **PLACED**: Initial state, can be edited or cancelled
- **ACKNOWLEDGED**: Restaurant confirmed, no modifications
- **CANCELED**: Customer cancelled within time window

### Business Rules
1. **Edit Orders**: Only PLACED status orders can be modified
2. **Cancel Orders**: Must be PLACED and within 10 minutes
3. **User Isolation**: Users can only access their own orders
4. **Idempotency**: Duplicate orders return same result

### Benefits
- **Data Integrity**: Database-level constraint enforcement
- **Atomic Operations**: Consistent state changes
- **Race Condition Prevention**: Conditional operations
- **Business Logic**: Clear state machine implementation

## 7. Error Handling Patterns

### Custom Exceptions
```python
class OrderStatusError(Exception):
    status_code = 400
    
    def __init__(self, message):
        super().__init__(message)
```

### Graceful Error Responses
```python
try:
    result = process_order(event)
    return success_response(result)
except OrderStatusError as oe:
    return error_response(oe.status_code, str(oe))
except Exception as err:
    logger.error(f"Unexpected error: {err}")
    raise
```

## 8. Security Patterns

### JWT Authorization
- **Provider**: AWS Cognito
- **Validation**: Automatic signature verification
- **Claims**: User identity and permissions
- **Isolation**: User-specific data access

### Least Privilege IAM
```yaml
Policies:
  - DynamoDBCrudPolicy:
      TableName: !Ref OrdersTable
  - DynamoDBCrudPolicy:
      TableName: !Ref IdempotencyTable
```

## 9. Testing Patterns

### Asynchronous Testing
- **Challenge**: Async operations complete after API response
- **Strategy**: Add delays in tests for processing time
- **EventBridge**: 1-2 second delay typical
- **SQS**: 1-2 second delay typical

```python
def test_add_address(api_endpoint, jwt_token):
    # Send async request
    response = requests.post(f"{api_endpoint}/address", 
                            json=address_data,
                            headers={"Authorization": f"Bearer {jwt_token}"})
    assert response.status_code == 200
    
    # Wait for async processing
    time.sleep(1)
    
    # Verify result
    response = requests.get(f"{api_endpoint}/address",
                           headers={"Authorization": f"Bearer {jwt_token}"})
    addresses = response.json()['addresses']
    assert len(addresses) > 0
```

## 10. Testing Patterns

### Integration Test Structure
1. **Authentication Tests**: Unauthorized access validation
2. **CRUD Operations**: Complete lifecycle testing
3. **Business Rules**: Constraint validation
4. **Idempotency**: Duplicate request handling
5. **Error Scenarios**: Exception path testing

### Test Data Management
- **Fixtures**: Reusable test data setup
- **Cleanup**: Automatic test data removal
- **Isolation**: Independent test execution

## 11. Monitoring and Observability

### EventBridge Monitoring
- **Metrics**: Invocations, FailedInvocations, TriggeredRules
- **Logs**: CloudWatch Logs for Lambda functions
- **Event Archive**: Store events for replay
- **Dead Letter Queue**: Failed event handling

### SQS Monitoring
- **Metrics**: ApproximateNumberOfMessagesVisible, ApproximateAgeOfOldestMessage
- **Alarms**: Queue depth, message age
- **Dead Letter Queue**: Failed message analysis
- **Lambda Integration**: Concurrent executions, errors

## 12. CloudWatch Observability

### CloudWatch Integration
- **Logs**: Structured JSON with context
- **Metrics**: Custom business metrics via EMF
- **Dashboards**: Real-time visualization
- **Alarms**: Automated alerting

### X-Ray Tracing
- **Distributed Tracing**: Request flow visualization
- **Performance Analysis**: Latency identification
- **Error Correlation**: Exception tracking

## Best Practices Summary

1. **Use Asynchronous Patterns** for decoupling and scalability
2. **Choose EventBridge** for event-driven, multi-subscriber scenarios
3. **Choose SQS** for command queues and buffering
4. **Use VTL Templates** for direct integrations without Lambda proxy
5. **Use Lambda Layers** for shared code and dependencies
6. **Implement Idempotency** for critical operations
7. **Structure Logs** with context and correlation IDs
8. **Emit Custom Metrics** for business observability
9. **Enforce Business Rules** at the database level
10. **Handle Errors Gracefully** with appropriate HTTP codes
11. **Secure APIs** with proper authentication and authorization
12. **Test Comprehensively** including async scenarios
13. **Monitor Proactively** with metrics and alarms
14. **Document Patterns** for team knowledge sharing

## Pattern Selection Guide

### When to Use EventBridge
- Multiple services need to react to same event
- Event sourcing or audit trail required
- Content-based routing needed
- Event replay capability desired

### When to Use SQS
- Single consumer processing commands
- Buffering traffic spikes required
- Message ordering needed (FIFO)
- Simple queue-based processing

### When to Use Lambda Layers
- Code shared across multiple functions
- Common utilities or libraries
- Dependency management

### When to Use Idempotency
- Financial transactions
- Order processing
- Any operation that shouldn't be duplicated
- Retry-safe operations required