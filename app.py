import os
import json
import boto3
from flask import Flask, render_template, request, jsonify, redirect, url_for
from werkzeug.utils import secure_filename
from datetime import datetime
import uuid
from dotenv import load_dotenv
from processors.resume_extractor import process_resume_locally

# Load environment variables
load_dotenv()

app = Flask(__name__)

@app.template_filter('format_date')
def format_date(date_string):
    if not date_string:
        return 'N/A'
    try:
        date_obj = datetime.fromisoformat(date_string.replace('Z', '+00:00'))
        return date_obj.strftime('%d-%m-%Y')
    except:
        return date_string[:10] if len(date_string) >= 10 else date_string
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max file size

# AWS Configuration
AWS_REGION = os.getenv('AWS_REGION', 'ap-southeast-1')
S3_BUCKET = os.getenv('S3_BUCKET', 'cvision-resumes')
DYNAMODB_TABLE = os.getenv('DYNAMODB_TABLE', 'cvision-extracted-data')

# Initialize AWS clients
s3_client = boto3.client('s3', region_name=AWS_REGION)
dynamodb = boto3.resource('dynamodb', region_name=AWS_REGION)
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
        
        try:
            # Read file content
            file_content = file.read()
            
            # Process resume locally
            result = process_resume_locally(
                file_content, 
                filename, 
                S3_BUCKET, 
                DYNAMODB_TABLE
            )
            
            if result['success']:
                return jsonify({
                    'message': result['message'],
                    'resume_id': result['resume_id']
                })
            else:
                return jsonify({'error': result['error']}), 500
            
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

@app.route('/api/resume/<resume_id>')
def get_resume_data(resume_id):
    try:
        response = table.get_item(Key={'resume_id': resume_id})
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