# CVision - AI-Powered Resume Extractor

CVision is a sophisticated resume extraction webapp that leverages AWS services to intelligently parse and extract structured data from uploaded resumes using AWS Bedrock's Claude 3.5 Sonnet model.

## 🚀 Features

- **Intelligent Resume Parsing**: Uses AWS Bedrock Claude 3.5 Sonnet for accurate data extraction
- **Multi-format Support**: Supports PDF, DOC, DOCX, and TXT files
- **Cloud Storage**: Secure file storage in AWS S3 with organized folder structure
- **Real-time Processing**: Serverless processing using AWS Lambda
- **Beautiful Dashboard**: Modern, responsive UI to view extracted data
- **Scalable Architecture**: Built on AWS serverless technologies

## 🏗️ Architecture

```
User Upload → S3 (received/) → Lambda Function → Bedrock AI → DynamoDB → S3 (processed/)
                                     ↓
                              Flask Web App ← Dashboard View
```

## 📋 Prerequisites

- AWS Account with appropriate permissions
- Python 3.9+
- AWS CLI configured
- Basic knowledge of AWS services

## 🛠️ Installation & Setup

### 1. Clone and Setup Project

```bash
cd CVision
pip install -r requirements.txt
```

### 2. Configure Environment Variables

```bash
cp .env.example .env
# Edit .env with your AWS credentials and configuration
```

### 3. Setup AWS Resources (Manual)

Create the following AWS resources manually:
- S3 bucket with `received/` and `processed/` folders
- DynamoDB table for storing extracted data
- Lambda function using code from `lambda_functions/resume_extractor.py`
- IAM roles and policies for Lambda function

### 4. Run the Application

```bash
python app.py
```

Visit `http://localhost:5000` to access CVision.

## 🔧 Configuration

### Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `AWS_REGION` | AWS region | `us-east-1` |
| `S3_BUCKET` | S3 bucket name | `cvision-resumes` |
| `DYNAMODB_TABLE` | DynamoDB table name | `cvision-extracted-data` |
| `LAMBDA_FUNCTION` | Lambda function name | `cvision-resume-extractor` |

### AWS Permissions Required

- S3: Full access to your bucket
- DynamoDB: Full access to your table
- Lambda: Execute function permissions
- Bedrock: Access to Claude 3.5 Sonnet model
- IAM: Role management permissions

## 📊 Data Structure

### Extracted Resume Data

```json
{
  "file_id": "unique-identifier",
  "name": "John Doe",
  "email": "john.doe@email.com",
  "phone": "+1-234-567-8900",
  "location": "New York, NY",
  "summary": "Professional summary...",
  "skills": ["Python", "AWS", "Machine Learning"],
  "experience": [
    {
      "company": "Tech Corp",
      "position": "Software Engineer",
      "duration": "2020 - Present",
      "description": "Job description..."
    }
  ],
  "education": [
    {
      "institution": "University Name",
      "degree": "Bachelor of Computer Science",
      "graduation_year": "2020",
      "gpa": "3.8"
    }
  ],
  "certifications": ["AWS Certified", "PMP"],
  "languages": ["English", "Spanish"]
}
```

## 🎨 UI Features

- **Drag & Drop Upload**: Intuitive file upload interface
- **Real-time Status**: Live updates on processing status
- **Responsive Design**: Works on desktop and mobile devices
- **Data Visualization**: Clean, organized display of extracted information
- **Search & Filter**: Easy navigation through processed resumes

## 🔒 Security Features

- File type validation
- File size limits (16MB max)
- Secure AWS IAM roles and policies
- Encrypted data storage in S3 and DynamoDB

## 📈 Scalability

- **Serverless Architecture**: Automatically scales with demand
- **Pay-per-use**: Only pay for what you use
- **High Availability**: Built on AWS's reliable infrastructure
- **Global Deployment**: Can be deployed in any AWS region

## 🚀 Deployment to AWS

### Option 1: EC2 Deployment

1. Launch an EC2 instance
2. Install Python and dependencies
3. Configure security groups (port 5000)
4. Run the application with Gunicorn:

```bash
gunicorn -w 4 -b 0.0.0.0:5000 app:app
```

### Option 2: AWS Elastic Beanstalk

1. Create Elastic Beanstalk application
2. Upload your code as a ZIP file
3. Configure environment variables
4. Deploy and access via provided URL

### Option 3: AWS Lambda + API Gateway

1. Convert Flask app to Lambda-compatible format
2. Use AWS SAM or Serverless Framework
3. Deploy as serverless application

## 🧪 Testing

```bash
# Test file upload
curl -X POST -F "resume=@test_resume.pdf" http://localhost:5000/upload

# Test API endpoints
curl http://localhost:5000/api/resumes
curl http://localhost:5000/api/resume/{file_id}
```

## 📝 API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/` | GET | Main upload page |
| `/upload` | POST | Upload resume file |
| `/dashboard` | GET | View dashboard |
| `/api/resumes` | GET | Get all resumes |
| `/api/resume/{id}` | GET | Get specific resume |

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests if applicable
5. Submit a pull request

## 📄 License

This project is licensed under the MIT License - see the LICENSE file for details.

## 🆘 Troubleshooting

### Common Issues

1. **Lambda timeout**: Increase timeout in Lambda configuration
2. **Bedrock access denied**: Ensure proper IAM permissions
3. **S3 upload fails**: Check bucket permissions and CORS settings
4. **DynamoDB errors**: Verify table exists and has correct permissions

### Support

For issues and questions:
1. Check the troubleshooting section
2. Review AWS CloudWatch logs
3. Verify all environment variables are set correctly
4. Ensure AWS credentials have proper permissions

## 🔮 Future Enhancements

- [ ] Automated AWS resource setup
- [ ] Batch processing support
- [ ] Advanced search and filtering
- [ ] Export to various formats (CSV, Excel)
- [ ] Resume comparison features
- [ ] Integration with HR systems
- [ ] Multi-language support
- [ ] Advanced analytics and reporting

---

**CVision** - Transforming resume processing with AI-powered extraction! 🎯