document.addEventListener('DOMContentLoaded', function() {
  // Initialize clients module components
  const clientSearch = document.getElementById('clientSearch');
  const profileTypeFilter = document.getElementById('profileTypeFilter');
  
  if (clientSearch) {
    clientSearch.addEventListener('keyup', function() {
      filterClients(this.value.toLowerCase());
    });
  }

  if (profileTypeFilter) {
    profileTypeFilter.addEventListener('change', filterClients);
  }

  initializeClientForms();
  initializeClientProfile();
  initializePetForms();
  initializeIntakeForms();
});

// Initialize client search functionality 
function initializeClientSearch() {
  // Function kept for backward compatibility
  return;
}

    // Clear search button
    const clearSearchBtn = document.getElementById('clear-search');
    if (clearSearchBtn) {
      clearSearchBtn.addEventListener('click', function() {
        searchInput.value = '';
        filterClients('');
      });
    }
  }
}

// Filter clients based on search term
function filterClients(searchTerm = '') {
  if (typeof searchTerm === 'object') { // Handle event from profileTypeFilter
    searchTerm = document.getElementById('clientSearch')?.value?.toLowerCase() || '';
  }
  
  const clientRows = document.querySelectorAll('tbody tr');
  const profileType = document.getElementById('profileTypeFilter')?.value || 'all';

  clientRows.forEach(row => {
    const nameCell = row.querySelector('td:first-child');
    const emailCell = row.querySelector('td:nth-child(2)');
    const phoneCell = row.querySelector('td:nth-child(3)');
    const rowType = row.getAttribute('data-type') || 'client';

    if (!nameCell || !emailCell || !phoneCell) return;

    const clientName = nameCell.textContent.toLowerCase();
    const clientEmail = emailCell.textContent.toLowerCase();
    const clientPhone = phoneCell.textContent.toLowerCase();

    if (clientName.includes(searchTerm) || 
        clientEmail.includes(searchTerm) || 
        clientPhone.includes(searchTerm)) {
      row.style.display = '';
    } else {
      row.style.display = 'none';
    }
  });

  // Show/hide "no results" message
  const noResults = document.getElementById('no-clients-found');
  if (noResults) {
    const visibleRows = document.querySelectorAll('.client-row[style=""]').length;
    noResults.style.display = visibleRows === 0 ? 'block' : 'none';
  }
}

// Initialize client forms (add/edit client)
function initializeClientForms() {
  // New client form
  const newClientForm = document.getElementById('new-client-form');
  if (newClientForm) {
    newClientForm.addEventListener('submit', function(e) {
      if (!validateClientForm(this)) {
        e.preventDefault();
      }
    });
  }

  // Edit client form
  const editClientForm = document.getElementById('edit-client-form');
  if (editClientForm) {
    editClientForm.addEventListener('submit', function(e) {
      if (!validateClientForm(this)) {
        e.preventDefault();
      }
    });
  }

  // Open new client modal if URL has ?new=true parameter
  if (window.location.search.includes('new=true')) {
    const newClientModal = document.getElementById('newClientModal');
    if (newClientModal) {
      const modal = new bootstrap.Modal(newClientModal);
      modal.show();
    }
  }
}

// Validate client form
function validateClientForm(form) {
  let isValid = true;

  // Required fields
  const requiredFields = ['first_name', 'last_name', 'email'];
  requiredFields.forEach(field => {
    const input = form.querySelector(`[name="${field}"]`);
    if (input && !input.value.trim()) {
      isValid = false;
      input.classList.add('is-invalid');
    } else if (input) {
      input.classList.remove('is-invalid');
    }
  });

  // Email validation
  const emailInput = form.querySelector('[name="email"]');
  if (emailInput && emailInput.value.trim()) {
    const emailPattern = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
    if (!emailPattern.test(emailInput.value)) {
      isValid = false;
      emailInput.classList.add('is-invalid');

      // Add custom error message
      let errorDiv = emailInput.nextElementSibling;
      if (!errorDiv || !errorDiv.classList.contains('invalid-feedback')) {
        errorDiv = document.createElement('div');
        errorDiv.className = 'invalid-feedback';
        emailInput.parentNode.insertBefore(errorDiv, emailInput.nextSibling);
      }
      errorDiv.textContent = 'Please enter a valid email address';
    }
  }

  // Phone validation (optional but if provided should be valid)
  const phoneInput = form.querySelector('[name="phone"]');
  if (phoneInput && phoneInput.value.trim()) {
    const phonePattern = /^[\d\(\)\-\+\s\.]{10,15}$/;
    if (!phonePattern.test(phoneInput.value)) {
      isValid = false;
      phoneInput.classList.add('is-invalid');

      // Add custom error message
      let errorDiv = phoneInput.nextElementSibling;
      if (!errorDiv || !errorDiv.classList.contains('invalid-feedback')) {
        errorDiv = document.createElement('div');
        errorDiv.className = 'invalid-feedback';
        phoneInput.parentNode.insertBefore(errorDiv, phoneInput.nextSibling);
      }
      errorDiv.textContent = 'Please enter a valid phone number';
    } else {
      phoneInput.classList.remove('is-invalid');
    }
  }

  return isValid;
}

// Initialize client profile functionality
function initializeClientProfile() {
  // Profile tabs
  const profileTabs = document.querySelectorAll('a[data-bs-toggle="tab"]');
  profileTabs.forEach(tab => {
    tab.addEventListener('shown.bs.tab', function(e) {
      // Update URL with tab ID without reloading page
      const tabId = e.target.getAttribute('href').substring(1);
      history.replaceState(null, null, `?tab=${tabId}`);
    });
  });

  // Show tab based on URL parameter
  const urlParams = new URLSearchParams(window.location.search);
  const tabParam = urlParams.get('tab');
  if (tabParam) {
    const tabToShow = document.querySelector(`a[href="#${tabParam}"]`);
    if (tabToShow) {
      const tab = new bootstrap.Tab(tabToShow);
      tab.show();
    }
  }

  // Delete client button
  const deleteClientBtn = document.getElementById('delete-client-btn');
  if (deleteClientBtn) {
    deleteClientBtn.addEventListener('click', function() {
      if (confirm('Are you sure you want to delete this client? This action cannot be undone.')) {
        const clientId = this.getAttribute('data-client-id');
        deleteClient(clientId);
      }
    });
  }

  // Add note button
  const addNoteBtn = document.getElementById('add-note-btn');
  if (addNoteBtn) {
    addNoteBtn.addEventListener('click', function() {
      const clientId = this.getAttribute('data-client-id');
      const noteText = document.getElementById('client-note').value;

      if (noteText.trim()) {
        addClientNote(clientId, noteText);
      }
    });
  }
}

// Delete client
function deleteClient(clientId) {
  fetch(`/clients/${clientId}/delete`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    }
  })
  .then(response => response.json())
  .then(data => {
    if (data.success) {
      window.location.href = '/clients';
    } else {
      showToast(data.error || 'Failed to delete client', 'error');
    }
  })
  .catch(error => {
    console.error('Error deleting client:', error);
    showToast('An error occurred. Please try again.', 'error');
  });
}

// Add client note
function addClientNote(clientId, noteText) {
  const formData = new FormData();
  formData.append('note', noteText);

  fetch(`/clients/${clientId}/add-note`, {
    method: 'POST',
    body: formData
  })
  .then(response => response.json())
  .then(data => {
    if (data.success) {
      // Clear note input
      document.getElementById('client-note').value = '';

      // Add note to the list
      const notesList = document.getElementById('client-notes-list');
      if (notesList) {
        const noteHtml = `
          <div class="note-item">
            <div class="note-header">
              <span>${data.note.created_by}</span>
              <span>${data.note.created_at}</span>
            </div>
            <div class="note-text">${data.note.text}</div>
          </div>
        `;
        notesList.insertAdjacentHTML('afterbegin', noteHtml);
      }

      showToast('Note added successfully', 'success');
    } else {
      showToast(data.error || 'Failed to add note', 'error');
    }
  })
  .catch(error => {
    console.error('Error adding note:', error);
    showToast('An error occurred. Please try again.', 'error');
  });
}

// Initialize pet forms
function initializePetForms() {
  // New pet form
  const newPetForm = document.getElementById('new-pet-form');
  if (newPetForm) {
    newPetForm.addEventListener('submit', function(e) {
      if (!validatePetForm(this)) {
        e.preventDefault();
      }
    });
  }

  // Edit pet form
  const editPetForm = document.getElementById('edit-pet-form');
  if (editPetForm) {
    editPetForm.addEventListener('submit', function(e) {
      if (!validatePetForm(this)) {
        e.preventDefault();
      }
    });
  }

  // Delete pet buttons
  document.querySelectorAll('.delete-pet-btn').forEach(btn => {
    btn.addEventListener('click', function() {
      if (confirm('Are you sure you want to delete this pet?')) {
        const petId = this.getAttribute('data-pet-id');
        const clientId = this.getAttribute('data-client-id');
        deletePet(clientId, petId);
      }
    });
  });
}

// Validate pet form
function validatePetForm(form) {
  let isValid = true;

  // Required fields
  const nameInput = form.querySelector('[name="name"]');
  if (nameInput && !nameInput.value.trim()) {
    isValid = false;
    nameInput.classList.add('is-invalid');
  } else if (nameInput) {
    nameInput.classList.remove('is-invalid');
  }

  // Age validation (if provided should be a number)
  const ageInput = form.querySelector('[name="age"]');
  if (ageInput && ageInput.value.trim()) {
    if (isNaN(ageInput.value) || parseInt(ageInput.value) < 0) {
      isValid = false;
      ageInput.classList.add('is-invalid');

      // Add custom error message
      let errorDiv = ageInput.nextElementSibling;
      if (!errorDiv || !errorDiv.classList.contains('invalid-feedback')) {
        errorDiv = document.createElement('div');
        errorDiv.className = 'invalid-feedback';
        ageInput.parentNode.insertBefore(errorDiv, ageInput.nextSibling);
      }
      errorDiv.textContent = 'Please enter a valid age';
    } else {
      ageInput.classList.remove('is-invalid');
    }
  }

  return isValid;
}

// Delete pet
function deletePet(clientId, petId) {
  fetch(`/clients/${clientId}/pets/${petId}/delete`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    }
  })
  .then(response => response.json())
  .then(data => {
    if (data.success) {
      // Remove pet from the UI
      const petCard = document.querySelector(`.pet-card[data-pet-id="${petId}"]`);
      if (petCard) {
        petCard.remove();
      }

      showToast('Pet deleted successfully', 'success');
    } else {
      showToast(data.error || 'Failed to delete pet', 'error');
    }
  })
  .catch(error => {
    console.error('Error deleting pet:', error);
    showToast('An error occurred. Please try again.', 'error');
  });
}

// Initialize intake forms
function initializeIntakeForms() {
  // New intake form
  const newIntakeForm = document.getElementById('new-intake-form');
  if (newIntakeForm) {
    newIntakeForm.addEventListener('submit', function(e) {
      if (!validateIntakeForm(this)) {
        e.preventDefault();
      }
    });
  }

  // Form type select
  const formTypeSelect = document.getElementById('form-type');
  if (formTypeSelect) {
    formTypeSelect.addEventListener('change', function() {
      showFormFields(this.value);
    });

    // Initialize form fields based on default selection
    if (formTypeSelect.value) {
      showFormFields(formTypeSelect.value);
    }
  }
}

// Validate intake form
function validateIntakeForm(form) {
  let isValid = true;

  // Check form type is selected
  const formTypeSelect = form.querySelector('[name="form_type"]');
  if (formTypeSelect && !formTypeSelect.value) {
    isValid = false;
    formTypeSelect.classList.add('is-invalid');
  } else if (formTypeSelect) {
    formTypeSelect.classList.remove('is-invalid');
  }

  // Validate required fields based on form type
  const formType = formTypeSelect ? formTypeSelect.value : '';
  const formFieldsContainer = document.getElementById(`${formType}-fields`);

  if (formFieldsContainer) {
    const requiredFields = formFieldsContainer.querySelectorAll('[required]');
    requiredFields.forEach(field => {
      if (!field.value.trim()) {
        isValid = false;
        field.classList.add('is-invalid');
      } else {
        field.classList.remove('is-invalid');
      }
    });
  }

  return isValid;
}

// Show form fields based on form type
function showFormFields(formType) {
  // Hide all form fields
  document.querySelectorAll('.form-fields').forEach(container => {
    container.style.display = 'none';
  });

  // Show selected form fields
  const selectedFormFields = document.getElementById(`${formType}-fields`);
  if (selectedFormFields) {
    selectedFormFields.style.display = 'block';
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
function searchClient(searchTerm) {
    if (!searchTerm) return;

    fetch(`/api/clients/search?q=${encodeURIComponent(searchTerm)}`)
        .then(response => response.json())
        .then(data => {
            updateClientList(data.clients);
        })
        .catch(error => console.error('Error searching clients:', error));
}