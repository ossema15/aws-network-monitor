# 🏗️ Architecture Deep-Dive

## Data Flow

### Stage 1 — Ingest
A client sends a `POST /events` HTTP request to **API Gateway** with a JSON payload containing network metadata (source IP, destination IP, protocol, port, bytes transferred). API Gateway proxies the request to the **netmonitor-ingest** Lambda.

### Stage 2 — Store Raw
The ingest Lambda parses the payload, generates a UUID (`eventId`), and writes a structured record to **DynamoDB** (`NetworkEvents` table) with `status: pending_analysis`.

### Stage 3 — Queue
The same Lambda sends the record as a message to the **SQS queue** (`netmonitor-ai-queue`). This decouples ingestion from analysis — if the AI Lambda is slow or fails, no events are lost.

### Stage 4 — Analyse
The **netmonitor-ai-analyzer** Lambda is triggered by SQS (batch size: 10). For each message it runs `analyze_event()`:
- Checks port against `SUSPICIOUS_PORTS = {22, 23, 3389, 4444, 6667}`
- Checks bytes against 100 KB threshold
- Assigns `riskLevel: HIGH` or `LOW`
- Assigns `sentiment: NEGATIVE / MIXED / NEUTRAL`
- Extracts `keyPhrases` and `flags`

It then updates the DynamoDB record with the analysis result (`status: analyzed`).

### Stage 5 — Alert
If `riskLevel == HIGH`, the Lambda:
1. Publishes an SNS notification → email alert to subscriber
2. Pushes a `HighRiskEvents` custom metric to **CloudWatch**

### Stage 6 — Observe
CloudWatch collects Lambda logs automatically. A CloudWatch alarm fires if `HighRiskEvents > 10` in a 5-minute window, sending another SNS alert.

### Stage 7 — Dashboard
The static dashboard (`index.html`) is hosted on **S3** and distributed globally via **CloudFront**. It calls `GET /events` on API Gateway, which triggers the ingest Lambda's GET branch — scanning DynamoDB and returning all events as JSON.

---

## Design Decisions

### Why SQS between the two Lambdas?
Decoupling. If the AI Lambda fails, crashes, or is throttled, messages stay safely in the queue and are retried automatically. Without SQS, a direct Lambda-to-Lambda call would drop events on failure.

### Why local analysis instead of Amazon Comprehend?
Amazon Comprehend is not available in `eu-west-3` (Paris) without a subscription. The local Python implementation preserves the same analytical structure — risk classification, sentiment, key phrases — without any external API dependency or cost.

### Why manual refresh on the dashboard?
Auto-refresh (e.g. every 5 seconds) would burn through API Gateway's free tier quickly at scale. A manual button gives full control over API calls during demos and testing.

### Why PAY_PER_REQUEST on DynamoDB?
No provisioned capacity to manage. Scales automatically and costs nothing within Free Tier limits (25 RCU/WCU free forever).

---

## IAM Role Permissions

The `netmonitor-lambda-role` requires:

| Policy | Why |
|--------|-----|
| `AmazonDynamoDBFullAccess` | Read/write NetworkEvents table |
| `AmazonS3FullAccess` | Store raw logs |
| `AmazonSQSFullAccess` | Send and receive SQS messages |
| `AmazonSNSFullAccess` | Publish HIGH risk alerts |
| `CloudWatchFullAccess` | Push custom metrics and write logs |

> ⚠️ For production, replace FullAccess policies with least-privilege custom policies scoped to specific resources.

---

## Free Tier Limits

| Service | Monthly Free Limit | Typical Usage This Project |
|---------|-------------------|---------------------------|
| Lambda | 1M invocations | ~200 |
| DynamoDB | 25 GB + 25 RCU/WCU | < 1 MB |
| S3 | 5 GB storage | < 1 MB |
| API Gateway | 1M API calls | ~200 |
| SQS | 1M requests | ~200 |
| SNS | 1M notifications | ~20 |
| CloudWatch | 10 custom metrics | 1 |
