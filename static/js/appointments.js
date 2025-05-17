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
    
    // Initialize tooltips
    initializeTooltips();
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