/**
 * Appointment POS Integration Module
 * 
 * This module provides functionality to check in/out appointments 
 * and add appointment services to the POS cart.
 */

document.addEventListener('DOMContentLoaded', function() {
    // Context menu functionality for appointments
    let selectedAppointmentId = null;
    
    // Event delegation for right click on appointments
    $(document).on('contextmenu', '.appointment-card, .daily-appointment', function(e) {
        e.preventDefault();
        
        // Store appointment id for later use
        selectedAppointmentId = $(this).data('appointment-id');
        
        // Position and show the context menu
        $('.appointment-context-menu').css({
            top: e.pageY + 'px',
            left: e.pageX + 'px'
        }).show();
        
        // Add active class to clicked appointment
        $('.appointment-card, .daily-appointment').removeClass('active');
        $(this).addClass('active');
    });
    
    // Hide context menu when clicking elsewhere
    $(document).on('click', function(e) {
        if (!$(e.target).closest('.appointment-context-menu').length) {
            $('.appointment-context-menu').hide();
        }
    });
    
    // Keyboard shortcut to hide context menu (Escape key)
    $(document).on('keydown', function(e) {
        if (e.key === 'Escape') {
            $('.appointment-context-menu').hide();
        }
    });
    
    // View appointment details
    $('.view-appointment').on('click', function() {
        if (selectedAppointmentId) {
            window.location.href = `/appointment/${selectedAppointmentId}`;
        }
        $('.appointment-context-menu').hide();
    });
    
    // Edit appointment
    $('.edit-appointment').on('click', function() {
        if (selectedAppointmentId) {
            window.location.href = `/appointment/${selectedAppointmentId}/edit`;
        }
        $('.appointment-context-menu').hide();
    });
    
    // Check in appointment
    $('.check-in-appointment').on('click', function() {
        if (selectedAppointmentId) {
            checkInAppointment(selectedAppointmentId);
        }
        $('.appointment-context-menu').hide();
    });
    
    // Check out appointment
    $('.check-out-appointment').on('click', function() {
        if (selectedAppointmentId) {
            checkOutAppointment(selectedAppointmentId);
        }
        $('.appointment-context-menu').hide();
    });
    
    // Add to POS
    $('.add-to-pos').on('click', function() {
        if (selectedAppointmentId) {
            addToPOS(selectedAppointmentId);
        }
        $('.appointment-context-menu').hide();
    });
    
    // Send reminder
    $('.send-reminder').on('click', function() {
        if (selectedAppointmentId) {
            sendReminder(selectedAppointmentId);
        }
        $('.appointment-context-menu').hide();
    });
    
    // Move appointment
    $('.move-appointment').on('click', function() {
        if (selectedAppointmentId) {
            // This functionality is handled in appointment-drag-drop.js
            // Just trigger the move mode
        }
        $('.appointment-context-menu').hide();
    });
    
    // Reschedule appointment
    $('.reschedule-appointment').on('click', function() {
        if (selectedAppointmentId) {
            $('#reschedule-appointment-id').val(selectedAppointmentId);
            $('#reschedule-modal').modal('show');
        }
        $('.appointment-context-menu').hide();
    });
    
    // Cancel appointment
    $('.cancel-appointment').on('click', function() {
        if (selectedAppointmentId) {
            if (confirm('Are you sure you want to cancel this appointment?')) {
                cancelAppointment(selectedAppointmentId);
            }
        }
        $('.appointment-context-menu').hide();
    });
    
    // Functions to handle appointment actions
    
    // Check in appointment
    function checkInAppointment(appointmentId) {
        showLoading();
        
        fetch('/api/appointments/check-in', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({ appointment_id: appointmentId })
        })
        .then(response => response.json())
        .then(data => {
            hideLoading();
            
            if (data.success) {
                showToast('Client checked in successfully', 'success');
                
                // Update the UI to reflect the change
                const appointmentElement = $(`.appointment-card[data-appointment-id="${appointmentId}"], .daily-appointment[data-appointment-id="${appointmentId}"]`);
                
                // Remove old status classes
                appointmentElement.removeClass('status-scheduled status-checked-in status-completed status-cancelled');
                
                // Add the new status class
                appointmentElement.addClass('status-checked-in');
                
                // Add check-in status indicator if not already present
                if (!appointmentElement.find('.check-in-status').length) {
                    appointmentElement.append('<div class="status-indicator check-in-status"><i class="fas fa-check-circle"></i></div>');
                }
            } else {
                showToast(data.message || 'Failed to check in client', 'danger');
            }
        })
        .catch(error => {
            hideLoading();
            console.error('Error checking in client:', error);
            showToast('An error occurred while checking in the client', 'danger');
        });
    }
    
    // Check out appointment
    function checkOutAppointment(appointmentId) {
        showLoading();
        
        fetch('/api/appointments/check-out', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({ appointment_id: appointmentId })
        })
        .then(response => response.json())
        .then(data => {
            hideLoading();
            
            if (data.success) {
                showToast('Client checked out successfully', 'success');
                
                // Update the UI to reflect the change
                const appointmentElement = $(`.appointment-card[data-appointment-id="${appointmentId}"], .daily-appointment[data-appointment-id="${appointmentId}"]`);
                
                // Remove old status classes
                appointmentElement.removeClass('status-scheduled status-checked-in status-completed status-cancelled');
                
                // Add the new status class
                appointmentElement.addClass('status-completed');
                
                // Ask if user wants to proceed to payment
                if (confirm('Appointment completed. Would you like to proceed to payment?')) {
                    addToPOS(appointmentId);
                }
            } else {
                showToast(data.message || 'Failed to check out client', 'danger');
            }
        })
        .catch(error => {
            hideLoading();
            console.error('Error checking out client:', error);
            showToast('An error occurred while checking out the client', 'danger');
        });
    }
    
    // Add appointment to POS
    function addToPOS(appointmentId) {
        showLoading();
        
        fetch('/api/appointments/add-to-pos', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({ appointment_id: appointmentId })
        })
        .then(response => response.json())
        .then(data => {
            hideLoading();
            
            if (data.success) {
                // Redirect to the POS page with the cart
                window.location.href = data.redirect_url;
            } else {
                showToast(data.message || 'Failed to add services to POS', 'danger');
            }
        })
        .catch(error => {
            hideLoading();
            console.error('Error adding services to POS:', error);
            showToast('An error occurred while adding services to POS', 'danger');
        });
    }
    
    // Send reminder for appointment
    function sendReminder(appointmentId) {
        showLoading();
        
        fetch('/api/appointments/send-reminder', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({ appointment_id: appointmentId })
        })
        .then(response => response.json())
        .then(data => {
            hideLoading();
            
            if (data.success) {
                showToast('Reminder sent successfully', 'success');
                
                // Update the UI to show the reminder was sent
                const appointmentElement = $(`.appointment-card[data-appointment-id="${appointmentId}"], .daily-appointment[data-appointment-id="${appointmentId}"]`);
                
                // Add reminder sent indicator if not already present
                if (!appointmentElement.find('.reminder-sent-indicator').length) {
                    appointmentElement.append('<div class="reminder-sent-indicator"><i class="fas fa-bell text-warning"></i></div>');
                }
            } else {
                showToast(data.message || 'Failed to send reminder', 'danger');
            }
        })
        .catch(error => {
            hideLoading();
            console.error('Error sending reminder:', error);
            showToast('An error occurred while sending the reminder', 'danger');
        });
    }
    
    // Cancel appointment
    function cancelAppointment(appointmentId) {
        showLoading();
        
        fetch('/api/appointments/cancel', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({ appointment_id: appointmentId })
        })
        .then(response => response.json())
        .then(data => {
            hideLoading();
            
            if (data.success) {
                showToast('Appointment cancelled successfully', 'success');
                
                // Update the UI to reflect the cancellation
                const appointmentElement = $(`.appointment-card[data-appointment-id="${appointmentId}"], .daily-appointment[data-appointment-id="${appointmentId}"]`);
                
                // Remove old status classes
                appointmentElement.removeClass('status-scheduled status-checked-in status-completed status-cancelled');
                
                // Add the cancelled status class
                appointmentElement.addClass('status-cancelled');
            } else {
                showToast(data.message || 'Failed to cancel appointment', 'danger');
            }
        })
        .catch(error => {
            hideLoading();
            console.error('Error cancelling appointment:', error);
            showToast('An error occurred while cancelling the appointment', 'danger');
        });
    }
    
    // Utility functions
    
    // Show loading spinner
    function showLoading() {
        if (!$('#loading-spinner').length) {
            $('body').append('<div id="loading-spinner" class="loading-overlay"><div class="spinner-border text-primary" role="status"><span class="visually-hidden">Loading...</span></div></div>');
        }
        $('#loading-spinner').show();
    }
    
    // Hide loading spinner
    function hideLoading() {
        $('#loading-spinner').hide();
    }
    
    // Show toast notification
    function showToast(message, type = 'info') {
        // Create toast container if it doesn't exist
        if (!$('#toast-container').length) {
            $('body').append('<div id="toast-container" class="position-fixed bottom-0 end-0 p-3" style="z-index: 9999;"></div>');
        }
        
        // Create a unique ID for this toast
        const toastId = 'toast-' + Date.now();
        
        // Create toast element
        const toast = `
            <div id="${toastId}" class="toast align-items-center text-white bg-${type} border-0" role="alert" aria-live="assertive" aria-atomic="true">
                <div class="d-flex">
                    <div class="toast-body">
                        ${message}
                    </div>
                    <button type="button" class="btn-close btn-close-white me-2 m-auto" data-bs-dismiss="toast" aria-label="Close"></button>
                </div>
            </div>
        `;
        
        // Add toast to container
        $('#toast-container').append(toast);
        
        // Initialize and show toast
        const toastElement = new bootstrap.Toast(document.getElementById(toastId), {
            autohide: true,
            delay: 5000
        });
        
        toastElement.show();
        
        // Remove toast element after it's hidden
        $(`#${toastId}`).on('hidden.bs.toast', function() {
            $(this).remove();
        });
    }
});