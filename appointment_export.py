"""
Appointment Export Utility for Aloha Light Center

This module provides functions for generating comprehensive appointment exports
in various formats (PDF, CSV, Excel) for reporting and analysis purposes.
"""
import io
import csv
import os
from datetime import datetime, timedelta

from reportlab.lib.pagesizes import letter, landscape
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image
from reportlab.lib.units import inch

from app import db
from models import Appointment, Client, User, Room, Service, AppointmentService

def generate_appointment_summary_pdf(start_date=None, end_date=None, status=None, practitioner_id=None):
    """
    Generate a comprehensive appointment summary report as PDF
    
    Args:
        start_date (datetime): Start date for appointments to include
        end_date (datetime): End date for appointments to include
        status (str): Filter by appointment status (e.g., 'scheduled', 'completed')
        practitioner_id (int): Filter by practitioner/staff ID
        
    Returns:
        bytes: PDF document as bytes
    """
    # Set default date range to current month if not specified
    if not start_date:
        start_date = datetime.now().replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    if not end_date:
        # Get last day of current month
        next_month = start_date.replace(month=start_date.month % 12 + 1, 
                                      year=start_date.year + (start_date.month == 12))
        end_date = next_month.replace(day=1) - timedelta(days=1)
        end_date = end_date.replace(hour=23, minute=59, second=59)
    
    # Build query for appointments
    query = db.session.query(
        Appointment,
        Client,
        User,
        Room
    ).join(
        Client, Appointment.client_id == Client.id
    ).outerjoin(
        User, Appointment.staff_id == User.id
    ).outerjoin(
        Room, Appointment.room_id == Room.id
    ).filter(
        Appointment.start_time.between(start_date, end_date)
    )
    
    # Apply filters if provided
    if status:
        query = query.filter(Appointment.status == status)
    if practitioner_id:
        query = query.filter(Appointment.staff_id == practitioner_id)
    
    # Order by date
    query = query.order_by(Appointment.start_time)
    
    # Get results
    appointments = query.all()
    
    # Create a buffer to receive PDF data
    buffer = io.BytesIO()
    
    # Create the PDF document - use landscape for better table layout
    doc = SimpleDocTemplate(buffer, pagesize=landscape(letter))
    styles = getSampleStyleSheet()
    
    # Add custom styles
    styles.add(ParagraphStyle(
        name='CenterHeading',
        parent=styles['Heading1'],
        alignment=1,  # Center alignment
        spaceAfter=12
    ))
    
    styles.add(ParagraphStyle(
        name='Title',
        parent=styles['Heading1'],
        fontSize=16,
        alignment=1,
        spaceAfter=12
    ))
    
    styles.add(ParagraphStyle(
        name='Subtitle',
        parent=styles['Heading2'],
        fontSize=14,
        alignment=1,
        spaceAfter=6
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
    content.append(Paragraph("Aloha Light Center", styles['Title']))
    content.append(Paragraph("Appointment Summary Report", styles['Subtitle']))
    
    # Add date range
    date_range_text = f"From {start_date.strftime('%B %d, %Y')} to {end_date.strftime('%B %d, %Y')}"
    content.append(Paragraph(date_range_text, styles['CenterHeading']))
    content.append(Spacer(1, 0.25*inch))
    
    # Add filters info
    filter_text = f"Total Appointments: {len(appointments)}"
    if status:
        filter_text += f" | Status: {status.upper()}"
    if practitioner_id:
        practitioner = User.query.get(practitioner_id)
        if practitioner:
            filter_text += f" | Practitioner: {practitioner.username}"
    
    content.append(Paragraph(filter_text, styles['Normal']))
    content.append(Spacer(1, 0.25*inch))
    
    # Generate summary statistics
    status_counts = {}
    practitioner_counts = {}
    service_counts = {}
    revenue_by_service = {}
    total_revenue = 0
    
    # Collect statistics
    for appointment, client, staff, room in appointments:
        # Count by status
        if appointment.status in status_counts:
            status_counts[appointment.status] += 1
        else:
            status_counts[appointment.status] = 1
        
        # Count by practitioner
        if staff:
            staff_name = staff.username
            if staff_name in practitioner_counts:
                practitioner_counts[staff_name] += 1
            else:
                practitioner_counts[staff_name] = 1
        else:
            # Handle unassigned staff
            if "Unassigned" in practitioner_counts:
                practitioner_counts["Unassigned"] += 1
            else:
                practitioner_counts["Unassigned"] = 1
        
        # Get services for this appointment
        appt_services = AppointmentService.query.filter_by(appointment_id=appointment.id).all()
        
        # Count and sum by service
        for appt_service in appt_services:
            service = Service.query.get(appt_service.service_id)
            if service:
                if service.name in service_counts:
                    service_counts[service.name] += 1
                    revenue_by_service[service.name] += appt_service.price
                else:
                    service_counts[service.name] = 1
                    revenue_by_service[service.name] = appt_service.price
                
                total_revenue += appt_service.price
    
    # Add summary statistics
    content.append(Paragraph("Summary Statistics", styles['Heading2']))
    
    # Status breakdown
    status_data = [['Status', 'Count']]
    for status_name, count in status_counts.items():
        status_data.append([status_name.capitalize(), str(count)])
    
    status_table = Table(status_data, colWidths=[2*inch, 1*inch])
    status_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (1, 0), colors.lightgrey),
        ('TEXTCOLOR', (0, 0), (1, 0), colors.black),
        ('ALIGN', (0, 0), (0, -1), 'LEFT'),
        ('ALIGN', (1, 0), (1, -1), 'CENTER'),
        ('FONTNAME', (0, 0), (1, 0), 'Helvetica-Bold'),
        ('GRID', (0, 0), (1, -1), 1, colors.black),
    ]))
    
    # Practitioner breakdown
    practitioner_data = [['Practitioner', 'Count']]
    for practitioner_name, count in practitioner_counts.items():
        practitioner_data.append([practitioner_name, str(count)])
    
    practitioner_table = Table(practitioner_data, colWidths=[2*inch, 1*inch])
    practitioner_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (1, 0), colors.lightgrey),
        ('TEXTCOLOR', (0, 0), (1, 0), colors.black),
        ('ALIGN', (0, 0), (0, -1), 'LEFT'),
        ('ALIGN', (1, 0), (1, -1), 'CENTER'),
        ('FONTNAME', (0, 0), (1, 0), 'Helvetica-Bold'),
        ('GRID', (0, 0), (1, -1), 1, colors.black),
    ]))
    
    # Service and revenue breakdown
    service_data = [['Service', 'Count', 'Revenue']]
    for service_name in service_counts.keys():
        service_data.append([
            service_name, 
            str(service_counts[service_name]), 
            f"${revenue_by_service[service_name]:.2f}"
        ])
    
    # Add total row
    service_data.append(['Total', str(sum(service_counts.values())), f"${total_revenue:.2f}"])
    
    service_table = Table(service_data, colWidths=[3*inch, 1*inch, 1.5*inch])
    service_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (2, 0), colors.lightgrey),
        ('TEXTCOLOR', (0, 0), (2, 0), colors.black),
        ('ALIGN', (0, 0), (0, -1), 'LEFT'),
        ('ALIGN', (1, 0), (2, -1), 'RIGHT'),
        ('FONTNAME', (0, 0), (2, 0), 'Helvetica-Bold'),
        ('FONTNAME', (0, -1), (2, -1), 'Helvetica-Bold'),
        ('GRID', (0, 0), (2, -1), 1, colors.black),
        ('LINEBELOW', (0, -2), (2, -2), 1, colors.black),
    ]))
    
    # Create tables side by side
    summary_tables = [
        [status_table, practitioner_table]
    ]
    summary_table = Table(summary_tables, colWidths=[3.5*inch, 3.5*inch])
    
    content.append(summary_table)
    content.append(Spacer(1, 0.25*inch))
    content.append(Paragraph("Services and Revenue", styles['Heading3']))
    content.append(service_table)
    content.append(Spacer(1, 0.5*inch))
    
    # Add appointment details
    content.append(Paragraph("Appointment Details", styles['Heading2']))
    
    # Create appointment details table
    appointment_data = [['Date/Time', 'Client', 'Service', 'Practitioner', 'Room', 'Status', 'Revenue']]
    
    # Add all appointments
    for appointment, client, staff, room in appointments:
        # Get appointment services
        services = []
        appointment_revenue = 0
        
        # Get services for this appointment
        appt_services = AppointmentService.query.filter_by(appointment_id=appointment.id).all()
        
        for appt_service in appt_services:
            service = Service.query.get(appt_service.service_id)
            if service:
                services.append(service.name)
                appointment_revenue += appt_service.price
        
        # Format date and time
        date_time = appointment.start_time.strftime('%m/%d/%Y %I:%M %p')
        
        # Get client name
        client_name = f"{client.first_name} {client.last_name}"
        
        # Get staff name
        staff_name = staff.username if staff else "Unassigned"
        
        # Get room name
        room_name = room.name if room else "Unassigned"
        
        # Join services with commas
        service_text = ", ".join(services) if services else "No services"
        
        # Add row
        appointment_data.append([
            date_time,
            client_name,
            service_text,
            staff_name,
            room_name,
            appointment.status.capitalize(),
            f"${appointment_revenue:.2f}"
        ])
    
    # Create table with appropriate styling
    col_widths = [1.3*inch, 1.5*inch, 2.5*inch, 1.2*inch, 1*inch, 0.8*inch, 0.7*inch]
    appointment_table = Table(appointment_data, colWidths=col_widths, repeatRows=1)
    
    # Style the table
    table_style = [
        ('BACKGROUND', (0, 0), (-1, 0), colors.lightgrey),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.black),
        ('ALIGN', (0, 0), (-1, 0), 'CENTER'),
        ('ALIGN', (0, 1), (0, -1), 'LEFT'),
        ('ALIGN', (1, 1), (1, -1), 'LEFT'),
        ('ALIGN', (2, 1), (2, -1), 'LEFT'),
        ('ALIGN', (3, 1), (3, -1), 'LEFT'),
        ('ALIGN', (4, 1), (4, -1), 'LEFT'),
        ('ALIGN', (5, 1), (5, -1), 'CENTER'),
        ('ALIGN', (6, 1), (6, -1), 'RIGHT'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, -1), 8),
        ('GRID', (0, 0), (-1, -1), 1, colors.black),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
    ]
    
    appointment_table.setStyle(TableStyle(table_style))
    content.append(appointment_table)
    
    # Add footer with timestamp
    content.append(Spacer(1, 0.5*inch))
    footer_text = f"Report generated on {datetime.now().strftime('%B %d, %Y at %I:%M %p')}"
    content.append(Paragraph(footer_text, styles['Normal']))
    
    # Build the PDF
    doc.build(content)
    
    # Get the PDF data
    pdf_data = buffer.getvalue()
    buffer.close()
    
    return pdf_data


def generate_appointment_summary_csv(start_date=None, end_date=None, status=None, practitioner_id=None):
    """
    Generate a comprehensive appointment summary report as CSV
    
    Args:
        start_date (datetime): Start date for appointments to include
        end_date (datetime): End date for appointments to include
        status (str): Filter by appointment status (e.g., 'scheduled', 'completed')
        practitioner_id (int): Filter by practitioner/staff ID
        
    Returns:
        bytes: CSV file as bytes
    """
    # Set default date range to current month if not specified
    if not start_date:
        start_date = datetime.now().replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    if not end_date:
        # Get last day of current month
        next_month = start_date.replace(month=start_date.month % 12 + 1, 
                                      year=start_date.year + (start_date.month == 12))
        end_date = next_month.replace(day=1) - timedelta(days=1)
        end_date = end_date.replace(hour=23, minute=59, second=59)
    
    # Build query for appointments
    query = db.session.query(
        Appointment,
        Client,
        User,
        Room
    ).join(
        Client, Appointment.client_id == Client.id
    ).outerjoin(
        User, Appointment.staff_id == User.id
    ).outerjoin(
        Room, Appointment.room_id == Room.id
    ).filter(
        Appointment.start_time.between(start_date, end_date)
    )
    
    # Apply filters if provided
    if status:
        query = query.filter(Appointment.status == status)
    if practitioner_id:
        query = query.filter(Appointment.staff_id == practitioner_id)
    
    # Order by date
    query = query.order_by(Appointment.start_time)
    
    # Get results
    appointments = query.all()
    
    # Create CSV buffer
    output = io.StringIO()
    writer = csv.writer(output)
    
    # Write header row
    writer.writerow([
        'Date', 'Start Time', 'End Time', 'Client Name', 'Client Email', 'Service',
        'Practitioner', 'Room', 'Status', 'Price', 'Notes', 'Reminder Sent'
    ])
    
    # Write appointment rows
    for appointment, client, staff, room in appointments:
        # Get services for this appointment
        services = []
        appointment_revenue = 0
        
        # Get services for this appointment
        appt_services = AppointmentService.query.filter_by(appointment_id=appointment.id).all()
        
        for appt_service in appt_services:
            service = Service.query.get(appt_service.service_id)
            if service:
                services.append(service.name)
                appointment_revenue += appt_service.price
                
        # Format date and times
        date = appointment.start_time.strftime('%Y-%m-%d')
        start_time = appointment.start_time.strftime('%I:%M %p')
        end_time = appointment.end_time.strftime('%I:%M %p')
        
        # Get client info
        client_name = f"{client.first_name} {client.last_name}"
        client_email = client.email
        
        # Get staff name
        staff_name = staff.username if staff else "Unassigned"
        
        # Get room name
        room_name = room.name if room else "Unassigned"
        
        # Join services with commas
        service_text = ", ".join(services) if services else "No services"
        
        # Add row
        writer.writerow([
            date,
            start_time,
            end_time,
            client_name,
            client_email,
            service_text,
            staff_name,
            room_name,
            appointment.status.capitalize(),
            f"${appointment_revenue:.2f}",
            appointment.notes if appointment.notes else "",
            "Yes" if appointment.reminder_sent else "No"
        ])
    
    # Get CSV data
    csv_data = output.getvalue()
    output.close()
    
    return csv_data.encode('utf-8')  # Convert to bytes