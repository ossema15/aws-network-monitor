# 🔧 Setup Guide — Windows CMD Edition

> All commands use Windows CMD syntax. Line continuation uses `^` (caret).
> **Never use backslash (`\`) for line continuation in CMD.**
> Always ensure there is NO space after the `^` character.

---

## Prerequisites

- AWS account (free at [aws.amazon.com](https://aws.amazon.com))
- AWS CLI installed and configured (`aws configure`)
- Python 3.x installed
- `pip install requests` for the test script

---

## Step 1 — IAM Setup

Create a user in IAM with `AdministratorAccess`, download the access key CSV, and configure the CLI:

```cmd
aws configure
```

Verify:
```cmd
aws sts get-caller-identity
```

Set a $5 billing alarm in **Billing → Budgets** immediately.

---

## Step 2 — S3 Buckets

```cmd
aws s3api create-bucket ^
  --bucket netmonitor-logs-YOURNAME ^
  --region eu-west-3 ^
  --create-bucket-configuration LocationConstraint=eu-west-3

aws s3api put-object --bucket netmonitor-logs-YOURNAME --key raw-logs/
aws s3api put-object --bucket netmonitor-logs-YOURNAME --key processed-logs/
```

> ⚠️ If using `us-east-1`, omit `--create-bucket-configuration`.

---

## Step 3 — DynamoDB

```cmd
aws dynamodb create-table ^
  --table-name NetworkEvents ^
  --attribute-definitions ^
    AttributeName=eventId,AttributeType=S ^
    AttributeName=timestamp,AttributeType=S ^
  --key-schema ^
    AttributeName=eventId,KeyType=HASH ^
    AttributeName=timestamp,KeyType=RANGE ^
  --billing-mode PAY_PER_REQUEST ^
  --region eu-west-3
```

---

## Step 4 — Lambda Ingest Function

```cmd
REM Create IAM role
aws iam create-role ^
  --role-name netmonitor-lambda-role ^
  --assume-role-policy-document file://trust-policy.json

REM Attach permissions
aws iam attach-role-policy ^
  --role-name netmonitor-lambda-role ^
  --policy-arn arn:aws:iam::aws:policy/AmazonDynamoDBFullAccess

aws iam attach-role-policy ^
  --role-name netmonitor-lambda-role ^
  --policy-arn arn:aws:iam::aws:policy/AmazonS3FullAccess

aws iam attach-role-policy ^
  --role-name netmonitor-lambda-role ^
  --policy-arn arn:aws:iam::aws:policy/AmazonSQSFullAccess

aws iam attach-role-policy ^
  --role-name netmonitor-lambda-role ^
  --policy-arn arn:aws:iam::aws:policy/AmazonSNSFullAccess

aws iam attach-role-policy ^
  --role-name netmonitor-lambda-role ^
  --policy-arn arn:aws:iam::aws:policy/CloudWatchFullAccess

REM Package and deploy
powershell Compress-Archive -Path lambda_function.py -DestinationPath function.zip

aws lambda create-function ^
  --function-name netmonitor-ingest ^
  --runtime python3.12 ^
  --role arn:aws:iam::YOUR_ACCOUNT_ID:role/netmonitor-lambda-role ^
  --handler lambda_function.lambda_handler ^
  --zip-file fileb://function.zip ^
  --region eu-west-3
```

> Replace `YOUR_ACCOUNT_ID` with your 12-digit account ID:
> `aws sts get-caller-identity --query Account --output text`

---

## Step 5 — API Gateway

```cmd
aws apigateway create-rest-api ^
  --name netmonitor-api ^
  --region eu-west-3
```

Then in the **AWS Console**:
1. Create resource: `/events`
2. Create **POST** method → Lambda: `netmonitor-ingest` → Enable Lambda Proxy
3. Create **GET** method → Lambda: `netmonitor-ingest` → Enable Lambda Proxy
4. Enable **CORS** on both methods
5. Actions → **Deploy API** → New stage: `prod`

---

## Step 6 — SQS Queue

```cmd
aws sqs create-queue ^
  --queue-name netmonitor-ai-queue ^
  --region eu-west-3

REM Get the queue ARN (needed for Lambda trigger)
aws sqs get-queue-attributes ^
  --queue-url https://sqs.eu-west-3.amazonaws.com/YOUR_ACCOUNT_ID/netmonitor-ai-queue ^
  --attribute-names QueueArn ^
  --region eu-west-3
```

Update `QUEUE_URL` in `lambda_function.py` with your actual queue URL, then redeploy:

```cmd
del function.zip
powershell Compress-Archive -Path lambda_function.py -DestinationPath function.zip
aws lambda update-function-code ^
  --function-name netmonitor-ingest ^
  --zip-file fileb://function.zip ^
  --region eu-west-3
```

---

## Step 7 — SNS + AI Lambda

```cmd
REM Create SNS topic
aws sns create-topic ^
  --name netmonitor-alerts ^
  --region eu-west-3

REM Subscribe your email
aws sns subscribe ^
  --topic-arn arn:aws:sns:eu-west-3:YOUR_ACCOUNT_ID:netmonitor-alerts ^
  --protocol email ^
  --notification-endpoint your@email.com ^
  --region eu-west-3
```

> ✅ Check your inbox and **confirm the subscription** by clicking the link AWS sends.

```cmd
REM Update SNS_ARN in ai_lambda.py, then deploy
powershell Compress-Archive -Path ai_lambda.py -DestinationPath ai_function.zip

aws lambda create-function ^
  --function-name netmonitor-ai-analyzer ^
  --runtime python3.12 ^
  --role arn:aws:iam::YOUR_ACCOUNT_ID:role/netmonitor-lambda-role ^
  --handler ai_lambda.lambda_handler ^
  --zip-file fileb://ai_function.zip ^
  --region eu-west-3

REM Connect SQS trigger
aws lambda create-event-source-mapping ^
  --function-name netmonitor-ai-analyzer ^
  --event-source-arn arn:aws:sqs:eu-west-3:YOUR_ACCOUNT_ID:netmonitor-ai-queue ^
  --batch-size 10 ^
  --region eu-west-3
```

---

## Step 8 — CloudWatch Alarm

```cmd
aws cloudwatch put-metric-alarm ^
  --alarm-name high-risk-events ^
  --metric-name HighRiskEvents ^
  --namespace NetMonitor ^
  --statistic Sum ^
  --period 300 ^
  --threshold 10 ^
  --comparison-operator GreaterThanThreshold ^
  --evaluation-periods 1 ^
  --alarm-actions arn:aws:sns:eu-west-3:YOUR_ACCOUNT_ID:netmonitor-alerts ^
  --region eu-west-3
```

---

## Step 9 — Dashboard (S3 + CloudFront)

```cmd
REM Disable Block Public Access in S3 Console first, then:
aws s3api put-bucket-policy ^
  --bucket netmonitor-logs-YOURNAME ^
  --policy "{\"Version\":\"2012-10-17\",\"Statement\":[{\"Sid\":\"PublicRead\",\"Effect\":\"Allow\",\"Principal\":\"*\",\"Action\":\"s3:GetObject\",\"Resource\":\"arn:aws:s3:::netmonitor-logs-YOURNAME/*\"}]}"

aws s3 website s3://netmonitor-logs-YOURNAME ^
  --index-document index.html ^
  --region eu-west-3

aws s3 cp index.html s3://netmonitor-logs-YOURNAME/ --region eu-west-3
```

Dashboard URL:
```
http://netmonitor-logs-YOURNAME.s3-website.eu-west-3.amazonaws.com
```

---

## Step 10 — Test

```cmd
pip install requests
python test_traffic.py
```

Watch events appear on the dashboard. Ports `22`, `3389`, and `4444` trigger HIGH risk alerts to your email.
