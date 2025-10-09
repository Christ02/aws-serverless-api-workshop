import json
import os
import boto3
from boto3.dynamodb.conditions import Key

# Globals
table_name = os.getenv('TABLE_NAME')
dynamodb = boto3.resource('dynamodb')

def lambda_handler(event, context):
    """List user favorites handler"""
    try:
        # Extract user ID from JWT token
        user_id = event['requestContext']['authorizer']['claims']['sub']
        
        # Query favorites for user
        table = dynamodb.Table(table_name)
        response = table.query(
            KeyConditionExpression=Key('user_id').eq(user_id)
        )
        
        favorites = response.get('Items', [])
        
        return {
            'statusCode': 200,
            'headers': {
                'Content-Type': 'application/json',
                'Access-Control-Allow-Origin': '*'
            },
            'body': json.dumps({'favorites': favorites})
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