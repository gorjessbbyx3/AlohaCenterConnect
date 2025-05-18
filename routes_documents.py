"""
Document Management Routes for Aloha Light Center

This module provides routes for document management, including:
- Folder creation and management
- File uploads and downloads
- File organization
- Document viewing and sharing
"""

import os
import uuid
from datetime import datetime
from flask import Blueprint, render_template, request, redirect, url_for, flash, send_from_directory, jsonify
from flask_login import login_required, current_user
from werkzeug.utils import secure_filename
from models import db, Document, DocumentFolder
from app import app

documents_bp = Blueprint('documents', __name__)

# Configuration
UPLOAD_FOLDER = 'static/uploads/documents'
ALLOWED_EXTENSIONS = {'pdf', 'doc', 'docx', 'xls', 'xlsx', 'txt', 'rtf', 'png', 'jpg', 'jpeg', 'gif'}

# System folders
SYSTEM_FOLDERS = {
    'intake_forms': 'Intake Forms',
    'client_materials': 'Client Materials',
    'templates': 'Templates'
}

def allowed_file(filename):
    """Check if file extension is allowed"""
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def get_file_size_display(size_in_bytes):
    """Convert file size in bytes to human readable format"""
    if size_in_bytes < 1024:
        return f"{size_in_bytes} B"
    elif size_in_bytes < 1024 * 1024:
        return f"{size_in_bytes / 1024:.1f} KB"
    elif size_in_bytes < 1024 * 1024 * 1024:
        return f"{size_in_bytes / (1024 * 1024):.1f} MB"
    else:
        return f"{size_in_bytes / (1024 * 1024 * 1024):.1f} GB"

@documents_bp.route('/')
@login_required
def index():
    """Redirect to document list"""
    return redirect(url_for('documents.document_list'))

@documents_bp.route('/list')
@login_required
def document_list():
    """Display document management page with folders and files"""
    folder_id = request.args.get('folder_id')
    folder_type = request.args.get('folder_type')
    
    # Get all folders for dropdown menus
    all_folders = DocumentFolder.query.all()
    
    if folder_id:
        # Show documents in a specific user folder
        current_folder = DocumentFolder.query.get_or_404(folder_id)
        files = Document.query.filter_by(folder_id=folder_id).all()
        
        # Build folder path for breadcrumbs
        folder_path = []
        parent = current_folder
        while parent:
            folder_path.insert(0, parent)
            parent = parent.parent
            
        folders = []
    
    elif folder_type:
        # Show documents in a system folder
        if folder_type not in SYSTEM_FOLDERS:
            flash('Invalid folder type', 'danger')
            return redirect(url_for('documents.document_list'))
            
        files = Document.query.filter_by(folder_type=folder_type).all()
        current_folder = {"name": SYSTEM_FOLDERS[folder_type], "id": None, "type": folder_type}
        folder_path = [current_folder]
        folders = []
    
    else:
        # Show root level - all folders and recent files
        current_folder = None
        folder_path = []
        
        # Get user created folders at root level
        folders = DocumentFolder.query.filter_by(parent_id=None).all()
        
        # Get recent files across all folders
        files = Document.query.order_by(Document.created_at.desc()).limit(10).all()
    
    # Format file data for display
    formatted_files = []
    for file in files:
        file_info = {
            'id': file.id,
            'name': file.name,
            'type': file.file_extension,
            'size': get_file_size_display(file.file_size),
            'uploaded_at': file.created_at
        }
        formatted_files.append(file_info)
    
    return render_template(
        'documents.html',
        current_folder=current_folder,
        folder_path=folder_path,
        folders=folders,
        files=formatted_files,
        all_folders=all_folders
    )

@documents_bp.route('/upload', methods=['POST'])
@login_required
def upload_file():
    """Handle file uploads to folders"""
    if 'file' not in request.files:
        flash('No file part', 'danger')
        return redirect(request.referrer or url_for('documents.document_list'))
    
    file = request.files['file']
    
    if file.filename == '':
        flash('No file selected', 'danger')
        return redirect(request.referrer or url_for('documents.document_list'))
    
    if file and allowed_file(file.filename):
        # Secure the filename and create unique filename
        filename = secure_filename(file.filename) if file.filename else "unknown_file"
        file_extension = filename.rsplit('.', 1)[1].lower() if '.' in filename else ""
        unique_filename = f"{uuid.uuid4().hex}.{file_extension}"
        
        # Get destination folder
        folder_id = request.form.get('folder_id')
        folder_type = None
        
        # Check if it's a system folder
        if folder_id in SYSTEM_FOLDERS:
            folder_type = folder_id
            folder_id = None
            
            # Create folder path if needed
            folder_path = os.path.join(UPLOAD_FOLDER, folder_type)
            if not os.path.exists(folder_path):
                os.makedirs(folder_path)
                
            file_path = os.path.join(folder_path, unique_filename)
        else:
            # Use the main upload directory if no folder specified
            if not os.path.exists(UPLOAD_FOLDER):
                os.makedirs(UPLOAD_FOLDER)
                
            file_path = os.path.join(UPLOAD_FOLDER, unique_filename)
        
        # Save the file
        file.save(file_path)
        
        # Create database record
        new_file = Document()
        new_file.name = filename
        new_file.file_path = file_path
        new_file.file_extension = file_extension
        new_file.file_size = os.path.getsize(file_path)
        if folder_id and folder_id.isdigit():
            new_file.folder_id = int(folder_id)
        new_file.folder_type = folder_type
        new_file.description = request.form.get('description', '')
        new_file.created_by_id = current_user.id
        
        db.session.add(new_file)
        db.session.commit()
        
        flash('File uploaded successfully', 'success')
        
        # Redirect to appropriate folder
        if folder_id and folder_id.isdigit():
            return redirect(url_for('documents.document_list', folder_id=folder_id))
        elif folder_type:
            return redirect(url_for('documents.document_list', folder_type=folder_type))
        else:
            return redirect(url_for('documents.document_list'))
    
    flash('File type not allowed', 'danger')
    return redirect(request.referrer or url_for('documents.document_list'))

@documents_bp.route('/folder/create', methods=['POST'])
@login_required
def create_folder():
    """Create a new document folder"""
    folder_name = request.form.get('name')
    parent_id = request.form.get('parent_id')
    
    if not folder_name:
        flash('Folder name is required', 'danger')
        return redirect(request.referrer or url_for('documents.document_list'))
    
    new_folder = DocumentFolder()
    new_folder.name = folder_name
    if parent_id:
        new_folder.parent_id = parent_id
    new_folder.created_by_id = current_user.id
    
    db.session.add(new_folder)
    db.session.commit()
    
    flash('Folder created successfully', 'success')
    
    # Redirect to the parent folder or root if no parent
    if parent_id:
        return redirect(url_for('documents.document_list', folder_id=parent_id))
    else:
        return redirect(url_for('documents.document_list'))

@documents_bp.route('/file/view/<int:file_id>')
@login_required
def view_file(file_id):
    """View or download a document file"""
    file = Document.query.get_or_404(file_id)
    
    # Check if user has permission to view this file
    if file.created_by_id != current_user.id and current_user.role != 'admin':
        flash('You do not have permission to view this file', 'danger')
        return redirect(url_for('documents.document_list'))
    
    directory = os.path.dirname(file.file_path)
    filename = os.path.basename(file.file_path)
    
    return send_from_directory(directory, filename, as_attachment=False)

@documents_bp.route('/file/rename', methods=['POST'])
@login_required
def rename_file():
    """Rename a document file"""
    file_id = request.form.get('file_id')
    new_name = request.form.get('new_name')
    
    if not file_id or not new_name:
        flash('File ID and new name are required', 'danger')
        return redirect(request.referrer or url_for('documents.document_list'))
    
    file = Document.query.get_or_404(file_id)
    
    # Check if user has permission to modify this file
    if file.created_by_id != current_user.id and current_user.role != 'admin':
        flash('You do not have permission to rename this file', 'danger')
        return redirect(request.referrer or url_for('documents.document_list'))
    
    file.name = new_name
    db.session.commit()
    
    flash('File renamed successfully', 'success')
    return redirect(request.referrer or url_for('documents.document_list'))

@documents_bp.route('/file/delete', methods=['POST'])
@login_required
def delete_file():
    """Delete a document file"""
    file_id = request.form.get('file_id')
    
    if not file_id:
        flash('File ID is required', 'danger')
        return redirect(request.referrer or url_for('documents.document_list'))
    
    file = Document.query.get_or_404(file_id)
    
    # Check if user has permission to delete this file
    if file.created_by_id != current_user.id and current_user.role != 'admin':
        flash('You do not have permission to delete this file', 'danger')
        return redirect(request.referrer or url_for('documents.document_list'))
    
    # Delete the physical file
    if os.path.exists(file.file_path):
        os.remove(file.file_path)
    
    # Delete the database record
    db.session.delete(file)
    db.session.commit()
    
    flash('File deleted successfully', 'success')
    return redirect(request.referrer or url_for('documents.document_list'))

def register_documents_routes(app):
    """Register the documents blueprint with the Flask app"""
    app.register_blueprint(documents_bp, url_prefix='/documents')