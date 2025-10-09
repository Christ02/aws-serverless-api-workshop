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
        
        update_parts = []
        expression_values = {}
        
        if 'line1' in detail:
            update_parts.append('line1 = :line1')
            expression_values[':line1'] = detail['line1']
        if 'line2' in detail:
            update_parts.append('line2 = :line2')
            expression_values[':line2'] = detail['line2']
        if 'city' in detail:
            update_parts.append('city = :city')
            expression_values[':city'] = detail['city']
        if 'stateProvince' in detail:
            update_parts.append('stateProvince = :state')
            expression_values[':state'] = detail['stateProvince']
        if 'postal' in detail:
            update_parts.append('postal = :postal')
            expression_values[':postal'] = detail['postal']
        
        table.update_item(
            Key={'user_id': user_id, 'address_id': address_id},
            UpdateExpression='SET ' + ', '.join(update_parts),
            ExpressionAttributeValues=expression_values
        )
        
        return {'statusCode': 200}
    except Exception as e:
        print(f"Error: {str(e)}")
        raise e