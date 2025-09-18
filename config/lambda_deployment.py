import os
import zipfile
import boto3
import json
from botocore.exceptions import ClientError

def create_lambda_deployment_package():
    """Create deployment package for Lambda function"""
    
    # Create deployment directory
    deployment_dir = 'lambda_deployment'
    if not os.path.exists(deployment_dir):
        os.makedirs(deployment_dir)
    
    # Copy Lambda function code
    lambda_code = """
import json
import boto3
import os
from datetime import datetime
import uuid
import base64

# Initialize AWS clients
s3_client = boto3.client('s3')
dynamodb = boto3.resource('dynamodb')
bedrock_client = boto3.client('bedrock-runtime', region_name='us-east-1')

DYNAMODB_TABLE = os.environ['DYNAMODB_TABLE']
table = dynamodb.Table(DYNAMODB_TABLE)

def lambda_handler(event, context):
    try:
        bucket = event['bucket']
        key = event['key']
        file_id = event['file_id']
        original_filename = event['original_filename']
        
        # Download file from S3
        response = s3_client.get_object(Bucket=bucket, Key=key)
        file_content = response['Body'].read()
        
        # Extract text based on file type
        if original_filename.lower().endswith('.pdf'):
            extracted_text = extract_pdf_text(file_content)
        elif original_filename.lower().endswith(('.doc', '.docx')):
            extracted_text = extract_word_text(file_content)
        else:
            extracted_text = file_content.decode('utf-8')
        
        # Use Bedrock to extract structured data
        structured_data = extract_resume_data_with_bedrock(extracted_text)
        
        # Store in DynamoDB
        item = {
            'file_id': file_id,
            'original_filename': original_filename,
            's3_key': key,
            'upload_date': datetime.now().isoformat(),
            'processing_status': 'completed',
            **structured_data
        }
        
        table.put_item(Item=item)
        
        # Move file to processed folder
        new_key = key.replace('received/', 'processed/')
        s3_client.copy_object(
            Bucket=bucket,
            CopySource={'Bucket': bucket, 'Key': key},
            Key=new_key
        )
        s3_client.delete_object(Bucket=bucket, Key=key)
        
        # Update DynamoDB with new S3 key
        table.update_item(
            Key={'file_id': file_id},
            UpdateExpression='SET s3_key = :new_key',
            ExpressionAttributeValues={':new_key': new_key}
        )
        
        return {
            'statusCode': 200,
            'body': json.dumps({
                'message': 'Resume processed successfully',
                'file_id': file_id
            })
        }
        
    except Exception as e:
        # Update status to failed
        try:
            table.update_item(
                Key={'file_id': file_id},
                UpdateExpression='SET processing_status = :status, error_message = :error',
                ExpressionAttributeValues={
                    ':status': 'failed',
                    ':error': str(e)
                }
            )
        except:
            pass
        
        return {
            'statusCode': 500,
            'body': json.dumps({
                'error': str(e)
            })
        }

def extract_pdf_text(file_content):
    try:
        import PyPDF2
        import io
        
        pdf_reader = PyPDF2.PdfReader(io.BytesIO(file_content))
        text = ""
        for page in pdf_reader.pages:
            text += page.extract_text() + "\\n"
        return text
    except Exception as e:
        return f"Error extracting PDF text: {str(e)}"

def extract_word_text(file_content):
    try:
        import docx
        import io
        
        doc = docx.Document(io.BytesIO(file_content))
        text = ""
        for paragraph in doc.paragraphs:
            text += paragraph.text + "\\n"
        return text
    except Exception as e:
        return f"Error extracting Word text: {str(e)}"

def extract_resume_data_with_bedrock(resume_text):
    prompt = f'''
    Please analyze the following resume text and extract structured information in JSON format. 
    Return ONLY valid JSON with the following structure:

    {{
        "name": "Full name of the candidate",
        "email": "Email address",
        "phone": "Phone number",
        "location": "City, State/Country",
        "summary": "Professional summary or objective",
        "skills": ["skill1", "skill2", "skill3"],
        "experience": [
            {{
                "company": "Company name",
                "position": "Job title",
                "duration": "Start date - End date",
                "description": "Job description"
            }}
        ],
        "education": [
            {{
                "institution": "School/University name",
                "degree": "Degree type and field",
                "graduation_year": "Year",
                "gpa": "GPA if mentioned"
            }}
        ],
        "certifications": ["certification1", "certification2"],
        "languages": ["language1", "language2"]
    }}

    Resume text:
    {resume_text}
    '''
    
    try:
        body = {
            "anthropic_version": "bedrock-2023-05-31",
            "max_tokens": 4000,
            "messages": [
                {
                    "role": "user",
                    "content": prompt
                }
            ]
        }
        
        response = bedrock_client.invoke_model(
            modelId="anthropic.claude-3-5-sonnet-20241022-v2:0",
            body=json.dumps(body)
        )
        
        response_body = json.loads(response['body'].read())
        extracted_data = json.loads(response_body['content'][0]['text'])
        
        return extracted_data
        
    except Exception as e:
        return {
            "name": "Error extracting data",
            "email": "",
            "phone": "",
            "location": "",
            "summary": f"Error: {str(e)}",
            "skills": [],
            "experience": [],
            "education": [],
            "certifications": [],
            "languages": []
        }
"""
    
    # Write lambda function
    with open(f'{deployment_dir}/lambda_function.py', 'w') as f:
        f.write(lambda_code)
    
    # Create zip file
    zip_filename = 'cvision-lambda-deployment.zip'
    with zipfile.ZipFile(zip_filename, 'w', zipfile.ZIP_DEFLATED) as zipf:
        zipf.write(f'{deployment_dir}/lambda_function.py', 'lambda_function.py')
    
    print(f"[SUCCESS] Lambda deployment package created: {zip_filename}")
    return zip_filename

def deploy_lambda_function(function_name='cvision-resume-extractor', region='us-east-1'):
    """Deploy Lambda function to AWS"""
    
    try:
        # Create deployment package
        zip_filename = create_lambda_deployment_package()
        
        lambda_client = boto3.client('lambda', region_name=region)
        iam_client = boto3.client('iam', region_name=region)
        
        # Get role ARN
        role_name = f"{function_name}-role"
        role_response = iam_client.get_role(RoleName=role_name)
        role_arn = role_response['Role']['Arn']
        
        # Read zip file
        with open(zip_filename, 'rb') as f:
            zip_content = f.read()
        
        try:
            # Try to create function
            response = lambda_client.create_function(
                FunctionName=function_name,
                Runtime='python3.9',
                Role=role_arn,
                Handler='lambda_function.lambda_handler',
                Code={'ZipFile': zip_content},
                Description='CVision Resume Extractor Function',
                Timeout=300,
                MemorySize=512,
                Environment={
                    'Variables': {
                        'DYNAMODB_TABLE': 'cvision-extracted-data'
                    }
                }
            )
            print(f"[SUCCESS] Lambda function '{function_name}' created successfully")
            
        except ClientError as e:
            if e.response['Error']['Code'] == 'ResourceConflictException':
                # Function exists, update it
                lambda_client.update_function_code(
                    FunctionName=function_name,
                    ZipFile=zip_content
                )
                print(f"[SUCCESS] Lambda function '{function_name}' updated successfully")
            else:
                raise e
        
        # Clean up
        os.remove(zip_filename)
        
        return True
        
    except Exception as e:
        print(f"[ERROR] Error deploying Lambda function: {e}")
        return False

if __name__ == "__main__":
    print("[INFO] Deploying Lambda function...")
    success = deploy_lambda_function()
    
    if success:
        print("\n[SUCCESS] Lambda function deployed successfully!")
        print("\n[INFO] Note: You may need to install dependencies in a Lambda layer")
        print("For production, consider using AWS SAM or Serverless Framework")
    else:
        print("\n[ERROR] Lambda deployment failed. Please check the errors above.")