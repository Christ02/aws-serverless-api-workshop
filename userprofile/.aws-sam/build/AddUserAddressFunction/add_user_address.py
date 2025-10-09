import json
import os
import boto3
import uuid

table_name = os.getenv('TABLE_NAME')
dynamodb = boto3.resource('dynamodb')

def lambda_handler(event, context):
    try:
        detail = event['detail']
        user_id = detail['userId']
        
        address_data = {
            'user_id': user_id,
            'address_id': str(uuid.uuid4()),
            'line1': detail.get('line1'),
            'line2': detail.get('line2', ''),
            'city': detail.get('city'),
            'stateProvince': detail.get('stateProvince'),
            'postal': detail.get('postal')
        }
        
        table = dynamodb.Table(table_name)
        table.put_item(Item=address_data)
        
        return {'statusCode': 200}
    except Exception as e:
        print(f"Error: {str(e)}")
        raise e