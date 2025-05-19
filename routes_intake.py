"""
Digital Intake Forms Routes
This module provides routes for creating, managing, and submitting digital intake forms
"""
from flask import render_template, request, redirect, url_for, flash, jsonify, abort, current_app
from flask_login import current_user, login_required
from datetime import datetime, timedelta
import json
import uuid
import secrets

from app import app, db
from models_intake import (
    IntakeFormTemplate, IntakeFormSubmission, IntakeFormInvitation,
    ClientDocumentPackage, DocumentPackageInvitation, FormFieldType
)
from models import Client, User, ServiceCategory
from utils import send_email, format_datetime

# Form Template Management Routes
@app.route('/intake-forms', methods=['GET'])
@login_required
def intake_forms_home():
    """
    Main intake forms dashboard
    """
    # Get all form templates
    templates = IntakeFormTemplate.query.all()
    
    # Get recent submissions
    recent_submissions = IntakeFormSubmission.query.order_by(
        IntakeFormSubmission.submission_date.desc()
    ).limit(10).all()
    
    # Get pending invitations
    pending_invitations = IntakeFormInvitation.query.filter_by(
        is_completed=False
    ).order_by(IntakeFormInvitation.sent_date.desc()).limit(10).all()
    
    # Get document packages
    document_packages = ClientDocumentPackage.query.all()
    
    return render_template(
        'intake/home.html',
        templates=templates,
        recent_submissions=recent_submissions,
        pending_invitations=pending_invitations,
        document_packages=document_packages
    )

@app.route('/intake-forms/templates/new', methods=['GET', 'POST'])
@login_required
def create_form_template():
    """
    Create a new intake form template
    """
    if request.method == 'POST':
        try:
            # Get basic form data
            name = request.form.get('name')
            description = request.form.get('description')
            is_required = bool(request.form.get('is_required'))
            validity_days = int(request.form.get('validity_days') or 365)
            
            # Get service categories
            service_category_ids = request.form.getlist('service_categories')
            
            # Get the form structure (JSON)
            form_structure = request.form.get('form_structure')
            if not form_structure:
                flash('Form structure is required', 'danger')
                return redirect(url_for('create_form_template'))
                
            # Validate form fields JSON
            try:
                fields = json.loads(form_structure)
                # Validate field structure if needed
            except json.JSONDecodeError:
                flash('Invalid form structure JSON', 'danger')
                return redirect(url_for('create_form_template'))
            
            # Create the template
            template = IntakeFormTemplate(
                name=name,
                description=description,
                form_fields=form_structure,
                is_required=is_required,
                validity_days=validity_days,
                created_by=current_user.id
            )
            
            # Set service categories
            template.set_service_categories(service_category_ids)
            
            db.session.add(template)
            db.session.commit()
            
            flash(f'Form template "{name}" created successfully', 'success')
            return redirect(url_for('intake_forms_home'))
            
        except Exception as e:
            db.session.rollback()
            app.logger.error(f"Error creating form template: {e}")
            flash(f'Error creating form template: {str(e)}', 'danger')
            return redirect(url_for('create_form_template'))
    
    # GET request - render form
    service_categories = ServiceCategory.query.all()
    field_types = FormFieldType.get_all_types()
    
    return render_template(
        'intake/create_template.html',
        service_categories=service_categories,
        field_types=field_types
    )

@app.route('/intake-forms/templates/<int:template_id>', methods=['GET'])
@login_required
def view_form_template(template_id):
    """
    View a form template's details
    """
    template = IntakeFormTemplate.query.get_or_404(template_id)
    
    # Get related submissions
    submissions = IntakeFormSubmission.query.filter_by(
        template_id=template_id
    ).order_by(IntakeFormSubmission.submission_date.desc()).limit(20).all()
    
    # Get pending invitations
    pending_invitations = IntakeFormInvitation.query.filter_by(
        template_id=template_id,
        is_completed=False
    ).order_by(IntakeFormInvitation.sent_date.desc()).all()
    
    return render_template(
        'intake/view_template.html',
        template=template,
        submissions=submissions,
        pending_invitations=pending_invitations,
        form_fields=template.get_fields()
    )

@app.route('/intake-forms/templates/<int:template_id>/edit', methods=['GET', 'POST'])
@login_required
def edit_form_template(template_id):
    """
    Edit an existing form template
    """
    template = IntakeFormTemplate.query.get_or_404(template_id)
    
    if request.method == 'POST':
        try:
            # Get basic form data
            template.name = request.form.get('name')
            template.description = request.form.get('description')
            template.is_required = bool(request.form.get('is_required'))
            template.validity_days = int(request.form.get('validity_days') or 365)
            template.is_active = bool(request.form.get('is_active', True))
            
            # Get service categories
            service_category_ids = request.form.getlist('service_categories')
            template.set_service_categories(service_category_ids)
            
            # Get the form structure (JSON)
            form_structure = request.form.get('form_structure')
            if form_structure:
                try:
                    fields = json.loads(form_structure)
                    template.form_fields = form_structure
                except json.JSONDecodeError:
                    flash('Invalid form structure JSON', 'danger')
                    return redirect(url_for('edit_form_template', template_id=template_id))
            
            db.session.commit()
            
            flash(f'Form template "{template.name}" updated successfully', 'success')
            return redirect(url_for('view_form_template', template_id=template_id))
            
        except Exception as e:
            db.session.rollback()
            app.logger.error(f"Error updating form template: {e}")
            flash(f'Error updating form template: {str(e)}', 'danger')
            return redirect(url_for('edit_form_template', template_id=template_id))
    
    # GET request - render form
    service_categories = ServiceCategory.query.all()
    field_types = FormFieldType.get_all_types()
    
    return render_template(
        'intake/edit_template.html',
        template=template,
        service_categories=service_categories,
        field_types=field_types,
        template_categories=template.get_service_categories(),
        form_fields=template.get_fields()
    )

# Form Submission Routes
@app.route('/intake-forms/submissions', methods=['GET'])
@login_required
def list_submissions():
    """
    List all form submissions
    """
    # Get submissions with filtering options
    client_id = request.args.get('client_id')
    template_id = request.args.get('template_id')
    
    query = IntakeFormSubmission.query
    
    if client_id:
        query = query.filter_by(client_id=client_id)
    
    if template_id:
        query = query.filter_by(template_id=template_id)
    
    submissions = query.order_by(IntakeFormSubmission.submission_date.desc()).all()
    
    return render_template(
        'intake/list_submissions.html',
        submissions=submissions,
        client_id=client_id,
        template_id=template_id
    )

@app.route('/intake-forms/submissions/<int:submission_id>', methods=['GET'])
@login_required
def view_submission(submission_id):
    """
    View a specific submission
    """
    submission = IntakeFormSubmission.query.get_or_404(submission_id)
    
    # Mark as reviewed if not already
    if not submission.staff_reviewed:
        submission.staff_reviewed = True
        submission.reviewed_by = current_user.id
        submission.review_date = datetime.utcnow()
        db.session.commit()
    
    return render_template(
        'intake/view_submission.html',
        submission=submission,
        template=submission.template,
        client=submission.client,
        submission_data=submission.get_data(),
        form_fields=submission.template.get_fields()
    )

@app.route('/intake-forms/submissions/<int:submission_id>/review', methods=['POST'])
@login_required
def review_submission(submission_id):
    """
    Add review notes to a submission
    """
    submission = IntakeFormSubmission.query.get_or_404(submission_id)
    
    review_notes = request.form.get('review_notes')
    submission.review_notes = review_notes
    submission.staff_reviewed = True
    submission.reviewed_by = current_user.id
    submission.review_date = datetime.utcnow()
    
    db.session.commit()
    
    flash('Submission review saved successfully', 'success')
    return redirect(url_for('view_submission', submission_id=submission_id))

# Form Invitation Routes
@app.route('/intake-forms/invite', methods=['GET', 'POST'])
@login_required
def invite_client():
    """
    Send form invitation to a client
    """
    if request.method == 'POST':
        try:
            client_id = request.form.get('client_id')
            template_id = request.form.get('template_id')
            
            if not client_id or not template_id:
                flash('Client and form template are required', 'danger')
                return redirect(url_for('invite_client'))
            
            client = Client.query.get_or_404(client_id)
            template = IntakeFormTemplate.query.get_or_404(template_id)
            
            # Check if client has email
            if not client.email:
                flash(f'Client {client.first_name} {client.last_name} does not have an email address', 'warning')
                return redirect(url_for('invite_client'))
            
            # Generate unique token
            token = secrets.token_urlsafe(32)
            
            # Set expiry date
            expiry_days = int(request.form.get('expiry_days') or 14)
            expiry_date = datetime.utcnow() + timedelta(days=expiry_days)
            
            # Create invitation
            invitation = IntakeFormInvitation(
                client_id=client_id,
                template_id=template_id,
                expiry_date=expiry_date,
                token=token,
                sent_to_email=client.email,
                created_by=current_user.id
            )
            
            db.session.add(invitation)
            db.session.commit()
            
            # Send email invitation
            success = send_form_invitation_email(invitation.id)
            
            if success:
                flash(f'Form invitation sent to {client.first_name} {client.last_name}', 'success')
            else:
                flash(f'Invitation created but email could not be sent to {client.email}', 'warning')
                
            return redirect(url_for('intake_forms_home'))
            
        except Exception as e:
            db.session.rollback()
            app.logger.error(f"Error sending form invitation: {e}")
            flash(f'Error sending form invitation: {str(e)}', 'danger')
            return redirect(url_for('invite_client'))
    
    # GET request - render form
    clients = Client.query.order_by(Client.last_name, Client.first_name).all()
    templates = IntakeFormTemplate.query.filter_by(is_active=True).all()
    
    return render_template(
        'intake/invite_client.html',
        clients=clients,
        templates=templates
    )

@app.route('/intake-forms/invitations/<int:invitation_id>/resend', methods=['POST'])
@login_required
def resend_invitation(invitation_id):
    """
    Resend an invitation email
    """
    invitation = IntakeFormInvitation.query.get_or_404(invitation_id)
    
    # Update sent date
    invitation.sent_date = datetime.utcnow()
    db.session.commit()
    
    # Send email
    success = send_form_invitation_email(invitation.id)
    
    if success:
        flash('Invitation email resent successfully', 'success')
    else:
        flash('Failed to resend invitation email', 'danger')
    
    return redirect(url_for('intake_forms_home'))

# Public form access routes
@app.route('/f/<token>', methods=['GET', 'POST'])
def public_form(token):
    """
    Public access to a form via token
    """
    # Find the invitation
    invitation = IntakeFormInvitation.query.filter_by(token=token).first_or_404()
    
    # Check if invitation has expired
    if invitation.is_expired():
        return render_template('intake/form_expired.html', invitation=invitation)
    
    # Check if already completed
    if invitation.is_completed:
        return render_template('intake/form_completed.html', invitation=invitation)
    
    # Get the related template and client
    template = invitation.template
    client = invitation.client
    
    if request.method == 'POST':
        try:
            # Get form data
            form_data = {}
            for field in template.get_fields():
                field_id = field.get('id')
                field_type = field.get('type')
                
                if field_id and field_type not in [FormFieldType.HEADING, FormFieldType.PARAGRAPH]:
                    if field_type == FormFieldType.CHECKBOX:
                        form_data[field_id] = request.form.getlist(field_id)
                    else:
                        form_data[field_id] = request.form.get(field_id)
            
            # Save submission
            submission = IntakeFormSubmission(
                template_id=template.id,
                client_id=client.id,
                submission_data=json.dumps(form_data),
                ip_address=request.remote_addr,
                user_agent=request.user_agent.string,
                is_complete=True,
                signature=request.form.get('signature'),
                signature_date=datetime.utcnow(),
                expires_on=datetime.utcnow() + timedelta(days=template.validity_days)
            )
            
            db.session.add(submission)
            
            # Update invitation
            invitation.is_completed = True
            invitation.completed_date = datetime.utcnow()
            
            db.session.commit()
            
            return render_template(
                'intake/form_thank_you.html',
                client=client,
                template=template
            )
            
        except Exception as e:
            db.session.rollback()
            app.logger.error(f"Error submitting form: {e}")
            flash('An error occurred while submitting the form. Please try again.', 'danger')
            
    # GET request - show the form
    return render_template(
        'intake/public_form.html',
        client=client,
        template=template,
        invitation=invitation,
        form_fields=template.get_fields()
    )

# Document Package Routes
@app.route('/intake-forms/packages', methods=['GET'])
@login_required
def list_packages():
    """
    List all document packages
    """
    packages = ClientDocumentPackage.query.all()
    return render_template('intake/list_packages.html', packages=packages)

@app.route('/intake-forms/packages/new', methods=['GET', 'POST'])
@login_required
def create_intake_package():
    """
    Create a new document package
    """
    if request.method == 'POST':
        try:
            name = request.form.get('name')
            description = request.form.get('description')
            template_ids = request.form.getlist('template_ids')
            
            if not name or not template_ids:
                flash('Name and at least one form template are required', 'danger')
                return redirect(url_for('create_package'))
            
            # Create package
            package = ClientDocumentPackage(
                name=name,
                description=description,
                created_by=current_user.id
            )
            
            # Set template IDs
            package.set_template_ids(template_ids)
            
            db.session.add(package)
            db.session.commit()
            
            flash(f'Document package "{name}" created successfully', 'success')
            return redirect(url_for('intake_forms_home'))
            
        except Exception as e:
            db.session.rollback()
            app.logger.error(f"Error creating document package: {e}")
            flash(f'Error creating document package: {str(e)}', 'danger')
            return redirect(url_for('create_package'))
    
    # GET request - render form
    templates = IntakeFormTemplate.query.filter_by(is_active=True).all()
    
    return render_template(
        'intake/create_package.html',
        templates=templates
    )

@app.route('/intake-forms/packages/<int:package_id>/invite', methods=['GET', 'POST'])
@login_required
def invite_package(package_id):
    """
    Send a package invitation to a client
    """
    package = ClientDocumentPackage.query.get_or_404(package_id)
    
    if request.method == 'POST':
        try:
            client_id = request.form.get('client_id')
            
            if not client_id:
                flash('Client is required', 'danger')
                return redirect(url_for('invite_package', package_id=package_id))
            
            client = Client.query.get_or_404(client_id)
            
            # Check if client has email
            if not client.email:
                flash(f'Client {client.first_name} {client.last_name} does not have an email address', 'warning')
                return redirect(url_for('invite_package', package_id=package_id))
            
            # Generate unique token
            token = secrets.token_urlsafe(32)
            
            # Set expiry date
            expiry_days = int(request.form.get('expiry_days') or 14)
            expiry_date = datetime.utcnow() + timedelta(days=expiry_days)
            
            # Create invitation
            invitation = DocumentPackageInvitation(
                package_id=package_id,
                client_id=client_id,
                expiry_date=expiry_date,
                token=token,
                sent_to_email=client.email,
                created_by=current_user.id
            )
            
            db.session.add(invitation)
            db.session.commit()
            
            # Send email invitation
            success = send_package_invitation_email(invitation.id)
            
            if success:
                flash(f'Package invitation sent to {client.first_name} {client.last_name}', 'success')
            else:
                flash(f'Invitation created but email could not be sent to {client.email}', 'warning')
                
            return redirect(url_for('list_packages'))
            
        except Exception as e:
            db.session.rollback()
            app.logger.error(f"Error sending package invitation: {e}")
            flash(f'Error sending package invitation: {str(e)}', 'danger')
            return redirect(url_for('invite_package', package_id=package_id))
    
    # GET request - render form
    clients = Client.query.order_by(Client.last_name, Client.first_name).all()
    
    return render_template(
        'intake/invite_package.html',
        package=package,
        clients=clients
    )

# Helper functions
def send_form_invitation_email(invitation_id):
    """
    Send form invitation email to client
    
    Args:
        invitation_id: ID of the IntakeFormInvitation
    
    Returns:
        bool: True if email was sent successfully, False otherwise
    """
    invitation = IntakeFormInvitation.query.get(invitation_id)
    if not invitation:
        return False
    
    client = invitation.client
    template = invitation.template
    
    if not client.email:
        return False
    
    # Create the public form URL with token
    form_url = url_for('public_form', token=invitation.token, _external=True)
    
    subject = f"Please complete your {template.name} form"
    
    # Email content
    text_content = f"""
    Dear {client.first_name},
    
    Please complete the {template.name} form at your earliest convenience.
    
    You can access the form using this link:
    {form_url}
    
    This link will expire on {invitation.expiry_date.strftime('%B %d, %Y')}.
    
    Thank you,
    Aloha Light Center
    """
    
    # Send email
    try:
        send_email(client.email, subject, text_content=text_content)
        return True
    except Exception as e:
        app.logger.error(f"Error sending form invitation email: {e}")
        return False

def send_package_invitation_email(invitation_id):
    """
    Send package invitation email to client
    
    Args:
        invitation_id: ID of the DocumentPackageInvitation
    
    Returns:
        bool: True if email was sent successfully, False otherwise
    """
    invitation = DocumentPackageInvitation.query.get(invitation_id)
    if not invitation:
        return False
    
    client = invitation.client
    package = invitation.package
    
    if not client.email:
        return False
    
    # Create the public package URL with token
    package_url = url_for('public_package', token=invitation.token, _external=True)
    
    subject = f"Please complete your {package.name} forms"
    
    # Get templates in package
    template_ids = package.get_template_ids()
    templates = IntakeFormTemplate.query.filter(IntakeFormTemplate.id.in_(template_ids)).all()
    template_names = [t.name for t in templates]
    
    # Email content
    template_list = "\n    - ".join(template_names)
    text_content = f"""
    Dear {client.first_name},
    
    Please complete the following forms in the {package.name} package at your earliest convenience:
    
    - {template_list}
    
    You can access these forms using this link:
    {package_url}
    
    This link will expire on {invitation.expiry_date.strftime('%B %d, %Y')}.
    
    Thank you,
    Aloha Light Center
    """
    
    # Send email
    try:
        send_email(client.email, subject, text_content=text_content)
        return True
    except Exception as e:
        app.logger.error(f"Error sending package invitation email: {e}")
        return False