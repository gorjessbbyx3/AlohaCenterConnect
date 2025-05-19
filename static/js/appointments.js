// Appointments Calendar JavaScript

document.addEventListener('DOMContentLoaded', function() {
    // Initialize appointment details modal functionality
    setupAppointmentDetailsModal();
    
    // Set up navigation buttons
    setupNavigationButtons();
    
    // Set up view type switching
    setupViewTypeSwitching();
    
    // Set up filtering
    setupFilterButtons();
    
    // Set up reminder filtering
    setupReminderFilterButtons();
    
    // Set up send reminders button
    setupSendRemindersButton();
    
    // Initialize reminder log modal and settings
    initReminderLogModal();
    
    // Initialize tooltips
    initializeTooltips();
    
    // Initialize group room booking features
    initializeGroupRoomBooking();
});

function setupAppointmentDetailsModal() {
    const appointmentDetailsModal = document.getElementById('appointment-details-modal');
    if (appointmentDetailsModal) {
        appointmentDetailsModal.addEventListener('show.bs.modal', function(event) {
            const button = event.relatedTarget;
            const appointmentId = button.getAttribute('data-appointment-id');
            const modalBody = this.querySelector('.modal-body');
            
            // AJAX request to get appointment details
            fetch(`/appointment/${appointmentId}/details`)
                .then(response => response.text())
                .then(data => {
                    modalBody.innerHTML = data;
                })
                .catch(error => {
                    console.error('Error fetching appointment details:', error);
                    modalBody.innerHTML = '<div class="alert alert-danger">Error loading appointment details</div>';
                });
        });
    }
}

function setupNavigationButtons() {
    // Setup navigation buttons
    const prevWeekBtn = document.getElementById('prev-week-btn');
    if (prevWeekBtn) {
        prevWeekBtn.addEventListener('click', function() {
            const startDate = new URLSearchParams(window.location.search).get('start_date');
            const date = startDate ? new Date(startDate) : new Date();
            date.setDate(date.getDate() - 7);
            window.location.href = `/appointments?start_date=${date.toISOString().split('T')[0]}`;
        });
    }
    
    const nextWeekBtn = document.getElementById('next-week-btn');
    if (nextWeekBtn) {
        nextWeekBtn.addEventListener('click', function() {
            const startDate = new URLSearchParams(window.location.search).get('start_date');
            const date = startDate ? new Date(startDate) : new Date();
            date.setDate(date.getDate() + 7);
            window.location.href = `/appointments?start_date=${date.toISOString().split('T')[0]}`;
        });
    }
    
    const todayBtn = document.getElementById('today-btn');
    if (todayBtn) {
        todayBtn.addEventListener('click', function() {
            window.location.href = '/appointments';
        });
    }
    
    const refreshBtn = document.getElementById('refresh-btn');
    if (refreshBtn) {
        refreshBtn.addEventListener('click', function() {
            console.log('Refreshing appointments...');
            window.location.reload();
        });
    }
}

function setupViewTypeSwitching() {
    // Handle next/previous day navigation
    document.querySelectorAll('.prev-day-btn, .next-day-btn').forEach(btn => {
        btn.addEventListener('click', function() {
            const isNext = this.classList.contains('next-day-btn');
            const currentDate = new Date(document.querySelector('.day-title h4').textContent);
            
            // Add or subtract one day
            currentDate.setDate(currentDate.getDate() + (isNext ? 1 : -1));
            
            // Format date for URL
            const dateStr = currentDate.toISOString().split('T')[0].replace(/-/g, '');
            window.location.href = `/appointments?start_date=${dateStr}`;
        });
    });

    // Handle view type switching
    document.querySelectorAll('.view-type-option').forEach(option => {
        option.addEventListener('click', function(e) {
            e.preventDefault();
            const viewType = this.getAttribute('data-view-type');
            
            // Update active state in dropdown
            document.querySelectorAll('.view-type-option').forEach(item => {
                item.classList.remove('active');
            });
            this.classList.add('active');
            
            // Hide all view containers
            document.querySelectorAll('.view-container').forEach(container => {
                container.style.display = 'none';
            });
            
            // Show the selected view container
            const selectedView = document.querySelector(`.view-container[data-view-type="${viewType}"]`);
            if (selectedView) {
                selectedView.style.display = 'block';
            }
            
            // Store the preference in local storage
            localStorage.setItem('preferred_view_type', viewType);
        });
    });
    
    // Load preferred view type from local storage
    const preferredViewType = localStorage.getItem('preferred_view_type');
    if (preferredViewType) {
        const viewOption = document.querySelector(`.view-type-option[data-view-type="${preferredViewType}"]`);
        if (viewOption) {
            viewOption.click();
        }
    }
}

function setupFilterButtons() {
    // Setup filter buttons
    document.querySelectorAll('[data-filter]').forEach(link => {
        link.addEventListener('click', function(e) {
            e.preventDefault();
            const filter = this.getAttribute('data-filter');
            
            // Remove active class from all filter options
            document.querySelectorAll('[data-filter]').forEach(item => {
                item.classList.remove('active');
            });
            
            // Add active class to the clicked filter
            this.classList.add('active');
            
            // Apply the filter
            if (filter === 'all') {
                // Show all appointments in all views
                document.querySelectorAll('.appointment-card, .daily-appointment, .appointment-row').forEach(item => {
                    item.style.display = '';
                });
            } else {
                // Weekly view filtering
                document.querySelectorAll('.appointment-card').forEach(card => {
                    if (card.classList.contains(`status-${filter}`)) {
                        card.style.display = '';
                    } else {
                        card.style.display = 'none';
                    }
                });
                
                // Daily view filtering
                document.querySelectorAll('.daily-appointment').forEach(appt => {
                    if (appt.classList.contains(`status-${filter}`)) {
                        appt.style.display = '';
                    } else {
                        appt.style.display = 'none';
                    }
                });
                
                // List view filtering
                document.querySelectorAll('.appointment-row').forEach(row => {
                    if (row.classList.contains(`status-${filter}-row`)) {
                        row.style.display = '';
                    } else {
                        row.style.display = 'none';
                    }
                });
            }
        });
    });
}

// Setup the reminder filter buttons to filter appointments by reminder status
function setupReminderFilterButtons() {
    // Setup reminder filter buttons
    document.querySelectorAll('[data-reminder-filter]').forEach(link => {
        link.addEventListener('click', function(e) {
            e.preventDefault();
            const filterType = this.getAttribute('data-reminder-filter');
            
            // Remove active class from all reminder filter options
            document.querySelectorAll('[data-reminder-filter]').forEach(item => {
                item.classList.remove('active');
            });
            
            // Add active class to the clicked filter
            this.classList.add('active');
            
            // Apply the reminder filter
            applyReminderFilter(filterType);
        });
    });
}

// Apply the reminder filter to appointment elements
function applyReminderFilter(filterType) {
    if (filterType === 'all') {
        // Show all appointments 
        document.querySelectorAll('.appointment-card, .daily-appointment, .appointment-row').forEach(item => {
            // If there's an active status filter, we need to respect it
            if (!item.style.display || item.style.display === '') {
                item.style.display = '';
            }
        });
    } else if (filterType === 'sent') {
        // Show only appointments with reminders sent
        
        // Weekly view
        document.querySelectorAll('.appointment-card').forEach(card => {
            if (card.querySelector('.reminder-sent-indicator:not(.d-none)')) {
                card.style.display = '';
            } else {
                card.style.display = 'none';
            }
        });
        
        // Daily view
        document.querySelectorAll('.daily-appointment').forEach(appt => {
            if (appt.querySelector('.reminder-sent-indicator:not(.d-none)')) {
                appt.style.display = '';
            } else {
                appt.style.display = 'none';
            }
        });
        
        // List view
        document.querySelectorAll('.appointment-row').forEach(row => {
            if (row.querySelector('.reminder-sent-indicator:not(.d-none)')) {
                row.style.display = '';
            } else {
                row.style.display = 'none';
            }
        });
    } else if (filterType === 'not-sent') {
        // Show only appointments without reminders sent
        
        // Weekly view
        document.querySelectorAll('.appointment-card').forEach(card => {
            if (!card.querySelector('.reminder-sent-indicator:not(.d-none)')) {
                card.style.display = '';
            } else {
                card.style.display = 'none';
            }
        });
        
        // Daily view
        document.querySelectorAll('.daily-appointment').forEach(appt => {
            if (!appt.querySelector('.reminder-sent-indicator:not(.d-none)')) {
                appt.style.display = '';
            } else {
                appt.style.display = 'none';
            }
        });
        
        // List view
        document.querySelectorAll('.appointment-row').forEach(row => {
            if (!row.querySelector('.reminder-sent-indicator:not(.d-none)')) {
                row.style.display = '';
            } else {
                row.style.display = 'none';
            }
        });
    }
}

function setupSendRemindersButton() {
    const sendRemindersBtn = document.getElementById('send-reminders-btn');
    if (sendRemindersBtn) {
        sendRemindersBtn.addEventListener('click', function() {
            // Disable the button to prevent multiple clicks
            this.disabled = true;
            
            // Show a loading state
            const originalText = this.innerHTML;
            this.innerHTML = '<i class="fas fa-spinner fa-spin"></i> Sending...';
            
            // Build the request data and headers
            const headers = {
                'Content-Type': 'application/json'
            };
            
            // Add CSRF token if available
            const csrfToken = getCsrfToken();
            if (csrfToken) {
                headers['X-CSRFToken'] = csrfToken;
            }
            
            // Send AJAX request to trigger reminders
            fetch('/appointments/send-reminders', {
                method: 'POST',
                headers: headers,
                body: JSON.stringify({})  // Empty body, but proper JSON format
            })
            .then(response => response.json())
            .then(data => {
                // Reset button
                this.disabled = false;
                this.innerHTML = originalText;
                
                // Show notification
                if (data.success) {
                    // Get detailed info about sent reminders from the response
                    const details = data.details || {};
                    const total = details.total || 0;
                    const sent = details.sent || 0;
                    const failed = details.failed || 0;
                    
                    let message = data.message;
                    if (!message) {
                        if (sent > 0) {
                            message = `Successfully sent ${sent} reminder(s).`;
                            if (failed > 0) {
                                message += ` Failed to send ${failed} reminder(s).`;
                            }
                        } else if (total === 0) {
                            message = "No appointments need reminders at this time.";
                        } else {
                            message = "No reminders were sent.";
                        }
                    }
                    
                    showNotification('success', 'Reminders Sent', message);
                    
                    // Reload page after a short delay to show updated reminder indicators
                    setTimeout(() => {
                        window.location.reload();
                    }, 3000);
                    
                } else {
                    showNotification('error', 'Error', data.error || 'Failed to send reminders');
                }
            })
            .catch(error => {
                console.error('Error sending reminders:', error);
                this.disabled = false;
                this.innerHTML = originalText;
                showNotification('error', 'Error', 'Failed to send reminders. Check console for details.');
            });
        });
    }
}

// Helper function to show notifications
function showNotification(type, title, message) {
    // Create notification element
    const notification = document.createElement('div');
    notification.className = `alert alert-${type === 'success' ? 'success' : 'danger'} notification-toast`;
    notification.innerHTML = `
        <strong>${title}</strong>
        <p>${message}</p>
        <button type="button" class="btn-close" data-bs-dismiss="alert" aria-label="Close"></button>
    `;
    
    // Add to document
    document.body.appendChild(notification);
    
    // Auto-dismiss after 5 seconds
    setTimeout(() => {
        notification.classList.add('fade-out');
        setTimeout(() => {
            notification.remove();
        }, 500);
    }, 5000);
}

// Helper function to get CSRF token
function getCsrfToken() {
    const csrfCookie = document.cookie.split(';')
        .find(cookie => cookie.trim().startsWith('csrftoken='));
    
    if (csrfCookie) {
        return csrfCookie.split('=')[1];
    }
    
    // Fallback: try to get from meta tag
    const csrfMeta = document.querySelector('meta[name="csrf-token"]');
    if (csrfMeta) {
        return csrfMeta.getAttribute('content');
    }
    
    return '';
}

// Initialize Bootstrap tooltips
function initializeTooltips() {
    // Initialize all elements with data-bs-toggle="tooltip" attribute
    const tooltipTriggerList = document.querySelectorAll('[data-bs-toggle="tooltip"]');
    const tooltipList = [...tooltipTriggerList].map(tooltipTriggerEl => new bootstrap.Tooltip(tooltipTriggerEl));
}

// Initialize group room booking features
function initializeGroupRoomBooking() {
    // Get elements
    const roomSelect = document.getElementById('room_id');
    const groupBookingSection = document.getElementById('group-booking-section');
    const isGroupBookingCheckbox = document.getElementById('is_group_booking');
    const seatsBookingSection = document.getElementById('seats-booking-section');
    const seatsBookedSelect = document.getElementById('seats_booked');
    
    // Function to update group booking options based on selected room
    function updateGroupBookingOptions() {
        if (!roomSelect || !groupBookingSection) return;
        
        const selectedOption = roomSelect.options[roomSelect.selectedIndex];
        if (!selectedOption || !selectedOption.value) {
            groupBookingSection.style.display = 'none';
            return;
        }
        
        const roomCapacity = parseInt(selectedOption.getAttribute('data-capacity') || '1');
        
        // Only show group booking section for rooms with capacity > 1
        if (roomCapacity > 1) {
            groupBookingSection.style.display = 'block';
            
            // Update max seats in the dropdown based on room capacity
            if (seatsBookedSelect) {
                // Clear existing options
                seatsBookedSelect.innerHTML = '';
                
                // Add options based on room capacity (max 6)
                const maxSeats = Math.min(roomCapacity, 6);
                for (let i = 1; i <= maxSeats; i++) {
                    const option = document.createElement('option');
                    option.value = i;
                    option.textContent = i === 1 ? '1 seat' : i + ' seats';
                    seatsBookedSelect.appendChild(option);
                }
            }
        } else {
            groupBookingSection.style.display = 'none';
            // Reset group booking checkbox
            if (isGroupBookingCheckbox) {
                isGroupBookingCheckbox.checked = false;
            }
        }
    }
    
    // Add event listener to room select dropdown
    if (roomSelect) {
        roomSelect.addEventListener('change', updateGroupBookingOptions);
        
        // Initialize on page load
        updateGroupBookingOptions();
    }
    
    // Add event listener to group booking checkbox
    if (isGroupBookingCheckbox && seatsBookingSection) {
        isGroupBookingCheckbox.addEventListener('change', function() {
            seatsBookingSection.style.display = this.checked ? 'block' : 'none';
        });
    }
    
    // Handle the new appointment form submission
    const newAppointmentForm = document.getElementById('new-appointment-form');
    const saveAppointmentBtn = document.getElementById('save-appointment-btn');
    
    if (newAppointmentForm && saveAppointmentBtn) {
        // Add event listener to save button
        saveAppointmentBtn.addEventListener('click', function() {
            // Get form data
            const formData = new FormData(newAppointmentForm);
            
            // Handle group booking specific data
            if (isGroupBookingCheckbox && isGroupBookingCheckbox.checked) {
                formData.set('is_group_booking', 'true');
                
                // Ensure seats_booked has a value
                if (!formData.has('seats_booked')) {
                    formData.set('seats_booked', '1');
                }
            } else {
                formData.set('is_group_booking', 'false');
                formData.set('seats_booked', '1'); // Default to 1 seat
            }
            
            // Submit the form via AJAX
            fetch('/appointments/create', {
                method: 'POST',
                body: formData
            })
            .then(response => response.json())
            .then(data => {
                if (data.success) {
                    // Close the modal
                    const modal = bootstrap.Modal.getInstance(document.getElementById('new-appointment-modal'));
                    if (modal) {
                        modal.hide();
                    }
                    
                    // Show success message
                    showNotification('success', 'Success', data.message || 'Appointment created successfully');
                    
                    // Reload page after a short delay
                    setTimeout(() => {
                        window.location.reload();
                    }, 1500);
                } else {
                    // Show error message
                    showNotification('error', 'Error', data.error || 'Failed to create appointment');
                }
            })
            .catch(error => {
                console.error('Error creating appointment:', error);
                showNotification('error', 'Error', 'Failed to create appointment. Check console for details.');
            });
        });
    }
}

// Functions for the Reminder Log Modal
function initReminderLogModal() {
    const refreshLogBtn = document.getElementById('refresh-reminder-log');
    const exportLogBtn = document.getElementById('export-reminder-log');
    const dateRangeSelect = document.getElementById('reminder-log-date-range');
    const statusSelect = document.getElementById('reminder-log-status');
    
    if (refreshLogBtn) {
        refreshLogBtn.addEventListener('click', function() {
            loadReminderLogData();
        });
    }
    
    if (exportLogBtn) {
        exportLogBtn.addEventListener('click', function() {
            exportReminderLog();
        });
    }
    
    // Load log data when dropdown values change
    if (dateRangeSelect) {
        dateRangeSelect.addEventListener('change', function() {
            loadReminderLogData();
        });
    }
    
    if (statusSelect) {
        statusSelect.addEventListener('change', function() {
            loadReminderLogData();
        });
    }
    
    // Initialize reminder settings handlers
    initReminderSettings();
    
    // Load reminder log data when the modal is shown
    const reminderLogModal = document.getElementById('reminder-log-modal');
    if (reminderLogModal) {
        reminderLogModal.addEventListener('show.bs.modal', function() {
            loadReminderLogData();
        });
    }
}

function initReminderSettings() {
    // Handle reminder days selector
    const reminderDaysSelect = document.getElementById('reminder-days');
    if (reminderDaysSelect) {
        // Get the saved preference or default to 1 day
        const savedDays = localStorage.getItem('reminder_days') || '1';
        reminderDaysSelect.value = savedDays;
        
        // Save preference when changed
        reminderDaysSelect.addEventListener('change', function() {
            localStorage.setItem('reminder_days', this.value);
            
            // Notify user
            showNotification('success', 'Settings Updated', `Reminder timeframe set to ${this.value} day(s) before appointment.`);
            
            // Update the reminder endpoint parameters
            updateReminderEndpoint(this.value);
        });
    }
    
    // Handle auto-reminders toggle
    const autoRemindersToggle = document.getElementById('auto-reminders');
    if (autoRemindersToggle) {
        // Get the saved preference or default to true
        const autoSend = localStorage.getItem('auto_reminders');
        autoRemindersToggle.checked = autoSend === null || autoSend === 'true';
        
        // Save preference when changed
        autoRemindersToggle.addEventListener('change', function() {
            localStorage.setItem('auto_reminders', this.checked);
            
            // Notify user
            const message = this.checked ? 
                'Reminders will be sent automatically.' : 
                'Automatic reminders have been disabled.';
            showNotification('success', 'Settings Updated', message);
            
            // Update the auto-reminder setting on the server
            updateAutoReminders(this.checked);
        });
    }
}

function updateReminderEndpoint(days) {
    // Send AJAX request to update the reminder days setting
    fetch('/appointments/settings/reminder-days', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
            'X-CSRFToken': getCsrfToken()
        },
        body: JSON.stringify({
            days: parseInt(days)
        })
    })
    .then(response => response.json())
    .then(data => {
        if (!data.success) {
            console.error('Failed to update reminder days setting');
        }
    })
    .catch(error => {
        console.error('Error updating reminder days setting:', error);
    });
}

function updateAutoReminders(enabled) {
    // Send AJAX request to update the auto-reminder setting
    fetch('/appointments/settings/auto-reminders', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
            'X-CSRFToken': getCsrfToken()
        },
        body: JSON.stringify({
            enabled: enabled
        })
    })
    .then(response => response.json())
    .then(data => {
        if (!data.success) {
            console.error('Failed to update auto-reminder setting');
        }
    })
    .catch(error => {
        console.error('Error updating auto-reminder setting:', error);
    });
}

function loadReminderLogData() {
    const tableBody = document.getElementById('reminder-log-table-body');
    const dateRange = document.getElementById('reminder-log-date-range').value;
    const status = document.getElementById('reminder-log-status').value;
    
    if (tableBody) {
        // Show loading placeholder
        tableBody.innerHTML = '<tr class="placeholder-row"><td colspan="6" class="text-center"><i class="fas fa-spinner fa-spin"></i> Loading reminder log...</td></tr>';
        
        // Fetch reminder log data
        fetch(`/appointments/reminder-log?date_range=${dateRange}&status=${status}`)
            .then(response => response.json())
            .then(data => {
                if (data.success) {
                    populateReminderLogTable(tableBody, data.reminders);
                } else {
                    tableBody.innerHTML = `<tr class="placeholder-row"><td colspan="6" class="text-center text-danger">${data.error || 'Error loading reminder log'}</td></tr>`;
                }
            })
            .catch(error => {
                console.error('Error loading reminder log:', error);
                tableBody.innerHTML = '<tr class="placeholder-row"><td colspan="6" class="text-center text-danger">Failed to load reminder log. Check console for details.</td></tr>';
            });
    }
}

function populateReminderLogTable(tableBody, reminders) {
    if (reminders.length === 0) {
        tableBody.innerHTML = '<tr class="placeholder-row"><td colspan="6" class="text-center">No reminders found for the selected filters.</td></tr>';
        return;
    }
    
    let html = '';
    
    reminders.forEach(reminder => {
        const sentDate = new Date(reminder.sent_at).toLocaleString();
        const apptDate = new Date(reminder.appointment_date).toLocaleString();
        
        html += `
            <tr>
                <td>${sentDate}</td>
                <td>${reminder.client_name}</td>
                <td>${apptDate}</td>
                <td>${reminder.service_name}</td>
                <td>
                    <span class="badge ${reminder.status === 'sent' ? 'bg-success' : 'bg-danger'}">
                        ${reminder.status === 'sent' ? 'Sent' : 'Failed'}
                    </span>
                </td>
                <td>
                    <button class="btn btn-sm btn-outline-primary resend-reminder" data-appointment-id="${reminder.appointment_id}">
                        <i class="fas fa-paper-plane"></i> Resend
                    </button>
                </td>
            </tr>
        `;
    });
    
    tableBody.innerHTML = html;
    
    // Add event listeners to resend buttons
    tableBody.querySelectorAll('.resend-reminder').forEach(button => {
        button.addEventListener('click', function() {
            const appointmentId = this.getAttribute('data-appointment-id');
            resendReminder(appointmentId, this);
        });
    });
}

function resendReminder(appointmentId, button) {
    // Disable the button and show loading state
    button.disabled = true;
    const originalHtml = button.innerHTML;
    button.innerHTML = '<i class="fas fa-spinner fa-spin"></i>';
    
    // Send AJAX request to resend the reminder
    fetch(`/appointments/${appointmentId}/resend-reminder`, {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
            'X-CSRFToken': getCsrfToken()
        }
    })
    .then(response => response.json())
    .then(data => {
        // Reset button
        button.disabled = false;
        button.innerHTML = originalHtml;
        
        if (data.success) {
            showNotification('success', 'Reminder Sent', data.message || 'Reminder was resent successfully.');
            
            // Refresh the log data
            loadReminderLogData();
        } else {
            showNotification('error', 'Error', data.error || 'Failed to resend reminder.');
        }
    })
    .catch(error => {
        console.error('Error resending reminder:', error);
        button.disabled = false;
        button.innerHTML = originalHtml;
        showNotification('error', 'Error', 'Failed to resend reminder. Check console for details.');
    });
}

function exportReminderLog() {
    const dateRange = document.getElementById('reminder-log-date-range').value;
    const status = document.getElementById('reminder-log-status').value;
    
    // Show notification
    showNotification('success', 'Exporting Log', 'Preparing reminder log for export...');
    
    // Fetch data for export
    fetch(`/appointments/reminder-log/export?date_range=${dateRange}&status=${status}`)
        .then(response => {
            if (!response.ok) {
                throw new Error('Failed to export reminder log');
            }
            return response.blob();
        })
        .then(blob => {
            // Create a download link
            const url = window.URL.createObjectURL(blob);
            const a = document.createElement('a');
            const timestamp = new Date().toISOString().replace(/[:.]/g, '-');
            a.href = url;
            a.download = `reminder-log-${timestamp}.csv`;
            document.body.appendChild(a);
            a.click();
            
            // Cleanup
            window.URL.revokeObjectURL(url);
            a.remove();
            
            showNotification('success', 'Export Complete', 'Reminder log has been exported.');
        })
        .catch(error => {
            console.error('Error exporting reminder log:', error);
            showNotification('error', 'Export Failed', 'Failed to export reminder log. Check console for details.');
        });
}