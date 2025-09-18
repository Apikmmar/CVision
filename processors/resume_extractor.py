import json
import boto3
import os
from datetime import datetime
import uuid
import io

# Initialize AWS clients
s3_client = boto3.client('s3', region_name='ap-southeast-1')
dynamodb = boto3.resource('dynamodb', region_name='ap-southeast-1')
bedrock_client = boto3.client('bedrock-runtime', region_name='ap-southeast-1')

def extract_pdf_text(file_content):
    try:
        import PyPDF2
        pdf_reader = PyPDF2.PdfReader(io.BytesIO(file_content))
        text = ""
        for page in pdf_reader.pages:
            text += page.extract_text() + "\n"
        return text
    except Exception as e:
        return f"Error extracting PDF text: {str(e)}"

def extract_word_text(file_content):
    try:
        import docx
        doc = docx.Document(io.BytesIO(file_content))
        text = ""
        for paragraph in doc.paragraphs:
            text += paragraph.text + "\n"
        return text
    except Exception as e:
        return f"Error extracting Word text: {str(e)}"

def extract_resume_data_with_bedrock(resume_text):
    prompt = f"""
    You are an information extraction system. 
    Your task is to extract structured information from the provided resume text. 
    Follow these rules strictly:

    1. Output must be ONLY valid JSON.
    2. Do not include explanations, comments, or extra text.
    3. If a field is missing in the resume, set it to null (for strings) or [] (for lists).
    4. Dates should be returned exactly as written in the resume (do not normalize).
    5. Descriptions must be concise but preserve key details.

    JSON schema to follow exactly:

    {{
        "name": "Full name or null",
        "email": "Email address or null",
        "phone": "Phone number or null",
        "location": "City, State/Country or null",
        "summary": "Professional summary or null",
        "skills": ["skill1", "skill2"],
        "experience": [
            {{
                "company": "Company name or null",
                "position": "Job title or null",
                "duration": "Start - End date or null",
                "description": "Job description or null"
            }}
        ],
        "education": [
            {{
                "institution": "School name or null",
                "degree": "Degree type or null",
                "graduation_year": "Year or null",
                "gpa": "GPA if mentioned or null"
            }}
        ],
        "certifications": ["cert1", "cert2"],
        "languages": ["lang1", "lang2"]
    }}

    Resume text:
    {resume_text}
    """
     
    try:
        body = {
            "anthropic_version": "bedrock-2023-05-31",
            "max_tokens": 4000,
            "messages": [{"role": "user", "content": prompt}]
        }
        
        response = bedrock_client.invoke_model(
            modelId="anthropic.claude-3-5-sonnet-20240620-v1:0",
            body=json.dumps(body)
        )
        
        response_body = json.loads(response['body'].read())
        extracted_data = json.loads(response_body['content'][0]['text'])
        
        # Extract token usage
        usage = response_body.get('usage', {})
        input_tokens = usage.get('input_tokens', 0)
        output_tokens = usage.get('output_tokens', 0)
        total_tokens = input_tokens + output_tokens
        
        return {
            'data': extracted_data,
            'token_usage': {
                'input_tokens': input_tokens,
                'output_tokens': output_tokens,
                'total_tokens': total_tokens
            }
        }
        
    except Exception as e:
        return {
            'data': {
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
            },
            'token_usage': {
                'input_tokens': 0,
                'output_tokens': 0,
                'total_tokens': 0
            }
        }

def process_resume_locally(file_content, filename, s3_bucket, dynamodb_table):
    resume_id = str(uuid.uuid4())
    received_key = f"received/{resume_id}_{filename}"
    processed_key = f"processed/{resume_id}_{filename}"
    
    try:
        # 1. Upload to received folder
        s3_client.put_object(
            Bucket=s3_bucket,
            Key=received_key,
            Body=file_content,
            ContentType='application/octet-stream'
        )
        
        # 2. Extract text based on file type
        if filename.lower().endswith('.pdf'):
            extracted_text = extract_pdf_text(file_content)
        elif filename.lower().endswith(('.doc', '.docx')):
            extracted_text = extract_word_text(file_content)
        else:
            extracted_text = file_content.decode('utf-8')
        
        # 3. Extract structured data using Bedrock
        extraction_result = extract_resume_data_with_bedrock(extracted_text)
        structured_data = extraction_result['data']
        token_usage = extraction_result['token_usage']
        
        # 4. Move file to processed folder
        s3_client.copy_object(
            Bucket=s3_bucket,
            CopySource={'Bucket': s3_bucket, 'Key': received_key},
            Key=processed_key
        )
        
        # 5. Delete from received folder
        s3_client.delete_object(Bucket=s3_bucket, Key=received_key)
        
        # 6. Store in DynamoDB
        table = dynamodb.Table(dynamodb_table)
        file_path = f"s3://{s3_bucket}/{processed_key}"
        item = {
            'resume_id': resume_id,
            'original_filename': filename,
            's3_key': processed_key,
            'file_path': file_path,
            'upload_date': datetime.now().isoformat(),
            'processing_status': 'completed',
            'input_tokens': token_usage['input_tokens'],
            'output_tokens': token_usage['output_tokens'],
            'total_tokens': token_usage['total_tokens'],
            **structured_data
        }
        
        table.put_item(Item=item)
        
        return {
            'success': True,
            'resume_id': resume_id,
            'message': 'Resume processed successfully'
        }
        
    except Exception as e:
        # Cleanup: try to delete from received folder if it exists
        try:
            s3_client.delete_object(Bucket=s3_bucket, Key=received_key)
        except:
            pass
        
        return {
            'success': False,
            'error': str(e)
        }