import json
import os
import boto3

table_name = os.getenv('TABLE_NAME')
dynamodb = boto3.resource('dynamodb')

def lambda_handler(event, context):
    try:
        for record in event['Records']:
            restaurant_id = record['body']
            message_attrs = record.get('messageAttributes', {})
            
            user_id = message_attrs.get('UserId', {}).get('stringValue')
            command_name = message_attrs.get('CommandName', {}).get('stringValue', 'AddFavorite')
            
            table = dynamodb.Table(table_name)
            
            if command_name == 'AddFavorite':
                table.put_item(
                    Item={
                        'user_id': user_id,
                        'restaurant_id': restaurant_id
                    }
                )
            elif command_name == 'DeleteFavorite':
                table.delete_item(
                    Key={
                        'user_id': user_id,
                        'restaurant_id': restaurant_id
                    }
                )
        
        return {'statusCode': 200}
    except Exception as e:
        print(f"Error: {str(e)}")
        raise e