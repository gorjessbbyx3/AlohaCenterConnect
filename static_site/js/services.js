document.addEventListener('DOMContentLoaded', function() {
  // Initialize services components
  initializeServiceForms();
  initializePackageForms();
  initializeCategoryForms();
  initializeServiceList();
  initializePackageList();
});

// Initialize service forms
function initializeServiceForms() {
  // New service form
  const newServiceForm = document.getElementById('new-service-form');
  if (newServiceForm) {
    newServiceForm.addEventListener('submit', function(e) {
      if (!validateServiceForm(this)) {
        e.preventDefault();
      }
    });
    
    // Duration input custom controls
    const durationInput = newServiceForm.querySelector('input[name="duration"]');
    const durationDecrease = newServiceForm.querySelector('.duration-decrease');
    const durationIncrease = newServiceForm.querySelector('.duration-increase');
    
    if (durationInput && durationDecrease && durationIncrease) {
      durationDecrease.addEventListener('click', function() {
        const currentValue = parseInt(durationInput.value) || 0;
        if (currentValue >= 15) {
          durationInput.value = currentValue - 15;
        }
      });
      
      durationIncrease.addEventListener('click', function() {
        const currentValue = parseInt(durationInput.value) || 0;
        durationInput.value = currentValue + 15;
      });
    }
  }
  
  // Edit service form
  const editServiceForms = document.querySelectorAll('.edit-service-form');
  editServiceForms.forEach(form => {
    form.addEventListener('submit', function(e) {
      if (!validateServiceForm(this)) {
        e.preventDefault();
      }
    });
    
    // Duration input custom controls
    const durationInput = form.querySelector('input[name="duration"]');
    const durationDecrease = form.querySelector('.duration-decrease');
    const durationIncrease = form.querySelector('.duration-increase');
    
    if (durationInput && durationDecrease && durationIncrease) {
      durationDecrease.addEventListener('click', function() {
        const currentValue = parseInt(durationInput.value) || 0;
        if (currentValue >= 15) {
          durationInput.value = currentValue - 15;
        }
      });
      
      durationIncrease.addEventListener('click', function() {
        const currentValue = parseInt(durationInput.value) || 0;
        durationInput.value = currentValue + 15;
      });
    }
  });
  
  // Service toggle activation
  document.querySelectorAll('.service-status-toggle').forEach(toggle => {
    toggle.addEventListener('change', function() {
      const serviceId = this.getAttribute('data-service-id');
      const isActive = this.checked;
      
      updateServiceStatus(serviceId, isActive);
    });
  });
  
  // Open edit service modal buttons
  document.querySelectorAll('.edit-service-btn').forEach(btn => {
    btn.addEventListener('click', function() {
      const serviceId = this.getAttribute('data-service-id');
      const editModal = document.getElementById(`editServiceModal-${serviceId}`);
      
      if (editModal) {
        const modal = new bootstrap.Modal(editModal);
        modal.show();
      }
    });
  });
  
  // Delete service buttons
  document.querySelectorAll('.delete-service-btn').forEach(btn => {
    btn.addEventListener('click', function() {
      const serviceId = this.getAttribute('data-service-id');
      const serviceName = this.getAttribute('data-service-name');
      
      if (confirm(`Are you sure you want to delete the service "${serviceName}"? This action cannot be undone.`)) {
        deleteService(serviceId);
      }
    });
  });
}

// Validate service form
function validateServiceForm(form) {
  let isValid = true;
  
  // Required fields
  const requiredFields = ['name', 'price', 'duration', 'category_id'];
  requiredFields.forEach(field => {
    const input = form.querySelector(`[name="${field}"]`);
    if (input && !input.value.trim()) {
      isValid = false;
      input.classList.add('is-invalid');
    } else if (input) {
      input.classList.remove('is-invalid');
    }
  });
  
  // Price validation
  const priceInput = form.querySelector('[name="price"]');
  if (priceInput && priceInput.value.trim()) {
    const price = parseFloat(priceInput.value);
    if (isNaN(price) || price < 0) {
      isValid = false;
      priceInput.classList.add('is-invalid');
      
      // Add custom error message
      let errorDiv = priceInput.nextElementSibling;
      if (!errorDiv || !errorDiv.classList.contains('invalid-feedback')) {
        errorDiv = document.createElement('div');
        errorDiv.className = 'invalid-feedback';
        priceInput.parentNode.insertBefore(errorDiv, priceInput.nextSibling);
      }
      errorDiv.textContent = 'Please enter a valid price';
    } else {
      priceInput.classList.remove('is-invalid');
    }
  }
  
  // Duration validation
  const durationInput = form.querySelector('[name="duration"]');
  if (durationInput && durationInput.value.trim()) {
    const duration = parseInt(durationInput.value);
    if (isNaN(duration) || duration <= 0) {
      isValid = false;
      durationInput.classList.add('is-invalid');
      
      // Add custom error message
      let errorDiv = durationInput.nextElementSibling;
      if (!errorDiv || !errorDiv.classList.contains('invalid-feedback')) {
        errorDiv = document.createElement('div');
        errorDiv.className = 'invalid-feedback';
        priceInput.parentNode.insertBefore(errorDiv, durationInput.nextSibling);
      }
      errorDiv.textContent = 'Please enter a valid duration';
    } else {
      durationInput.classList.remove('is-invalid');
    }
  }
  
  return isValid;
}

// Update service active status
function updateServiceStatus(serviceId, isActive) {
  const formData = new FormData();
  formData.append('is_active', isActive ? '1' : '0');
  
  fetch(`/services/${serviceId}/update-status`, {
    method: 'POST',
    body: formData
  })
  .then(response => response.json())
  .then(data => {
    if (data.success) {
      showToast(`Service ${isActive ? 'activated' : 'deactivated'} successfully`, 'success');
    } else {
      showToast(`Failed to update service status: ${data.error}`, 'error');
      
      // Revert the toggle
      const toggle = document.querySelector(`.service-status-toggle[data-service-id="${serviceId}"]`);
      if (toggle) {
        toggle.checked = !isActive;
      }
    }
  })
  .catch(error => {
    console.error('Error updating service status:', error);
    showToast('Failed to update service status', 'error');
    
    // Revert the toggle
    const toggle = document.querySelector(`.service-status-toggle[data-service-id="${serviceId}"]`);
    if (toggle) {
      toggle.checked = !isActive;
    }
  });
}

// Delete a service
function deleteService(serviceId) {
  fetch(`/services/${serviceId}/delete`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    }
  })
  .then(response => response.json())
  .then(data => {
    if (data.success) {
      showToast('Service deleted successfully', 'success');
      
      // Remove service from the UI
      const serviceCard = document.querySelector(`.service-card[data-service-id="${serviceId}"]`);
      if (serviceCard) {
        serviceCard.remove();
      }
    } else {
      showToast(`Failed to delete service: ${data.error}`, 'error');
    }
  })
  .catch(error => {
    console.error('Error deleting service:', error);
    showToast('Failed to delete service', 'error');
  });
}

// Initialize package forms
function initializePackageForms() {
  // New package form
  const newPackageForm = document.getElementById('new-package-form');
  if (newPackageForm) {
    newPackageForm.addEventListener('submit', function(e) {
      if (!validatePackageForm(this)) {
        e.preventDefault();
      }
    });
  }
  
  // Edit package forms
  const editPackageForms = document.querySelectorAll('.edit-package-form');
  editPackageForms.forEach(form => {
    form.addEventListener('submit', function(e) {
      if (!validatePackageForm(this)) {
        e.preventDefault();
      }
    });
  });
  
  // Package toggle activation
  document.querySelectorAll('.package-status-toggle').forEach(toggle => {
    toggle.addEventListener('change', function() {
      const packageId = this.getAttribute('data-package-id');
      const isActive = this.checked;
      
      updatePackageStatus(packageId, isActive);
    });
  });
  
  // Open edit package modal buttons
  document.querySelectorAll('.edit-package-btn').forEach(btn => {
    btn.addEventListener('click', function() {
      const packageId = this.getAttribute('data-package-id');
      const editModal = document.getElementById(`editPackageModal-${packageId}`);
      
      if (editModal) {
        const modal = new bootstrap.Modal(editModal);
        modal.show();
      }
    });
  });
  
  // Delete package buttons
  document.querySelectorAll('.delete-package-btn').forEach(btn => {
    btn.addEventListener('click', function() {
      const packageId = this.getAttribute('data-package-id');
      const packageName = this.getAttribute('data-package-name');
      
      if (confirm(`Are you sure you want to delete the package "${packageName}"? This action cannot be undone.`)) {
        deletePackage(packageId);
      }
    });
  });
  
  // Calculate package price from selected services
  document.querySelectorAll('.calculate-package-price').forEach(btn => {
    btn.addEventListener('click', function() {
      const form = this.closest('form');
      if (!form) return;
      
      const serviceCheckboxes = form.querySelectorAll('input[name="service_ids"]:checked');
      let totalPrice = 0;
      
      serviceCheckboxes.forEach(checkbox => {
        const servicePrice = parseFloat(checkbox.getAttribute('data-price')) || 0;
        const quantity = parseInt(checkbox.nextElementSibling?.value) || 1;
        totalPrice += servicePrice * quantity;
      });
      
      // Apply discount (10% for example)
      const discountedPrice = totalPrice * 0.9;
      
      const priceInput = form.querySelector('input[name="price"]');
      if (priceInput) {
        priceInput.value = discountedPrice.toFixed(2);
      }
    });
  });
}

// Validate package form
function validatePackageForm(form) {
  let isValid = true;
  
  // Required fields
  const requiredFields = ['name', 'price'];
  requiredFields.forEach(field => {
    const input = form.querySelector(`[name="${field}"]`);
    if (input && !input.value.trim()) {
      isValid = false;
      input.classList.add('is-invalid');
    } else if (input) {
      input.classList.remove('is-invalid');
    }
  });
  
  // Price validation
  const priceInput = form.querySelector('[name="price"]');
  if (priceInput && priceInput.value.trim()) {
    const price = parseFloat(priceInput.value);
    if (isNaN(price) || price < 0) {
      isValid = false;
      priceInput.classList.add('is-invalid');
    } else {
      priceInput.classList.remove('is-invalid');
    }
  }
  
  // At least one service must be selected
  const serviceCheckboxes = form.querySelectorAll('input[name="service_ids"]:checked');
  if (serviceCheckboxes.length === 0) {
    isValid = false;
    
    const servicesContainer = form.querySelector('.services-selection');
    if (servicesContainer) {
      servicesContainer.classList.add('is-invalid');
      
      // Add custom error message
      let errorDiv = servicesContainer.nextElementSibling;
      if (!errorDiv || !errorDiv.classList.contains('invalid-feedback')) {
        errorDiv = document.createElement('div');
        errorDiv.className = 'invalid-feedback d-block';
        servicesContainer.parentNode.insertBefore(errorDiv, servicesContainer.nextSibling);
      }
      errorDiv.textContent = 'Please select at least one service';
    }
  } else {
    const servicesContainer = form.querySelector('.services-selection');
    if (servicesContainer) {
      servicesContainer.classList.remove('is-invalid');
      
      const errorDiv = servicesContainer.nextElementSibling;
      if (errorDiv && errorDiv.classList.contains('invalid-feedback')) {
        errorDiv.remove();
      }
    }
  }
  
  return isValid;
}

// Update package active status
function updatePackageStatus(packageId, isActive) {
  const formData = new FormData();
  formData.append('is_active', isActive ? '1' : '0');
  
  fetch(`/packages/${packageId}/update-status`, {
    method: 'POST',
    body: formData
  })
  .then(response => response.json())
  .then(data => {
    if (data.success) {
      showToast(`Package ${isActive ? 'activated' : 'deactivated'} successfully`, 'success');
    } else {
      showToast(`Failed to update package status: ${data.error}`, 'error');
      
      // Revert the toggle
      const toggle = document.querySelector(`.package-status-toggle[data-package-id="${packageId}"]`);
      if (toggle) {
        toggle.checked = !isActive;
      }
    }
  })
  .catch(error => {
    console.error('Error updating package status:', error);
    showToast('Failed to update package status', 'error');
    
    // Revert the toggle
    const toggle = document.querySelector(`.package-status-toggle[data-package-id="${packageId}"]`);
    if (toggle) {
      toggle.checked = !isActive;
    }
  });
}

// Delete a package
function deletePackage(packageId) {
  fetch(`/packages/${packageId}/delete`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    }
  })
  .then(response => response.json())
  .then(data => {
    if (data.success) {
      showToast('Package deleted successfully', 'success');
      
      // Remove package from the UI
      const packageCard = document.querySelector(`.package-card[data-package-id="${packageId}"]`);
      if (packageCard) {
        packageCard.remove();
      }
    } else {
      showToast(`Failed to delete package: ${data.error}`, 'error');
    }
  })
  .catch(error => {
    console.error('Error deleting package:', error);
    showToast('Failed to delete package', 'error');
  });
}

// Initialize category forms
function initializeCategoryForms() {
  // New category form
  const newCategoryForm = document.getElementById('new-category-form');
  if (newCategoryForm) {
    newCategoryForm.addEventListener('submit', function(e) {
      if (!validateCategoryForm(this)) {
        e.preventDefault();
      }
    });
  }
  
  // Edit category forms
  const editCategoryForms = document.querySelectorAll('.edit-category-form');
  editCategoryForms.forEach(form => {
    form.addEventListener('submit', function(e) {
      if (!validateCategoryForm(this)) {
        e.preventDefault();
      }
    });
  });
  
  // Open edit category modal buttons
  document.querySelectorAll('.edit-category-btn').forEach(btn => {
    btn.addEventListener('click', function() {
      const categoryId = this.getAttribute('data-category-id');
      const editModal = document.getElementById(`editCategoryModal-${categoryId}`);
      
      if (editModal) {
        const modal = new bootstrap.Modal(editModal);
        modal.show();
      }
    });
  });
  
  // Delete category buttons
  document.querySelectorAll('.delete-category-btn').forEach(btn => {
    btn.addEventListener('click', function() {
      const categoryId = this.getAttribute('data-category-id');
      const categoryName = this.getAttribute('data-category-name');
      
      if (confirm(`Are you sure you want to delete the category "${categoryName}"? This will also delete all services in this category. This action cannot be undone.`)) {
        deleteCategory(categoryId);
      }
    });
  });
}

// Validate category form
function validateCategoryForm(form) {
  let isValid = true;
  
  // Name is required
  const nameInput = form.querySelector('[name="name"]');
  if (nameInput && !nameInput.value.trim()) {
    isValid = false;
    nameInput.classList.add('is-invalid');
  } else if (nameInput) {
    nameInput.classList.remove('is-invalid');
  }
  
  return isValid;
}

// Delete a category
function deleteCategory(categoryId) {
  fetch(`/categories/${categoryId}/delete`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    }
  })
  .then(response => response.json())
  .then(data => {
    if (data.success) {
      showToast('Category deleted successfully', 'success');
      
      // Remove category from the UI
      const categoryCard = document.querySelector(`.category-card[data-category-id="${categoryId}"]`);
      if (categoryCard) {
        categoryCard.remove();
      }
      
      // Remove services in this category
      document.querySelectorAll(`.service-card[data-category-id="${categoryId}"]`).forEach(service => {
        service.remove();
      });
    } else {
      showToast(`Failed to delete category: ${data.error}`, 'error');
    }
  })
  .catch(error => {
    console.error('Error deleting category:', error);
    showToast('Failed to delete category', 'error');
  });
}

// Initialize service list functionality
function initializeServiceList() {
  // Filter services by category
  const categoryFilter = document.getElementById('category-filter');
  if (categoryFilter) {
    categoryFilter.addEventListener('change', function() {
      const categoryId = this.value;
      filterServicesByCategory(categoryId);
    });
  }
  
  // Search services
  const serviceSearch = document.getElementById('service-search');
  if (serviceSearch) {
    serviceSearch.addEventListener('keyup', function() {
      const searchTerm = this.value.toLowerCase();
      searchServices(searchTerm);
    });
  }
  
  // Toggle between grid and list views
  document.querySelectorAll('.view-toggle-btn').forEach(btn => {
    btn.addEventListener('click', function() {
      const viewType = this.getAttribute('data-view');
      toggleServiceView(viewType);
      
      // Update active state
      document.querySelectorAll('.view-toggle-btn').forEach(b => {
        b.classList.remove('active');
      });
      this.classList.add('active');
    });
  });
}

// Filter services by category
function filterServicesByCategory(categoryId) {
  const serviceCards = document.querySelectorAll('.service-card');
  
  serviceCards.forEach(card => {
    if (categoryId === 'all' || card.getAttribute('data-category-id') === categoryId) {
      card.style.display = '';
    } else {
      card.style.display = 'none';
    }
  });
}

// Search services
function searchServices(searchTerm) {
  const serviceCards = document.querySelectorAll('.service-card');
  
  serviceCards.forEach(card => {
    const serviceName = card.querySelector('.service-name').textContent.toLowerCase();
    const serviceDescription = card.querySelector('.service-description')?.textContent.toLowerCase() || '';
    
    if (serviceName.includes(searchTerm) || serviceDescription.includes(searchTerm)) {
      card.style.display = '';
    } else {
      card.style.display = 'none';
    }
  });
}

// Toggle service view between grid and list
function toggleServiceView(viewType) {
  const servicesContainer = document.getElementById('services-container');
  if (!servicesContainer) return;
  
  if (viewType === 'grid') {
    servicesContainer.classList.remove('services-list-view');
    servicesContainer.classList.add('services-grid-view');
  } else {
    servicesContainer.classList.remove('services-grid-view');
    servicesContainer.classList.add('services-list-view');
  }
}

// Initialize package list functionality
function initializePackageList() {
  // Search packages
  const packageSearch = document.getElementById('package-search');
  if (packageSearch) {
    packageSearch.addEventListener('keyup', function() {
      const searchTerm = this.value.toLowerCase();
      searchPackages(searchTerm);
    });
  }
}

// Search packages
function searchPackages(searchTerm) {
  const packageCards = document.querySelectorAll('.package-card');
  
  packageCards.forEach(card => {
    const packageName = card.querySelector('.package-name').textContent.toLowerCase();
    const packageDescription = card.querySelector('.package-description')?.textContent.toLowerCase() || '';
    
    if (packageName.includes(searchTerm) || packageDescription.includes(searchTerm)) {
      card.style.display = '';
    } else {
      card.style.display = 'none';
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
