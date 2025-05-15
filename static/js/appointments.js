document.addEventListener('DOMContentLoaded', function() {
  // Initialize appointments calendar
  initializeCalendar();
  
  // Initialize appointments list filters
  initializeFilters();
  
  // Initialize appointment detail popup
  initializeAppointmentDetailPopup();
  
  // Initialize appointment form
  initializeAppointmentForm();
  
  // Initialize check-in functionality
  initializeCheckIn();
  
  // Initialize room status indicators
  initializeRoomStatus();
  
  // Initialize Calendly integration if available
  initializeCalendly();
});

// Calendar instance variable to access it globally
let calendar;

// Initialize the FullCalendar component
function initializeCalendar() {
  const calendarEl = document.getElementById('appointments-calendar');
  if (!calendarEl) return;
  
  // Get room resources
  const rooms = [];
  document.querySelectorAll('[data-room]').forEach(el => {
    const roomId = el.getAttribute('data-room-id');
    const roomName = el.getAttribute('data-room-name');
    
    rooms.push({
      id: roomId,
      title: roomName
    });
  });
  
  // Initialize the calendar
  calendar = new FullCalendar.Calendar(calendarEl, {
    initialView: 'timeGridWeek',
    headerToolbar: {
      left: 'prev,next today',
      center: 'title',
      right: 'dayGridMonth,timeGridWeek,timeGridDay,resourceTimeGridDay'
    },
    views: {
      resourceTimeGridDay: {
        type: 'resourceTimeGrid',
        dayHeaderFormat: { weekday: 'long', day: 'numeric', month: 'long', year: 'numeric' }
      }
    },
    resources: rooms,
    editable: true,
    selectable: true,
    selectMirror: true,
    dayMaxEvents: true,
    allDaySlot: false,
    slotMinTime: '08:00:00',
    slotMaxTime: '20:00:00',
    slotDuration: '00:15:00',
    height: 'auto',
    nowIndicator: true,
    businessHours: {
      daysOfWeek: [0, 1, 2, 3, 4, 5, 6],
      startTime: '08:00',
      endTime: '20:00',
    },
    eventTimeFormat: {
      hour: 'numeric',
      minute: '2-digit',
      meridiem: 'short'
    },
    // Event handlers
    dateClick: handleDateClick,
    select: handleTimeSlotSelect,
    eventClick: handleEventClick,
    eventDrop: handleEventDrop,
    eventResize: handleEventResize,
    events: fetchEvents
  });
  
  calendar.render();
  
  // Add view buttons outside of FullCalendar's header
  document.querySelectorAll('.calendar-view-option').forEach(btn => {
    btn.addEventListener('click', function() {
      const view = this.getAttribute('data-view');
      calendar.changeView(view);
      
      // Update active state
      document.querySelectorAll('.calendar-view-option').forEach(b => b.classList.remove('active'));
      this.classList.add('active');
    });
  });
  
  // Initialize today and date range buttons
  const todayBtn = document.getElementById('calendar-today');
  if (todayBtn) {
    todayBtn.addEventListener('click', function() {
      calendar.today();
    });
  }
  
  const prevBtn = document.getElementById('calendar-prev');
  if (prevBtn) {
    prevBtn.addEventListener('click', function() {
      calendar.prev();
    });
  }
  
  const nextBtn = document.getElementById('calendar-next');
  if (nextBtn) {
    nextBtn.addEventListener('click', function() {
      calendar.next();
    });
  }
}

// Fetch events from the server
function fetchEvents(info, successCallback, failureCallback) {
  const start = info.startStr;
  const end = info.endStr;
  
  fetch(`/api/appointments?start=${start}&end=${end}`)
    .then(response => response.json())
    .then(data => {
      successCallback(data);
    })
    .catch(error => {
      console.error('Error fetching events:', error);
      failureCallback(error);
    });
}

// Handle clicking on a date
function handleDateClick(info) {
  // Only proceed if it's day view
  if (calendar.view.type !== 'timeGridDay' && calendar.view.type !== 'resourceTimeGridDay') {
    calendar.changeView('timeGridDay', info.dateStr);
    return;
  }
  
  // Show appointment form for the clicked time
  showAppointmentForm({
    start: info.date,
    end: new Date(info.date.getTime() + 60 * 60 * 1000) // 1 hour later
  });
}

// Handle selecting a time slot
function handleTimeSlotSelect(info) {
  // Show appointment form for the selected time range
  showAppointmentForm({
    start: info.start,
    end: info.end,
    resourceId: info.resource ? info.resource.id : null
  });
}

// Handle clicking on an event
function handleEventClick(info) {
  const appointmentId = info.event.id;
  showAppointmentDetail(appointmentId);
}

// Handle dropping an event (rescheduling)
function handleEventDrop(info) {
  updateAppointmentTime(
    info.event.id,
    info.event.start,
    info.event.end,
    info.newResource ? info.newResource.id : info.event.getResources()[0]?.id
  );
}

// Handle resizing an event (changing duration)
function handleEventResize(info) {
  updateAppointmentTime(
    info.event.id,
    info.event.start,
    info.event.end
  );
}

// Update appointment time on the server
function updateAppointmentTime(appointmentId, start, end, roomId) {
  const data = {
    start_time: start.toISOString(),
    end_time: end.toISOString()
  };
  
  if (roomId) {
    data.room_id = roomId;
  }
  
  fetch(`/appointments/${appointmentId}/update`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify(data)
  })
  .then(response => response.json())
  .then(data => {
    if (data.success) {
      showToast('Appointment updated successfully', 'success');
    } else {
      calendar.refetchEvents(); // Revert changes on failure
      showToast('Failed to update appointment: ' + data.error, 'error');
    }
  })
  .catch(error => {
    console.error('Error updating appointment:', error);
    calendar.refetchEvents(); // Revert changes on failure
    showToast('Failed to update appointment', 'error');
  });
}

// Show the appointment form
function showAppointmentForm(options) {
  const appointmentFormModal = document.getElementById('appointmentFormModal');
  if (!appointmentFormModal) return;
  
  // Set form values
  const startInput = document.getElementById('appointment-start');
  const endInput = document.getElementById('appointment-end');
  const roomSelect = document.getElementById('appointment-room');
  const dateDisplay = document.getElementById('appointment-date-display');
  
  if (startInput && options.start) {
    startInput.value = formatDateTimeForInput(options.start);
  }
  
  if (endInput && options.end) {
    endInput.value = formatDateTimeForInput(options.end);
  }
  
  if (roomSelect && options.resourceId) {
    roomSelect.value = options.resourceId;
  }
  
  if (dateDisplay && options.start) {
    dateDisplay.textContent = formatDateForDisplay(options.start);
  }
  
  // Show the modal
  const modal = new bootstrap.Modal(appointmentFormModal);
  modal.show();
}

// Format date for input fields
function formatDateTimeForInput(date) {
  const year = date.getFullYear();
  const month = String(date.getMonth() + 1).padStart(2, '0');
  const day = String(date.getDate()).padStart(2, '0');
  const hours = String(date.getHours()).padStart(2, '0');
  const minutes = String(date.getMinutes()).padStart(2, '0');
  
  return `${year}-${month}-${day}T${hours}:${minutes}`;
}

// Format date for display
function formatDateForDisplay(date) {
  const options = { weekday: 'long', year: 'numeric', month: 'long', day: 'numeric' };
  return date.toLocaleDateString(undefined, options);
}

// Show appointment details
function showAppointmentDetail(appointmentId) {
  const detailPopup = document.getElementById('appointment-detail-popup');
  if (!detailPopup) return;
  
  // Fetch appointment details
  fetch(`/appointments/${appointmentId}`)
    .then(response => response.json())
    .then(appointment => {
      // Populate the popup with appointment details
      const clientName = document.getElementById('appointment-client-name');
      const appointmentTime = document.getElementById('appointment-time');
      const appointmentRoom = document.getElementById('appointment-room-name');
      const appointmentStatus = document.getElementById('appointment-status');
      const appointmentNotes = document.getElementById('appointment-notes');
      const appointmentServices = document.getElementById('appointment-services');
      
      if (clientName) clientName.textContent = appointment.client.name;
      
      if (appointmentTime) {
        const start = new Date(appointment.start_time);
        const end = new Date(appointment.end_time);
        appointmentTime.textContent = `${formatTime(start)} - ${formatTime(end)}`;
      }
      
      if (appointmentRoom) appointmentRoom.textContent = appointment.room || 'No room assigned';
      
      if (appointmentStatus) {
        appointmentStatus.textContent = appointment.status;
        
        // Clear existing classes
        appointmentStatus.className = 'badge';
        
        // Add status-specific class
        if (appointment.status === 'scheduled') {
          appointmentStatus.classList.add('bg-primary');
        } else if (appointment.status === 'checked-in') {
          appointmentStatus.classList.add('bg-info');
        } else if (appointment.status === 'completed') {
          appointmentStatus.classList.add('bg-success');
        } else if (appointment.status === 'cancelled') {
          appointmentStatus.classList.add('bg-danger');
        }
      }
      
      if (appointmentNotes) appointmentNotes.textContent = appointment.notes || 'No notes';
      
      if (appointmentServices) {
        appointmentServices.innerHTML = '';
        
        if (appointment.services.length === 0) {
          appointmentServices.innerHTML = '<p>No services</p>';
        } else {
          const servicesList = document.createElement('ul');
          servicesList.className = 'list-group';
          
          appointment.services.forEach(service => {
            const serviceItem = document.createElement('li');
            serviceItem.className = 'list-group-item d-flex justify-content-between align-items-center';
            serviceItem.innerHTML = `
              <span>${service.name}</span>
              <span>$${service.price.toFixed(2)}</span>
            `;
            
            if (service.is_addon) {
              const addonBadge = document.createElement('span');
              addonBadge.className = 'badge bg-info ms-2';
              addonBadge.textContent = 'Add-on';
              serviceItem.querySelector('span:first-child').appendChild(addonBadge);
            }
            
            servicesList.appendChild(serviceItem);
          });
          
          appointmentServices.appendChild(servicesList);
        }
      }
      
      // Set button data attributes for actions
      const checkInBtn = document.getElementById('appointment-check-in');
      const addServiceBtn = document.getElementById('appointment-add-service');
      const editAppointmentBtn = document.getElementById('appointment-edit');
      const cancelAppointmentBtn = document.getElementById('appointment-cancel');
      
      if (checkInBtn) {
        checkInBtn.setAttribute('data-id', appointment.id);
        
        // Disable if not in scheduled status
        checkInBtn.disabled = appointment.status !== 'scheduled';
      }
      
      if (addServiceBtn) addServiceBtn.setAttribute('data-id', appointment.id);
      if (editAppointmentBtn) editAppointmentBtn.setAttribute('data-id', appointment.id);
      if (cancelAppointmentBtn) cancelAppointmentBtn.setAttribute('data-id', appointment.id);
      
      // Show the popup
      detailPopup.classList.add('show');
    })
    .catch(error => {
      console.error('Error fetching appointment details:', error);
      showToast('Failed to load appointment details', 'error');
    });
}

// Format time for display
function formatTime(date) {
  const hours = date.getHours();
  const minutes = String(date.getMinutes()).padStart(2, '0');
  const ampm = hours >= 12 ? 'PM' : 'AM';
  const displayHours = hours % 12 || 12;
  
  return `${displayHours}:${minutes} ${ampm}`;
}

// Initialize filters for appointments list
function initializeFilters() {
  const statusFilter = document.getElementById('status-filter');
  if (statusFilter) {
    statusFilter.addEventListener('change', function() {
      filterAppointmentsByStatus(this.value);
    });
  }
  
  const roomFilter = document.getElementById('room-filter');
  if (roomFilter) {
    roomFilter.addEventListener('change', function() {
      filterAppointmentsByRoom(this.value);
    });
  }
  
  const dateRangeStart = document.getElementById('date-range-start');
  const dateRangeEnd = document.getElementById('date-range-end');
  const applyDateRange = document.getElementById('apply-date-range');
  
  if (dateRangeStart && dateRangeEnd && applyDateRange) {
    applyDateRange.addEventListener('click', function() {
      const start = dateRangeStart.value;
      const end = dateRangeEnd.value;
      
      if (start && end) {
        window.location.href = `/appointments?start_date=${start}&end_date=${end}`;
      }
    });
  }
}

// Filter appointments by status
function filterAppointmentsByStatus(status) {
  const appointmentItems = document.querySelectorAll('.appointment-item');
  
  appointmentItems.forEach(item => {
    if (status === 'all' || item.getAttribute('data-status') === status) {
      item.style.display = '';
    } else {
      item.style.display = 'none';
    }
  });
}

// Filter appointments by room
function filterAppointmentsByRoom(roomId) {
  const appointmentItems = document.querySelectorAll('.appointment-item');
  
  appointmentItems.forEach(item => {
    if (roomId === 'all' || item.getAttribute('data-room-id') === roomId) {
      item.style.display = '';
    } else {
      item.style.display = 'none';
    }
  });
}

// Initialize appointment detail popup
function initializeAppointmentDetailPopup() {
  const detailPopup = document.getElementById('appointment-detail-popup');
  if (!detailPopup) return;
  
  // Close button functionality
  const closeBtn = detailPopup.querySelector('.appointment-detail-close');
  if (closeBtn) {
    closeBtn.addEventListener('click', function() {
      detailPopup.classList.remove('show');
    });
  }
  
  // Close when clicking outside the content
  detailPopup.addEventListener('click', function(e) {
    if (e.target === detailPopup) {
      detailPopup.classList.remove('show');
    }
  });
  
  // Check-in button
  const checkInBtn = document.getElementById('appointment-check-in');
  if (checkInBtn) {
    checkInBtn.addEventListener('click', function() {
      const appointmentId = this.getAttribute('data-id');
      checkInAppointment(appointmentId);
    });
  }
  
  // Add service button
  const addServiceBtn = document.getElementById('appointment-add-service');
  if (addServiceBtn) {
    addServiceBtn.addEventListener('click', function() {
      const appointmentId = this.getAttribute('data-id');
      showAddServiceModal(appointmentId);
    });
  }
  
  // Edit appointment button
  const editAppointmentBtn = document.getElementById('appointment-edit');
  if (editAppointmentBtn) {
    editAppointmentBtn.addEventListener('click', function() {
      const appointmentId = this.getAttribute('data-id');
      editAppointment(appointmentId);
    });
  }
  
  // Cancel appointment button
  const cancelAppointmentBtn = document.getElementById('appointment-cancel');
  if (cancelAppointmentBtn) {
    cancelAppointmentBtn.addEventListener('click', function() {
      const appointmentId = this.getAttribute('data-id');
      
      if (confirm('Are you sure you want to cancel this appointment?')) {
        cancelAppointment(appointmentId);
      }
    });
  }
}

// Check-in an appointment
function checkInAppointment(appointmentId) {
  fetch(`/appointments/${appointmentId}/check-in`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    }
  })
  .then(response => response.json())
  .then(data => {
    if (data.success) {
      showToast('Client checked in successfully', 'success');
      
      // Close the detail popup
      const detailPopup = document.getElementById('appointment-detail-popup');
      if (detailPopup) {
        detailPopup.classList.remove('show');
      }
      
      // Refresh calendar events
      if (calendar) {
        calendar.refetchEvents();
      }
      
      // Update appointment item in list view if present
      const appointmentItem = document.querySelector(`.appointment-item[data-id="${appointmentId}"]`);
      if (appointmentItem) {
        appointmentItem.setAttribute('data-status', 'checked-in');
        appointmentItem.classList.remove('scheduled');
        appointmentItem.classList.add('checked-in');
        
        const statusBadge = appointmentItem.querySelector('.appointment-item-status');
        if (statusBadge) {
          statusBadge.textContent = 'Checked-in';
          statusBadge.className = 'appointment-item-status checked-in';
        }
      }
    } else {
      showToast('Failed to check in client: ' + data.error, 'error');
    }
  })
  .catch(error => {
    console.error('Error checking in appointment:', error);
    showToast('Failed to check in client', 'error');
  });
}

// Show modal to add a service to an appointment
function showAddServiceModal(appointmentId) {
  const addServiceModal = document.getElementById('addServiceModal');
  if (!addServiceModal) return;
  
  // Set the appointment ID on the form
  const appointmentIdInput = addServiceModal.querySelector('#add-service-appointment-id');
  if (appointmentIdInput) {
    appointmentIdInput.value = appointmentId;
  }
  
  // Show the modal
  const modal = new bootstrap.Modal(addServiceModal);
  modal.show();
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
      showToast('Service added successfully', 'success');
      
      // Close the modal
      const addServiceModal = document.getElementById('addServiceModal');
      if (addServiceModal) {
        const modal = bootstrap.Modal.getInstance(addServiceModal);
        if (modal) modal.hide();
      }
      
      // Refresh calendar events
      if (calendar) {
        calendar.refetchEvents();
      }
    } else {
      showToast('Failed to add service: ' + data.error, 'error');
    }
  })
  .catch(error => {
    console.error('Error adding service:', error);
    showToast('Failed to add service', 'error');
  });
}

// Edit an appointment
function editAppointment(appointmentId) {
  // Fetch appointment details first
  fetch(`/appointments/${appointmentId}`)
    .then(response => response.json())
    .then(appointment => {
      showAppointmentForm({
        id: appointment.id,
        start: new Date(appointment.start_time),
        end: new Date(appointment.end_time),
        resourceId: appointment.room_id,
        clientId: appointment.client.id,
        status: appointment.status,
        notes: appointment.notes,
        services: appointment.services
      });
    })
    .catch(error => {
      console.error('Error fetching appointment for editing:', error);
      showToast('Failed to load appointment details', 'error');
    });
}

// Cancel an appointment
function cancelAppointment(appointmentId) {
  fetch(`/appointments/${appointmentId}/update`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify({ status: 'cancelled' })
  })
  .then(response => response.json())
  .then(data => {
    if (data.success) {
      showToast('Appointment cancelled successfully', 'success');
      
      // Close the detail popup
      const detailPopup = document.getElementById('appointment-detail-popup');
      if (detailPopup) {
        detailPopup.classList.remove('show');
      }
      
      // Refresh calendar events
      if (calendar) {
        calendar.refetchEvents();
      }
      
      // Update appointment item in list view if present
      const appointmentItem = document.querySelector(`.appointment-item[data-id="${appointmentId}"]`);
      if (appointmentItem) {
        appointmentItem.setAttribute('data-status', 'cancelled');
        appointmentItem.classList.remove('scheduled', 'checked-in', 'completed');
        appointmentItem.classList.add('cancelled');
        
        const statusBadge = appointmentItem.querySelector('.appointment-item-status');
        if (statusBadge) {
          statusBadge.textContent = 'Cancelled';
          statusBadge.className = 'appointment-item-status cancelled';
        }
      }
    } else {
      showToast('Failed to cancel appointment: ' + data.error, 'error');
    }
  })
  .catch(error => {
    console.error('Error cancelling appointment:', error);
    showToast('Failed to cancel appointment', 'error');
  });
}

// Initialize appointment form
function initializeAppointmentForm() {
  const appointmentForm = document.getElementById('appointment-form');
  if (!appointmentForm) return;
  
  appointmentForm.addEventListener('submit', function(e) {
    e.preventDefault();
    
    const formData = new FormData(this);
    const appointment = {
      client_id: formData.get('client_id'),
      room_id: formData.get('room_id'),
      start_time: formData.get('start_time'),
      end_time: formData.get('end_time'),
      service_ids: [...formData.getAll('service_ids')],
      notes: formData.get('notes')
    };
    
    // If there's an appointment ID, update it, otherwise create a new one
    const appointmentId = formData.get('appointment_id');
    
    if (appointmentId) {
      updateAppointment(appointmentId, appointment);
    } else {
      createAppointment(appointment);
    }
  });
  
  // Service selection handling
  const serviceCheckboxes = document.querySelectorAll('.service-option input[type="checkbox"]');
  serviceCheckboxes.forEach(checkbox => {
    checkbox.addEventListener('change', function() {
      const serviceOption = this.closest('.service-option');
      if (this.checked) {
        serviceOption.classList.add('selected');
      } else {
        serviceOption.classList.remove('selected');
      }
    });
  });
  
  // Duration calculation based on selected services
  document.querySelectorAll('input[name="service_ids"]').forEach(input => {
    input.addEventListener('change', function() {
      calculateAppointmentDuration();
    });
  });
}

// Calculate appointment duration based on selected services
function calculateAppointmentDuration() {
  const startInput = document.getElementById('appointment-start');
  const endInput = document.getElementById('appointment-end');
  
  if (!startInput || !endInput) return;
  
  // Get selected services
  const selectedServices = document.querySelectorAll('input[name="service_ids"]:checked');
  
  if (selectedServices.length === 0) return;
  
  // Calculate total duration
  let totalDuration = 0;
  selectedServices.forEach(service => {
    const duration = parseInt(service.getAttribute('data-duration')) || 0;
    totalDuration += duration;
  });
  
  // Update end time
  const startTime = new Date(startInput.value);
  const endTime = new Date(startTime.getTime() + totalDuration * 60 * 1000);
  
  endInput.value = formatDateTimeForInput(endTime);
}

// Create a new appointment
function createAppointment(appointment) {
  fetch('/appointments/create', {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify(appointment)
  })
  .then(response => response.json())
  .then(data => {
    if (data.success) {
      showToast('Appointment created successfully', 'success');
      
      // Close the form modal
      const appointmentFormModal = document.getElementById('appointmentFormModal');
      if (appointmentFormModal) {
        const modal = bootstrap.Modal.getInstance(appointmentFormModal);
        if (modal) modal.hide();
      }
      
      // Refresh calendar events
      if (calendar) {
        calendar.refetchEvents();
      }
    } else {
      showToast('Failed to create appointment: ' + data.error, 'error');
    }
  })
  .catch(error => {
    console.error('Error creating appointment:', error);
    showToast('Failed to create appointment', 'error');
  });
}

// Update an existing appointment
function updateAppointment(appointmentId, appointment) {
  fetch(`/appointments/${appointmentId}/update`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify(appointment)
  })
  .then(response => response.json())
  .then(data => {
    if (data.success) {
      showToast('Appointment updated successfully', 'success');
      
      // Close the form modal
      const appointmentFormModal = document.getElementById('appointmentFormModal');
      if (appointmentFormModal) {
        const modal = bootstrap.Modal.getInstance(appointmentFormModal);
        if (modal) modal.hide();
      }
      
      // Refresh calendar events
      if (calendar) {
        calendar.refetchEvents();
      }
    } else {
      showToast('Failed to update appointment: ' + data.error, 'error');
    }
  })
  .catch(error => {
    console.error('Error updating appointment:', error);
    showToast('Failed to update appointment', 'error');
  });
}

// Initialize check-in functionality for list view
function initializeCheckIn() {
  document.querySelectorAll('.btn-check-in').forEach(btn => {
    btn.addEventListener('click', function(e) {
      e.preventDefault();
      const appointmentId = this.getAttribute('data-id');
      checkInAppointment(appointmentId);
    });
  });
}

// Initialize room status display
function initializeRoomStatus() {
  // Refresh room status every 2 minutes
  setInterval(refreshRoomStatus, 120000);
}

// Refresh room status
function refreshRoomStatus() {
  // Get all room status cards
  const roomStatusCards = document.querySelectorAll('.room-status-card');
  
  // For each room, check if there's a current appointment
  roomStatusCards.forEach(card => {
    const roomId = card.getAttribute('data-room-id');
    
    fetch(`/rooms/${roomId}/status`)
      .then(response => response.json())
      .then(data => {
        const statusIndicator = card.querySelector('.room-status-indicator');
        const currentAppointment = card.querySelector('.room-current-appointment');
        
        if (data.occupied) {
          // Room is occupied
          card.classList.add('occupied');
          card.classList.remove('available');
          
          if (statusIndicator) {
            statusIndicator.classList.add('occupied');
            statusIndicator.classList.remove('available');
          }
          
          if (currentAppointment) {
            currentAppointment.innerHTML = `
              <div class="room-appointment-time">${formatTime(new Date(data.appointment.start_time))} - ${formatTime(new Date(data.appointment.end_time))}</div>
              <div class="room-appointment-client">${data.appointment.client_name}</div>
              <div class="room-appointment-service">${data.appointment.service}</div>
            `;
          }
        } else {
          // Room is available
          card.classList.add('available');
          card.classList.remove('occupied');
          
          if (statusIndicator) {
            statusIndicator.classList.add('available');
            statusIndicator.classList.remove('occupied');
          }
          
          if (currentAppointment) {
            currentAppointment.innerHTML = '<div class="text-muted">No current appointment</div>';
          }
        }
      })
      .catch(error => {
        console.error('Error fetching room status:', error);
      });
  });
}

// Initialize Calendly integration
function initializeCalendly() {
  const calendlyContainer = document.getElementById('calendly-container');
  if (!calendlyContainer) return;
  
  const calendlyConfig = calendlyContainer.getAttribute('data-config');
  if (!calendlyConfig) return;
  
  try {
    const config = JSON.parse(calendlyConfig);
    
    // Initialize Calendly widget
    Calendly.initInlineWidget({
      url: config.url,
      parentElement: calendlyContainer,
      prefill: {
        name: config.name,
        email: config.email,
        custom_answers: config.custom_answers
      }
    });
  } catch (e) {
    console.error('Error initializing Calendly:', e);
    calendlyContainer.innerHTML = '<div class="alert alert-danger">Failed to initialize Calendly</div>';
  }
}

// Show a toast notification
function showToast(message, type = 'info') {
  // Check if the toast container exists, create it if not
  let toastContainer = document.querySelector('.toast-container');
  if (!toastContainer) {
    toastContainer = document.createElement('div');
    toastContainer.className = 'toast-container position-fixed bottom-0 end-0 p-3';
    document.body.appendChild(toastContainer);
  }
  
  // Create the toast element
  const toastId = 'toast-' + Date.now();
  const toastHtml = `
    <div id="${toastId}" class="toast" role="alert" aria-live="assertive" aria-atomic="true">
      <div class="toast-header ${type === 'success' ? 'bg-success text-white' : type === 'error' ? 'bg-danger text-white' : 'bg-primary text-white'}">
        <strong class="me-auto">${type === 'success' ? 'Success' : type === 'error' ? 'Error' : 'Notification'}</strong>
        <small>just now</small>
        <button type="button" class="btn-close ${type === 'success' || type === 'error' ? 'btn-close-white' : ''}" data-bs-dismiss="toast" aria-label="Close"></button>
      </div>
      <div class="toast-body">
        ${message}
      </div>
    </div>
  `;
  
  // Add the toast to the container
  toastContainer.insertAdjacentHTML('beforeend', toastHtml);
  
  // Initialize and show the toast
  const toastElement = document.getElementById(toastId);
  const toast = new bootstrap.Toast(toastElement, {
    autohide: true,
    delay: 5000
  });
  toast.show();
  
  // Clean up the toast after it's hidden
  toastElement.addEventListener('hidden.bs.toast', function() {
    toastElement.remove();
  });
}
