# Testing Guide

## Test Structure

### Users Service
```
users/tests/
├── unit/           # Unit tests for Lambda functions
├── integration/    # API integration tests
└── requirements.txt
```

### Orders Service
```
orders/tests/
├── integration/    # API integration tests (8 tests)
└── requirements.txt
```

### UserProfile Service
```
userprofile/tests/
├── integration/    # API integration tests (7 tests)
│   ├── conftest.py
│   ├── test_api_gateway_user_addresses.py
│   └── test_api_gateway_favorites.py
└── requirements.txt
```

## Running Tests

### Users Service
```bash
cd users
pip install -r tests/requirements.txt
pytest tests/unit/ -v
pytest tests/integration/ -v
```

### Orders Service
```bash
cd orders
pip install -r tests/requirements.txt

# Set environment variable
export ORDERS_STACK_NAME=ws-serverless-patterns-orders

# Run integration tests (8 tests)
pytest tests/integration -v
```

### UserProfile Service
```bash
cd userprofile
pip install -r tests/requirements.txt

# Set environment variables
export USERS_STACK_NAME=ws-serverless-patterns-users
export USERPROFILE_STACK_NAME=ws-serverless-patterns-userprofile

# Run integration tests (7 tests)
pytest tests/integration -v
```

## Test Coverage

### Users Service

#### Unit Tests
- **Users Function**: All CRUD operations
- **Authorizer Function**: JWT validation and policy generation
- **Error Handling**: Invalid requests and exceptions
- **Data Validation**: Input sanitization

#### Integration Tests
- **API Endpoints**: Full request/response cycle
- **Authentication**: Token validation flow
- **Authorization**: Permission enforcement
- **Database Operations**: DynamoDB interactions

### Orders Service (8 Integration Tests)

1. **test_unauthorized_request**: Validates 401 response without JWT token
2. **test_add_order**: Creates order with idempotency protection
3. **test_get_order**: Retrieves individual order by ID
4. **test_edit_order**: Updates order with PLACED status
5. **test_cancel_order**: Cancels order within 10-minute window
6. **test_cancel_order_invalid_status**: Validates business rule for ACKNOWLEDGED orders
7. **test_idempotency**: Verifies duplicate request handling
8. **test_list_orders**: Lists all orders for authenticated user

### UserProfile Service (7 Integration Tests)

#### Address Tests (4 tests)
1. **test_unauthorized_request**: Validates 401 response without JWT token
2. **test_add_address_invalid_fields**: Validates 400 response for missing fields
3. **test_add_address**: Creates address via EventBridge async pattern
4. **test_update_address**: Updates address via EventBridge async pattern
5. **test_delete_address**: Deletes address via EventBridge async pattern

#### Favorites Tests (3 tests)
1. **test_add_favorite**: Adds favorite restaurant via SQS async pattern
2. **test_list_favorites**: Lists all favorites for authenticated user
3. **test_delete_favorite**: Removes favorite via SQS async pattern

**Key Testing Features:**
- **Async Processing**: Tests include time.sleep() delays for EventBridge/SQS
- **Cognito Integration**: Real JWT token authentication
- **Data Cleanup**: Automatic DynamoDB table cleanup in fixtures
- **User Isolation**: Tests verify user-specific data access

## Test Fixtures

### conftest.py (UserProfile Service)
```python
@pytest.fixture(scope="module")
def get_stack_outputs():
    """Get CloudFormation stack outputs"""
    # Returns API endpoints, table names, etc.

@pytest.fixture(scope="module")
def create_cognito_accounts():
    """Create test users in Cognito"""
    # Creates users and returns JWT tokens

@pytest.fixture(scope="function")
def clear_dynamo_tables():
    """Clear DynamoDB tables before each test"""
    # Ensures clean test environment
```

## Mock Services
- **DynamoDB**: Using `moto` library for unit tests
- **Cognito**: Real Cognito integration for integration tests
- **Time**: Using `freezegun` for timestamp testing

## Test Data
- **Users**: Test users created dynamically in Cognito
- **JWT Tokens**: Real tokens from Cognito authentication
- **Addresses**: Sample address data with all required fields
- **Favorites**: Restaurant IDs for testing favorites

## Continuous Integration
Tests can be integrated into CI/CD pipelines:
```yaml
test:
  script:
    - pip install -r tests/requirements.txt
    - export USERS_STACK_NAME=ws-serverless-patterns-users
    - export ORDERS_STACK_NAME=ws-serverless-patterns-orders
    - export USERPROFILE_STACK_NAME=ws-serverless-patterns-userprofile
    - pytest tests/ --junitxml=test-results.xml -v
```

## Test Summary

| Service | Unit Tests | Integration Tests | Total |
|---------|-----------|-------------------|-------|
| Users | Multiple | Multiple | N/A |
| Orders | 0 | 8 | 8 |
| UserProfile | 0 | 7 | 7 |
| **Total** | **N/A** | **15** | **15+** |

## Async Testing Considerations

### EventBridge Pattern
- **Processing Time**: 1-2 seconds typical delay
- **Test Strategy**: Use time.sleep(1) after POST/PUT/DELETE
- **Verification**: Query DynamoDB or use GET endpoint

### SQS Pattern
- **Processing Time**: 1-2 seconds typical delay
- **Test Strategy**: Use time.sleep(2) after POST/DELETE
- **Verification**: Use GET endpoint to verify changes

### Rate Limiting
- **Cognito**: LimitExceededException with frequent test runs
- **Solution**: Wait 5-10 minutes between test executions
- **Alternative**: Use cached JWT tokens when possible

## Performance Testing
For load testing, use tools like:
- **Artillery**: API load testing
- **AWS Load Testing Solution**: Distributed load testing
- **Locust**: Python-based load testing

### Generate Metrics Data (Orders Service)
```bash
# Run tests multiple times to generate CloudWatch metrics
cmd="pytest tests/integration -v"
for i in $(seq 10); do $cmd; sleep 15; done
```

## Security Testing
- JWT token validation edge cases
- Authorization boundary testing
- Input validation and sanitization
- User isolation verification
- API Gateway request validation

## Troubleshooting Tests

### Common Issues

**Environment Variables:**
- Use .strip() when reading from os.getenv()
- Windows set command may add trailing whitespace

**Async Processing:**
- Increase sleep delays if tests fail intermittently
- Check CloudWatch Logs for Lambda errors

**Cognito Rate Limits:**
- Wait between test runs
- Use fewer test iterations
- Cache authentication tokens

**DynamoDB Schema:**
- Verify snake_case column names (user_id, address_id)
- Check composite key structure
- Ensure proper query syntax