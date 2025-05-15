document.addEventListener('DOMContentLoaded', function() {
    // Initialize the appointment calendar and components
    initCalendarDatePicker();
    initAppointmentCalendar();
    initAppointmentDetails();
    initAppointmentForm();
    handleTimeIndicator();
    initDragAndDrop();
});

// Initialize the date picker for the calendar
function initCalendarDatePicker() {
    const startDateInput = document.getElementById('calendar-start-date');
    const endDateInput = document.getElementById('calendar-end-date');
    const viewCalendarBtn = document.getElementById('view-calendar-btn');
    
    if (startDateInput && endDateInput && viewCalendarBtn) {
        // Set default dates if not already set
        if (!startDateInput.value) {
            const today = new Date();
            startDateInput.value = formatDate(today);
        }
        
        if (!endDateInput.value) {
            const nextWeek = new Date();
            nextWeek.setDate(nextWeek.getDate() + 7);
            endDateInput.value = formatDate(nextWeek);
        }
        
        // Min/max date constraints
        startDateInput.addEventListener('change', function() {
            if (endDateInput.value && new Date(endDateInput.value) < new Date(this.value)) {
                endDateInput.value = this.value;
            }
            endDateInput.min = this.value;
        });
        
        endDateInput.addEventListener('change', function() {
            if (startDateInput.value && new Date(startDateInput.value) > new Date(this.value)) {
                startDateInput.value = this.value;
            }
            startDateInput.max = this.value;
        });
        
        // View calendar button - reload with new date range
        viewCalendarBtn.addEventListener('click', function() {
            const startDate = startDateInput.value;
            const endDate = endDateInput.value;
            
            if (startDate && endDate) {
                window.location.href = `/appointments?start_date=${startDate}&end_date=${endDate}`;
            }
        });
    }
}

// Initialize the appointment calendar
function initAppointmentCalendar() {
    // Make appointment blocks clickable
    const appointmentBlocks = document.querySelectorAll('.appointment-block');
    appointmentBlocks.forEach(block => {
        block.addEventListener('click', function() {
            const appointmentId = this.getAttribute('data-appointment-id');
            openAppointmentDetails(appointmentId);
        });
    });
    
    // Initialize room-based timeslot clicking for new appointments
    const timeSlots = document.querySelectorAll('.time-slot');
    timeSlots.forEach(slot => {
        slot.addEventListener('click', function() {
            if (!this.classList.contains('occupied')) {
                const roomId = this.closest('.room-column').getAttribute('data-room-id');
                const timeSlot = this.getAttribute('data-time');
                openNewAppointmentForm(roomId, timeSlot);
            }
        });
    });
}

// Open appointment details modal
function openAppointmentDetails(appointmentId) {
    const modal = document.getElementById('appointment-details-modal');
    const modalBody = modal.querySelector('.modal-body');
    const modalTitle = modal.querySelector('.modal-title');
    
    // Show loading state
    modalBody.innerHTML = '<div class="text-center py-5"><div class="spinner-border" role="status"><span class="visually-hidden">Loading...</span></div></div>';
    modalTitle.textContent = 'Loading Appointment...';
    
    // Initialize the modal
    const modalInstance = new bootstrap.Modal(modal);
    modalInstance.show();
    
    // Fetch appointment details
    fetch(`/appointments/${appointmentId}`)
        .then(response => response.json())
        .then(data => {
            // Update modal title
            modalTitle.textContent = `Appointment: ${data.client.name}`;
            
            // Format appointment details
            const startTime = new Date(data.start_time);
            const endTime = new Date(data.end_time);
            
            // Calculate duration in minutes
            const durationMs = endTime - startTime;
            const durationMinutes = Math.floor(durationMs / 60000);
            
            // Format services and calculate total
            let servicesHTML = '';
            let totalPrice = 0;
            
            data.services.forEach(service => {
                servicesHTML += `
                    <div class="service-item">
                        <div class="service-name">${service.name}</div>
                        <div class="service-price">${formatCurrency(service.price)}</div>
                    </div>
                `;
                totalPrice += service.price;
            });
            
            // Get client initials for avatar
            const nameParts = data.client.name.split(' ');
            const initials = nameParts.length > 1
                ? `${nameParts[0][0]}${nameParts[1][0]}`
                : nameParts[0][0];
            
            // Update modal content
            modalBody.innerHTML = `
                <div class="client-info">
                    <div class="client-avatar">${initials}</div>
                    <div>
                        <h4 class="client-name">${data.client.name}</h4>
                        <div class="client-contact">
                            <i class="fas fa-envelope"></i> ${data.client.email}
                            <i class="fas fa-phone ms-3"></i> ${data.client.phone || 'No phone number'}
                        </div>
                    </div>
                </div>
                
                <div class="appointment-details">
                    <div class="row mb-3">
                        <div class="col-md-6">
                            <strong>Date:</strong> ${startTime.toLocaleDateString()}
                        </div>
                        <div class="col-md-6">
                            <strong>Time:</strong> ${startTime.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })} - ${endTime.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}
                        </div>
                    </div>
                    
                    <div class="row mb-3">
                        <div class="col-md-6">
                            <strong>Duration:</strong> ${durationMinutes} minutes
                        </div>
                        <div class="col-md-6">
                            <strong>Room:</strong> ${data.room || 'No room assigned'}
                        </div>
                    </div>
                    
                    <div class="row mb-3">
                        <div class="col-md-6">
                            <strong>Status:</strong> 
                            <span class="badge ${getStatusBadgeClass(data.status)}">${data.status}</span>
                        </div>
                    </div>
                </div>
                
                <div class="service-list">
                    <h5>Services</h5>
                    ${servicesHTML}
                    <div class="service-item mt-2 fw-bold">
                        <div class="service-name">Total</div>
                        <div class="service-price">${formatCurrency(totalPrice)}</div>
                    </div>
                </div>
                
                ${data.notes ? `
                <div class="notes mt-3">
                    <h5>Notes</h5>
                    <p class="bg-light p-2 rounded">${data.notes}</p>
                </div>
                ` : ''}
                
                <div class="action-buttons">
                    ${data.status === 'scheduled' ? 
                      `<button type="button" class="btn btn-success check-in-btn" data-appointment-id="${data.id}">
                          <i class="fas fa-check-circle"></i> Check In
                       </button>` : ''}
                       
                    ${data.status !== 'completed' && data.status !== 'cancelled' ? 
                      `<button type="button" class="btn btn-primary add-service-btn" data-appointment-id="${data.id}">
                          <i class="fas fa-plus-circle"></i> Add Service
                       </button>` : ''}
                       
                    ${data.status !== 'completed' && data.status !== 'cancelled' ? 
                      `<button type="button" class="btn btn-warning edit-btn" data-appointment-id="${data.id}">
                          <i class="fas fa-edit"></i> Edit
                       </button>` : ''}
                       
                    ${data.status !== 'completed' && data.status !== 'cancelled' ? 
                      `<button type="button" class="btn btn-danger cancel-btn" data-appointment-id="${data.id}">
                          <i class="fas fa-times-circle"></i> Cancel
                       </button>` : ''}
                       
                    ${data.status === 'checked-in' ? 
                      `<button type="button" class="btn btn-success complete-btn" data-appointment-id="${data.id}">
                          <i class="fas fa-check-double"></i> Complete
                       </button>` : ''}
                       
                    ${data.status === 'checked-in' || data.status === 'completed' ? 
                      `<button type="button" class="btn btn-info checkout-btn" data-appointment-id="${data.id}">
                          <i class="fas fa-cash-register"></i> Checkout
                       </button>` : ''}
                </div>
            `;
            
            // Initialize action buttons
            initializeActionButtons(data.id);
        })
        .catch(error => {
            console.error('Error fetching appointment details:', error);
            modalBody.innerHTML = '<div class="alert alert-danger">Error loading appointment details. Please try again.</div>';
        });
}

// Initialize the action buttons in the appointment details modal
function initializeActionButtons(appointmentId) {
    // Check In button
    const checkInBtn = document.querySelector(`.check-in-btn[data-appointment-id="${appointmentId}"]`);
    if (checkInBtn) {
        checkInBtn.addEventListener('click', function() {
            updateAppointmentStatus(appointmentId, 'checked-in');
        });
    }
    
    // Cancel button
    const cancelBtn = document.querySelector(`.cancel-btn[data-appointment-id="${appointmentId}"]`);
    if (cancelBtn) {
        cancelBtn.addEventListener('click', function() {
            if (confirm('Are you sure you want to cancel this appointment?')) {
                updateAppointmentStatus(appointmentId, 'cancelled');
            }
        });
    }
    
    // Complete button
    const completeBtn = document.querySelector(`.complete-btn[data-appointment-id="${appointmentId}"]`);
    if (completeBtn) {
        completeBtn.addEventListener('click', function() {
            updateAppointmentStatus(appointmentId, 'completed');
        });
    }
    
    // Edit button
    const editBtn = document.querySelector(`.edit-btn[data-appointment-id="${appointmentId}"]`);
    if (editBtn) {
        editBtn.addEventListener('click', function() {
            openEditAppointmentForm(appointmentId);
        });
    }
    
    // Add Service button
    const addServiceBtn = document.querySelector(`.add-service-btn[data-appointment-id="${appointmentId}"]`);
    if (addServiceBtn) {
        addServiceBtn.addEventListener('click', function() {
            openAddServiceForm(appointmentId);
        });
    }
    
    // Checkout button
    const checkoutBtn = document.querySelector(`.checkout-btn[data-appointment-id="${appointmentId}"]`);
    if (checkoutBtn) {
        checkoutBtn.addEventListener('click', function() {
            window.location.href = `/pos?appointment_id=${appointmentId}`;
        });
    }
}

// Update appointment status
function updateAppointmentStatus(appointmentId, status) {
    fetch(`/appointments/${appointmentId}/update`, {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
        },
        body: JSON.stringify({ status: status })
    })
    .then(response => response.json())
    .then(data => {
        if (data.success) {
            // Close the modal
            const modal = document.getElementById('appointment-details-modal');
            const modalInstance = bootstrap.Modal.getInstance(modal);
            modalInstance.hide();
            
            // Show success message
            showAlert(`Appointment status updated to ${status}`, 'success');
            
            // Reload the page to reflect changes
            setTimeout(() => {
                window.location.reload();
            }, 1500);
        } else {
            showAlert(`Failed to update appointment status: ${data.error}`, 'danger');
        }
    })
    .catch(error => {
        console.error('Error updating appointment status:', error);
        showAlert('Failed to update appointment status. Please try again.', 'danger');
    });
}

// Open form to add a service to an appointment
function openAddServiceForm(appointmentId) {
    // Hide the details modal first
    const detailsModal = document.getElementById('appointment-details-modal');
    const detailsModalInstance = bootstrap.Modal.getInstance(detailsModal);
    detailsModalInstance.hide();
    
    // Show the add service modal
    const modal = document.getElementById('add-service-modal');
    const modalBody = modal.querySelector('.modal-body');
    
    // Show loading state
    modalBody.innerHTML = '<div class="text-center py-5"><div class="spinner-border" role="status"><span class="visually-hidden">Loading...</span></div></div>';
    
    // Initialize the modal
    const modalInstance = new bootstrap.Modal(modal);
    modalInstance.show();
    
    // Fetch available services
    fetch('/services/api')
        .then(response => response.json())
        .then(services => {
            let servicesHTML = '';
            
            if (services.length > 0) {
                services.forEach(service => {
                    servicesHTML += `
                        <div class="form-check service-item mb-2">
                            <input class="form-check-input" type="radio" name="service_id" id="service-${service.id}" value="${service.id}" required>
                            <label class="form-check-label d-flex justify-content-between w-100" for="service-${service.id}">
                                <div>
                                    <div class="fw-bold">${service.name}</div>
                                    <div class="text-muted small">${service.duration} minutes</div>
                                </div>
                                <div class="text-end">${formatCurrency(service.price)}</div>
                            </label>
                        </div>
                    `;
                });
            } else {
                servicesHTML = '<div class="alert alert-info">No services available</div>';
            }
            
            modalBody.innerHTML = `
                <form id="add-service-form" data-appointment-id="${appointmentId}">
                    <div class="form-group mb-3">
                        <label class="form-label">Select Service</label>
                        <div class="service-selection">
                            ${servicesHTML}
                        </div>
                    </div>
                    
                    <div class="d-flex justify-content-end mt-4">
                        <button type="button" class="btn btn-secondary me-2" data-bs-dismiss="modal">Cancel</button>
                        <button type="submit" class="btn btn-primary">Add Service</button>
                    </div>
                </form>
            `;
            
            // Initialize form submission
            const form = document.getElementById('add-service-form');
            if (form) {
                form.addEventListener('submit', function(e) {
                    e.preventDefault();
                    const serviceId = this.querySelector('input[name="service_id"]:checked')?.value;
                    
                    if (serviceId) {
                        addServiceToAppointment(appointmentId, serviceId);
                    } else {
                        showAlert('Please select a service', 'warning');
                    }
                });
            }
        })
        .catch(error => {
            console.error('Error fetching services:', error);
            modalBody.innerHTML = '<div class="alert alert-danger">Error loading services. Please try again.</div>';
        });
}

// Add a service to an appointment
function addServiceToAppointment(appointmentId, serviceId) {
    fetch(`/appointments/${appointmentId}/add-service`, {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
        },
        body: JSON.stringify({ service_id: serviceId })
    })
    .then(response => response.json())
    .then(data => {
        if (data.success) {
            // Close the modal
            const modal = document.getElementById('add-service-modal');
            const modalInstance = bootstrap.Modal.getInstance(modal);
            modalInstance.hide();
            
            // Show success message
            showAlert(`Service "${data.service.name}" added to the appointment`, 'success');
            
            // Reload the page to reflect changes
            setTimeout(() => {
                window.location.reload();
            }, 1500);
        } else {
            showAlert(`Failed to add service: ${data.error}`, 'danger');
        }
    })
    .catch(error => {
        console.error('Error adding service:', error);
        showAlert('Failed to add service. Please try again.', 'danger');
    });
}

// Initialize appointment details modal
function initAppointmentDetails() {
    // Close button should clear the modal
    const modal = document.getElementById('appointment-details-modal');
    if (modal) {
        modal.addEventListener('hidden.bs.modal', function() {
            this.querySelector('.modal-body').innerHTML = '';
            this.querySelector('.modal-title').textContent = 'Appointment Details';
        });
    }
}

// Open form to create a new appointment
function openNewAppointmentForm(roomId, timeSlot) {
    const modal = document.getElementById('appointment-form-modal');
    const modalTitle = modal.querySelector('.modal-title');
    const modalBody = modal.querySelector('.modal-body');
    
    modalTitle.textContent = 'New Appointment';
    
    // Get the date and time from the timeSlot attribute
    const [date, time] = timeSlot.split(' ');
    const startTime = new Date(`${date}T${time}`);
    
    // Default end time is 1 hour later
    const endTime = new Date(startTime);
    endTime.setHours(endTime.getHours() + 1);
    
    // Format the times for the inputs
    const formattedStartDate = formatDate(startTime);
    const formattedStartTime = formatTime(startTime);
    const formattedEndTime = formatTime(endTime);
    
    // Fetch clients and services in parallel
    Promise.all([
        fetch('/clients/api').then(response => response.json()),
        fetch('/services/api').then(response => response.json())
    ])
    .then(([clients, services]) => {
        // Generate client options
        let clientOptionsHTML = '<option value="">Select a client</option>';
        if (clients.length > 0) {
            clients.forEach(client => {
                clientOptionsHTML += `<option value="${client.id}">${client.first_name} ${client.last_name}</option>`;
            });
        }
        
        // Generate service checkboxes
        let servicesHTML = '';
        if (services.length > 0) {
            services.forEach(service => {
                servicesHTML += `
                    <div class="service-checkbox">
                        <input type="checkbox" class="form-check-input" id="service-${service.id}" name="service_ids" value="${service.id}">
                        <label for="service-${service.id}" class="form-check-label">
                            <div class="service-checkbox-info">
                                <div class="service-checkbox-name">${service.name}</div>
                                <div class="service-checkbox-details">${service.duration} minutes</div>
                            </div>
                            <div class="service-checkbox-price">${formatCurrency(service.price)}</div>
                        </label>
                    </div>
                `;
            });
        } else {
            servicesHTML = '<div class="alert alert-info">No services available</div>';
        }
        
        // Create the form HTML
        modalBody.innerHTML = `
            <form id="appointment-form" class="appointment-form">
                <input type="hidden" name="room_id" value="${roomId}">
                
                <div class="form-group">
                    <label for="client_id">Client</label>
                    <select class="form-select" id="client_id" name="client_id" required>
                        ${clientOptionsHTML}
                    </select>
                </div>
                
                <div class="row">
                    <div class="col-md-4">
                        <div class="form-group">
                            <label for="start_date">Date</label>
                            <input type="date" class="form-control" id="start_date" name="start_date" value="${formattedStartDate}" required>
                        </div>
                    </div>
                    <div class="col-md-4">
                        <div class="form-group">
                            <label for="start_time">Start Time</label>
                            <input type="time" class="form-control" id="start_time" name="start_time" value="${formattedStartTime}" required>
                        </div>
                    </div>
                    <div class="col-md-4">
                        <div class="form-group">
                            <label for="end_time">End Time</label>
                            <input type="time" class="form-control" id="end_time" name="end_time" value="${formattedEndTime}" required>
                        </div>
                    </div>
                </div>
                
                <div class="form-group mt-3">
                    <label>Services</label>
                    <div class="service-selection">
                        ${servicesHTML}
                    </div>
                </div>
                
                <div class="form-group mt-3">
                    <label for="notes">Notes</label>
                    <textarea class="form-control" id="notes" name="notes" rows="3"></textarea>
                </div>
                
                <div class="d-flex justify-content-end mt-4">
                    <button type="button" class="btn btn-secondary me-2" data-bs-dismiss="modal">Cancel</button>
                    <button type="submit" class="btn btn-primary">Create Appointment</button>
                </div>
            </form>
        `;
        
        // Initialize the modal
        const modalInstance = new bootstrap.Modal(modal);
        modalInstance.show();
        
        // Auto-update end time based on selected services
        const serviceCheckboxes = document.querySelectorAll('input[name="service_ids"]');
        const startTimeInput = document.getElementById('start_time');
        const endTimeInput = document.getElementById('end_time');
        
        function updateEndTime() {
            const startDate = document.getElementById('start_date').value;
            const startTime = startTimeInput.value;
            
            if (startDate && startTime) {
                // Calculate total duration of selected services
                let totalDuration = 0;
                serviceCheckboxes.forEach(checkbox => {
                    if (checkbox.checked) {
                        const serviceId = checkbox.value;
                        const service = services.find(s => s.id == serviceId);
                        if (service) {
                            totalDuration += service.duration;
                        }
                    }
                });
                
                // If no services selected, default to 1 hour
                if (totalDuration === 0) {
                    totalDuration = 60;
                }
                
                // Calculate new end time
                const startDateTime = new Date(`${startDate}T${startTime}`);
                const endDateTime = new Date(startDateTime.getTime() + totalDuration * 60000);
                
                // Update end time input
                endTimeInput.value = formatTime(endDateTime);
            }
        }
        
        // Update end time when services or start time changes
        serviceCheckboxes.forEach(checkbox => {
            checkbox.addEventListener('change', updateEndTime);
        });
        
        startTimeInput.addEventListener('change', updateEndTime);
    })
    .catch(error => {
        console.error('Error fetching data:', error);
        modalBody.innerHTML = '<div class="alert alert-danger">Error loading form data. Please try again.</div>';
    });
}

// Initialize appointment form
function initAppointmentForm() {
    const modal = document.getElementById('appointment-form-modal');
    if (modal) {
        modal.addEventListener('shown.bs.modal', function() {
            // Focus the client select when modal opens
            const clientSelect = document.getElementById('client_id');
            if (clientSelect) {
                clientSelect.focus();
            }
        });
        
        // Handle form submission via event delegation
        modal.addEventListener('submit', function(e) {
            if (e.target && e.target.id === 'appointment-form') {
                e.preventDefault();
                createAppointment(e.target);
            }
        });
    }
}

// Create a new appointment
function createAppointment(form) {
    // Extract form data
    const roomId = form.querySelector('[name="room_id"]').value;
    const clientId = form.querySelector('[name="client_id"]').value;
    const startDate = form.querySelector('[name="start_date"]').value;
    const startTime = form.querySelector('[name="start_time"]').value;
    const endTime = form.querySelector('[name="end_time"]').value;
    const notes = form.querySelector('[name="notes"]').value;
    
    // Get selected services
    const serviceIds = [];
    form.querySelectorAll('[name="service_ids"]:checked').forEach(checkbox => {
        serviceIds.push(checkbox.value);
    });
    
    // Create datetime strings
    const startDateTime = `${startDate}T${startTime}:00`;
    const endDateTime = `${startDate}T${endTime}:00`;
    
    // Create request payload
    const payload = {
        room_id: roomId,
        client_id: clientId,
        start_time: startDateTime,
        end_time: endDateTime,
        service_ids: serviceIds,
        notes: notes
    };
    
    // Submit the request
    fetch('/appointments/create', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
        },
        body: JSON.stringify(payload)
    })
    .then(response => response.json())
    .then(data => {
        if (data.success) {
            // Close the modal
            const modal = document.getElementById('appointment-form-modal');
            const modalInstance = bootstrap.Modal.getInstance(modal);
            modalInstance.hide();
            
            // Show success message
            showAlert('Appointment created successfully', 'success');
            
            // Reload the page to reflect changes
            setTimeout(() => {
                window.location.reload();
            }, 1500);
        } else {
            showAlert(`Failed to create appointment: ${data.error}`, 'danger');
        }
    })
    .catch(error => {
        console.error('Error creating appointment:', error);
        showAlert('Failed to create appointment. Please try again.', 'danger');
    });
}

// Open form to edit an existing appointment
function openEditAppointmentForm(appointmentId) {
    // Hide the details modal first
    const detailsModal = document.getElementById('appointment-details-modal');
    const detailsModalInstance = bootstrap.Modal.getInstance(detailsModal);
    detailsModalInstance.hide();
    
    // Show the appointment form modal
    const modal = document.getElementById('appointment-form-modal');
    const modalTitle = modal.querySelector('.modal-title');
    const modalBody = modal.querySelector('.modal-body');
    
    modalTitle.textContent = 'Edit Appointment';
    
    // Show loading state
    modalBody.innerHTML = '<div class="text-center py-5"><div class="spinner-border" role="status"><span class="visually-hidden">Loading...</span></div></div>';
    
    // Initialize the modal
    const modalInstance = new bootstrap.Modal(modal);
    modalInstance.show();
    
    // Fetch appointment, clients, and services in parallel
    Promise.all([
        fetch(`/appointments/${appointmentId}`).then(response => response.json()),
        fetch('/clients/api').then(response => response.json()),
        fetch('/services/api').then(response => response.json()),
        fetch('/rooms/api').then(response => response.json())
    ])
    .then(([appointment, clients, services, rooms]) => {
        // Parse dates
        const startDateTime = new Date(appointment.start_time);
        const endDateTime = new Date(appointment.end_time);
        
        // Format the dates for the inputs
        const formattedStartDate = formatDate(startDateTime);
        const formattedStartTime = formatTime(startDateTime);
        const formattedEndTime = formatTime(endDateTime);
        
        // Generate client options
        let clientOptionsHTML = '<option value="">Select a client</option>';
        if (clients.length > 0) {
            clients.forEach(client => {
                const selected = client.id == appointment.client.id ? 'selected' : '';
                clientOptionsHTML += `<option value="${client.id}" ${selected}>${client.first_name} ${client.last_name}</option>`;
            });
        }
        
        // Generate room options
        let roomOptionsHTML = '<option value="">Select a room</option>';
        if (rooms.length > 0) {
            rooms.forEach(room => {
                const selected = room.id == appointment.room_id ? 'selected' : '';
                roomOptionsHTML += `<option value="${room.id}" ${selected}>${room.name}</option>`;
            });
        }
        
        // Generate service checkboxes
        let servicesHTML = '';
        if (services.length > 0) {
            services.forEach(service => {
                // Check if this service is already in the appointment
                const isSelected = appointment.services.some(s => s.id == service.id);
                
                servicesHTML += `
                    <div class="service-checkbox">
                        <input type="checkbox" class="form-check-input" id="service-${service.id}" name="service_ids" value="${service.id}" ${isSelected ? 'checked' : ''}>
                        <label for="service-${service.id}" class="form-check-label">
                            <div class="service-checkbox-info">
                                <div class="service-checkbox-name">${service.name}</div>
                                <div class="service-checkbox-details">${service.duration} minutes</div>
                            </div>
                            <div class="service-checkbox-price">${formatCurrency(service.price)}</div>
                        </label>
                    </div>
                `;
            });
        } else {
            servicesHTML = '<div class="alert alert-info">No services available</div>';
        }
        
        // Create the form HTML
        modalBody.innerHTML = `
            <form id="edit-appointment-form" class="appointment-form" data-appointment-id="${appointmentId}">
                <div class="form-group">
                    <label for="client_id">Client</label>
                    <select class="form-select" id="client_id" name="client_id" required>
                        ${clientOptionsHTML}
                    </select>
                </div>
                
                <div class="form-group mt-3">
                    <label for="room_id">Room</label>
                    <select class="form-select" id="room_id" name="room_id">
                        ${roomOptionsHTML}
                    </select>
                </div>
                
                <div class="row mt-3">
                    <div class="col-md-4">
                        <div class="form-group">
                            <label for="start_date">Date</label>
                            <input type="date" class="form-control" id="start_date" name="start_date" value="${formattedStartDate}" required>
                        </div>
                    </div>
                    <div class="col-md-4">
                        <div class="form-group">
                            <label for="start_time">Start Time</label>
                            <input type="time" class="form-control" id="start_time" name="start_time" value="${formattedStartTime}" required>
                        </div>
                    </div>
                    <div class="col-md-4">
                        <div class="form-group">
                            <label for="end_time">End Time</label>
                            <input type="time" class="form-control" id="end_time" name="end_time" value="${formattedEndTime}" required>
                        </div>
                    </div>
                </div>
                
                <div class="form-group mt-3">
                    <label for="status">Status</label>
                    <select class="form-select" id="status" name="status" required>
                        <option value="scheduled" ${appointment.status === 'scheduled' ? 'selected' : ''}>Scheduled</option>
                        <option value="checked-in" ${appointment.status === 'checked-in' ? 'selected' : ''}>Checked In</option>
                        <option value="completed" ${appointment.status === 'completed' ? 'selected' : ''}>Completed</option>
                        <option value="cancelled" ${appointment.status === 'cancelled' ? 'selected' : ''}>Cancelled</option>
                    </select>
                </div>
                
                <div class="form-group mt-3">
                    <label>Services</label>
                    <div class="service-selection">
                        ${servicesHTML}
                    </div>
                </div>
                
                <div class="form-group mt-3">
                    <label for="notes">Notes</label>
                    <textarea class="form-control" id="notes" name="notes" rows="3">${appointment.notes || ''}</textarea>
                </div>
                
                <div class="d-flex justify-content-end mt-4">
                    <button type="button" class="btn btn-secondary me-2" data-bs-dismiss="modal">Cancel</button>
                    <button type="submit" class="btn btn-primary">Update Appointment</button>
                </div>
            </form>
        `;
        
        // Initialize the form submission
        const form = document.getElementById('edit-appointment-form');
        if (form) {
            form.addEventListener('submit', function(e) {
                e.preventDefault();
                updateAppointment(appointmentId, this);
            });
        }
    })
    .catch(error => {
        console.error('Error fetching appointment data:', error);
        modalBody.innerHTML = '<div class="alert alert-danger">Error loading appointment data. Please try again.</div>';
    });
}

// Update an existing appointment
function updateAppointment(appointmentId, form) {
    // Extract form data
    const clientId = form.querySelector('[name="client_id"]').value;
    const roomId = form.querySelector('[name="room_id"]').value;
    const startDate = form.querySelector('[name="start_date"]').value;
    const startTime = form.querySelector('[name="start_time"]').value;
    const endTime = form.querySelector('[name="end_time"]').value;
    const status = form.querySelector('[name="status"]').value;
    const notes = form.querySelector('[name="notes"]').value;
    
    // Get selected services
    const serviceIds = [];
    form.querySelectorAll('[name="service_ids"]:checked').forEach(checkbox => {
        serviceIds.push(checkbox.value);
    });
    
    // Create datetime strings
    const startDateTime = `${startDate}T${startTime}:00`;
    const endDateTime = `${startDate}T${endTime}:00`;
    
    // Create request payload
    const payload = {
        client_id: clientId,
        room_id: roomId,
        start_time: startDateTime,
        end_time: endDateTime,
        status: status,
        service_ids: serviceIds,
        notes: notes
    };
    
    // Submit the request
    fetch(`/appointments/${appointmentId}/update`, {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
        },
        body: JSON.stringify(payload)
    })
    .then(response => response.json())
    .then(data => {
        if (data.success) {
            // Close the modal
            const modal = document.getElementById('appointment-form-modal');
            const modalInstance = bootstrap.Modal.getInstance(modal);
            modalInstance.hide();
            
            // Show success message
            showAlert('Appointment updated successfully', 'success');
            
            // Reload the page to reflect changes
            setTimeout(() => {
                window.location.reload();
            }, 1500);
        } else {
            showAlert(`Failed to update appointment: ${data.error}`, 'danger');
        }
    })
    .catch(error => {
        console.error('Error updating appointment:', error);
        showAlert('Failed to update appointment. Please try again.', 'danger');
    });
}

// Handle the current time indicator
function handleTimeIndicator() {
    // Add the current time indicator
    updateTimeIndicator();
    
    // Update the indicator every minute
    setInterval(updateTimeIndicator, 60000);
}

// Update the time indicator position
function updateTimeIndicator() {
    const now = new Date();
    const currentHour = now.getHours();
    const currentMinute = now.getMinutes();
    
    // Calculate position as percentage of the hour
    const positionPercent = (currentMinute / 60) * 100;
    
    // Find all time slots for the current hour
    const timeSlots = document.querySelectorAll(`.time-slot[data-hour="${currentHour}"]`);
    
    // Remove existing time markers
    document.querySelectorAll('.time-marker').forEach(marker => marker.remove());
    
    // Add a time marker to each matching time slot
    timeSlots.forEach(slot => {
        const marker = document.createElement('div');
        marker.className = 'time-marker';
        marker.style.top = `${positionPercent}%`;
        
        slot.appendChild(marker);
    });
}

// Utility functions
function formatDate(date) {
    return date.toISOString().split('T')[0];
}

function formatTime(date) {
    return date.toTimeString().substring(0, 5);
}

function formatCurrency(amount) {
    return '$' + amount.toFixed(2);
}

function getStatusBadgeClass(status) {
    switch (status) {
        case 'scheduled': return 'bg-warning';
        case 'checked-in': return 'bg-info';
        case 'completed': return 'bg-success';
        case 'cancelled': return 'bg-danger';
        default: return 'bg-secondary';
    }
}

function showAlert(message, type = 'info') {
    const alertContainer = document.getElementById('alert-container');
    if (!alertContainer) {
        // Create the alert container if it doesn't exist
        const container = document.createElement('div');
        container.id = 'alert-container';
        container.style.position = 'fixed';
        container.style.top = '20px';
        container.style.right = '20px';
        container.style.zIndex = '9999';
        document.body.appendChild(container);
    }
    
    // Create alert element
    const alert = document.createElement('div');
    alert.className = `alert alert-${type} alert-dismissible fade show`;
    alert.innerHTML = `
        ${message}
        <button type="button" class="btn-close" data-bs-dismiss="alert" aria-label="Close"></button>
    `;
    
    // Add to container
    document.getElementById('alert-container').appendChild(alert);
    
    // Auto-dismiss after 5 seconds
    setTimeout(() => {
        if (alert.parentNode) {
            alert.classList.remove('show');
            setTimeout(() => alert.remove(), 150);
        }
    }, 5000);
}