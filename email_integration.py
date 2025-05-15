
import os
import logging
from typing import Optional
from datetime import datetime
from sendgrid import SendGridAPIClient
from sendgrid.helpers.mail import Mail, Email, To, Content, Subject
from utils import format_datetime

# Configure logging
logger = logging.getLogger(__name__)

def get_sendgrid_client() -> Optional[SendGridAPIClient]:
    api_key = os.environ.get('SENDGRID_API_KEY')
    return SendGridAPIClient(api_key) if api_key else None

def send_custom_notification(
    to_email: str,
    subject: str,
    content: str,
    template_id: Optional[str] = None
) -> bool:
    try:
        sg = get_sendgrid_client()
        if not sg:
            return False

        message = Mail(
            from_email=Email(os.environ.get('FROM_EMAIL', 'notifications@alohalightcenter.com')),
            to_emails=To(to_email),
            subject=Subject(subject),
            plain_text_content=Content("text/plain", content)
        )

        if template_id:
            message.template_id = template_id

        response = sg.send(message)
        return response.status_code in [200, 201, 202]
    except Exception as e:
        error_msg = f"Error sending email: {str(e)}"
        logger.error(error_msg)
        print(error_msg)
        return False

def send_appointment_reminder(
    client_email: str,
    client_name: str,
    appointment_date: datetime,
    service_name: str
) -> bool:
    subject = "Appointment Reminder - Aloha Light Center"
    content = f"""
    Dear {client_name},

    This is a reminder of your upcoming appointment:
    Date: {format_datetime(appointment_date)}
    Service: {service_name}

    We look forward to seeing you!

    Best regards,
    Aloha Light Center Team
    """
    return send_custom_notification(client_email, subject, content)

def send_payment_confirmation(
    client_email: str,
    client_name: str,
    amount: float,
    payment_date: datetime
) -> bool:
    subject = "Payment Confirmation - Aloha Light Center"
    content = f"""
    Dear {client_name},

    We've received your payment of ${amount:.2f} on {format_datetime(payment_date)}.

    Thank you for your business!

    Best regards,
    Aloha Light Center Team
    """
    return send_custom_notification(client_email, subject, content)
