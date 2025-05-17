/**
 * Grants Management System
 * 
 * This script provides interactive functionality for the grants management system:
 * - Filtering and searching grants
 * - Interactive charts and visualizations
 * - Calendar event management
 * - Form submissions and validations
 * - Modal interactions
 */

document.addEventListener('DOMContentLoaded', function() {
  console.log('Grants management system initialized');
  
  // Initialize all grant components
  initializeGrantFilters();
  initializeGrantCharts();
  initializeGrantCalendar();
  initializeGrantForms();
  initializeGoalsForms();
  initializeAccomplishmentForms();
  initializeTestimonialForms();
  initializeAnimations();
});

/**
 * Initialize grant filters
 */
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
  const toggleDateFilter = document.getElementById('toggle-date-filter');
  const dateFilterContainer = document.getElementById('date-filter-container');
  
  if (toggleDateFilter && dateFilterContainer) {
    toggleDateFilter.addEventListener('click', function() {
      if (dateFilterContainer.style.display === 'none') {
        dateFilterContainer.style.display = 'flex';
        this.innerHTML = '<i class="fas fa-calendar-minus me-1"></i>Hide Date Filter';
      } else {
        dateFilterContainer.style.display = 'none';
        this.innerHTML = '<i class="fas fa-calendar me-1"></i>Date Filter';
      }
    });
  }
  
  const applyDateFilter = document.getElementById('apply-date-filter');
  const startDateFilter = document.getElementById('start-date-filter');
  const endDateFilter = document.getElementById('end-date-filter');
  
  if (applyDateFilter && startDateFilter && endDateFilter) {
    applyDateFilter.addEventListener('click', function() {
      filterGrantsByDateRange(startDateFilter.value, endDateFilter.value);
    });
  }
  
  // Reset filters
  const resetAllFilters = document.getElementById('reset-all-filters');
  if (resetAllFilters) {
    resetAllFilters.addEventListener('click', function() {
      // Reset status filter
      if (statusFilter) {
        statusFilter.value = 'all';
      }
      
      // Reset search
      if (searchInput) {
        searchInput.value = '';
      }
      
      // Reset date filters
      if (startDateFilter) {
        startDateFilter.value = '';
      }
      
      if (endDateFilter) {
        endDateFilter.value = '';
      }
      
      // Reset all cards to visible
      const grantCards = document.querySelectorAll('.grant-card-container');
      grantCards.forEach(card => {
        card.style.display = 'block';
      });
      
      // Reset staggered animations
      initializeAnimations();
    });
  }
}

/**
 * Filter grants by status
 */
function filterGrantsByStatus(status) {
  const grantCards = document.querySelectorAll('.grant-card-container');
  const searchTerm = document.getElementById('grant-search').value.toLowerCase();
  
  grantCards.forEach(card => {
    const cardStatus = card.getAttribute('data-status');
    const cardVisible = (status === 'all' || cardStatus === status);
    
    // If search is also active, consider that too
    if (searchTerm.length > 0) {
      const cardText = card.textContent.toLowerCase();
      card.style.display = (cardVisible && cardText.includes(searchTerm)) ? 'block' : 'none';
    } else {
      card.style.display = cardVisible ? 'block' : 'none';
    }
  });
}

/**
 * Search grants by name, description or grantor
 */
function searchGrants(searchTerm) {
  const grantCards = document.querySelectorAll('.grant-card-container');
  const status = document.getElementById('status-filter').value;
  
  grantCards.forEach(card => {
    const cardText = card.textContent.toLowerCase();
    const cardStatus = card.getAttribute('data-status');
    const statusMatch = (status === 'all' || cardStatus === status);
    
    // Show card if search term is found in card content AND status matches (if filter is active)
    card.style.display = (cardText.includes(searchTerm) && statusMatch) ? 'block' : 'none';
  });
}

/**
 * Filter grants by date range
 */
function filterGrantsByDateRange(startDate, endDate) {
  const grantCards = document.querySelectorAll('.grant-card-container');
  const status = document.getElementById('status-filter').value;
  const searchTerm = document.getElementById('grant-search').value.toLowerCase();
  
  const startTimestamp = startDate ? new Date(startDate).getTime() : 0;
  const endTimestamp = endDate ? new Date(endDate).getTime() : Infinity;
  
  grantCards.forEach(card => {
    const cardStartDate = card.getAttribute('data-start-date');
    const cardEndDate = card.getAttribute('data-end-date');
    const cardStatus = card.getAttribute('data-status');
    const cardText = card.textContent.toLowerCase();
    
    // Convert to timestamps for comparison
    const cardStartTimestamp = new Date(cardStartDate).getTime();
    const cardEndTimestamp = new Date(cardEndDate).getTime();
    
    // Date logic: Show if card date range overlaps with filter date range
    const dateMatch = (
      (startTimestamp <= cardEndTimestamp) && 
      (endTimestamp >= cardStartTimestamp)
    );
    
    // Status match and search match
    const statusMatch = (status === 'all' || cardStatus === status);
    const searchMatch = (searchTerm.length === 0 || cardText.includes(searchTerm));
    
    // Final visibility
    card.style.display = (dateMatch && statusMatch && searchMatch) ? 'block' : 'none';
  });
}

/**
 * Initialize charts
 */
function initializeGrantCharts() {
  // This function is implemented in the grants.html template
  // due to the integration with server-side data
}

/**
 * Initialize grant calendar
 */
function initializeGrantCalendar() {
  // This function is implemented in the grants.html template
  // due to the integration with server-side data
}

/**
 * Initialize grant forms
 */
function initializeGrantForms() {
  // New Grant Form
  const newGrantForm = document.getElementById('newGrantForm');
  if (newGrantForm) {
    // Form validation
    newGrantForm.addEventListener('submit', function(event) {
      if (!this.checkValidity()) {
        event.preventDefault();
        event.stopPropagation();
      }
      
      this.classList.add('was-validated');
    });
    
    // Auto-calculate duration
    const startDateInput = document.getElementById('grant-start-date');
    const endDateInput = document.getElementById('grant-end-date');
    
    if (startDateInput && endDateInput) {
      const calculateDuration = function() {
        if (startDateInput.value && endDateInput.value) {
          const startDate = new Date(startDateInput.value);
          const endDate = new Date(endDateInput.value);
          
          // Ensure end date is after start date
          if (endDate < startDate) {
            endDateInput.setCustomValidity('End date must be after start date');
          } else {
            endDateInput.setCustomValidity('');
            
            // Calculate duration in days
            const durationDays = Math.round((endDate - startDate) / (1000 * 60 * 60 * 24));
            
            // Update duration display if it exists
            const durationDisplay = document.getElementById('grant-duration-display');
            if (durationDisplay) {
              durationDisplay.textContent = durationDays + ' days';
            }
          }
        }
      };
      
      startDateInput.addEventListener('change', calculateDuration);
      endDateInput.addEventListener('change', calculateDuration);
    }
  }
  
  // Edit Grant Form - Pre-populate data from API
  const editGrantModal = document.getElementById('editGrantModal');
  if (editGrantModal) {
    editGrantModal.addEventListener('show.bs.modal', function(event) {
      const button = event.relatedTarget;
      const grantId = button.getAttribute('data-grant-id');
      
      // Set the grant ID in the form
      document.getElementById('edit-grant-id').value = grantId;
      
      // Fetch grant data to populate form
      fetch(`/api/grants/${grantId}`)
        .then(response => response.json())
        .then(data => {
          // Populate the form fields
          for (const key in data) {
            const input = document.getElementById(`edit-grant-${key.replace('_', '-')}`);
            if (input) {
              if (input.type === 'date' && data[key]) {
                // Format dates as YYYY-MM-DD
                input.value = data[key].split('T')[0];
              } else {
                input.value = data[key];
              }
            }
          }
        })
        .catch(error => {
          console.error('Error fetching grant data:', error);
          alert('Error loading grant data. Please try again.');
        });
    });
  }
}

/**
 * Initialize goals forms
 */
function initializeGoalsForms() {
  // Add Goal Form
  const addGoalForm = document.getElementById('addGoalForm');
  if (addGoalForm) {
    addGoalForm.addEventListener('submit', function(event) {
      if (!this.checkValidity()) {
        event.preventDefault();
        event.stopPropagation();
      }
      
      this.classList.add('was-validated');
    });
  }
  
  // Update Goal Modal - Pre-populate data
  const updateGoalModal = document.getElementById('updateGoalModal');
  if (updateGoalModal) {
    updateGoalModal.addEventListener('show.bs.modal', function(event) {
      const button = event.relatedTarget;
      
      // Get data from button attributes
      const goalId = button.getAttribute('data-goal-id');
      const description = button.getAttribute('data-goal-description');
      const target = button.getAttribute('data-goal-target');
      const progress = button.getAttribute('data-goal-progress');
      const completed = button.getAttribute('data-goal-completed');
      
      // Set values in the form
      document.getElementById('update-goal-id').value = goalId;
      document.getElementById('update-goal-description').value = description;
      document.getElementById('update-goal-target').value = target;
      document.getElementById('update-goal-progress').value = progress;
      document.getElementById('update-goal-completed').checked = (completed === 'true');
    });
  }
}

/**
 * Initialize accomplishment forms
 */
function initializeAccomplishmentForms() {
  // Add Accomplishment Form
  const addAccomplishmentForm = document.getElementById('addAccomplishmentForm');
  if (addAccomplishmentForm) {
    // Set default date to today
    const dateInput = document.getElementById('accomplishment-date');
    if (dateInput && !dateInput.value) {
      const today = new Date().toISOString().split('T')[0];
      dateInput.value = today;
    }
    
    // Form validation
    addAccomplishmentForm.addEventListener('submit', function(event) {
      if (!this.checkValidity()) {
        event.preventDefault();
        event.stopPropagation();
      }
      
      this.classList.add('was-validated');
    });
  }
}

/**
 * Initialize testimonial forms
 */
function initializeTestimonialForms() {
  // Add Testimonial Form
  const addTestimonialForm = document.getElementById('addTestimonialForm');
  if (addTestimonialForm) {
    // Set default date to today
    const dateInput = document.getElementById('testimonial-date');
    if (dateInput && !dateInput.value) {
      const today = new Date().toISOString().split('T')[0];
      dateInput.value = today;
    }
    
    // Form validation
    addTestimonialForm.addEventListener('submit', function(event) {
      if (!this.checkValidity()) {
        event.preventDefault();
        event.stopPropagation();
      }
      
      this.classList.add('was-validated');
    });
  }
}

/**
 * Initialize animations for grant cards and summary sections
 */
function initializeAnimations() {
  // Staggered animations for grant cards
  const grantCards = document.querySelectorAll('.staggered-animation');
  
  grantCards.forEach((card, index) => {
    // Reset animation state
    card.style.opacity = '0';
    card.classList.remove('animate-slide-up');
    
    // Apply animation with staggered delay
    setTimeout(() => {
      card.classList.add('animate-slide-up');
    }, index * 100); // 100ms delay between each card
  });
  
  // Add hover effects for grant cards
  const cards = document.querySelectorAll('.grant-card');
  cards.forEach(card => {
    card.addEventListener('mouseenter', function() {
      this.style.transform = 'translateY(-5px)';
      this.style.boxShadow = '0 8px 15px rgba(0, 0, 0, 0.1)';
      
      // Highlight the header
      const header = this.querySelector('.grant-card-header');
      if (header) {
        header.style.borderBottomColor = '#ddd';
      }
    });
    
    card.addEventListener('mouseleave', function() {
      this.style.transform = '';
      this.style.boxShadow = '';
      
      // Reset header
      const header = this.querySelector('.grant-card-header');
      if (header) {
        header.style.borderBottomColor = '';
      }
    });
  });
}

/**
 * Expand/collapse all functionality for grant details
 */
function initializeExpandCollapse() {
  const expandAllBtn = document.getElementById('expand-all-btn');
  const collapseAllBtn = document.getElementById('collapse-all-btn');
  
  if (expandAllBtn) {
    expandAllBtn.addEventListener('click', function() {
      const collapsibles = document.querySelectorAll('.collapse');
      collapsibles.forEach(collapse => {
        const bsCollapse = new bootstrap.Collapse(collapse, { toggle: false });
        bsCollapse.show();
      });
    });
  }
  
  if (collapseAllBtn) {
    collapseAllBtn.addEventListener('click', function() {
      const collapsibles = document.querySelectorAll('.collapse.show');
      collapsibles.forEach(collapse => {
        const bsCollapse = new bootstrap.Collapse(collapse, { toggle: false });
        bsCollapse.hide();
      });
    });
  }
}

/**
 * Report generation functions
 */
function initializeReporting() {
  const reportTypeSelect = document.getElementById('report-type');
  const reportSections = document.getElementById('report-sections');
  
  if (reportTypeSelect && reportSections) {
    reportTypeSelect.addEventListener('change', function() {
      const reportType = this.value;
      
      // Update available sections based on report type
      switch (reportType) {
        case 'summary':
          toggleSections(['overview', 'goals', 'finances'], true);
          toggleSections(['testimonials', 'attachments'], false);
          break;
        case 'detailed':
          toggleSections(['overview', 'goals', 'finances', 'testimonials', 'attachments'], true);
          break;
        case 'financial':
          toggleSections(['overview', 'finances'], true);
          toggleSections(['goals', 'testimonials', 'attachments'], false);
          break;
        case 'impact':
          toggleSections(['overview', 'goals', 'testimonials'], true);
          toggleSections(['finances', 'attachments'], false);
          break;
      }
      
      // Update report preview
      updateReportPreview(reportType);
    });
  }
  
  function toggleSections(sectionIds, checked) {
    sectionIds.forEach(id => {
      const checkbox = document.getElementById(`include-${id}`);
      if (checkbox) {
        checkbox.checked = checked;
      }
    });
  }
  
  function updateReportPreview(reportType) {
    const previewTitle = document.querySelector('.report-preview-title');
    if (previewTitle) {
      previewTitle.textContent = `${reportType.charAt(0).toUpperCase() + reportType.slice(1)} Report`;
    }
    
    // Update preview sections visibility
    const sections = ['overview', 'goals', 'finances', 'testimonials', 'attachments'];
    sections.forEach(section => {
      const sectionElement = document.querySelector(`.report-preview-section.${section}`);
      const checkbox = document.getElementById(`include-${section}`);
      
      if (sectionElement && checkbox) {
        sectionElement.style.display = checkbox.checked ? 'block' : 'none';
      }
    });
  }
}

/**
 * Utility functions
 */
function formatCurrency(amount) {
  return new Intl.NumberFormat('en-US', {
    style: 'currency',
    currency: 'USD',
    minimumFractionDigits: 2
  }).format(amount);
}

function formatDate(dateString) {
  const date = new Date(dateString);
  return date.toLocaleDateString('en-US', {
    month: 'short',
    day: 'numeric',
    year: 'numeric'
  });
}