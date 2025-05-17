"""
Export Routes for Aloha Light Center

This module provides routes for exporting data from the system in various formats.
"""
import io
from datetime import datetime, timedelta
from dateutil import parser

from flask import request, jsonify, send_file, make_response
from flask_login import login_required, current_user

from app import app
from appointment_export import generate_appointment_summary_pdf, generate_appointment_summary_csv


@app.route('/export/appointments/pdf', methods=['GET'])
@login_required
def export_appointments_pdf():
    """
    Generate and download a comprehensive appointment summary report as PDF
    
    Query parameters:
        start_date (str): Start date in format YYYY-MM-DD
        end_date (str): End date in format YYYY-MM-DD
        status (str): Filter by appointment status
        practitioner_id (int): Filter by practitioner ID
    """
    try:
        # Get query parameters
        start_date_str = request.args.get('start_date')
        end_date_str = request.args.get('end_date')
        status = request.args.get('status')
        practitioner_id = request.args.get('practitioner_id')
        
        # Parse dates if provided
        start_date = parser.parse(start_date_str) if start_date_str else None
        end_date = parser.parse(end_date_str) if end_date_str else None
        
        # If end_date is just a date (without time), set it to end of day
        if end_date and end_date.hour == 0 and end_date.minute == 0 and end_date.second == 0:
            end_date = end_date.replace(hour=23, minute=59, second=59)
        
        # Parse practitioner_id if provided
        if practitioner_id and practitioner_id.isdigit():
            practitioner_id = int(practitioner_id)
        else:
            practitioner_id = None
        
        # Generate the PDF
        pdf_data = generate_appointment_summary_pdf(
            start_date=start_date,
            end_date=end_date,
            status=status,
            practitioner_id=practitioner_id
        )
        
        # Create filename
        date_range = f"{start_date.strftime('%Y%m%d')}-{end_date.strftime('%Y%m%d')}" if start_date and end_date else "all"
        status_str = f"_{status}" if status else ""
        filename = f"appointments_{date_range}{status_str}.pdf"
        
        # Return the PDF
        return send_file(
            io.BytesIO(pdf_data),
            mimetype='application/pdf',
            as_attachment=True,
            download_name=filename
        )
    
    except Exception as e:
        app.logger.error(f"Error generating appointment PDF: {str(e)}")
        return jsonify({
            'success': False,
            'error': f"Error generating PDF: {str(e)}"
        }), 500


@app.route('/export/appointments/csv', methods=['GET'])
@login_required
def export_appointments_csv():
    """
    Generate and download a comprehensive appointment summary report as CSV
    
    Query parameters:
        start_date (str): Start date in format YYYY-MM-DD
        end_date (str): End date in format YYYY-MM-DD
        status (str): Filter by appointment status
        practitioner_id (int): Filter by practitioner ID
    """
    try:
        # Get query parameters
        start_date_str = request.args.get('start_date')
        end_date_str = request.args.get('end_date')
        status = request.args.get('status')
        practitioner_id = request.args.get('practitioner_id')
        
        # Parse dates if provided
        start_date = parser.parse(start_date_str) if start_date_str else None
        end_date = parser.parse(end_date_str) if end_date_str else None
        
        # If end_date is just a date (without time), set it to end of day
        if end_date and end_date.hour == 0 and end_date.minute == 0 and end_date.second == 0:
            end_date = end_date.replace(hour=23, minute=59, second=59)
        
        # Parse practitioner_id if provided
        if practitioner_id and practitioner_id.isdigit():
            practitioner_id = int(practitioner_id)
        else:
            practitioner_id = None
        
        # Generate the CSV
        csv_data = generate_appointment_summary_csv(
            start_date=start_date,
            end_date=end_date,
            status=status,
            practitioner_id=practitioner_id
        )
        
        # Create filename
        date_range = f"{start_date.strftime('%Y%m%d')}-{end_date.strftime('%Y%m%d')}" if start_date and end_date else "all"
        status_str = f"_{status}" if status else ""
        filename = f"appointments_{date_range}{status_str}.csv"
        
        # Return the CSV
        response = make_response(csv_data)
        response.headers["Content-Disposition"] = f"attachment; filename={filename}"
        response.headers["Content-type"] = "text/csv"
        
        return response
    
    except Exception as e:
        app.logger.error(f"Error generating appointment CSV: {str(e)}")
        return jsonify({
            'success': False,
            'error': f"Error generating CSV: {str(e)}"
        }), 500


# One-click current month export
@app.route('/export/appointments/current-month', methods=['GET'])
@login_required
def export_appointments_current_month():
    """One-click export of the current month's appointments as PDF or CSV"""
    try:
        # Get current month's date range
        today = datetime.now()
        start_date = today.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        
        # Get last day of current month
        if today.month == 12:
            end_date = datetime(today.year + 1, 1, 1) - timedelta(days=1)
        else:
            end_date = datetime(today.year, today.month + 1, 1) - timedelta(days=1)
        
        end_date = end_date.replace(hour=23, minute=59, second=59)
        
        # Default to PDF format
        format_type = request.args.get('format', 'pdf')
        
        if format_type.lower() == 'csv':
            # Generate CSV
            csv_data = generate_appointment_summary_csv(
                start_date=start_date,
                end_date=end_date
            )
            
            # Create filename
            month_name = start_date.strftime('%B_%Y').lower()
            filename = f"appointments_{month_name}.csv"
            
            # Return the CSV
            response = make_response(csv_data)
            response.headers["Content-Disposition"] = f"attachment; filename={filename}"
            response.headers["Content-type"] = "text/csv"
            
            return response
        else:
            # Generate PDF
            pdf_data = generate_appointment_summary_pdf(
                start_date=start_date,
                end_date=end_date
            )
            
            # Create filename
            month_name = start_date.strftime('%B_%Y').lower()
            filename = f"appointments_{month_name}.pdf"
            
            # Return the PDF
            return send_file(
                io.BytesIO(pdf_data),
                mimetype='application/pdf',
                as_attachment=True,
                download_name=filename
            )
    
    except Exception as e:
        app.logger.error(f"Error generating current month export: {str(e)}")
        return jsonify({
            'success': False,
            'error': f"Error generating export: {str(e)}"
        }), 500


# One-click current week export
@app.route('/export/appointments/current-week', methods=['GET'])
@login_required
def export_appointments_current_week():
    """One-click export of the current week's appointments as PDF or CSV"""
    try:
        # Get current week's date range
        today = datetime.now()
        # Calculate the start of the week (Monday)
        start_date = today - timedelta(days=today.weekday())
        start_date = start_date.replace(hour=0, minute=0, second=0, microsecond=0)
        
        # End of the week (Sunday)
        end_date = start_date + timedelta(days=6)
        end_date = end_date.replace(hour=23, minute=59, second=59)
        
        # Default to PDF format
        format_type = request.args.get('format', 'pdf')
        
        if format_type.lower() == 'csv':
            # Generate CSV
            csv_data = generate_appointment_summary_csv(
                start_date=start_date,
                end_date=end_date
            )
            
            # Create filename
            week_start = start_date.strftime('%Y%m%d')
            week_end = end_date.strftime('%Y%m%d')
            filename = f"appointments_week_{week_start}_{week_end}.csv"
            
            # Return the CSV
            response = make_response(csv_data)
            response.headers["Content-Disposition"] = f"attachment; filename={filename}"
            response.headers["Content-type"] = "text/csv"
            
            return response
        else:
            # Generate PDF
            pdf_data = generate_appointment_summary_pdf(
                start_date=start_date,
                end_date=end_date
            )
            
            # Create filename
            week_start = start_date.strftime('%Y%m%d')
            week_end = end_date.strftime('%Y%m%d')
            filename = f"appointments_week_{week_start}_{week_end}.pdf"
            
            # Return the PDF
            return send_file(
                io.BytesIO(pdf_data),
                mimetype='application/pdf',
                as_attachment=True,
                download_name=filename
            )
    
    except Exception as e:
        app.logger.error(f"Error generating current week export: {str(e)}")
        return jsonify({
            'success': False,
            'error': f"Error generating export: {str(e)}"
        }), 500


# Export appointments for custom date range
@app.route('/export/appointments/custom', methods=['POST'])
@login_required
def export_appointments_custom():
    """Export appointments for a custom date range"""
    try:
        # Get request data
        data = request.json or {}
        
        start_date_str = data.get('start_date') if data else None
        end_date_str = data.get('end_date') if data else None
        status = data.get('status') if data else None
        practitioner_id = data.get('practitioner_id') if data else None
        format_type = data.get('format', 'pdf') if data else 'pdf'
        
        # Parse dates
        start_date = parser.parse(start_date_str) if start_date_str else None
        end_date = parser.parse(end_date_str) if end_date_str else None
        
        # If end_date is just a date (without time), set it to end of day
        if end_date and end_date.hour == 0 and end_date.minute == 0 and end_date.second == 0:
            end_date = end_date.replace(hour=23, minute=59, second=59)
        
        # Parse practitioner_id if provided
        if practitioner_id and isinstance(practitioner_id, str) and practitioner_id.isdigit():
            practitioner_id = int(practitioner_id)
        
        if format_type.lower() == 'csv':
            # Generate CSV
            csv_data = generate_appointment_summary_csv(
                start_date=start_date,
                end_date=end_date,
                status=status,
                practitioner_id=practitioner_id
            )
            
            # Create filename
            date_range = f"{start_date.strftime('%Y%m%d')}-{end_date.strftime('%Y%m%d')}" if start_date and end_date else "custom"
            status_str = f"_{status}" if status else ""
            filename = f"appointments_{date_range}{status_str}.csv"
            
            # Return the CSV
            response = make_response(csv_data)
            response.headers["Content-Disposition"] = f"attachment; filename={filename}"
            response.headers["Content-type"] = "text/csv"
            
            return response
        else:
            # Generate PDF
            pdf_data = generate_appointment_summary_pdf(
                start_date=start_date,
                end_date=end_date,
                status=status,
                practitioner_id=practitioner_id
            )
            
            # Create filename
            date_range = f"{start_date.strftime('%Y%m%d')}-{end_date.strftime('%Y%m%d')}" if start_date and end_date else "custom"
            status_str = f"_{status}" if status else ""
            filename = f"appointments_{date_range}{status_str}.pdf"
            
            # Return the PDF
            return send_file(
                io.BytesIO(pdf_data),
                mimetype='application/pdf',
                as_attachment=True,
                download_name=filename
            )
    
    except Exception as e:
        app.logger.error(f"Error generating custom export: {str(e)}")
        return jsonify({
            'success': False,
            'error': f"Error generating export: {str(e)}"
        }), 500