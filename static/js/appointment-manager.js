/**
 * Appointment Calendar Manager 
 * - Handles appointment calendar navigation
 * - Implements appointment detail popup functionality
 */

document.addEventListener('DOMContentLoaded', function() {
    // Navigation buttons for weekly view
    setupWeeklyNavigation();
    
    // Setup appointment detail modal
    setupAppointmentDetailModal();
    
    // Setup mini calendar
    setupMiniCalendar();
});

/**
 * Sets up navigation for weekly view (previous/next week buttons)
 */
function setupWeeklyNavigation() {
    const prevWeekBtn = document.getElementById('prev-week-btn');
    const nextWeekBtn = document.getElementById('next-week-btn');
    const todayBtn = document.getElementById('today-btn');
    
    if (prevWeekBtn) {
        prevWeekBtn.addEventListener('click', function() {
            navigateToWeek(-7); // Go to previous week
        });
    }
    
    if (nextWeekBtn) {
        nextWeekBtn.addEventListener('click', function() {
            navigateToWeek(7); // Go to next week
        });
    }
    
    if (todayBtn) {
        todayBtn.addEventListener('click', function() {
            // Navigate to today
            const today = new Date();
            const formattedDate = formatDate(today);
            window.location.href = `/appointments?date=${formattedDate}`;
        });
    }
}

/**
 * Sets up the mini calendar in the sidebar
 */
function setupMiniCalendar() {
    const prevMonthBtn = document.getElementById('prev-month');
    const nextMonthBtn = document.getElementById('next-month');
    const monthYearDisplay = document.getElementById('month-year');
    const calendarDaysContainer = document.getElementById('calendar-days');
    
    let currentDate = new Date();
    
    // Initialize the calendar with current month
    renderCalendar(currentDate);
    
    // Set up month navigation
    if (prevMonthBtn) {
        prevMonthBtn.addEventListener('click', function() {
            currentDate.setMonth(currentDate.getMonth() - 1);
            renderCalendar(currentDate);
        });
    }
    
    if (nextMonthBtn) {
        nextMonthBtn.addEventListener('click', function() {
            currentDate.setMonth(currentDate.getMonth() + 1);
            renderCalendar(currentDate);
        });
    }
    
    /**
     * Renders the mini calendar for a given month
     */
    function renderCalendar(date) {
        if (!monthYearDisplay || !calendarDaysContainer) return;
        
        const month = date.getMonth();
        const year = date.getFullYear();
        const firstDayOfMonth = new Date(year, month, 1);
        const lastDayOfMonth = new Date(year, month + 1, 0);
        const daysInMonth = lastDayOfMonth.getDate();
        const startingDay = firstDayOfMonth.getDay(); // 0 = Sunday
        
        // Update month/year display
        const monthNames = ["January", "February", "March", "April", "May", "June", 
                             "July", "August", "September", "October", "November", "December"];
        monthYearDisplay.textContent = `${monthNames[month]} ${year}`;
        
        // Clear existing calendar days
        calendarDaysContainer.innerHTML = '';
        
        // Create calendar days grid
        let dayCount = 1;
        
        // Add empty cells for days before the first of the month
        for (let i = 0; i < startingDay; i++) {
            const emptyDay = document.createElement('div');
            emptyDay.className = 'calendar-day empty';
            calendarDaysContainer.appendChild(emptyDay);
        }
        
        // Add days of the month
        const today = new Date();
        for (let i = 1; i <= daysInMonth; i++) {
            const dayElement = document.createElement('div');
            dayElement.className = 'calendar-day';
            dayElement.textContent = i;
            
            // Highlight current day
            if (i === today.getDate() && 
                month === today.getMonth() && 
                year === today.getFullYear()) {
                dayElement.classList.add('current-day');
            }
            
            // Make days clickable to navigate to that date
            dayElement.addEventListener('click', function() {
                const selectedDate = new Date(year, month, i);
                const formattedDate = formatDate(selectedDate);
                window.location.href = `/appointments?date=${formattedDate}`;
            });
            
            calendarDaysContainer.appendChild(dayElement);
        }
    }
}

/**
 * Navigate to a different week
 * @param {number} offset - Number of days to offset from current week
 */
function navigateToWeek(offset) {
    // Get current date from URL or default to today
    const urlParams = new URLSearchParams(window.location.search);
    let currentDate = urlParams.get('date');
    
    if (!currentDate) {
        currentDate = formatDate(new Date());
    }
    
    // Parse the date and add the offset
    const date = new Date(currentDate);
    date.setDate(date.getDate() + offset);
    
    // Format the date and navigate
    const formattedDate = formatDate(date);
    window.location.href = `/appointments?date=${formattedDate}`;
}

/**
 * Formats a date as YYYY-MM-DD
 * @param {Date} date - The date to format
 * @returns {string} The formatted date
 */
function formatDate(date) {
    const year = date.getFullYear();
    const month = (date.getMonth() + 1).toString().padStart(2, '0');
    const day = date.getDate().toString().padStart(2, '0');
    return `${year}-${month}-${day}`;
}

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