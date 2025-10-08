# Serverless Patterns Documentation

This document details the advanced serverless patterns implemented in the Orders service, demonstrating production-ready practices for building resilient, observable, and maintainable serverless applications.

## 1. Lambda Layers Pattern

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

## 2. Idempotency Pattern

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

## 3. Structured Logging Pattern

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

## 4. Custom Metrics Pattern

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

## 5. Business Rules Enforcement Pattern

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

## 6. Error Handling Patterns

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

## 7. Security Patterns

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

## Testing Patterns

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

## Monitoring and Observability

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

1. **Use Lambda Layers** for shared code and dependencies
2. **Implement Idempotency** for critical operations
3. **Structure Logs** with context and correlation IDs
4. **Emit Custom Metrics** for business observability
5. **Enforce Business Rules** at the database level
6. **Handle Errors Gracefully** with appropriate HTTP codes
7. **Secure APIs** with proper authentication and authorization
8. **Test Comprehensively** including error scenarios
9. **Monitor Proactively** with metrics and alarms
10. **Document Patterns** for team knowledge sharing