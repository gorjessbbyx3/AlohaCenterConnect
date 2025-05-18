// Initialize service form controls (duration increase/decrease)
function initializeServiceForms() {
  document.querySelectorAll('.duration-decrease, .duration-increase').forEach(button => {
    button.addEventListener('click', function() {
      const input = this.parentElement.querySelector('input[type="number"]');
      let value = parseInt(input.value, 10) || 0;
      
      if (this.classList.contains('duration-decrease')) {
        // Decrease by 15 minute increments, but not below 15
        if (value >= 30) {
          value -= 15;
        }
      } else {
        // Increase by 15 minute increments
        value += 15;
      }
      
      input.value = value;
    });
  });
}

// Initialize service list filtering functionality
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
}

// Initialize package form functionality
function initializePackageForms() {
  // Remove service rows in package forms
  document.querySelectorAll('.remove-service').forEach(button => {
    button.addEventListener('click', function() {
      const row = this.closest('tr');
      row.parentNode.removeChild(row);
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
  
  // Also filter the list view
  const tableRows = document.querySelectorAll('.services-list tbody tr');
  tableRows.forEach(row => {
    if (categoryId === 'all' || row.getAttribute('data-category-id') === categoryId) {
      row.style.display = '';
    } else {
      row.style.display = 'none';
    }
  });
}

// Search services by name or description
function searchServices(searchTerm) {
  const serviceCards = document.querySelectorAll('.service-card');
  const tableRows = document.querySelectorAll('.services-list tbody tr');
  
  if (!searchTerm) {
    // If search is empty, show all services
    serviceCards.forEach(card => card.style.display = '');
    tableRows.forEach(row => row.style.display = '');
    return;
  }
  
  // Filter the grid view
  serviceCards.forEach(card => {
    const serviceName = card.querySelector('.service-name').textContent.toLowerCase();
    const serviceDescription = card.querySelector('.service-description')?.textContent.toLowerCase() || '';
    
    if (serviceName.includes(searchTerm) || serviceDescription.includes(searchTerm)) {
      card.style.display = '';
    } else {
      card.style.display = 'none';
    }
  });
  
  // Filter the list view
  tableRows.forEach(row => {
    const serviceName = row.cells[0].textContent.toLowerCase();
    
    if (serviceName.includes(searchTerm)) {
      row.style.display = '';
    } else {
      row.style.display = 'none';
    }
  });
}

// Toggle service view between grid and list
function toggleServiceView(viewType) {
  const gridView = document.querySelector('.services-grid');
  const listView = document.querySelector('.services-list');
  
  if (viewType === 'grid') {
    gridView.style.display = 'grid';
    listView.style.display = 'none';
  } else {
    gridView.style.display = 'none';
    listView.style.display = 'block';
  }
}