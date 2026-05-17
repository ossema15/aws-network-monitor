# 🛰️ AWS AI Network Monitor

> A fully serverless, AI-powered network analysis pipeline built on AWS Free Tier — 10 services, zero servers, zero dollars.

![AWS](https://img.shields.io/badge/AWS-Free%20Tier-orange?style=flat-square&logo=amazon-aws)
![Python](https://img.shields.io/badge/Python-3.12-blue?style=flat-square&logo=python)
![Serverless](https://img.shields.io/badge/Architecture-Serverless-green?style=flat-square)
![Region](https://img.shields.io/badge/Region-eu--west--3-yellow?style=flat-square)
![License](https://img.shields.io/badge/License-MIT-lightgrey?style=flat-square)

---

## 📌 Overview

This project demonstrates a production-grade, event-driven architecture that ingests simulated network traffic through a REST API, queues it for async AI analysis, detects anomalies, fires real-time alerts, and presents results on a live dashboard — all within AWS Free Tier limits.

Built entirely from **Windows CMD** using the **AWS CLI**.

---

## 🏗️ Architecture

```
                        ┌─────────────┐
  HTTP POST             │             │
  /events ────────────► │ API Gateway │
                        │             │
                        └──────┬──────┘
                               │
                               ▼
                        ┌─────────────┐       ┌────────────┐
                        │   Lambda    │──────►│  DynamoDB  │
                        │  (Ingest)   │       │ NetworkEvents│
                        └──────┬──────┘       └────────────┘
                               │
                               ▼
                        ┌─────────────┐
                        │     SQS     │
                        │  (Queue)    │
                        └──────┬──────┘
                               │
                               ▼
                        ┌─────────────┐       ┌────────────┐
                        │   Lambda    │──────►│  DynamoDB  │
                        │ (AI Analyze)│       │  (update)  │
                        └──────┬──────┘       └────────────┘
                               │
                    ┌──────────┴──────────┐
                    ▼                     ▼
             ┌──────────┐        ┌─────────────┐
             │   SNS    │        │  CloudWatch │
             │ (Alerts) │        │  (Metrics)  │
             └──────────┘        └─────────────┘
                    │
                    ▼
             📧 Email Alert

  Dashboard: S3 + CloudFront (GET /events → DynamoDB scan)
```

---

## 🛠️ AWS Services Used

| # | Service | Role |
|---|---------|------|
| 1 | **IAM** | Lambda execution role, CLI user |
| 2 | **S3** | Raw log storage + static dashboard hosting |
| 3 | **DynamoDB** | Event store — all parsed network events |
| 4 | **Lambda** | Ingest function + AI analysis function |
| 5 | **API Gateway** | Public REST endpoint (POST + GET /events) |
| 6 | **SQS** | Decouples ingest from AI analysis |
| 7 | **SNS** | Email alerts for HIGH risk events |
| 8 | **CloudWatch** | Metrics, logs, and alarms |
| 9 | **CloudFront** | CDN for global dashboard delivery |
| 10 | **Cognito** | Dashboard authentication |

---

## 📁 Repository Structure

```
aws-network-monitor/
├── README.md
├── lambda_function.py      # Ingest Lambda (POST + GET /events)
├── ai_lambda.py            # AI analysis Lambda (SQS consumer)
├── test_traffic.py         # Test script — sends 20 simulated events
├── index.html              # Live dashboard (S3-hosted)
├── trust-policy.json       # IAM trust policy for Lambda role
└── docs/
    ├── SETUP.md            # Step-by-step build guide
    ├── ARCHITECTURE.md     # Deep-dive architecture notes
    └── CLEANUP.md          # Full resource teardown guide
```

---

## ⚡ Quick Start

### Prerequisites
- AWS account (Free Tier)
- AWS CLI installed and configured
- Python 3.x + `pip install requests`
- Windows CMD (all commands use `^` for line continuation)

### 1. Clone the repo
```cmd
git clone https://github.com/YOUR_USERNAME/aws-network-monitor.git
cd aws-network-monitor
```

### 2. Follow the setup guide
See [`docs/SETUP.md`](docs/SETUP.md) for the full step-by-step build guide.

### 3. Run the test script
```cmd
python test_traffic.py
```

### 4. Open the dashboard
```
http://YOUR-BUCKET.s3-website.eu-west-3.amazonaws.com
```

---

## 🤖 AI Analysis Logic

The AI Lambda analyzes each network event for:

| Signal | Condition | Risk |
|--------|-----------|------|
| Suspicious port | 22, 23, 3389, 4444, 6667 | HIGH |
| Large transfer | > 100 KB | HIGH |
| Medium transfer | > 50 KB | MIXED sentiment |
| Normal traffic | Everything else | LOW |

Each event is updated in DynamoDB with:
- `riskLevel` — HIGH or LOW
- `sentiment` — NEGATIVE / MIXED / NEUTRAL
- `flags` — list of triggered anomaly rules
- `keyPhrases` — extracted signal descriptors

---

## 📊 Dashboard

The dashboard is a single-page HTML app hosted on S3 with a manual **FETCH EVENTS** button (no auto-refresh — keeps API Gateway calls within Free Tier).

Features:
- Live event stream table with color-coded risk badges
- Stats row: total / high / low / pending counts
- System log strip showing each API call in real time
- Sorts newest events first

---

## 🔑 Key Lessons Learned

- **IAM permissions are the silent killer** — SNS and CloudWatch permissions were missing from the Lambda role, causing silent failures with no logs
- **Region availability matters** — Amazon Comprehend is not available in `eu-west-3`; replaced with local Python-based analysis
- **SQS decoupling works** — even when the AI Lambda failed, no events were lost; they stayed in the queue
- **S3 ACLs are disabled by default** since 2023 — use bucket policies instead of `--acl public-read`
- **Always add `--region` explicitly** in every CLI command when not using `us-east-1`

---

## 💰 Cost

**$0.00** — built and tested entirely within AWS Free Tier limits.

| Service | Free Tier Limit | Used |
|---------|----------------|------|
| Lambda | 1M invocations/month | ~100 |
| DynamoDB | 25 GB + 25 RCU/WCU | < 1 MB |
| S3 | 5 GB storage | < 1 MB |
| API Gateway | 1M calls/month | ~100 |
| SQS | 1M requests/month | ~100 |
| SNS | 1M notifications/month | ~20 |

---

## 📄 License

MIT — free to use, fork, and build on.

---

## 👤 Author

**Ghuilaine** — ICT Student, Faculté des Sciences de Tunis  
Cloud & Infrastructure · AI/ML · Network Engineering

[![LinkedIn](https://img.shields.io/badge/LinkedIn-Connect-blue?style=flat-square&logo=linkedin)](https://linkedin.com/in/YOUR_PROFILE)
[![GitHub](https://img.shields.io/badge/GitHub-Follow-black?style=flat-square&logo=github)](https://github.com/YOUR_USERNAME)
