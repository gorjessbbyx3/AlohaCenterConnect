import os
import logging
from typing import Optional, Dict, Any
from datetime import datetime
from sendgrid import SendGridAPIClient
from sendgrid.helpers.mail import Mail, Email, To, Content, Subject, HtmlContent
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
    if not api_key:
        logger.warning("SENDGRID_API_KEY not set. Email functionality will be limited.")
        return None
    return SendGridAPIClient(api_key)

def generate_html_email_template(
    template_type: str, 
    context: Dict[str, Any]
) -> str:
    """
    Generate an HTML email template based on type and context.
    
    Args:
        template_type (str): Type of template to generate (appointment, package, payment)
        context (dict): Data to populate the template
        
    Returns:
        str: HTML template content
    """
    
    # Common header and footer for all emails
    header = """
    <!DOCTYPE html>
    <html>
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>Aloha Light Center</title>
        <style>
            body {
                font-family: Arial, sans-serif;
                line-height: 1.6;
                color: #333;
                max-width: 600px;
                margin: 0 auto;
                padding: 20px;
            }
            .header {
                background-color: #00549e;
                color: white;
                padding: 20px;
                text-align: center;
            }
            .content {
                padding: 20px;
                background-color: #f9f9f9;
            }
            .footer {
                text-align: center;
                padding: 20px;
                font-size: 12px;
                color: #666;
            }
            .btn {
                display: inline-block;
                padding: 10px 20px;
                background-color: #00549e;
                color: white;
                text-decoration: none;
                border-radius: 4px;
            }
        </style>
    </head>
    <body>
    """
    
    footer = """
        <div class="footer">
            <p>Aloha Light Center<br>
            123 Healing Way, Honolulu, HI 96815<br>
            808-555-1234<br>
            info@alohalightcenter.com</p>
        </div>
    </body>
    </html>
    """
    
    # Generate content based on template type
    if template_type == "appointment":
        client_name = context.get('client_name', '')
        appointment_date = context.get('appointment_date', '')
        service_name = context.get('service_name', '')
        
        if not isinstance(appointment_date, str):
            appointment_date = format_datetime(appointment_date)
        
        # Customize based on service type
        extra_content = ""
        header_color = "#00549e"
        
        if "aloha light system" in service_name.lower():
            header_color = "#00549e"  # Blue for light
            extra_content = """
            <p>Our signature therapeutic approach combines traditional Hawaiian healing with modern energy techniques for a transformative experience.</p>
            <p>Please arrive 10 minutes early to complete any necessary paperwork. Wear comfortable clothing and stay hydrated before your session.</p>
            <p>We look forward to guiding your healing journey!</p>
            """
        elif "wellness package" in service_name.lower():
            header_color = "#f26b21"  # Orange for packages
            extra_content = """
            <p>Your comprehensive care session is designed for total harmony and rejuvenation. This appointment is part of your multi-session package.</p>
            <p>Please arrive 10 minutes early and wear comfortable clothing. It's best to avoid heavy meals before your session.</p>
            <p>We're excited to continue your wellness journey!</p>
            """
        elif "hawaiian healing" in service_name.lower():
            header_color = "#0ab169"  # Green for Hawaiian
            extra_content = """
            <p>Your session will incorporate ancient healing practices like Ho'oponopono and Lomi Lomi techniques for deep restoration.</p>
            <p>Please arrive 10 minutes early. We recommend light, comfortable clothing and suggest avoiding caffeine before your appointment.</p>
            <p>We look forward to sharing these traditional healing practices with you!</p>
            """
        else:
            # Default content for other services
            extra_content = """
            <p>Please arrive 10 minutes early to prepare for your session.</p>
            <p>We look forward to seeing you!</p>
            """
        
        # Update header style with custom color
        header = header.replace('#00549e', header_color)
        
        # Add spiritually-aligned language for Light System services
        spiritual_content = ""
        if "light system" in service_name.lower() or "quantum" in service_name.lower() or "coherence" in service_name.lower() or "resonance" in service_name.lower() or "cellular" in service_name.lower():
            spiritual_content = """
            <div style="background-color: #f8f9fa; padding: 15px; border-left: 4px solid #00549e; margin: 15px 0;">
                <p><em>"Energy follows intention. As you prepare for your session, we invite you to set a clear intention for your healing journey."</em></p>
                <p>To enhance your cellular resonance and energy alignment before your session:</p>
                <ul>
                    <li>Stay hydrated with pure water to support your cellular frequencies</li>
                    <li>Take a few moments for quiet reflection or meditation to center your energetic field</li>
                    <li>Wear comfortable clothing made from natural fibers if possible</li>
                    <li>Arrive with an open heart and receptive energy field</li>
                </ul>
            </div>
            """
        
        content = f"""
        <div class="header">
            <h1>Sacred Appointment Confirmation</h1>
        </div>
        <div class="content">
            <p>Dear {client_name},</p>
            
            <p>We are honored to confirm your {service_name} appointment with Aloha Light Center. Your journey toward energetic balance and cellular harmony begins with this session.</p>
            
            <h3>Appointment Details:</h3>
            <p>
                <strong>Date:</strong> {appointment_date}<br>
                <strong>Service:</strong> {service_name}<br>
                <strong>Location:</strong> Aloha Light Center - A Sacred Space for Healing
            </p>
            
            {spiritual_content}
            {extra_content}
            
            <p>If your energy needs shift and you need to reschedule or cancel your appointment, please contact us at least 24 hours in advance to maintain the harmonic flow of our schedule.</p>
            
            <p>We look forward to supporting your journey toward vibrational alignment and optimal wellbeing.</p>
        </div>
        """
    
    elif template_type == "package":
        client_name = context.get('client_name', '')
        package_name = context.get('package_name', '')
        package_price = context.get('package_price', 0.0)
        
        # Customize content based on package type
        extra_content = ""
        header_color = "#f26b21"  # Default orange for packages
        
        if "aloha light system" in package_name.lower():
            extra_content = """
            <p>You've scheduled an appointment for our signature Aloha Light System package, which combines traditional Hawaiian healing with modern energy techniques for a transformative experience.</p>
            <p>This package includes multiple sessions to promote deep healing and balance.</p>
            <p>Please arrive 10 minutes early to complete any necessary paperwork. Wear comfortable clothing and stay hydrated before your session.</p>
            <p>We look forward to guiding your healing journey!</p>
            """
        elif "wellness package" in package_name.lower():
            extra_content = """
            <p>You've scheduled an appointment for our Wellness Package, designed for total harmony and rejuvenation.</p>
            <p>This comprehensive multi-session package will address various aspects of your wellbeing.</p>
            <p>Please arrive 10 minutes early and wear comfortable clothing. It's best to avoid heavy meals before your session.</p>
            <p>We're excited to begin your wellness journey!</p>
            """
        elif "hawaiian healing" in package_name.lower():
            header_color = "#0ab169"  # Green for Hawaiian
            extra_content = """
            <p>You've scheduled an appointment for our Hawaiian Healing Traditions package.</p>
            <p>This special package incorporates ancient healing practices like Ho'oponopono and Lomi Lomi techniques for deep restoration.</p>
            <p>Please arrive 10 minutes early. We recommend light, comfortable clothing and suggest avoiding caffeine before your appointment.</p>
            <p>We look forward to sharing these traditional healing practices with you!</p>
            """
        else:
            # Default content for other packages
            extra_content = """
            <p>You've scheduled an appointment for one of our specialized packages.</p>
            <p>This package includes multiple services designed to provide a comprehensive treatment experience.</p>
            <p>Please arrive 10 minutes early to prepare for your session.</p>
            <p>We look forward to seeing you!</p>
            """
        
        # Update header style with custom color
        header = header.replace('#00549e', header_color)
        
        # Add spiritually-aligned language for Light System packages
        spiritual_content = ""
        if "light system" in package_name.lower() or "quantum" in package_name.lower() or "coherence" in package_name.lower() or "resonance" in package_name.lower() or "cellular" in package_name.lower():
            spiritual_content = """
            <div style="background-color: #f8f9fa; padding: 15px; border-left: 4px solid #00549e; margin: 15px 0;">
                <p><em>"Your journey of energetic transformation has begun. This sacred package represents a commitment to your higher self and cellular harmony."</em></p>
                <p>As you prepare for this multi-session energetic journey:</p>
                <ul>
                    <li>Consider keeping a journal of your energetic experiences between sessions</li>
                    <li>Notice subtle shifts in your vibrational field and consciousness</li>
                    <li>Maintain regular hydration with structured water when possible</li>
                    <li>Practice moments of gratitude to enhance the coherent field of your sessions</li>
                </ul>
            </div>
            """
        
        content = f"""
        <div class="header">
            <h1>Sacred Journey Package Confirmation</h1>
        </div>
        <div class="content">
            <p>Dear {client_name},</p>
            
            <p>We are honored to confirm your commitment to the {package_name} journey with Aloha Light Center. This selected series of energy sessions has been carefully designed to support your holistic wellbeing and spiritual alignment.</p>
            
            <h3>Energetic Journey Details:</h3>
            <p>
                <strong>Sacred Package:</strong> {package_name}<br>
                <strong>Energy Exchange:</strong> ${package_price:.2f}<br>
                <strong>Sacred Space:</strong> Aloha Light Center
            </p>
            
            {spiritual_content}
            {extra_content}
            
            <p>If you have questions about your sacred journey package, please connect with us at 808-555-1234 to align your energetic intentions with our healing practices.</p>
            
            <p>In Light and Harmony,<br>
            The Aloha Light Center Team</p>
        </div>
        """
    
    elif template_type == "payment":
        client_name = context.get('client_name', '')
        amount = context.get('amount', 0.0)
        payment_date = context.get('payment_date', '')
        service_name = context.get('service_name', '')
        
        if not isinstance(payment_date, str):
            payment_date = format_datetime(payment_date)
        
        # Add spiritually-aligned language for Light System payments
        spiritual_content = ""
        if service_name and ("light system" in service_name.lower() or "quantum" in service_name.lower() or 
                           "coherence" in service_name.lower() or "resonance" in service_name.lower() or 
                           "cellular" in service_name.lower()):
            spiritual_content = """
            <div style="background-color: #f8f9fa; padding: 15px; border-left: 4px solid #00549e; margin: 15px 0;">
                <p><em>"Energy exchanges create balance in the universe. Your contribution supports the continuation of sacred healing work and maintains the harmony of giving and receiving."</em></p>
                <p>We honor your investment in your spiritual wellbeing and growth.</p>
            </div>
            """
        
        # Base content with spiritually-aligned language
        content = f"""
        <div class="header">
            <h1>Sacred Energy Exchange Confirmation</h1>
        </div>
        <div class="content">
            <p>Dear {client_name},</p>
            
            <p>We gratefully acknowledge your energy exchange of ${amount:.2f} received in the sacred cycle of giving and receiving on {payment_date}.</p>
            
            {spiritual_content}
        """
        
        # Customize based on service/package if provided
        if service_name:
            if "aloha light system" in service_name.lower():
                content += f"""
                <p>Your investment in our signature Aloha Light System therapy demonstrates your commitment to holistic wellness.</p>
                
                <p>As you continue your journey with us, remember that this therapeutic approach combines the best of traditional Hawaiian healing with modern energy techniques for truly transformative results.</p>
                
                <p>Thank you for choosing Aloha Light Center for your wellness journey.</p>
                """
            elif "wellness package" in service_name.lower():
                content += f"""
                <p>Your Wellness Package is now active! This comprehensive multi-session care program is designed to bring total harmony to your mind, body, and spirit.</p>
                
                <p>Our team will reach out shortly to help you schedule your remaining sessions at your convenience.</p>
                
                <p>Thank you for investing in your complete wellbeing with Aloha Light Center.</p>
                """
            elif "hawaiian healing" in service_name.lower():
                content += f"""
                <p>Your payment for Hawaiian Healing Traditions therapy has been processed successfully.</p>
                
                <p>These ancient healing practices including Ho'oponopono and Lomi Lomi massage are part of our heritage, and we're honored to share them with you.</p>
                
                <p>We hope you enjoyed your session and look forward to continuing to support your healing journey.</p>
                """
            else:
                # Default for other named services
                content += f"""
                <p>Your payment for {service_name} has been processed successfully.</p>
                
                <p>We appreciate your business and look forward to continuing to serve your wellness needs.</p>
                """
        else:
            # Most generic version if no service name is provided
            content += """
            <p>We appreciate your business and look forward to continuing to serve your wellness needs.</p>
            """
        
        content += """
            <p>If you have any questions about your payment or receipt, please contact us at 808-555-1234.</p>
        </div>
        """
    
    else:
        # Default template if type not specified
        client_name = context.get('client_name', 'Valued Customer')
        subject = context.get('subject', 'Notification from Aloha Light Center')
        body_text = context.get('content', 'Thank you for choosing Aloha Light Center.')
        
        content = f"""
        <div class="header">
            <h1>{subject}</h1>
        </div>
        <div class="content">
            <p>Dear {client_name},</p>
            
            <p>{body_text}</p>
            
            <p>Thank you for choosing Aloha Light Center.</p>
        </div>
        """
    
    # Combine header, content, and footer
    return header + content + footer

def send_custom_notification(
    to_email: str,
    subject: str,
    content: str,
    html_content: Optional[str] = None,
    template_id: Optional[str] = None
) -> bool:
    try:
        sg = get_sendgrid_client()
        if not sg:
            logger.warning("SendGrid client not available. Cannot send email.")
            return False

        message = Mail(
            from_email=Email(os.environ.get('FROM_EMAIL', 'notifications@alohalightcenter.com')),
            to_emails=To(to_email),
            subject=Subject(subject),
            plain_text_content=Content("text/plain", content)
        )

        if html_content:
            message.content = HtmlContent(html_content)

        if template_id:
            message.template_id = template_id

        response = sg.send(message)
        success = response.status_code in [200, 201, 202]
        if success:
            logger.info(f"Email sent successfully to {to_email}")
        else:
            logger.error(f"Failed to send email: {response.status_code} {response.body}")
        return success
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
    
    # Create a plain text version for email clients that don't support HTML
    plain_text_content = f"""
    Dear {client_name},

    This is a reminder of your upcoming appointment:
    Date: {format_datetime(appointment_date)}
    Service: {service_name}

    Please arrive 10 minutes early. We look forward to seeing you!

    Best regards,
    Aloha Light Center Team
    """
    
    # Create the HTML email using our template generator
    context = {
        'client_name': client_name,
        'appointment_date': appointment_date,
        'service_name': service_name
    }
    
    html_content = generate_html_email_template('appointment', context)
    
    return send_custom_notification(
        to_email=client_email, 
        subject=subject, 
        content=plain_text_content,
        html_content=html_content
    )

def send_payment_confirmation(
    client_email: str,
    client_name: str,
    amount: float,
    payment_date: datetime,
    service_name: Optional[str] = ""
) -> bool:
    subject = "Payment Confirmation - Aloha Light Center"
    
    # Create a plain text version for email clients that don't support HTML
    plain_text_content = f"""
    Dear {client_name},

    Thank you for your payment of ${amount:.2f} received on {format_datetime(payment_date)}.
    
    We appreciate your business and look forward to continuing to serve your wellness needs.

    Best regards,
    Aloha Light Center Team
    """
    
    # Create the HTML email using our template generator
    context = {
        'client_name': client_name,
        'amount': amount,
        'payment_date': payment_date,
        'service_name': service_name if service_name else ""
    }
    
    html_content = generate_html_email_template('payment', context)
    
    return send_custom_notification(
        to_email=client_email, 
        subject=subject, 
        content=plain_text_content,
        html_content=html_content
    )

def send_package_confirmation(
    client_email: str,
    client_name: str,
    package_name: str,
    package_price: float
) -> bool:
    """
    Send a package purchase confirmation email.
    
    Args:
        client_email (str): The client's email address
        client_name (str): The client's name
        package_name (str): Name of the package
        package_price (float): Price of the package
        
    Returns:
        bool: True if email was sent successfully, False otherwise
    """
    subject = "Package Confirmation - Aloha Light Center"
    
    # Create a plain text version for email clients that don't support HTML
    plain_text_content = f"""
    Dear {client_name},

    Thank you for purchasing the {package_name} with Aloha Light Center.
    
    Package Price: ${package_price:.2f}
    
    We're excited to start your wellness journey with this package and will reach out shortly to schedule your first appointment.
    
    Best regards,
    Aloha Light Center Team
    """
    
    # Create the HTML email using our template generator
    context = {
        'client_name': client_name,
        'package_name': package_name,
        'package_price': package_price
    }
    
    html_content = generate_html_email_template('package', context)
    
    return send_custom_notification(
        to_email=client_email, 
        subject=subject, 
        content=plain_text_content,
        html_content=html_content
    )
