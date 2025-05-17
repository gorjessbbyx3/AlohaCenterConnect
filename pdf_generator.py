"""
PDF Generation Utility for Aloha Light Center using ReportLab

This module provides functions for generating various PDF documents:
- Invoices for client transactions
- Individual appointment summaries
- Batch appointment summary exports
- Service brochures
"""
import os
import io
from datetime import datetime

from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image
from reportlab.lib.units import inch
from reportlab.graphics.shapes import Drawing, Line

from models import Transaction, TransactionItem, Client, Appointment, User, Service


def generate_invoice_pdf(transaction_id):
    """Generate PDF invoice for a transaction"""
    # Fetch transaction details
    transaction = Transaction.query.get(transaction_id)
    if not transaction:
        return None

    # Fetch related data
    client = Client.query.get(transaction.client_id)
    staff = User.query.get(transaction.staff_id)
    
    # Create a buffer to receive PDF data
    buffer = io.BytesIO()
    
    # Create the PDF document
    doc = SimpleDocTemplate(buffer, pagesize=letter)
    styles = getSampleStyleSheet()
    
    # Create custom styles
    styles.add(ParagraphStyle(
        name='CenterHeading',
        parent=styles['Heading1'],
        alignment=1,  # Center alignment
        spaceAfter=12
    ))
    
    styles.add(ParagraphStyle(
        name='RightAlign',
        parent=styles['Normal'],
        alignment=2  # Right alignment
    ))
    
    # Initialize content list for the document
    content = []
    
    # Add header with logo
    try:
        logo_path = os.path.join('static', 'img', 'logo.png')
        if os.path.exists(logo_path):
            img = Image(logo_path, width=2*inch, height=1*inch)
            content.append(img)
    except:
        # If logo fails, just use text
        pass
    
    # Add title
    content.append(Paragraph("Aloha Light Center", styles['CenterHeading']))
    content.append(Paragraph("INVOICE", styles['CenterHeading']))
    content.append(Spacer(1, 0.25*inch))
    
    # Add invoice info
    transaction_date = transaction.transaction_date.strftime('%B %d, %Y')
    invoice_info = [
        ['Invoice No:', f'ALC-{transaction.id:06d}'],
        ['Date:', transaction_date],
        ['Status:', transaction.payment_status.upper()]
    ]
    
    t = Table(invoice_info, colWidths=[1.5*inch, 2*inch])
    t.setStyle(TableStyle([
        ('ALIGN', (0, 0), (0, -1), 'RIGHT'),
        ('ALIGN', (1, 0), (1, -1), 'LEFT'),
        ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (1, -1), 10),
        ('BOTTOMPADDING', (0, 0), (1, -1), 6),
    ]))
    content.append(t)
    content.append(Spacer(1, 0.25*inch))
    
    # Add client and business info
    content.append(Paragraph("Bill To:", styles['Heading3']))
    client_info = ""
    if client:
        client_info = f"{client.first_name} {client.last_name}<br/>"
        if client.email:
            client_info += f"Email: {client.email}<br/>"
        if client.phone:
            client_info += f"Phone: {client.phone}<br/>"
    else:
        client_info = "Guest Client<br/>"
    
    content.append(Paragraph(client_info, styles['Normal']))
    content.append(Spacer(1, 0.25*inch))
    
    # Add item details
    items = transaction.transaction_items
    
    # Create table header
    item_data = [['Item', 'Qty', 'Price', 'Total']]
    
    # Add item rows
    for item in items:
        item_data.append([
            item.name,
            f"{item.quantity}",
            f"${item.price:.2f}",
            f"${item.total:.2f}"
        ])
    
    # Add summary rows
    item_data.append(['', '', 'Subtotal:', f"${transaction.subtotal:.2f}"])
    item_data.append(['', '', 'Tax:', f"${transaction.tax:.2f}"])
    
    if transaction.discount > 0:
        item_data.append(['', '', 'Discount:', f"-${transaction.discount:.2f}"])
    
    if transaction.tip > 0:
        item_data.append(['', '', 'Tip:', f"${transaction.tip:.2f}"])
    
    item_data.append(['', '', 'TOTAL:', f"${transaction.total:.2f}"])
    
    # Create table with appropriate styling
    col_widths = [3*inch, 0.75*inch, 1*inch, 1*inch]
    t = Table(item_data, colWidths=col_widths)
    
    # Style the table
    table_style = [
        ('BACKGROUND', (0, 0), (3, 0), colors.lightgrey),
        ('TEXTCOLOR', (0, 0), (3, 0), colors.black),
        ('ALIGN', (0, 0), (0, -1), 'LEFT'),
        ('ALIGN', (1, 0), (3, -1), 'RIGHT'),
        ('FONTNAME', (0, 0), (3, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (3, -1), 10),
        ('BOTTOMPADDING', (0, 0), (3, 0), 12),
        ('GRID', (0, 0), (3, len(items)), 1, colors.black),
        ('LINEBELOW', (2, -5), (3, -1), 1, colors.black),
        ('FONTNAME', (2, -1), (3, -1), 'Helvetica-Bold'),
    ]
    
    t.setStyle(TableStyle(table_style))
    content.append(t)
    content.append(Spacer(1, 0.5*inch))
    
    # Add payment information
    payment_info = f"<b>Payment Method:</b> {transaction.payment_method.upper()}"
    content.append(Paragraph(payment_info, styles['Normal']))
    
    if transaction.notes:
        content.append(Spacer(1, 0.25*inch))
        content.append(Paragraph("<b>Notes:</b>", styles['Normal']))
        content.append(Paragraph(transaction.notes, styles['Normal']))
    
    # Add footer with thank you message
    content.append(Spacer(1, 0.5*inch))
    content.append(Paragraph("Thank you for your patronage!", styles['CenterHeading']))
    content.append(Spacer(1, 0.25*inch))
    
    # Add business contact info in footer
    footer_text = """
    Aloha Light Center<br/>
    123 Healing Way, Maui, HI 96761<br/>
    (808) 555-1234 | info@alohalightcenter.org<br/>
    www.alohalightcenter.org
    """
    content.append(Paragraph(footer_text, styles['CenterHeading']))
    
    # Build the PDF
    doc.build(content)
    
    # Get the PDF data
    pdf_data = buffer.getvalue()
    buffer.close()
    
    return pdf_data


def generate_appointment_receipt(appointment_id):
    """Generate PDF receipt for an appointment"""
    # Fetch appointment details
    appointment = Appointment.query.get(appointment_id)
    if not appointment:
        return None
    
    # Fetch related data
    client = Client.query.get(appointment.client_id)
    staff_name = "Staff"
    if appointment.staff_id:
        staff = User.query.get(appointment.staff_id)
        if staff:
            staff_name = f"{staff.username}"
    
    # Create a buffer to receive PDF data
    buffer = io.BytesIO()
    
    # Create the PDF document
    doc = SimpleDocTemplate(buffer, pagesize=letter)
    styles = getSampleStyleSheet()
    
    # Create custom styles
    styles.add(ParagraphStyle(
        name='CenterHeading',
        parent=styles['Heading1'],
        alignment=1,  # Center alignment
        spaceAfter=12
    ))
    
    # Initialize content list for the document
    content = []
    
    # Add header with logo
    try:
        logo_path = os.path.join('static', 'img', 'logo.png')
        if os.path.exists(logo_path):
            img = Image(logo_path, width=2*inch, height=1*inch)
            content.append(img)
    except:
        # If logo fails, just use text
        pass
    
    # Add title
    content.append(Paragraph("Aloha Light Center", styles['CenterHeading']))
    content.append(Paragraph("APPOINTMENT CONFIRMATION", styles['CenterHeading']))
    content.append(Spacer(1, 0.25*inch))
    
    # Add appointment info
    start_time = appointment.start_time.strftime('%B %d, %Y at %I:%M %p')
    end_time = appointment.end_time.strftime('%I:%M %p')
    duration = int((appointment.end_time - appointment.start_time).total_seconds() / 60)
    
    appt_info = []
    if client:
        appt_info.append(['Client:', f"{client.first_name} {client.last_name}"])
    else:
        appt_info.append(['Client:', "Guest Client"])
    appt_info.append(['Date & Time:', f"{start_time} to {end_time}"])
    appt_info.append(['Duration:', f"{duration} minutes"])
    appt_info.append(['Practitioner:', staff_name])
    appt_info.append(['Status:', appointment.status.upper()])
    
    if appointment.room:
        appt_info.append(['Room:', appointment.room.name])
    
    t = Table(appt_info, colWidths=[1.5*inch, 4*inch])
    t.setStyle(TableStyle([
        ('ALIGN', (0, 0), (0, -1), 'RIGHT'),
        ('ALIGN', (1, 0), (1, -1), 'LEFT'),
        ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (1, -1), 10),
        ('BOTTOMPADDING', (0, 0), (1, -1), 6),
    ]))
    content.append(t)
    content.append(Spacer(1, 0.25*inch))
    
    # Add services
    content.append(Paragraph("Services:", styles['Heading3']))
    
    # Create table for services
    services_data = [['Service', 'Price']]
    
    # Add service rows
    total_price = 0
    for appt_service in appointment.appointment_services:
        service = Service.query.get(appt_service.service_id)
        if service:
            services_data.append([service.name, f"${appt_service.price:.2f}"])
            total_price += appt_service.price
    
    services_data.append(['Total:', f"${total_price:.2f}"])
    
    # Create table with appropriate styling
    t = Table(services_data, colWidths=[4*inch, 1.5*inch])
    
    # Style the table
    table_style = [
        ('BACKGROUND', (0, 0), (1, 0), colors.lightgrey),
        ('TEXTCOLOR', (0, 0), (1, 0), colors.black),
        ('ALIGN', (0, 0), (0, -1), 'LEFT'),
        ('ALIGN', (1, 0), (1, -1), 'RIGHT'),
        ('FONTNAME', (0, 0), (1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (1, -1), 10),
        ('BOTTOMPADDING', (0, 0), (1, 0), 12),
        ('GRID', (0, 0), (1, len(appointment.appointment_services)), 1, colors.black),
        ('LINEBELOW', (0, -2), (1, -1), 1, colors.black),
        ('FONTNAME', (0, -1), (1, -1), 'Helvetica-Bold'),
    ]
    
    t.setStyle(TableStyle(table_style))
    content.append(t)
    
    # Add notes if available
    if appointment.notes:
        content.append(Spacer(1, 0.25*inch))
        content.append(Paragraph("Notes:", styles['Heading3']))
        content.append(Paragraph(appointment.notes, styles['Normal']))
    
    # Add footer with thank you message
    content.append(Spacer(1, 0.5*inch))
    content.append(Paragraph("Thank you for choosing Aloha Light Center!", styles['CenterHeading']))
    content.append(Spacer(1, 0.25*inch))
    
    # Add business contact info in footer
    footer_text = """
    Aloha Light Center<br/>
    123 Healing Way, Maui, HI 96761<br/>
    (808) 555-1234 | info@alohalightcenter.org<br/>
    www.alohalightcenter.org
    """
    content.append(Paragraph(footer_text, styles['CenterHeading']))
    
    # Build the PDF
    doc.build(content)
    
    # Get the PDF data
    pdf_data = buffer.getvalue()
    buffer.close()
    
    return pdf_data