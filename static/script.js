// CVision JavaScript
document.addEventListener('DOMContentLoaded', function() {
    const uploadArea = document.getElementById('uploadArea');
    const fileInput = document.getElementById('resumeFile');
    const uploadForm = document.getElementById('uploadForm');
    const uploadBtn = document.getElementById('uploadBtn');
    const uploadStatus = document.getElementById('uploadStatus');

    // File input change handler
    fileInput.addEventListener('change', function(e) {
        handleFileSelect(e.target.files[0]);
    });

    // Upload area click handler
    uploadArea.addEventListener('click', function() {
        fileInput.click();
    });

    // Drag and drop handlers
    uploadArea.addEventListener('dragover', function(e) {
        e.preventDefault();
        uploadArea.classList.add('dragover');
    });

    uploadArea.addEventListener('dragleave', function(e) {
        e.preventDefault();
        uploadArea.classList.remove('dragover');
    });

    uploadArea.addEventListener('drop', function(e) {
        e.preventDefault();
        uploadArea.classList.remove('dragover');
        
        const files = e.dataTransfer.files;
        if (files.length > 0) {
            handleFileSelect(files[0]);
        }
    });

    // Form submit handler
    uploadForm.addEventListener('submit', function(e) {
        e.preventDefault();
        uploadResume();
    });

    function handleFileSelect(file) {
        if (!file) return;

        // Validate file type
        const allowedTypes = ['application/pdf', 'application/msword', 
                             'application/vnd.openxmlformats-officedocument.wordprocessingml.document', 
                             'text/plain'];
        
        if (!allowedTypes.includes(file.type)) {
            showMessage('Please select a valid file type (PDF, DOC, DOCX, TXT)', 'error');
            return;
        }

        // Validate file size (16MB)
        if (file.size > 16 * 1024 * 1024) {
            showMessage('File size must be less than 16MB', 'error');
            return;
        }

        // Update UI
        const uploadContent = uploadArea.querySelector('.upload-content');
        uploadContent.innerHTML = `
            <i class="fas fa-file-alt mb-3"></i>
            <p class="mb-0"><strong>${file.name}</strong></p>
            <small class="text-muted">${formatFileSize(file.size)}</small>
        `;

        uploadBtn.disabled = false;
        uploadBtn.innerHTML = '<i class="fas fa-upload me-2"></i>Extract Resume Data';
    }

    function uploadResume() {
        const file = fileInput.files[0];
        if (!file) {
            showMessage('Please select a file first', 'error');
            return;
        }

        const formData = new FormData();
        formData.append('resume', file);

        // Update UI to loading state
        uploadBtn.disabled = true;
        uploadBtn.innerHTML = '<i class="fas fa-spinner fa-spin me-2"></i>Processing...';
        
        showMessage('Uploading and processing your resume...', 'info');

        fetch('/upload', {
            method: 'POST',
            body: formData
        })
        .then(response => response.json())
        .then(data => {
            if (data.error) {
                throw new Error(data.error);
            }
            
            showMessage(
                `Resume uploaded successfully! Processing has started. 
                <br><small>File ID: ${data.file_id}</small>
                <br><a href="/dashboard" class="btn btn-sm btn-outline-primary mt-2">
                    <i class="fas fa-chart-bar me-1"></i>View Dashboard
                </a>`, 
                'success'
            );
            
            // Reset form
            setTimeout(() => {
                resetForm();
            }, 3000);
        })
        .catch(error => {
            showMessage(`Upload failed: ${error.message}`, 'error');
            uploadBtn.disabled = false;
            uploadBtn.innerHTML = '<i class="fas fa-upload me-2"></i>Extract Resume Data';
        });
    }

    function showMessage(message, type) {
        const alertClass = type === 'success' ? 'success-message' : 
                          type === 'error' ? 'error-message' : 'alert alert-info';
        
        uploadStatus.innerHTML = `
            <div class="${alertClass} fade-in">
                <i class="fas fa-${type === 'success' ? 'check-circle' : 
                                  type === 'error' ? 'exclamation-triangle' : 'info-circle'} me-2"></i>
                ${message}
            </div>
        `;
    }

    function resetForm() {
        fileInput.value = '';
        uploadBtn.disabled = true;
        uploadBtn.innerHTML = '<i class="fas fa-upload me-2"></i>Extract Resume Data';
        
        const uploadContent = uploadArea.querySelector('.upload-content');
        uploadContent.innerHTML = `
            <i class="fas fa-plus-circle mb-3"></i>
            <p class="mb-0">Click to select or drag & drop your resume</p>
        `;
        
        uploadStatus.innerHTML = '';
    }

    function formatFileSize(bytes) {
        if (bytes === 0) return '0 Bytes';
        
        const k = 1024;
        const sizes = ['Bytes', 'KB', 'MB', 'GB'];
        const i = Math.floor(Math.log(bytes) / Math.log(k));
        
        return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
    }
});

// Dashboard specific functions
function refreshDashboard() {
    location.reload();
}

// Auto-refresh dashboard every 30 seconds if on dashboard page
if (window.location.pathname === '/dashboard') {
    setInterval(() => {
        // Only refresh if no modal is open
        if (!document.querySelector('.modal.show')) {
            fetch('/api/resumes')
                .then(response => response.json())
                .then(data => {
                    // Update the page content without full reload
                    // This is a simplified version - you might want to implement
                    // more sophisticated real-time updates
                })
                .catch(error => {
                    console.log('Auto-refresh failed:', error);
                });
        }
    }, 30000);
}