import boto3
import json
import os
from botocore.exceptions import ClientError

def create_s3_bucket(bucket_name, region='us-east-1'):
    """Create S3 bucket for storing resumes"""
    try:
        s3_client = boto3.client('s3', region_name=region)
        
        if region == 'us-east-1':
            s3_client.create_bucket(Bucket=bucket_name)
        else:
            s3_client.create_bucket(
                Bucket=bucket_name,
                CreateBucketConfiguration={'LocationConstraint': region}
            )
        
        # Create folders
        s3_client.put_object(Bucket=bucket_name, Key='received/')
        s3_client.put_object(Bucket=bucket_name, Key='processed/')
        
        print(f"[SUCCESS] S3 bucket '{bucket_name}' created successfully")
        return True
    except ClientError as e:
        if e.response['Error']['Code'] == 'BucketAlreadyOwnedByYou':
            print(f"[SUCCESS] S3 bucket '{bucket_name}' already exists")
            return True
        else:
            print(f"[ERROR] Error creating S3 bucket: {e}")
            return False

def create_dynamodb_table(table_name, region='us-east-1'):
    """Create DynamoDB table for storing extracted data"""
    try:
        dynamodb = boto3.resource('dynamodb', region_name=region)
        
        table = dynamodb.create_table(
            TableName=table_name,
            KeySchema=[
                {
                    'AttributeName': 'file_id',
                    'KeyType': 'HASH'
                }
            ],
            AttributeDefinitions=[
                {
                    'AttributeName': 'file_id',
                    'AttributeType': 'S'
                }
            ],
            BillingMode='PAY_PER_REQUEST'
        )
        
        # Wait for table to be created
        table.wait_until_exists()
        print(f"[SUCCESS] DynamoDB table '{table_name}' created successfully")
        return True
    except ClientError as e:
        if e.response['Error']['Code'] == 'ResourceInUseException':
            print(f"[SUCCESS] DynamoDB table '{table_name}' already exists")
            return True
        else:
            print(f"[ERROR] Error creating DynamoDB table: {e}")
            return False

def create_lambda_function(function_name, region='us-east-1'):
    """Create Lambda function for resume processing"""
    try:
        lambda_client = boto3.client('lambda', region_name=region)
        iam_client = boto3.client('iam', region_name=region)
        
        # Create IAM role for Lambda
        trust_policy = {
            "Version": "2012-10-17",
            "Statement": [
                {
                    "Effect": "Allow",
                    "Principal": {
                        "Service": "lambda.amazonaws.com"
                    },
                    "Action": "sts:AssumeRole"
                }
            ]
        }
        
        role_name = f"{function_name}-role"
        
        try:
            iam_client.create_role(
                RoleName=role_name,
                AssumeRolePolicyDocument=json.dumps(trust_policy),
                Description='Role for CVision Lambda function'
            )
            
            # Attach policies
            policies = [
                'arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole',
                'arn:aws:iam::aws:policy/AmazonS3FullAccess',
                'arn:aws:iam::aws:policy/AmazonDynamoDBFullAccess',
                'arn:aws:iam::aws:policy/AmazonBedrockFullAccess'
            ]
            
            for policy in policies:
                iam_client.attach_role_policy(
                    RoleName=role_name,
                    PolicyArn=policy
                )
            
            print(f"[SUCCESS] IAM role '{role_name}' created successfully")
            
        except ClientError as e:
            if e.response['Error']['Code'] == 'EntityAlreadyExists':
                print(f"[SUCCESS] IAM role '{role_name}' already exists")
            else:
                print(f"[ERROR] Error creating IAM role: {e}")
                return False
        
        # Get role ARN
        role_response = iam_client.get_role(RoleName=role_name)
        role_arn = role_response['Role']['Arn']
        
        print(f"""
[INFO] Lambda Function Setup Instructions:

1. Create a deployment package:
   - Zip the contents of lambda_functions/ directory
   - Include all dependencies from requirements.txt

2. Create Lambda function manually in AWS Console:
   - Function name: {function_name}
   - Runtime: Python 3.9 or later
   - Role ARN: {role_arn}
   - Environment variables:
     * DYNAMODB_TABLE: cvision-db

3. Upload your deployment package

4. Set timeout to 5 minutes and memory to 512MB
        """)
        
        return True
        
    except Exception as e:
        print(f"[ERROR] Error setting up Lambda function: {e}")
        return False

def setup_aws_resources():
    """Setup all AWS resources for CVision"""
    print("[INFO] Setting up AWS resources for CVision...")
    
    bucket_name = 's3-cvision-resumes'
    table_name = 'cvision-db'
    function_name = 'cvision-resume-extractor'
    
    # Create resources
    s3_success = create_s3_bucket(bucket_name)
    dynamodb_success = create_dynamodb_table(table_name)
    lambda_success = create_lambda_function(function_name)
    
    if s3_success and dynamodb_success and lambda_success:
        print("\n[SUCCESS] All AWS resources setup completed!")
        print("\n[INFO] Next steps:")
        print("1. Copy .env.example to .env and fill in your AWS credentials")
        print("2. Deploy the Lambda function using the instructions above")
        print("3. Run the Flask application: python app.py")
    else:
        print("\n[ERROR] Some resources failed to create. Please check the errors above.")

if __name__ == "__main__":
    setup_aws_resources()