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