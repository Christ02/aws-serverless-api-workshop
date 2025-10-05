# Testing Guide

## Test Structure
```
tests/
├── unit/           # Unit tests for Lambda functions
├── integration/    # API integration tests
└── requirements.txt
```

## Running Tests

### Install Dependencies
```bash
pip install -r tests/requirements.txt
```

### Unit Tests
```bash
pytest tests/unit/ -v
```

### Integration Tests
```bash
pytest tests/integration/ -v
```

### All Tests
```bash
pytest tests/ -v
```

## Test Coverage

### Unit Tests
- **Users Function**: All CRUD operations
- **Authorizer Function**: JWT validation and policy generation
- **Error Handling**: Invalid requests and exceptions
- **Data Validation**: Input sanitization

### Integration Tests
- **API Endpoints**: Full request/response cycle
- **Authentication**: Token validation flow
- **Authorization**: Permission enforcement
- **Database Operations**: DynamoDB interactions

## Mock Services
- **DynamoDB**: Using `moto` library
- **Cognito**: JWT token mocking
- **Time**: Using `freezegun` for timestamp testing

## Test Data
Sample test users and tokens are generated dynamically in test fixtures.

## Continuous Integration
Tests can be integrated into CI/CD pipelines:
```yaml
test:
  script:
    - pip install -r tests/requirements.txt
    - pytest tests/ --junitxml=test-results.xml
```

## Performance Testing
For load testing, use tools like:
- **Artillery**: API load testing
- **AWS Load Testing Solution**: Distributed load testing
- **Locust**: Python-based load testing

## Security Testing
- JWT token validation edge cases
- Authorization boundary testing
- Input validation and sanitization
- SQL injection prevention (DynamoDB NoSQL)