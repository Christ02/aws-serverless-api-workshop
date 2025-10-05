# AWS Serverless Patterns – Command Reference (Ready for GitHub)

> Copy/paste into **Git Bash** / **WSL**.
> Region: **us-east-1**.


## Constants

```bash
API_BASE='https://t9pfo283je.execute-api.us-east-1.amazonaws.com/Prod'
USER_POOL_ID='us-east-1_qr4gXWE8H'
APP_CLIENT_ID='79cicrviqpbklcdg360pk0ujf2'
ADMIN_EMAIL='adminUser@example.com'
TEST_EMAIL='testuser@example.com'
UNIVERSAL_PWD='UniversalPwd-2025!A'  # meets pool policy
```



## 0) Utilities

```bash
aws configure set region us-east-1
```



## 1) Discover Stack Resources

```bash
# All stack outputs
aws cloudformation describe-stacks \
  --stack-name ws-serverless-patterns-users \
  --query "Stacks[0].Outputs"

# Using SAM helper
sam list stack-outputs --stack-name ws-serverless-patterns-users
```



## 2) Cognito Authentication (Get IdToken)

```bash
# Set permanent password (only if needed)
aws cognito-idp admin-set-user-password \
  --user-pool-id "$USER_POOL_ID" \
  --username "$ADMIN_EMAIL" \
  --password "$UNIVERSAL_PWD" \
  --permanent

aws cognito-idp admin-set-user-password \
  --user-pool-id "$USER_POOL_ID" \
  --username "$TEST_EMAIL" \
  --password "$UNIVERSAL_PWD" \
  --permanent

# Login and capture IdToken
ID_TOKEN=$(aws cognito-idp initiate-auth \
  --auth-flow USER_PASSWORD_AUTH \
  --client-id "$APP_CLIENT_ID" \
  --auth-parameters USERNAME="$ADMIN_EMAIL",PASSWORD="$UNIVERSAL_PWD" \
  --query 'AuthenticationResult.IdToken' --output text)

# Quick verification (prints first 30 chars)
echo "Token: ${ID_TOKEN:0:30}..."
```

> **Alternative (AccessToken)**
> If you need `ADMIN_NO_SRP_AUTH`:

```bash
ACCESS_TOKEN=$(aws cognito-idp admin-initiate-auth \
  --user-pool-id "$USER_POOL_ID" \
  --client-id "$APP_CLIENT_ID" \
  --auth-flow ADMIN_NO_SRP_AUTH \
  --auth-parameters USERNAME="$ADMIN_EMAIL",PASSWORD="$UNIVERSAL_PWD" \
  --query 'AuthenticationResult.AccessToken' --output text)
```



## 3) Test API with `curl`

```bash
# Expect 401/Unauthorized (no auth) – evidence of protection
curl -X GET "$API_BASE/users"

# Authorized with IdToken (commonly works)
curl -s -H "Authorization: $ID_TOKEN" "$API_BASE/users" | jq .

# Bearer variant (if your authorizer expects it)
curl -s -H "Authorization: Bearer $ID_TOKEN" "$API_BASE/users" | jq .

# GET by specific userid (replace with a real id)
curl -s -H "Authorization: $ID_TOKEN" "$API_BASE/users/a-user-id" | jq .
```



## 4) Break / Fix Lambda & Deploy with SAM

```bash
# After editing your handler (break: lambda_handler → lambda_handlr, fix: revert)
sam build
sam deploy
```



## 5) Tests

```bash
# Unit tests
python -m pytest tests/unit -v

# Integration tests
python -m pytest tests/integration -v

# Only the test that creates a user (handy to capture a userid)
python -m pytest tests/integration/test_api.py::test_allow_post_user_by_administrative_user -v -s
```



## 6) Force Lambda Throttling (Reserved Concurrency = 0)

```bash
# Find function name candidates
aws lambda list-functions \
  --query 'Functions[?contains(FunctionName, `users`)].FunctionName'

# Apply throttling
aws lambda put-function-concurrency \
  --function-name ws-serverless-patterns-users-GetUsersFunction-REPLACE \
  --reserved-concurrent-executions 0

# Test under throttling (expect 429 / TooManyRequests)
curl -X GET "$API_BASE/users/a-user-id"

# Remove throttling
aws lambda delete-function-concurrency \
  --function-name ws-serverless-patterns-users-GetUsersFunction-REPLACE
```



## 7) CloudWatch (Logs, Alarms, Dashboard as Code)

```bash
# Redeploy after pasting dashboard JSON into template.yaml (AWS::CloudWatch::Dashboard)
sam build
sam deploy
```

* **Logs group (Console):** `/aws/lambda/ws-serverless-patterns-users-GetUsersFunction`
* **Dashboard:** Console → Dashboards → Actions → View/edit source → copy JSON → paste in template → redeploy.



## 8) DynamoDB Helper (Grab a Real `userid`)

```bash
USER_ID=$(aws dynamodb scan \
  --table-name ws-serverless-patterns-users-Users \
  --query "Items[0].userid.S" --output text)

echo "$USER_ID"
```



## Troubleshooting

* **Unauthorized (401/403):**

  * Ensure you **log in again** after adding a user to a group (e.g., `apiAdmins`) so the new claims appear in the JWT.
  * Try the **Bearer** header format.
  * Use the **admin user** to list `/users` if the endpoint is admin-only.

* **InvalidParameterException on `--username`:**

  * Use the exact **Username** from Cognito (UUID), not the email.
  * Clean whitespace:

    ```bash
    aws cognito-idp list-users --user-pool-id "$USER_POOL_ID" \
      --query 'Users[].Username' --output json | jq -r '.[]'
    ```

* **Password policy failures:**

  * Ensure the password meets **min length + upper + lower + number + symbol**.
