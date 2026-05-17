import json, boto3, uuid
from datetime import datetime

dynamodb = boto3.resource('dynamodb')
sqs = boto3.client('sqs', region_name='eu-west-3')
table = dynamodb.Table('NetworkEvents')

QUEUE_URL = 'https://sqs.eu-west-3.amazonaws.com/YOUR_ACCOUNT_ID/netmonitor-ai-queue'


def lambda_handler(event, context):
    method = event.get('httpMethod', 'POST')

    # ── GET /events ── scan DynamoDB and return all events
    if method == 'GET':
        response = table.scan()
        items = response.get('Items', [])
        return {
            'statusCode': 200,
            'headers': {
                'Access-Control-Allow-Origin': '*',
                'Content-Type': 'application/json'
            },
            'body': json.dumps(items)
        }

    # ── POST /events ── ingest new event
    body = json.loads(event['body']) if isinstance(event.get('body'), str) else event
    record = {
        'eventId':   str(uuid.uuid4()),
        'timestamp': datetime.utcnow().isoformat(),
        'sourceIp':  body.get('source_ip', 'unknown'),
        'destIp':    body.get('dest_ip', 'unknown'),
        'protocol':  body.get('protocol', 'unknown'),
        'bytes':     str(body.get('bytes', 0)),
        'port':      str(body.get('port', 0)),
        'status':    'pending_analysis'
    }
    table.put_item(Item=record)
    sqs.send_message(QueueUrl=QUEUE_URL, MessageBody=json.dumps(record))

    return {
        'statusCode': 200,
        'headers': {'Access-Control-Allow-Origin': '*'},
        'body': json.dumps({'message': 'Event recorded', 'eventId': record['eventId']})
    }
