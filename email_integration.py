"""
Email Integration for Aloha Light Center

This module provides functions for sending emails, including support for:
- Appointment confirmations and reminders
- Invoice and receipt attachments
- Marketing emails and newsletters
"""
import os
import logging
import base64
from datetime import datetime
from sendgrid import SendGridAPIClient
from sendgrid.helpers.mail import (
    Mail, Attachment, FileContent, FileName,
    FileType, Disposition, ContentId, Email, To, Content
)

# Configure logging
logger = logging.getLogger(__name__)

# Get SendGrid API key from environment variables
SENDGRID_API_KEY = os.environ.get('SENDGRID_API_KEY')
DEFAULT_FROM_EMAIL = os.environ.get('DEFAULT_FROM_EMAIL', 'info@alohalightcenter.org')
DEFAULT_FROM_NAME = os.environ.get('DEFAULT_FROM_NAME', 'Aloha Light Center')

def send_email(to_email, subject, html_content=None, text_content=None):
    """
    Send an email using SendGrid
    
    Args:
        to_email (str): Recipient email address
        subject (str): Email subject
        html_content (str, optional): HTML content of the email
        text_content (str, optional): Plain text content of the email
        
    Returns:
        bool: True if email was sent successfully, False otherwise
    """
    if not SENDGRID_API_KEY:
        logger.error("SendGrid API key not found")
        return False
        
    if not html_content and not text_content:
        logger.error("No content provided for email")
        return False
    
    # Set default content if only one type is provided
    if not html_content:
        html_content = f"<p>{text_content}</p>"
    if not text_content:
        text_content = "Please view this email with an HTML-compatible email client."
    
    try:
        message = Mail(
            from_email=Email(DEFAULT_FROM_EMAIL, DEFAULT_FROM_NAME),
            to_emails=To(to_email),
            subject=subject,
            html_content=Content("text/html", html_content),
            plain_text_content=Content("text/plain", text_content)
        )
        
        sg = SendGridAPIClient(SENDGRID_API_KEY)
        response = sg.send(message)
        
        if response.status_code >= 200 and response.status_code < 300:
            logger.info(f"Email sent successfully to {to_email}")
            return True
        else:
            logger.error(f"Failed to send email: {response.status_code} - {response.body}")
            return False
            
    except Exception as e:
        logger.error(f"Error sending email: {str(e)}")
        return False

def send_email_with_attachment(to_email, subject, message, attachment_data, attachment_name, attachment_type='application/pdf'):
    """
    Send an email with an attachment using SendGrid
    
    Args:
        to_email (str): Recipient email address
        subject (str): Email subject
        message (str): Email message body (text)
        attachment_data (bytes): Binary data of attachment
        attachment_name (str): Name of the attachment file
        attachment_type (str): MIME type of attachment (default: application/pdf)
        
    Returns:
        bool: True if email was sent successfully, False otherwise
    """
    if not SENDGRID_API_KEY:
        logger.error("SendGrid API key not found")
        return False
    
    try:
        # Create and format message
        html_content = message.replace('\n', '<br>')
        
        message = Mail(
            from_email=Email(DEFAULT_FROM_EMAIL, DEFAULT_FROM_NAME),
            to_emails=To(to_email),
            subject=subject,
            html_content=Content("text/html", html_content),
            plain_text_content=Content("text/plain", message)
        )
        
        # Encode attachment data as base64
        encoded_file = base64.b64encode(attachment_data).decode()
        
        # Create attachment
        attachment = Attachment()
        attachment.file_content = FileContent(encoded_file)
        attachment.file_name = FileName(attachment_name)
        attachment.file_type = FileType(attachment_type)
        attachment.disposition = Disposition('attachment')
        attachment.content_id = ContentId('Attachment')
        
        # Add attachment to message
        message.attachment = attachment
        
        # Send email
        sg = SendGridAPIClient(SENDGRID_API_KEY)
        response = sg.send(message)
        
        if response.status_code >= 200 and response.status_code < 300:
            logger.info(f"Email with attachment sent successfully to {to_email}")
            return True
        else:
            logger.error(f"Failed to send email with attachment: {response.status_code} - {response.body}")
            return False
            
    except Exception as e:
        logger.error(f"Error sending email with attachment: {str(e)}")
        return False

def send_appointment_confirmation(to_email, client_name, appointment_date, service_name, staff_name=None):
    """
    Send an appointment confirmation email
    
    Args:
        to_email (str): Client email address
        client_name (str): Client name
        appointment_date (datetime): Appointment date and time
        service_name (str): Name of the service
        staff_name (str, optional): Name of the staff member
        
    Returns:
        bool: True if email was sent successfully, False otherwise
    """
    subject = "Your Appointment Confirmation - Aloha Light Center"
    
    formatted_date = appointment_date.strftime("%A, %B %d, %Y at %I:%M %p")
    
    staff_text = f"with {staff_name}" if staff_name else ""
    
    html_content = f"""
    <div style="font-family: Arial, sans-serif; padding: 20px; max-width: 600px;">
        <h2 style="color: #3a7563;">Appointment Confirmation</h2>
        <p>Dear {client_name},</p>
        <p>Thank you for scheduling an appointment with Aloha Light Center. Your appointment details are:</p>
        <div style="background-color: #f5f5f5; padding: 15px; border-left: 4px solid #3a7563; margin: 15px 0;">
            <p><strong>Service:</strong> {service_name}</p>
            <p><strong>Date & Time:</strong> {formatted_date}</p>
            <p><strong>Practitioner:</strong> {staff_name if staff_name else "TBD"}</p>
        </div>
        <p>If you need to cancel or reschedule, please contact us at least 24 hours in advance.</p>
        <p>We look forward to seeing you!</p>
        <p>Warm regards,<br>Aloha Light Center Team</p>
    </div>
    """
    
    text_content = f"""
    APPOINTMENT CONFIRMATION
    
    Dear {client_name},
    
    Thank you for scheduling an appointment with Aloha Light Center. Your appointment details are:
    
    Service: {service_name}
    Date & Time: {formatted_date}
    Practitioner: {staff_name if staff_name else "TBD"}
    
    If you need to cancel or reschedule, please contact us at least 24 hours in advance.
    
    We look forward to seeing you!
    
    Warm regards,
    Aloha Light Center Team
    """
    
    return send_email(to_email, subject, html_content, text_content)

def send_payment_confirmation(to_email, client_name, amount, payment_method, transaction_id=None):
    """
    Send a payment confirmation email
    
    Args:
        to_email (str): Client email address
        client_name (str): Client name
        amount (float): Payment amount
        payment_method (str): Payment method used
        transaction_id (str, optional): Transaction ID
        
    Returns:
        bool: True if email was sent successfully, False otherwise
    """
    subject = "Payment Confirmation - Aloha Light Center"
    
    # Format amount as currency
    formatted_amount = f"${amount:.2f}"
    transaction_text = f" (Transaction #{transaction_id})" if transaction_id else ""
    
    html_content = f"""
    <div style="font-family: Arial, sans-serif; padding: 20px; max-width: 600px;">
        <h2 style="color: #3a7563;">Payment Confirmation</h2>
        <p>Dear {client_name},</p>
        <p>Thank you for your payment to Aloha Light Center. Your payment details are:</p>
        <div style="background-color: #f5f5f5; padding: 15px; border-left: 4px solid #3a7563; margin: 15px 0;">
            <p><strong>Amount:</strong> {formatted_amount}</p>
            <p><strong>Payment Method:</strong> {payment_method.upper()}</p>
            <p><strong>Date:</strong> {datetime.now().strftime("%B %d, %Y")}</p>
            <p><strong>Reference:</strong> {transaction_id if transaction_id else "N/A"}</p>
        </div>
        <p>If you have any questions about this payment, please contact us.</p>
        <p>Thank you for choosing Aloha Light Center for your wellness journey!</p>
        <p>Warm regards,<br>Aloha Light Center Team</p>
    </div>
    """
    
    text_content = f"""
    PAYMENT CONFIRMATION
    
    Dear {client_name},
    
    Thank you for your payment to Aloha Light Center. Your payment details are:
    
    Amount: {formatted_amount}
    Payment Method: {payment_method.upper()}
    Date: {datetime.now().strftime("%B %d, %Y")}
    Reference: {transaction_id if transaction_id else "N/A"}
    
    If you have any questions about this payment, please contact us.
    
    Thank you for choosing Aloha Light Center for your wellness journey!
    
    Warm regards,
    Aloha Light Center Team
    """
    
    return send_email(to_email, subject, html_content, text_content)
    
def send_appointment_reminder(to_email, client_name, appointment_date, service_name, staff_name=None):
    """
    Send an appointment reminder email
    
    Args:
        to_email (str): Client email address
        client_name (str): Client name
        appointment_date (datetime): Appointment date and time
        service_name (str): Name of the service
        staff_name (str, optional): Name of the staff member
        
    Returns:
        bool: True if email was sent successfully, False otherwise
    """
    subject = "Reminder: Your Upcoming Appointment - Aloha Light Center"
    
    formatted_date = appointment_date.strftime("%A, %B %d, %Y at %I:%M %p")
    
    staff_text = f"with {staff_name}" if staff_name else ""
    
    html_content = f"""
    <div style="font-family: Arial, sans-serif; padding: 20px; max-width: 600px;">
        <h2 style="color: #3a7563;">Appointment Reminder</h2>
        <p>Dear {client_name},</p>
        <p>This is a friendly reminder about your upcoming appointment with Aloha Light Center:</p>
        <div style="background-color: #f5f5f5; padding: 15px; border-left: 4px solid #3a7563; margin: 15px 0;">
            <p><strong>Service:</strong> {service_name}</p>
            <p><strong>Date & Time:</strong> {formatted_date}</p>
            <p><strong>Practitioner:</strong> {staff_name if staff_name else "TBD"}</p>
        </div>
        <p>Please arrive 10 minutes early to complete any necessary paperwork.</p>
        <p>If you need to cancel or reschedule, please contact us as soon as possible.</p>
        <p>We look forward to seeing you!</p>
        <p>Warm regards,<br>Aloha Light Center Team</p>
    </div>
    """
    
    text_content = f"""
    APPOINTMENT REMINDER
    
    Dear {client_name},
    
    This is a friendly reminder about your upcoming appointment with Aloha Light Center:
    
    Service: {service_name}
    Date & Time: {formatted_date}
    Practitioner: {staff_name if staff_name else "TBD"}
    
    Please arrive 10 minutes early to complete any necessary paperwork.
    
    If you need to cancel or reschedule, please contact us as soon as possible.
    
    We look forward to seeing you!
    
    Warm regards,
    Aloha Light Center Team
    """
    
    return send_email(to_email, subject, html_content, text_content)