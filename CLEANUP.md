# 🧹 Resource Cleanup Guide

Run these commands in order to fully remove all AWS resources created by this project.

> ⚠️ **Delete resources BEFORE deleting the IAM user.** Deleting the user first removes your CLI access.

---

## 1. Lambda Functions

```cmd
aws lambda delete-function --function-name netmonitor-ingest --region eu-west-3
aws lambda delete-function --function-name netmonitor-ai-analyzer --region eu-west-3
```

---

## 2. SQS Queue

```cmd
aws sqs delete-queue ^
  --queue-url https://sqs.eu-west-3.amazonaws.com/YOUR_ACCOUNT_ID/netmonitor-ai-queue ^
  --region eu-west-3
```

---

## 3. SNS Topic

```cmd
aws sns delete-topic ^
  --topic-arn arn:aws:sns:eu-west-3:YOUR_ACCOUNT_ID:netmonitor-alerts ^
  --region eu-west-3
```

---

## 4. DynamoDB Table

```cmd
aws dynamodb delete-table --table-name NetworkEvents --region eu-west-3
```

---

## 5. S3 Bucket

```cmd
REM Empty the bucket first
aws s3 rm s3://netmonitor-logs-YOURNAME --recursive

REM Then delete it
aws s3api delete-bucket --bucket netmonitor-logs-YOURNAME --region eu-west-3
```

---

## 6. CloudWatch Alarm

```cmd
aws cloudwatch delete-alarms --alarm-names high-risk-events --region eu-west-3
```

---

## 7. IAM Role

```cmd
aws iam detach-role-policy --role-name netmonitor-lambda-role --policy-arn arn:aws:iam::aws:policy/AmazonDynamoDBFullAccess
aws iam detach-role-policy --role-name netmonitor-lambda-role --policy-arn arn:aws:iam::aws:policy/AmazonS3FullAccess
aws iam detach-role-policy --role-name netmonitor-lambda-role --policy-arn arn:aws:iam::aws:policy/AmazonSQSFullAccess
aws iam detach-role-policy --role-name netmonitor-lambda-role --policy-arn arn:aws:iam::aws:policy/AmazonSNSFullAccess
aws iam detach-role-policy --role-name netmonitor-lambda-role --policy-arn arn:aws:iam::aws:policy/CloudWatchFullAccess
aws iam delete-role --role-name netmonitor-lambda-role
```

---

## 8. API Gateway — Console only

1. Go to **API Gateway Console**
2. Select `netmonitor-api`
3. Actions → **Delete**

---

## 9. IAM User — Console only

1. Go to **IAM → Users**
2. Select your user (e.g. `netmonitor-dev`)
3. Click **Delete**

---

## Verify

After cleanup, go to **Billing → Cost Explorer** and confirm no unexpected charges are accumulating. Check that no resources remain under Lambda, DynamoDB, S3, SQS, SNS, or API Gateway in `eu-west-3`.
