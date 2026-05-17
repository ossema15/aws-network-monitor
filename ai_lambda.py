import json, boto3

dynamodb   = boto3.resource('dynamodb')
sns        = boto3.client('sns',        region_name='eu-west-3')
cloudwatch = boto3.client('cloudwatch', region_name='eu-west-3')

table            = dynamodb.Table('NetworkEvents')
SNS_ARN          = 'arn:aws:sns:eu-west-3:YOUR_ACCOUNT_ID:netmonitor-alerts'
SUSPICIOUS_PORTS = {22, 23, 3389, 4444, 6667}


def analyze_event(record):
    """
    Analyze a network event for anomalies.
    Returns a dict with riskLevel, sentiment, flags, and keyPhrases.

    Note: Originally designed to use Amazon Comprehend for NLP sentiment analysis.
    Replaced with local Python logic due to Comprehend unavailability in eu-west-3.
    The same risk classification and flag logic is preserved.
    """
    flags = []
    port = int(record.get('port', 0))
    byt  = int(record.get('bytes', 0))

    if port in SUSPICIOUS_PORTS:
        flags.append(f'Suspicious port: {port}')
    if byt > 100000:
        flags.append(f'Large transfer: {byt} bytes')

    # Sentiment classification (local — no external API needed)
    if flags:
        sentiment = 'NEGATIVE'
    elif byt > 50000:
        sentiment = 'MIXED'
    else:
        sentiment = 'NEUTRAL'

    # Key phrase extraction
    key_phrases = []
    if port in SUSPICIOUS_PORTS:
        key_phrases.append(f'port {port}')
    if byt > 100000:
        key_phrases.append('large data transfer')
    key_phrases.append(record.get('protocol', 'unknown'))

    return {
        'flags':      flags,
        'sentiment':  sentiment,
        'keyPhrases': key_phrases,
        'riskLevel':  'HIGH' if flags else 'LOW'
    }


def lambda_handler(event, context):
    for msg in event['Records']:
        record   = json.loads(msg['body'])
        analysis = analyze_event(record)

        # Update DynamoDB with analysis result
        table.update_item(
            Key={
                'eventId':   record['eventId'],
                'timestamp': record['timestamp']
            },
            UpdateExpression='SET #s = :s, analysis = :a',
            ExpressionAttributeNames={'#s': 'status'},
            ExpressionAttributeValues={
                ':s': 'analyzed',
                ':a': json.dumps(analysis)
            }
        )

        # Alert via SNS and push CloudWatch metric for HIGH risk events
        if analysis['riskLevel'] == 'HIGH':
            sns.publish(
                TopicArn=SNS_ARN,
                Subject='⚠ Network Alert — High Risk Event Detected',
                Message=json.dumps(record, indent=2)
            )
            cloudwatch.put_metric_data(
                Namespace='NetMonitor',
                MetricData=[{
                    'MetricName': 'HighRiskEvents',
                    'Value': 1,
                    'Unit': 'Count'
                }]
            )

    return {'statusCode': 200}
