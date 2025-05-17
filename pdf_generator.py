"""
PDF Generation Utilities for Invoices and Receipts

This module provides functions to generate PDF invoices and receipts
for appointments, transactions, and other billable items.
"""

import os
import tempfile
from datetime import datetime
from flask import render_template
import pdfkit
from app import app
from models import Client, Appointment, AppointmentService, Transaction, TransactionItem
from utils_appointment import exclude_setup_cleanup_from_invoice

def generate_invoice_html(transaction=None, appointment=None, preview=False):
    """
    Generate an HTML invoice that can be converted to PDF
    
    Args:
        transaction: Transaction object if the invoice is for a completed transaction
        appointment: Appointment object if creating a preview invoice for an appointment
        preview: Boolean indicating if this is a preview invoice
        
    Returns:
        str: HTML content of the invoice
    """
    # Get the client
    client = None
    items = []
    subtotal = 0
    tax = 0
    total = 0
    tip = 0
    discount = 0
    payment_method = None
    transaction_date = datetime.now()
    transaction_id = None
    appointment_id = None
    
    if transaction:
        # Use transaction data
        client = transaction.client
        transaction_id = transaction.id
        appointment_id = transaction.appointment_id
        
        # Get transaction items, excluding setup/cleanup if needed
        items = transaction.items
        if appointment_id:
            items = exclude_setup_cleanup_from_invoice(items)
        
        # Calculate totals
        subtotal = transaction.subtotal
        tax = transaction.tax
        tip = transaction.tip
        discount = transaction.discount
        total = transaction.total
        payment_method = transaction.payment_method
        transaction_date = transaction.transaction_date
    
    elif appointment:
        # Create a preview invoice
        client = appointment.client
        appointment_id = appointment.id
        
        # Get services from appointment, excluding setup/cleanup
        appointment_services = appointment.appointment_services
        appointment_services = exclude_setup_cleanup_from_invoice(appointment_services)
        
        # Convert to a format similar to transaction items
        for service in appointment_services:
            items.append({
                'name': service.service.name,
                'quantity': 1,
                'price': service.price,
                'total': service.price
            })
        
        # Calculate totals
        subtotal = sum(item['total'] for item in items)
        tax_rate = 0.04  # 4% tax
        tax = subtotal * tax_rate
        total = subtotal + tax
    
    # Generate the HTML using the invoice template
    html_content = render_template(
        'invoice_template.html',
        client=client,
        items=items,
        subtotal=subtotal,
        tax=tax,
        tip=tip,
        discount=discount,
        total=total,
        payment_method=payment_method,
        transaction_date=transaction_date,
        transaction_id=transaction_id,
        appointment_id=appointment_id,
        preview=preview,
        current_date=datetime.now()
    )
    
    return html_content

def generate_receipt_html(transaction):
    """
    Generate an HTML receipt that can be converted to PDF
    
    Args:
        transaction: Transaction object for the receipt
        
    Returns:
        str: HTML content of the receipt
    """
    # Get transaction details
    client = transaction.client
    items = transaction.items
    
    # Filter out setup/cleanup items if this is for an appointment
    if transaction.appointment_id:
        items = exclude_setup_cleanup_from_invoice(items)
    
    # Generate the HTML using the receipt template
    html_content = render_template(
        'receipt_template.html',
        client=client,
        items=items,
        subtotal=transaction.subtotal,
        tax=transaction.tax,
        tip=transaction.tip,
        discount=transaction.discount,
        total=transaction.total,
        payment_method=transaction.payment_method,
        transaction_date=transaction.transaction_date,
        transaction_id=transaction.id,
        appointment_id=transaction.appointment_id,
        current_date=datetime.now()
    )
    
    return html_content

def html_to_pdf(html_content):
    """
    Convert HTML content to a PDF document
    
    Args:
        html_content: HTML string to convert
        
    Returns:
        bytes: PDF file content as bytes
    """
    # Create a temporary file for the HTML
    with tempfile.NamedTemporaryFile(suffix='.html', delete=False) as temp_html:
        temp_html.write(html_content.encode('utf-8'))
        temp_html_path = temp_html.name
    
    try:
        # Configure pdfkit options
        options = {
            'page-size': 'Letter',
            'margin-top': '0.75in',
            'margin-right': '0.75in',
            'margin-bottom': '0.75in',
            'margin-left': '0.75in',
            'encoding': 'UTF-8',
            'quiet': ''
        }
        
        # Generate the PDF
        pdf_content = pdfkit.from_file(temp_html_path, False, options=options)
        return pdf_content
    
    finally:
        # Clean up the temporary file
        if os.path.exists(temp_html_path):
            os.unlink(temp_html_path)

def generate_invoice_pdf(transaction=None, appointment=None, preview=False):
    """
    Generate a PDF invoice
    
    Args:
        transaction: Transaction object if the invoice is for a completed transaction
        appointment: Appointment object if creating a preview invoice for an appointment
        preview: Boolean indicating if this is a preview invoice
        
    Returns:
        bytes: PDF file content as bytes
    """
    html_content = generate_invoice_html(transaction, appointment, preview)
    return html_to_pdf(html_content)

def generate_receipt_pdf(transaction):
    """
    Generate a PDF receipt
    
    Args:
        transaction: Transaction object for the receipt
        
    Returns:
        bytes: PDF file content as bytes
    """
    html_content = generate_receipt_html(transaction)
    return html_to_pdf(html_content)