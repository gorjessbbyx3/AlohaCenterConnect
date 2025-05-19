document.addEventListener('DOMContentLoaded', function() {
  // Initialize settings page with checks
  const searchInput = document.getElementById('settings-search');
  if (searchInput) {
    searchInput.addEventListener('keyup', filterSettings);
  }

  // Initialize tab switching
  const tabLinks = document.querySelectorAll('.list-group-item');
  tabLinks.forEach(link => {
    link.addEventListener('click', function(e) {
      e.preventDefault();
      tabLinks.forEach(l => l.classList.remove('active'));
      this.classList.add('active');
    });
  });

  // Initialize form submissions with validation
  const forms = document.querySelectorAll('form');
  forms.forEach(form => {
    form.addEventListener('submit', function(e) {
      if (!form.checkValidity()) {
        e.preventDefault();
        e.stopPropagation();
      }
      form.classList.add('was-validated');
    });
  });
});

function filterSettings(e) {
  const searchTerm = e.target.value.toLowerCase();
  const settingItems = document.querySelectorAll('.settings-item');

  settingItems.forEach(item => {
    const text = item.textContent.toLowerCase();
    item.style.display = text.includes(searchTerm) ? '' : 'none';
  });
}