import json
import os
import boto3
from boto3.dynamodb.conditions import Key

# Globals
table_name = os.getenv('TABLE_NAME')
dynamodb = boto3.resource('dynamodb')

def lambda_handler(event, context):
    """List user addresses handler"""
    try:
        # Extract user ID from JWT token
        user_id = event['requestContext']['authorizer']['claims']['sub']
        
        # Query addresses for user
        table = dynamodb.Table(table_name)
        response = table.query(
            KeyConditionExpression=Key('user_id').eq(user_id)
        )
        
        addresses = response.get('Items', [])
        
        return {
            'statusCode': 200,
            'headers': {
                'Content-Type': 'application/json',
                'Access-Control-Allow-Origin': '*'
            },
            'body': json.dumps({'addresses': addresses})
        }
        
    except Exception as e:
        return {
            'statusCode': 500,
            'headers': {
                'Content-Type': 'application/json',
                'Access-Control-Allow-Origin': '*'
            },
            'body': json.dumps({'error': str(e)})
        }