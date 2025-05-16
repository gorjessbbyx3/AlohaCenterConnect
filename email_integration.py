
import os
import logging
from typing import Optional
from datetime import datetime
from sendgrid import SendGridAPIClient
from sendgrid.helpers.mail import Mail, Email, To, Content, Subject
from datetime import datetime as dt

def format_datetime(date_obj):
    """Format datetime object into a readable string."""
    if isinstance(date_obj, datetime):
        return date_obj.strftime("%A, %B %d, %Y at %I:%M %p")
    return str(date_obj)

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
    
    # Customize content based on service type
    if "aloha light system" in service_name.lower():
        content = f"""
        Dear {client_name},

        This is a reminder of your upcoming Aloha Light System appointment:
        Date: {format_datetime(appointment_date)}
        
        Our signature therapeutic approach combines traditional Hawaiian healing with modern energy techniques for a transformative experience.
        
        Please arrive 10 minutes early to complete any necessary paperwork. Wear comfortable clothing and stay hydrated before your session.

        We look forward to guiding your healing journey!

        Best regards,
        Aloha Light Center Team
        """
    elif "wellness package" in service_name.lower():
        content = f"""
        Dear {client_name},

        This is a reminder of your upcoming Wellness Package appointment:
        Date: {format_datetime(appointment_date)}
        
        Your comprehensive care session is designed for total harmony and rejuvenation. This appointment is part of your multi-session package.
        
        Please arrive 10 minutes early and wear comfortable clothing. It's best to avoid heavy meals before your session.

        We're excited to continue your wellness journey!

        Best regards,
        Aloha Light Center Team
        """
    elif "hawaiian healing" in service_name.lower():
        content = f"""
        Dear {client_name},

        This is a reminder of your upcoming Hawaiian Healing Traditions appointment:
        Date: {format_datetime(appointment_date)}
        
        Your session will incorporate ancient healing practices like Ho'oponopono and Lomi Lomi techniques for deep restoration.
        
        Please arrive 10 minutes early. We recommend light, comfortable clothing and suggest avoiding caffeine before your appointment.

        We look forward to sharing these traditional healing practices with you!

        Best regards,
        Aloha Light Center Team
        """
    else:
        # Default content for other services
        content = f"""
        Dear {client_name},

        This is a reminder of your upcoming appointment:
        Date: {format_datetime(appointment_date)}
        Service: {service_name}

        Please arrive 10 minutes early. We look forward to seeing you!

        Best regards,
        Aloha Light Center Team
        """
    
    return send_custom_notification(client_email, subject, content)

def send_payment_confirmation(
    client_email: str,
    client_name: str,
    amount: float,
    payment_date: datetime,
    service_name: Optional[str] = ""
) -> bool:
    subject = "Payment Confirmation - Aloha Light Center"
    
    # Base content that all emails will have
    base_content = f"""
    Dear {client_name},

    Thank you for your payment of ${amount:.2f} received on {format_datetime(payment_date)}.
    """
    
    # Customize based on service/package if provided
    if service_name and len(service_name) > 0:
        if "aloha light system" in service_name.lower():
            content = base_content + f"""
    Your investment in our signature Aloha Light System therapy demonstrates your commitment to holistic wellness. 
    
    As you continue your journey with us, remember that this therapeutic approach combines the best of traditional Hawaiian healing with modern energy techniques for truly transformative results.
            
    Thank you for choosing Aloha Light Center for your wellness journey.

    Best regards,
    Aloha Light Center Team
    """
        elif "wellness package" in service_name.lower():
            content = base_content + f"""
    Your Wellness Package is now active! This comprehensive multi-session care program is designed to bring total harmony to your mind, body, and spirit.
    
    Our team will reach out shortly to help you schedule your remaining sessions at your convenience.
    
    Thank you for investing in your complete wellbeing with Aloha Light Center.

    Best regards,
    Aloha Light Center Team
    """
        elif "hawaiian healing" in service_name.lower():
            content = base_content + f"""
    Your payment for Hawaiian Healing Traditions therapy has been processed successfully. 
    
    These ancient healing practices including Ho'oponopono and Lomi Lomi massage are part of our heritage, and we're honored to share them with you.
    
    We hope you enjoyed your session and look forward to continuing to support your healing journey.

    Best regards,
    Aloha Light Center Team
    """
        else:
            # Default for other named services
            content = base_content + f"""
    Your payment for {service_name} has been processed successfully.
    
    We appreciate your business and look forward to continuing to serve your wellness needs.

    Best regards,
    Aloha Light Center Team
    """
    else:
        # Most generic version if no service name is provided
        content = base_content + """
    We appreciate your business and look forward to continuing to serve your wellness needs.

    Best regards,
    Aloha Light Center Team
    """
    
    return send_custom_notification(client_email, subject, content)
