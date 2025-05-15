
// Add smooth reveal animation to dashboard tiles
document.addEventListener('DOMContentLoaded', function() {
    const tiles = document.querySelectorAll('.dashboard-tile');
    
    tiles.forEach((tile, index) => {
        tile.style.opacity = '0';
        tile.style.transform = 'translateY(20px)';
        
        setTimeout(() => {
            tile.style.transition = 'all 0.5s ease';
            tile.style.opacity = '1';
            tile.style.transform = 'translateY(0)';
        }, index * 100);
    });
});

document.addEventListener('DOMContentLoaded', function() {
  // Initialize dashboard components
  initializeDashboardCharts();
  initializeNotificationSystem();
  initializeAppointmentsRefresh();
  initializeRoomStatus();
  setupQuickActions();
});

// Initialize charts for dashboard statistics
function initializeDashboardCharts() {
  // Monthly appointments chart
  if (document.getElementById('appointmentsChart')) {
    const ctx = document.getElementById('appointmentsChart').getContext('2d');
    
    // Sample data - This would normally come from an API
    const months = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
    const currentMonth = new Date().getMonth();
    const visibleMonths = months.slice(currentMonth - 5, currentMonth + 1);
    
    new Chart(ctx, {
      type: 'line',
      data: {
        labels: visibleMonths,
        datasets: [{
          label: 'Appointments',
          data: [65, 59, 80, 81, 56, 55],
          borderColor: '#008080',
          backgroundColor: 'rgba(0, 128, 128, 0.1)',
          tension: 0.3,
          borderWidth: 2,
          pointBackgroundColor: '#008080',
          fill: true
        }]
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: {
          legend: {
            display: false
          },
          tooltip: {
            backgroundColor: 'rgba(0, 0, 0, 0.7)',
            titleColor: '#fff',
            bodyColor: '#fff',
            displayColors: false,
            callbacks: {
              title: function(tooltipItem) {
                return tooltipItem[0].label;
              },
              label: function(tooltipItem) {
                return tooltipItem.formattedValue + ' appointments';
              }
            }
          }
        },
        scales: {
          y: {
            beginAtZero: true,
            ticks: {
              precision: 0
            }
          }
        }
      }
    });
  }

  // Revenue chart
  if (document.getElementById('revenueChart')) {
    const ctx = document.getElementById('revenueChart').getContext('2d');
    
    new Chart(ctx, {
      type: 'bar',
      data: {
        labels: ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'],
        datasets: [{
          label: 'Revenue',
          data: [1200, 1900, 800, 1700, 2100, 1500, 1300],
          backgroundColor: '#daa520',
          borderRadius: 4
        }]
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: {
          legend: {
            display: false
          },
          tooltip: {
            backgroundColor: 'rgba(0, 0, 0, 0.7)',
            titleColor: '#fff',
            bodyColor: '#fff',
            displayColors: false,
            callbacks: {
              title: function(tooltipItem) {
                return tooltipItem[0].label;
              },
              label: function(tooltipItem) {
                return '$' + tooltipItem.formattedValue;
              }
            }
          }
        },
        scales: {
          y: {
            beginAtZero: true,
            ticks: {
              callback: function(value) {
                return '$' + value;
              }
            }
          }
        }
      }
    });
  }

  // Services distribution chart
  if (document.getElementById('servicesChart')) {
    const ctx = document.getElementById('servicesChart').getContext('2d');
    
    new Chart(ctx, {
      type: 'doughnut',
      data: {
        labels: ['Massage', 'Energy Work', 'Animal Services', 'Packages'],
        datasets: [{
          data: [45, 25, 15, 15],
          backgroundColor: ['#008080', '#daa520', '#b2d8d8', '#b8860b'],
          borderWidth: 1
        }]
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: {
          legend: {
            position: 'right',
            labels: {
              boxWidth: 12,
              padding: 15
            }
          },
          tooltip: {
            backgroundColor: 'rgba(0, 0, 0, 0.7)',
            titleColor: '#fff',
            bodyColor: '#fff',
            displayColors: false,
            callbacks: {
              label: function(tooltipItem) {
                return tooltipItem.label + ': ' + tooltipItem.formattedValue + '%';
              }
            }
          }
        }
      }
    });
  }

  // Grant progress chart
  if (document.getElementById('grantProgressChart')) {
    const ctx = document.getElementById('grantProgressChart').getContext('2d');
    
    new Chart(ctx, {
      type: 'bar',
      data: {
        labels: ['Community Healing Project'],
        datasets: [
          {
            label: 'Progress',
            data: [65],
            backgroundColor: '#008080',
            borderRadius: 4
          },
          {
            label: 'Target',
            data: [100],
            backgroundColor: '#aaaaaa',
            borderRadius: 4
          }
        ]
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        indexAxis: 'y',
        plugins: {
          legend: {
            display: false
          },
          tooltip: {
            backgroundColor: 'rgba(0, 0, 0, 0.7)',
            titleColor: '#fff',
            bodyColor: '#fff',
            displayColors: false,
            callbacks: {
              label: function(tooltipItem) {
                return tooltipItem.dataset.label + ': ' + tooltipItem.formattedValue + '%';
              }
            }
          }
        },
        scales: {
          x: {
            min: 0,
            max: 100,
            ticks: {
              callback: function(value) {
                return value + '%';
              }
            }
          }
        }
      }
    });
  }
}

// Initialize the notification system
function initializeNotificationSystem() {
  // Fetch notifications periodically
  fetchNotifications();
  
  // Set up refresh interval (every minute)
  setInterval(fetchNotifications, 60000);
  
  // Mark notification as read when clicked
  document.querySelectorAll('.notification-item').forEach(item => {
    item.addEventListener('click', function() {
      const notificationId = this.getAttribute('data-id');
      markNotificationAsRead(notificationId);
    });
  });
}

// Fetch notifications from the server
function fetchNotifications() {
  // This would normally make an AJAX request to the server
  // For now, we'll just update the count in the navbar
  const notificationBadge = document.querySelector('.notification-badge');
  if (notificationBadge) {
    // Simulate updating the count (in a real app, this would come from the server)
    const currentCount = parseInt(notificationBadge.textContent);
    if (!isNaN(currentCount)) {
      notificationBadge.textContent = currentCount;
    }
  }
}

// Mark a notification as read
function markNotificationAsRead(notificationId) {
  // Send AJAX request to mark notification as read
  fetch(`/notifications/mark-read/${notificationId}`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    }
  })
  .then(response => response.json())
  .then(data => {
    if (data.success) {
      // Update UI to show notification as read
      const notificationItem = document.querySelector(`.notification-item[data-id="${notificationId}"]`);
      if (notificationItem) {
        notificationItem.classList.remove('unread');
      }
      
      // Update notification count
      updateNotificationCount();
    }
  })
  .catch(error => {
    console.error('Error marking notification as read:', error);
  });
}

// Update the notification count in the navbar
function updateNotificationCount() {
  // Count unread notifications
  const unreadCount = document.querySelectorAll('.notification-item.unread').length;
  
  // Update the badge
  const notificationBadge = document.querySelector('.notification-badge');
  if (notificationBadge) {
    notificationBadge.textContent = unreadCount;
    
    // Hide badge if count is zero
    if (unreadCount === 0) {
      notificationBadge.style.display = 'none';
    } else {
      notificationBadge.style.display = 'block';
    }
  }
}

// Initialize appointments refresh
function initializeAppointmentsRefresh() {
  // Refresh upcoming appointments every 5 minutes
  setInterval(refreshAppointments, 300000);
  
  // Set up click handlers for appointment actions
  setupAppointmentActions();
}

// Refresh the appointments list
function refreshAppointments() {
  fetch('/api/appointments')
    .then(response => response.json())
    .then(data => {
      if (data.success) {
        // Update appointments display
        updateAppointmentsDisplay(data.appointments);
      } else {
        console.error('Failed to refresh appointments:', data.error);
      }
    })
    .catch(error => {
      console.error('Error refreshing appointments:', error);
    });
}

function updateAppointmentsDisplay(appointments) {
  const container = document.querySelector('.appointments-list');
  if (!container) return;
  
  // Update the UI with new appointments data
  container.innerHTML = appointments.map(appt => `
    <div class="appointment-item">
      <span class="time">${new Date(appt.start_time).toLocaleTimeString()}</span>
      <span class="client">${appt.client_name}</span>
      <span class="status">${appt.status}</span>
    </div>
  `).join('');
}

// Set up appointment action buttons
function setupAppointmentActions() {
  // Check-in button
  document.querySelectorAll('.btn-check-in').forEach(button => {
    button.addEventListener('click', function(e) {
      e.preventDefault();
      const appointmentId = this.getAttribute('data-id');
      checkInAppointment(appointmentId);
    });
  });
  
  // Add service button
  document.querySelectorAll('.btn-add-service').forEach(button => {
    button.addEventListener('click', function(e) {
      e.preventDefault();
      const appointmentId = this.getAttribute('data-id');
      showAddServiceModal(appointmentId);
    });
  });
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
      // Update UI to show appointment as checked-in
      const appointmentItem = document.querySelector(`.appointment-item[data-id="${appointmentId}"]`);
      if (appointmentItem) {
        appointmentItem.querySelector('.appointment-status').textContent = 'Checked-in';
        appointmentItem.classList.remove('scheduled');
        appointmentItem.classList.add('checked-in');
      }
      
      // Show success message
      showToast('Client successfully checked in!', 'success');
    }
  })
  .catch(error => {
    console.error('Error checking in appointment:', error);
    showToast('Failed to check in client. Please try again.', 'error');
  });
}

// Show the add service modal
function showAddServiceModal(appointmentId) {
  // In a real application, this would show a modal dialog with service options
  console.log('Showing add service modal for appointment:', appointmentId);
}

// Initialize room status updates
function initializeRoomStatus() {
  // Refresh room status every 2 minutes
  setInterval(refreshRoomStatus, 120000);
}

// Refresh the room status
function refreshRoomStatus() {
  // In a real application, this would make an AJAX request to get the latest room status
  console.log('Refreshing room status...');
}

// Set up quick action buttons
function setupQuickActions() {
  // New appointment button
  const newAppointmentBtn = document.getElementById('new-appointment-btn');
  if (newAppointmentBtn) {
    newAppointmentBtn.addEventListener('click', function() {
      window.location.href = '/appointments?new=true';
    });
  }
  
  // New client button
  const newClientBtn = document.getElementById('new-client-btn');
  if (newClientBtn) {
    newClientBtn.addEventListener('click', function() {
      window.location.href = '/clients?new=true';
    });
  }
  
  // New transaction button
  const newTransactionBtn = document.getElementById('new-transaction-btn');
  if (newTransactionBtn) {
    newTransactionBtn.addEventListener('click', function() {
      window.location.href = '/pos';
    });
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
