/**
 * Appointment Calendar Manager 
 * - Handles appointment calendar navigation
 * - Implements appointment detail popup functionality
 */

document.addEventListener('DOMContentLoaded', function() {
    // Navigation buttons for daily view
    setupDailyNavigation();
    
    // Setup appointment detail modal
    setupAppointmentDetailModal();
});

/**
 * Sets up navigation for daily view (next/previous day buttons)
 */
function setupDailyNavigation() {
    const prevDayBtn = document.querySelector('.prev-day-btn');
    const nextDayBtn = document.querySelector('.next-day-btn');
    const todayBtn = document.querySelector('.today-btn');
    
    if (prevDayBtn) {
        prevDayBtn.addEventListener('click', function() {
            navigateToDay(-1); // Go to previous day
        });
    }
    
    if (nextDayBtn) {
        nextDayBtn.addEventListener('click', function() {
            navigateToDay(1); // Go to next day
        });
    }
    
    if (todayBtn) {
        todayBtn.addEventListener('click', function() {
            // Navigate to today
            const today = new Date();
            const formattedDate = formatDate(today);
            window.location.href = `/appointments?view=daily&day=${formattedDate}`;
        });
    }
}

/**
 * Navigate to a different day (previous/next)
 * @param {number} offset - Number of days to offset from current day
 */
function navigateToDay(offset) {
    // Get current day from URL or default to today
    const urlParams = new URLSearchParams(window.location.search);
    let currentDay = urlParams.get('day');
    
    if (!currentDay) {
        // Check if there's a date displayed in the day title header
        const dayTitleHeader = document.querySelector('.day-title h4');
        if (dayTitleHeader) {
            // Try to parse the date from the header
            try {
                const headerDate = new Date(dayTitleHeader.textContent);
                if (!isNaN(headerDate.getTime())) {
                    currentDay = formatDate(headerDate);
                } else {
                    currentDay = formatDate(new Date());
                }
            } catch (e) {
                currentDay = formatDate(new Date());
            }
        } else {
            currentDay = formatDate(new Date());
        }
    }
    
    // Calculate new date
    const newDate = new Date(currentDay);
    newDate.setDate(newDate.getDate() + offset);
    
    // Format date for URL and navigate
    window.location.href = `/appointments?view=daily&day=${formatDate(newDate)}`;
}

/**
 * Format date as YYYY-MM-DD
 * @param {Date} date - Date to format
 * @returns {string} Formatted date
 */
function formatDate(date) {
    const year = date.getFullYear();
    const month = String(date.getMonth() + 1).padStart(2, '0');
    const day = String(date.getDate()).padStart(2, '0');
    return `${year}-${month}-${day}`;
}

/**
 * Sets up the appointment detail modal functionality
 */
function setupAppointmentDetailModal() {
    // Get all appointment cards/elements that can be clicked
    const appointmentElements = document.querySelectorAll('.appointment-card, .daily-appointment');
    const modal = document.getElementById('appointment-details-modal');
    const editBtn = document.getElementById('edit-appointment-btn');
    
    appointmentElements.forEach(element => {
        element.addEventListener('click', function(e) {
            // Prevent any default behavior or event propagation
            e.preventDefault();
            e.stopPropagation();
            
            // Get appointment ID
            const appointmentId = this.dataset.appointmentId || this.dataset.id;
            
            if (appointmentId) {
                // Show loading state
                const modalContent = document.getElementById('appointment-details-content');
                modalContent.innerHTML = `
                    <div class="text-center py-5">
                        <div class="spinner-border text-primary" role="status">
                            <span class="visually-hidden">Loading...</span>
                        </div>
                        <p class="mt-2">Loading appointment details...</p>
                    </div>
                `;
                
                // Update edit button href
                if (editBtn) {
                    editBtn.href = `/appointments/${appointmentId}/edit`;
                }
                
                // Fetch appointment details from server
                fetch(`/appointments/${appointmentId}/details`)
                    .then(response => response.json())
                    .then(data => {
                        if (data.success) {
                            displayAppointmentDetails(data.appointment, modalContent);
                        } else {
                            modalContent.innerHTML = `
                                <div class="alert alert-danger">
                                    <i class="fas fa-exclamation-circle me-2"></i>
                                    Error loading appointment details: ${data.message || 'Unknown error'}
                                </div>
                            `;
                        }
                    })
                    .catch(error => {
                        modalContent.innerHTML = `
                            <div class="alert alert-danger">
                                <i class="fas fa-exclamation-circle me-2"></i>
                                Error loading appointment details: ${error.message || 'Network error'}
                            </div>
                        `;
                    });
            }
        });
    });
}

/**
 * Display appointment details in the modal
 * @param {Object} appointment - Appointment data
 * @param {HTMLElement} container - Container element to display details in
 */
function displayAppointmentDetails(appointment, container) {
    // Format services
    let servicesHtml = '';
    if (appointment.services && appointment.services.length > 0) {
        servicesHtml = `
            <div class="service-list mt-3">
                <h6>Services</h6>
                <ul class="list-group">
                    ${appointment.services.map(service => `
                        <li class="list-group-item d-flex justify-content-between align-items-center">
                            ${service.name}
                            <span class="badge bg-primary rounded-pill">$${service.price.toFixed(2)}</span>
                        </li>
                    `).join('')}
                </ul>
                <p class="text-end mt-2 fw-bold">Total: $${appointment.total_price.toFixed(2)}</p>
            </div>
        `;
    }
    
    // Format payment status badge
    const paymentStatusClass = {
        'paid': 'bg-success',
        'unpaid': 'bg-warning',
        'partial': 'bg-info'
    };
    
    const paymentStatusBadge = `
        <span class="badge ${paymentStatusClass[appointment.payment_status] || 'bg-secondary'}">
            ${appointment.payment_status ? appointment.payment_status.charAt(0).toUpperCase() + appointment.payment_status.slice(1) : 'Unknown'}
        </span>
    `;
    
    // Format appointment status badge
    const statusClass = {
        'scheduled': 'bg-primary',
        'checked-in': 'bg-success',
        'completed': 'bg-secondary',
        'cancelled': 'bg-danger'
    };
    
    const statusBadge = `
        <span class="badge ${statusClass[appointment.status] || 'bg-secondary'}">
            ${appointment.status ? appointment.status.charAt(0).toUpperCase() + appointment.status.slice(1) : 'Unknown'}
        </span>
    `;
    
    // Build HTML
    const html = `
        <div class="appointment-detail-container">
            <div class="row">
                <div class="col-md-6">
                    <h5 class="mb-3">Client Information</h5>
                    <p><strong>Name:</strong> ${appointment.client_name}</p>
                    <p><strong>Phone:</strong> ${appointment.client_phone || 'N/A'}</p>
                    <p><strong>Email:</strong> ${appointment.client_email || 'N/A'}</p>
                </div>
                <div class="col-md-6">
                    <h5 class="mb-3">Appointment Information</h5>
                    <p><strong>Date:</strong> ${appointment.start_date}</p>
                    <p><strong>Time:</strong> ${appointment.start_time} - ${appointment.end_time}</p>
                    <p><strong>Room:</strong> ${appointment.room || 'Not specified'}</p>
                    <p><strong>Status:</strong> ${statusBadge}</p>
                    <p><strong>Payment:</strong> ${paymentStatusBadge}</p>
                </div>
            </div>
            
            ${servicesHtml}
            
            <div class="notes-section mt-3">
                <h6>Notes</h6>
                <div class="card">
                    <div class="card-body bg-light">
                        ${appointment.notes || 'No notes available for this appointment.'}
                    </div>
                </div>
            </div>
            
            <div class="actions-section mt-4">
                <div class="d-flex flex-wrap gap-2">
                    <a href="/appointments/${appointment.id}/check-in" class="btn btn-sm btn-success">
                        <i class="fas fa-clipboard-check me-1"></i> Check In
                    </a>
                    <a href="/appointments/${appointment.id}/cancel" class="btn btn-sm btn-danger">
                        <i class="fas fa-ban me-1"></i> Cancel
                    </a>
                    <a href="/appointments/${appointment.id}/complete" class="btn btn-sm btn-primary">
                        <i class="fas fa-check-circle me-1"></i> Mark Complete
                    </a>
                    <a href="/pos?appointment_id=${appointment.id}" class="btn btn-sm btn-warning">
                        <i class="fas fa-cash-register me-1"></i> Payment
                    </a>
                </div>
            </div>
        </div>
    `;
    
    container.innerHTML = html;
}