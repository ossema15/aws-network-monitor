"""
test_traffic.py — NetMonitor Test Script
Sends 20 simulated network events to the API Gateway endpoint.
Mix of normal and suspicious traffic to trigger HIGH risk detection.

Usage:
    pip install requests
    python test_traffic.py

Expected output:
    Event 1: {'message': 'Event recorded', 'eventId': 'abc123...'}
    ...
    Events with ports 22 / 3389 / 4444 will trigger SNS email alerts.
"""

import requests
import random
import time

# ── Replace with your API Gateway URL ──
API = 'https://YOUR_API_ID.execute-api.eu-west-3.amazonaws.com/prod/events'

IPS   = ['192.168.1.10', '10.0.0.5', '172.16.0.1', '203.0.113.42']
PROTOS = ['TCP', 'UDP', 'ICMP']
PORTS  = [80, 443, 22, 3389, 53, 4444, 8080]  # mix of normal + suspicious

print(f"Sending 20 events to {API}\n")

for i in range(20):
    payload = {
        'source_ip': random.choice(IPS),
        'dest_ip':   f'8.8.{random.randint(0, 255)}.{random.randint(0, 255)}',
        'protocol':  random.choice(PROTOS),
        'port':      random.choice(PORTS),
        'bytes':     random.randint(100, 150000)
    }

    try:
        r = requests.post(API, json=payload, timeout=10)
        print(f'Event {i+1:02d}: port={payload["port"]:>5} bytes={payload["bytes"]:>7} → {r.json()}')
    except Exception as e:
        print(f'Event {i+1:02d}: ERROR — {e}')

    time.sleep(1)

print('\nDone. Check your dashboard and Gmail inbox for HIGH risk alerts.')
