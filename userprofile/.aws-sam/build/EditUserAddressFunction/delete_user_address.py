import json
import os
import boto3

table_name = os.getenv('TABLE_NAME')
dynamodb = boto3.resource('dynamodb')

def lambda_handler(event, context):
    try:
        detail = event['detail']
        user_id = detail['userId']
        address_id = detail['addressId']
        
        table = dynamodb.Table(table_name)
        table.delete_item(
            Key={'user_id': user_id, 'address_id': address_id}
        )
        
        return {'statusCode': 200}
    except Exception as e:
        print(f"Error: {str(e)}")
        raise e