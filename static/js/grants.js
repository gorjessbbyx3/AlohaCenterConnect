document.addEventListener('DOMContentLoaded', function() {
  // Initialize grants components
  initializeGrantForms();
  initializeGoalsForms();
  initializeAccomplishmentForms();
  initializeTestimonialForms();
  initializeGrantFilters();
  initializeGrantCharts();
  initializeExpandCollapse();
});

// Initialize grant forms
function initializeGrantForms() {
  // New grant form
  const newGrantForm = document.getElementById('new-grant-form');
  if (newGrantForm) {
    newGrantForm.addEventListener('submit', function(e) {
      if (!validateGrantForm(this)) {
        e.preventDefault();
      }
    });
    
    // Date input constraints
    const startDateInput = document.getElementById('grant-start-date');
    const endDateInput = document.getElementById('grant-end-date');
    
    if (startDateInput && endDateInput) {
      startDateInput.addEventListener('change', function() {
        endDateInput.min = this.value;
        
        // If end date is before start date, update it
        if (endDateInput.value && endDateInput.value < this.value) {
          endDateInput.value = this.value;
        }
      });
      
      endDateInput.addEventListener('change', function() {
        startDateInput.max = this.value;
        
        // If start date is after end date, update it
        if (startDateInput.value && startDateInput.value > this.value) {
          startDateInput.value = this.value;
        }
      });
    }
  }
  
  // Edit grant form
  const editGrantForm = document.getElementById('edit-grant-form');
  if (editGrantForm) {
    editGrantForm.addEventListener('submit', function(e) {
      if (!validateGrantForm(this)) {
        e.preventDefault();
      }
    });
    
    // Date input constraints
    const startDateInput = document.getElementById('edit-grant-start-date');
    const endDateInput = document.getElementById('edit-grant-end-date');
    
    if (startDateInput && endDateInput) {
      startDateInput.addEventListener('change', function() {
        endDateInput.min = this.value;
        
        // If end date is before start date, update it
        if (endDateInput.value && endDateInput.value < this.value) {
          endDateInput.value = this.value;
        }
      });
      
      endDateInput.addEventListener('change', function() {
        startDateInput.max = this.value;
        
        // If start date is after end date, update it
        if (startDateInput.value && startDateInput.value > this.value) {
          startDateInput.value = this.value;
        }
      });
    }
  }
  
  // Grant status changes
  const grantStatusSelects = document.querySelectorAll('.grant-status-select');
  grantStatusSelects.forEach(select => {
    select.addEventListener('change', function() {
      const grantId = this.getAttribute('data-grant-id');
      const status = this.value;
      
      updateGrantStatus(grantId, status);
    });
  });
  
  // Delete grant buttons
  document.querySelectorAll('.delete-grant-btn').forEach(btn => {
    btn.addEventListener('click', function() {
      const grantId = this.getAttribute('data-grant-id');
      const grantName = this.getAttribute('data-grant-name');
      
      if (confirm(`Are you sure you want to delete the grant "${grantName}"? This will also delete all goals, accomplishments, and testimonials associated with this grant. This action cannot be undone.`)) {
        deleteGrant(grantId);
      }
    });
  });
}

// Validate grant form
function validateGrantForm(form) {
  let isValid = true;
  
  // Required fields
  const requiredFields = ['name', 'grantor', 'amount', 'start_date', 'end_date', 'status'];
  requiredFields.forEach(field => {
    const input = form.querySelector(`[name="${field}"]`);
    if (input && !input.value.trim()) {
      isValid = false;
      input.classList.add('is-invalid');
    } else if (input) {
      input.classList.remove('is-invalid');
    }
  });
  
  // Amount validation
  const amountInput = form.querySelector('[name="amount"]');
  if (amountInput && amountInput.value.trim()) {
    const amount = parseFloat(amountInput.value);
    if (isNaN(amount) || amount <= 0) {
      isValid = false;
      amountInput.classList.add('is-invalid');
      
      // Add custom error message
      let errorDiv = amountInput.nextElementSibling;
      if (!errorDiv || !errorDiv.classList.contains('invalid-feedback')) {
        errorDiv = document.createElement('div');
        errorDiv.className = 'invalid-feedback';
        amountInput.parentNode.insertBefore(errorDiv, amountInput.nextSibling);
      }
      errorDiv.textContent = 'Please enter a valid amount';
    } else {
      amountInput.classList.remove('is-invalid');
    }
  }
  
  // Date validation
  const startDateInput = form.querySelector('[name="start_date"]');
  const endDateInput = form.querySelector('[name="end_date"]');
  
  if (startDateInput && startDateInput.value && endDateInput && endDateInput.value) {
    const startDate = new Date(startDateInput.value);
    const endDate = new Date(endDateInput.value);
    
    if (startDate > endDate) {
      isValid = false;
      endDateInput.classList.add('is-invalid');
      
      // Add custom error message
      let errorDiv = endDateInput.nextElementSibling;
      if (!errorDiv || !errorDiv.classList.contains('invalid-feedback')) {
        errorDiv = document.createElement('div');
        errorDiv.className = 'invalid-feedback';
        endDateInput.parentNode.insertBefore(errorDiv, endDateInput.nextSibling);
      }
      errorDiv.textContent = 'End date cannot be before start date';
    } else {
      endDateInput.classList.remove('is-invalid');
    }
  }
  
  return isValid;
}

// Update grant status
function updateGrantStatus(grantId, status) {
  const formData = new FormData();
  formData.append('status', status);
  
  fetch(`/grants/${grantId}/update-status`, {
    method: 'POST',
    body: formData
  })
  .then(response => response.json())
  .then(data => {
    if (data.success) {
      showToast('Grant status updated successfully', 'success');
      
      // Update status badge
      const statusBadge = document.querySelector(`.grant-status-badge[data-grant-id="${grantId}"]`);
      if (statusBadge) {
        // Clear existing classes
        statusBadge.className = 'grant-card-status';
        statusBadge.textContent = status;
        
        // Add status-specific class
        statusBadge.classList.add(status.toLowerCase());
      }
      
      // Update status in card
      const grantCard = document.querySelector(`.grant-card[data-grant-id="${grantId}"]`);
      if (grantCard) {
        grantCard.setAttribute('data-status', status);
      }
    } else {
      showToast(`Failed to update grant status: ${data.error}`, 'error');
      
      // Revert the select value
      const select = document.querySelector(`.grant-status-select[data-grant-id="${grantId}"]`);
      if (select) {
        select.value = select.getAttribute('data-original-value');
      }
    }
  })
  .catch(error => {
    console.error('Error updating grant status:', error);
    showToast('Failed to update grant status', 'error');
    
    // Revert the select value
    const select = document.querySelector(`.grant-status-select[data-grant-id="${grantId}"]`);
    if (select) {
      select.value = select.getAttribute('data-original-value');
    }
  });
}

// Delete a grant
function deleteGrant(grantId) {
  fetch(`/grants/${grantId}/delete`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    }
  })
  .then(response => response.json())
  .then(data => {
    if (data.success) {
      showToast('Grant deleted successfully', 'success');
      
      // Remove grant from the UI
      const grantCard = document.querySelector(`.grant-card[data-grant-id="${grantId}"]`);
      if (grantCard) {
        grantCard.remove();
      }
    } else {
      showToast(`Failed to delete grant: ${data.error}`, 'error');
    }
  })
  .catch(error => {
    console.error('Error deleting grant:', error);
    showToast('Failed to delete grant', 'error');
  });
}

// Initialize goals forms
function initializeGoalsForms() {
  // New goal form
  const newGoalForm = document.getElementById('new-goal-form');
  if (newGoalForm) {
    newGoalForm.addEventListener('submit', function(e) {
      if (!validateGoalForm(this)) {
        e.preventDefault();
      }
    });
  }
  
  // Edit goal forms
  document.querySelectorAll('.edit-goal-form').forEach(form => {
    form.addEventListener('submit', function(e) {
      if (!validateGoalForm(this)) {
        e.preventDefault();
      }
    });
  });
  
  // Update goal progress forms
  document.querySelectorAll('.update-goal-progress-form').forEach(form => {
    form.addEventListener('submit', function(e) {
      if (!validateGoalProgressForm(this)) {
        e.preventDefault();
      }
    });
    
    // Progress slider
    const progressSlider = form.querySelector('input[type="range"]');
    const progressValue = form.querySelector('.progress-value');
    const progressInput = form.querySelector('input[name="current_progress"]');
    
    if (progressSlider && progressValue && progressInput) {
      progressSlider.addEventListener('input', function() {
        const value = this.value;
        progressValue.textContent = value;
        progressInput.value = value;
      });
    }
  });
  
  // Delete goal buttons
  document.querySelectorAll('.delete-goal-btn').forEach(btn => {
    btn.addEventListener('click', function() {
      const goalId = this.getAttribute('data-goal-id');
      const grantId = this.getAttribute('data-grant-id');
      
      if (confirm('Are you sure you want to delete this goal? This action cannot be undone.')) {
        deleteGoal(grantId, goalId);
      }
    });
  });
}

// Validate goal form
function validateGoalForm(form) {
  let isValid = true;
  
  // Description is required
  const descriptionInput = form.querySelector('[name="description"]');
  if (descriptionInput && !descriptionInput.value.trim()) {
    isValid = false;
    descriptionInput.classList.add('is-invalid');
  } else if (descriptionInput) {
    descriptionInput.classList.remove('is-invalid');
  }
  
  // Target validation (if provided should be a number)
  const targetInput = form.querySelector('[name="target"]');
  if (targetInput && targetInput.value.trim()) {
    const target = parseFloat(targetInput.value);
    if (isNaN(target) || target <= 0) {
      isValid = false;
      targetInput.classList.add('is-invalid');
      
      // Add custom error message
      let errorDiv = targetInput.nextElementSibling;
      if (!errorDiv || !errorDiv.classList.contains('invalid-feedback')) {
        errorDiv = document.createElement('div');
        errorDiv.className = 'invalid-feedback';
        targetInput.parentNode.insertBefore(errorDiv, targetInput.nextSibling);
      }
      errorDiv.textContent = 'Please enter a valid target';
    } else {
      targetInput.classList.remove('is-invalid');
    }
  }
  
  return isValid;
}

// Validate goal progress form
function validateGoalProgressForm(form) {
  let isValid = true;
  
  // Progress is required
  const progressInput = form.querySelector('[name="current_progress"]');
  if (progressInput && !progressInput.value.trim()) {
    isValid = false;
    progressInput.classList.add('is-invalid');
  } else if (progressInput) {
    progressInput.classList.remove('is-invalid');
  }
  
  return isValid;
}

// Delete a goal
function deleteGoal(grantId, goalId) {
  fetch(`/grants/${grantId}/goals/${goalId}/delete`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    }
  })
  .then(response => response.json())
  .then(data => {
    if (data.success) {
      showToast('Goal deleted successfully', 'success');
      
      // Remove goal from the UI
      const goalItem = document.querySelector(`.grant-goal[data-goal-id="${goalId}"]`);
      if (goalItem) {
        goalItem.remove();
      }
    } else {
      showToast(`Failed to delete goal: ${data.error}`, 'error');
    }
  })
  .catch(error => {
    console.error('Error deleting goal:', error);
    showToast('Failed to delete goal', 'error');
  });
}

// Initialize accomplishment forms
function initializeAccomplishmentForms() {
  // New accomplishment form
  const newAccomplishmentForm = document.getElementById('new-accomplishment-form');
  if (newAccomplishmentForm) {
    newAccomplishmentForm.addEventListener('submit', function(e) {
      if (!validateAccomplishmentForm(this)) {
        e.preventDefault();
      }
    });
    
    // Current date as default
    const dateInput = newAccomplishmentForm.querySelector('[name="date_achieved"]');
    if (dateInput && !dateInput.value) {
      const today = new Date();
      const year = today.getFullYear();
      const month = String(today.getMonth() + 1).padStart(2, '0');
      const day = String(today.getDate()).padStart(2, '0');
      
      dateInput.value = `${year}-${month}-${day}`;
    }
  }
  
  // Edit accomplishment forms
  document.querySelectorAll('.edit-accomplishment-form').forEach(form => {
    form.addEventListener('submit', function(e) {
      if (!validateAccomplishmentForm(this)) {
        e.preventDefault();
      }
    });
  });
  
  // Delete accomplishment buttons
  document.querySelectorAll('.delete-accomplishment-btn').forEach(btn => {
    btn.addEventListener('click', function() {
      const accomplishmentId = this.getAttribute('data-accomplishment-id');
      const grantId = this.getAttribute('data-grant-id');
      
      if (confirm('Are you sure you want to delete this accomplishment? This action cannot be undone.')) {
        deleteAccomplishment(grantId, accomplishmentId);
      }
    });
  });
}

// Validate accomplishment form
function validateAccomplishmentForm(form) {
  let isValid = true;
  
  // Required fields
  const requiredFields = ['description', 'date_achieved'];
  requiredFields.forEach(field => {
    const input = form.querySelector(`[name="${field}"]`);
    if (input && !input.value.trim()) {
      isValid = false;
      input.classList.add('is-invalid');
    } else if (input) {
      input.classList.remove('is-invalid');
    }
  });
  
  // Date validation
  const dateInput = form.querySelector('[name="date_achieved"]');
  if (dateInput && dateInput.value.trim()) {
    const date = new Date(dateInput.value);
    const today = new Date();
    
    if (date > today) {
      isValid = false;
      dateInput.classList.add('is-invalid');
      
      // Add custom error message
      let errorDiv = dateInput.nextElementSibling;
      if (!errorDiv || !errorDiv.classList.contains('invalid-feedback')) {
        errorDiv = document.createElement('div');
        errorDiv.className = 'invalid-feedback';
        dateInput.parentNode.insertBefore(errorDiv, dateInput.nextSibling);
      }
      errorDiv.textContent = 'Date cannot be in the future';
    } else {
      dateInput.classList.remove('is-invalid');
    }
  }
  
  return isValid;
}

// Delete an accomplishment
function deleteAccomplishment(grantId, accomplishmentId) {
  fetch(`/grants/${grantId}/accomplishments/${accomplishmentId}/delete`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    }
  })
  .then(response => response.json())
  .then(data => {
    if (data.success) {
      showToast('Accomplishment deleted successfully', 'success');
      
      // Remove accomplishment from the UI
      const accomplishmentItem = document.querySelector(`.grant-accomplishment[data-accomplishment-id="${accomplishmentId}"]`);
      if (accomplishmentItem) {
        accomplishmentItem.remove();
      }
    } else {
      showToast(`Failed to delete accomplishment: ${data.error}`, 'error');
    }
  })
  .catch(error => {
    console.error('Error deleting accomplishment:', error);
    showToast('Failed to delete accomplishment', 'error');
  });
}

// Initialize testimonial forms
function initializeTestimonialForms() {
  // New testimonial form
  const newTestimonialForm = document.getElementById('new-testimonial-form');
  if (newTestimonialForm) {
    newTestimonialForm.addEventListener('submit', function(e) {
      if (!validateTestimonialForm(this)) {
        e.preventDefault();
      }
    });
    
    // Anonymous checkbox handling
    const anonymousCheckbox = newTestimonialForm.querySelector('#is_anonymous');
    const clientSelect = newTestimonialForm.querySelector('#client_id');
    
    if (anonymousCheckbox && clientSelect) {
      anonymousCheckbox.addEventListener('change', function() {
        if (this.checked) {
          clientSelect.disabled = true;
          clientSelect.value = '';
        } else {
          clientSelect.disabled = false;
        }
      });
    }
    
    // Current date as default
    const dateInput = newTestimonialForm.querySelector('[name="testimonial_date"]');
    if (dateInput && !dateInput.value) {
      const today = new Date();
      const year = today.getFullYear();
      const month = String(today.getMonth() + 1).padStart(2, '0');
      const day = String(today.getDate()).padStart(2, '0');
      
      dateInput.value = `${year}-${month}-${day}`;
    }
  }
  
  // Edit testimonial forms
  document.querySelectorAll('.edit-testimonial-form').forEach(form => {
    form.addEventListener('submit', function(e) {
      if (!validateTestimonialForm(this)) {
        e.preventDefault();
      }
    });
    
    // Anonymous checkbox handling
    const anonymousCheckbox = form.querySelector('[name="is_anonymous"]');
    const clientSelect = form.querySelector('[name="client_id"]');
    
    if (anonymousCheckbox && clientSelect) {
      anonymousCheckbox.addEventListener('change', function() {
        if (this.checked) {
          clientSelect.disabled = true;
          clientSelect.value = '';
        } else {
          clientSelect.disabled = false;
        }
      });
      
      // Initialize state
      if (anonymousCheckbox.checked) {
        clientSelect.disabled = true;
      }
    }
  });
  
  // Delete testimonial buttons
  document.querySelectorAll('.delete-testimonial-btn').forEach(btn => {
    btn.addEventListener('click', function() {
      const testimonialId = this.getAttribute('data-testimonial-id');
      const grantId = this.getAttribute('data-grant-id');
      
      if (confirm('Are you sure you want to delete this testimonial? This action cannot be undone.')) {
        deleteTestimonial(grantId, testimonialId);
      }
    });
  });
}

// Validate testimonial form
function validateTestimonialForm(form) {
  let isValid = true;
  
  // Required fields
  const requiredFields = ['testimonial', 'testimonial_date'];
  requiredFields.forEach(field => {
    const input = form.querySelector(`[name="${field}"]`);
    if (input && !input.value.trim()) {
      isValid = false;
      input.classList.add('is-invalid');
    } else if (input) {
      input.classList.remove('is-invalid');
    }
  });
  
  // Client is required if not anonymous
  const anonymousCheckbox = form.querySelector('[name="is_anonymous"]');
  const clientSelect = form.querySelector('[name="client_id"]');
  
  if (anonymousCheckbox && clientSelect && !anonymousCheckbox.checked && !clientSelect.value) {
    isValid = false;
    clientSelect.classList.add('is-invalid');
    
    // Add custom error message
    let errorDiv = clientSelect.nextElementSibling;
    if (!errorDiv || !errorDiv.classList.contains('invalid-feedback')) {
      errorDiv = document.createElement('div');
      errorDiv.className = 'invalid-feedback';
      clientSelect.parentNode.insertBefore(errorDiv, clientSelect.nextSibling);
    }
    errorDiv.textContent = 'Please select a client or mark as anonymous';
  } else if (clientSelect) {
    clientSelect.classList.remove('is-invalid');
  }
  
  // Date validation
  const dateInput = form.querySelector('[name="testimonial_date"]');
  if (dateInput && dateInput.value.trim()) {
    const date = new Date(dateInput.value);
    const today = new Date();
    
    if (date > today) {
      isValid = false;
      dateInput.classList.add('is-invalid');
      
      // Add custom error message
      let errorDiv = dateInput.nextElementSibling;
      if (!errorDiv || !errorDiv.classList.contains('invalid-feedback')) {
        errorDiv = document.createElement('div');
        errorDiv.className = 'invalid-feedback';
        dateInput.parentNode.insertBefore(errorDiv, dateInput.nextSibling);
      }
      errorDiv.textContent = 'Date cannot be in the future';
    } else {
      dateInput.classList.remove('is-invalid');
    }
  }
  
  return isValid;
}

// Delete a testimonial
function deleteTestimonial(grantId, testimonialId) {
  fetch(`/grants/${grantId}/testimonials/${testimonialId}/delete`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    }
  })
  .then(response => response.json())
  .then(data => {
    if (data.success) {
      showToast('Testimonial deleted successfully', 'success');
      
      // Remove testimonial from the UI
      const testimonialItem = document.querySelector(`.grant-testimonial[data-testimonial-id="${testimonialId}"]`);
      if (testimonialItem) {
        testimonialItem.remove();
      }
    } else {
      showToast(`Failed to delete testimonial: ${data.error}`, 'error');
    }
  })
  .catch(error => {
    console.error('Error deleting testimonial:', error);
    showToast('Failed to delete testimonial', 'error');
  });
}

// Initialize grant filters
function initializeGrantFilters() {
  // Status filter
  const statusFilter = document.getElementById('status-filter');
  if (statusFilter) {
    statusFilter.addEventListener('change', function() {
      const status = this.value;
      filterGrantsByStatus(status);
    });
  }
  
  // Search filter
  const searchInput = document.getElementById('grant-search');
  if (searchInput) {
    searchInput.addEventListener('keyup', function() {
      const searchTerm = this.value.toLowerCase();
      searchGrants(searchTerm);
    });
  }
  
  // Date range filter
  const startDateFilter = document.getElementById('start-date-filter');
  const endDateFilter = document.getElementById('end-date-filter');
  const applyDateFilter = document.getElementById('apply-date-filter');
  
  if (startDateFilter && endDateFilter && applyDateFilter) {
    applyDateFilter.addEventListener('click', function() {
      filterGrantsByDateRange(startDateFilter.value, endDateFilter.value);
    });
  }
}

// Filter grants by status
function filterGrantsByStatus(status) {
  const grantCards = document.querySelectorAll('.grant-card');
  
  grantCards.forEach(card => {
    if (status === 'all' || card.getAttribute('data-status') === status) {
      card.style.display = '';
    } else {
      card.style.display = 'none';
    }
  });
}

// Search grants
function searchGrants(searchTerm) {
  const grantCards = document.querySelectorAll('.grant-card');
  
  grantCards.forEach(card => {
    const grantName = card.querySelector('.grant-card-title').textContent.toLowerCase();
    const grantGrantor = card.querySelector('.grant-grantor').textContent.toLowerCase();
    const grantDescription = card.querySelector('.grant-description')?.textContent.toLowerCase() || '';
    
    if (grantName.includes(searchTerm) || 
        grantGrantor.includes(searchTerm) || 
        grantDescription.includes(searchTerm)) {
      card.style.display = '';
    } else {
      card.style.display = 'none';
    }
  });
}

// Filter grants by date range
function filterGrantsByDateRange(startDate, endDate) {
  if (!startDate && !endDate) return;
  
  const grantCards = document.querySelectorAll('.grant-card');
  
  grantCards.forEach(card => {
    const cardStartDate = card.getAttribute('data-start-date');
    const cardEndDate = card.getAttribute('data-end-date');
    
    let showCard = true;
    
    if (startDate && cardEndDate < startDate) {
      showCard = false;
    }
    
    if (endDate && cardStartDate > endDate) {
      showCard = false;
    }
    
    card.style.display = showCard ? '' : 'none';
  });
}

// Initialize grant charts
function initializeGrantCharts() {
  // Grant progress chart
  const progressCharts = document.querySelectorAll('.grant-progress-chart');
  progressCharts.forEach(canvas => {
    const ctx = canvas.getContext('2d');
    const grantId = canvas.getAttribute('data-grant-id');
    const goals = JSON.parse(canvas.getAttribute('data-goals') || '[]');
    
    if (goals.length === 0) return;
    
    const labels = goals.map(goal => goal.description.substring(0, 30) + (goal.description.length > 30 ? '...' : ''));
    const progress = goals.map(goal => goal.current_progress || 0);
    const targets = goals.map(goal => goal.target || 100);
    
    new Chart(ctx, {
      type: 'bar',
      data: {
        labels: labels,
        datasets: [
          {
            label: 'Progress',
            data: progress,
            backgroundColor: '#008080',
            borderColor: '#008080',
            borderWidth: 1
          },
          {
            label: 'Target',
            data: targets,
            backgroundColor: '#daa520',
            borderColor: '#daa520',
            borderWidth: 1
          }
        ]
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        scales: {
          y: {
            beginAtZero: true
          }
        }
      }
    });
  });
  
  // Accomplishments timeline chart
  const timelineCharts = document.querySelectorAll('.grant-timeline-chart');
  timelineCharts.forEach(canvas => {
    const ctx = canvas.getContext('2d');
    const grantId = canvas.getAttribute('data-grant-id');
    const accomplishments = JSON.parse(canvas.getAttribute('data-accomplishments') || '[]');
    
    if (accomplishments.length === 0) return;
    
    // Group accomplishments by month
    const accomplishmentsByMonth = {};
    accomplishments.forEach(accomplishment => {
      const date = new Date(accomplishment.date_achieved);
      const month = date.toLocaleString('default', { month: 'short', year: 'numeric' });
      
      if (!accomplishmentsByMonth[month]) {
        accomplishmentsByMonth[month] = 0;
      }
      
      accomplishmentsByMonth[month]++;
    });
    
    const labels = Object.keys(accomplishmentsByMonth).sort((a, b) => {
      const dateA = new Date(a);
      const dateB = new Date(b);
      return dateA - dateB;
    });
    
    const counts = labels.map(label => accomplishmentsByMonth[label]);
    
    new Chart(ctx, {
      type: 'line',
      data: {
        labels: labels,
        datasets: [
          {
            label: 'Accomplishments',
            data: counts,
            backgroundColor: 'rgba(0, 128, 128, 0.2)',
            borderColor: '#008080',
            tension: 0.3,
            fill: true
          }
        ]
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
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
  });
}

// Initialize expand/collapse functionality for long descriptions
function initializeExpandCollapse() {
  document.querySelectorAll('.expandable-text').forEach(text => {
    const content = text.querySelector('.expandable-content');
    const toggle = text.querySelector('.expand-toggle');
    
    if (content && toggle) {
      toggle.addEventListener('click', function() {
        content.classList.toggle('expanded');
        
        if (content.classList.contains('expanded')) {
          toggle.textContent = 'Show less';
        } else {
          toggle.textContent = 'Show more';
        }
      });
    }
  });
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
