import os
import json
import boto3
from flask import Flask, render_template, request, jsonify, redirect, url_for
from werkzeug.utils import secure_filename
from datetime import datetime
import uuid
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

app = Flask(__name__)
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max file size

# AWS Configuration
AWS_REGION = os.getenv('AWS_REGION', 'us-east-1')
S3_BUCKET = os.getenv('S3_BUCKET', 'cvision-resumes')
DYNAMODB_TABLE = os.getenv('DYNAMODB_TABLE', 'cvision-extracted-data')
LAMBDA_FUNCTION = os.getenv('LAMBDA_FUNCTION', 'cvision-resume-extractor')

# Initialize AWS clients
s3_client = boto3.client('s3', region_name=AWS_REGION)
dynamodb = boto3.resource('dynamodb', region_name=AWS_REGION)
lambda_client = boto3.client('lambda', region_name=AWS_REGION)
table = dynamodb.Table(DYNAMODB_TABLE)

ALLOWED_EXTENSIONS = {'pdf', 'doc', 'docx', 'txt'}

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/upload', methods=['POST'])
def upload_resume():
    if 'resume' not in request.files:
        return jsonify({'error': 'No file selected'}), 400
    
    file = request.files['resume']
    if file.filename == '':
        return jsonify({'error': 'No file selected'}), 400
    
    if file and allowed_file(file.filename):
        filename = secure_filename(file.filename)
        file_id = str(uuid.uuid4())
        s3_key = f"received/{file_id}_{filename}"
        
        try:
            # Upload to S3
            s3_client.upload_fileobj(
                file,
                S3_BUCKET,
                s3_key,
                ExtraArgs={'ContentType': file.content_type}
            )
            
            # Trigger Lambda function
            payload = {
                'bucket': S3_BUCKET,
                'key': s3_key,
                'file_id': file_id,
                'original_filename': filename
            }
            
            lambda_client.invoke(
                FunctionName=LAMBDA_FUNCTION,
                InvocationType='Event',
                Payload=json.dumps(payload)
            )
            
            return jsonify({
                'message': 'Resume uploaded successfully and processing started',
                'file_id': file_id
            })
            
        except Exception as e:
            return jsonify({'error': f'Upload failed: {str(e)}'}), 500
    
    return jsonify({'error': 'Invalid file type'}), 400

@app.route('/dashboard')
def dashboard():
    try:
        response = table.scan()
        items = response.get('Items', [])
        
        # Sort by upload_date descending
        items.sort(key=lambda x: x.get('upload_date', ''), reverse=True)
        
        return render_template('dashboard.html', resumes=items)
    except Exception as e:
        return render_template('dashboard.html', resumes=[], error=str(e))

@app.route('/api/resume/<file_id>')
def get_resume_data(file_id):
    try:
        response = table.get_item(Key={'file_id': file_id})
        if 'Item' in response:
            return jsonify(response['Item'])
        else:
            return jsonify({'error': 'Resume not found'}), 404
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/resumes')
def get_all_resumes():
    try:
        response = table.scan()
        items = response.get('Items', [])
        items.sort(key=lambda x: x.get('upload_date', ''), reverse=True)
        return jsonify(items)
    except Exception as e:
        return jsonify({'error': str(e)}), 500

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)