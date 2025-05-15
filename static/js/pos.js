document.addEventListener('DOMContentLoaded', function() {
  // Initialize POS components
  initializeCart();
  initializeProductSelection();
  initializeClientSelection();
  initializeAppointmentSelection();
  initializePaymentOptions();
  initializeCheckout();
});

// Global cart state
const cart = {
  items: [],
  client: null,
  appointment: null,
  subtotal: 0,
  tax: 0,
  discount: 0,
  tip: 0,
  total: 0,
  paymentMethod: 'credit',
  giftCardCode: null,
  notes: ''
};

// Initialize the shopping cart
function initializeCart() {
  // Listen for cart updates and refresh the UI
  document.addEventListener('cart:updated', function() {
    updateCartUI();
  });
  
  // Set up event listeners for cart controls
  document.addEventListener('click', function(e) {
    // Remove item button
    if (e.target.matches('.cart-item-remove')) {
      const itemId = e.target.closest('.cart-item').getAttribute('data-id');
      const itemType = e.target.closest('.cart-item').getAttribute('data-type');
      removeFromCart(itemId, itemType);
    }
    
    // Quantity adjustment buttons
    if (e.target.matches('.qty-decrease')) {
      const itemId = e.target.closest('.cart-item').getAttribute('data-id');
      const itemType = e.target.closest('.cart-item').getAttribute('data-type');
      updateCartItemQuantity(itemId, itemType, -1);
    }
    
    if (e.target.matches('.qty-increase')) {
      const itemId = e.target.closest('.cart-item').getAttribute('data-id');
      const itemType = e.target.closest('.cart-item').getAttribute('data-type');
      updateCartItemQuantity(itemId, itemType, 1);
    }
  });
  
  // Set up discount input
  const discountInput = document.getElementById('discount-amount');
  if (discountInput) {
    discountInput.addEventListener('change', function() {
      const discount = parseFloat(this.value) || 0;
      cart.discount = discount;
      updateCartTotals();
    });
  }
  
  // Set up notes input
  const notesInput = document.getElementById('transaction-notes');
  if (notesInput) {
    notesInput.addEventListener('change', function() {
      cart.notes = this.value;
    });
  }
  
  // Clear cart button
  const clearCartBtn = document.getElementById('clear-cart-btn');
  if (clearCartBtn) {
    clearCartBtn.addEventListener('click', function() {
      clearCart();
    });
  }
}

// Add item to cart
function addToCart(item) {
  // Check if item already exists in cart
  const existingItemIndex = cart.items.findIndex(i => 
    i.id === item.id && i.type === item.type
  );
  
  if (existingItemIndex !== -1) {
    // Item exists, increase quantity
    cart.items[existingItemIndex].quantity += 1;
    cart.items[existingItemIndex].total = cart.items[existingItemIndex].price * cart.items[existingItemIndex].quantity;
  } else {
    // Add new item
    cart.items.push({
      id: item.id,
      type: item.type,
      name: item.name,
      price: parseFloat(item.price),
      quantity: 1,
      total: parseFloat(item.price)
    });
  }
  
  // Update cart totals
  updateCartTotals();
  
  // Trigger cart updated event
  document.dispatchEvent(new CustomEvent('cart:updated'));
  
  // Show feedback
  showToast(`${item.name} added to cart`, 'success');
}

// Remove item from cart
function removeFromCart(itemId, itemType) {
  const itemIndex = cart.items.findIndex(i => 
    i.id === itemId && i.type === itemType
  );
  
  if (itemIndex !== -1) {
    // Get item name for feedback
    const itemName = cart.items[itemIndex].name;
    
    // Remove item
    cart.items.splice(itemIndex, 1);
    
    // Update cart totals
    updateCartTotals();
    
    // Trigger cart updated event
    document.dispatchEvent(new CustomEvent('cart:updated'));
    
    // Show feedback
    showToast(`${itemName} removed from cart`, 'info');
  }
}

// Update cart item quantity
function updateCartItemQuantity(itemId, itemType, change) {
  const itemIndex = cart.items.findIndex(i => 
    i.id === itemId && i.type === itemType
  );
  
  if (itemIndex !== -1) {
    // Update quantity
    cart.items[itemIndex].quantity += change;
    
    // If quantity is zero or less, remove item
    if (cart.items[itemIndex].quantity <= 0) {
      removeFromCart(itemId, itemType);
      return;
    }
    
    // Update item total
    cart.items[itemIndex].total = cart.items[itemIndex].price * cart.items[itemIndex].quantity;
    
    // Update cart totals
    updateCartTotals();
    
    // Trigger cart updated event
    document.dispatchEvent(new CustomEvent('cart:updated'));
  }
}

// Clear the cart
function clearCart() {
  cart.items = [];
  cart.discount = 0;
  cart.tip = 0;
  
  // Reset discount input
  const discountInput = document.getElementById('discount-amount');
  if (discountInput) {
    discountInput.value = '0';
  }
  
  // Reset tip options
  document.querySelectorAll('.tip-option').forEach(option => {
    option.classList.remove('active');
  });
  
  // Reset tip input
  const tipInput = document.getElementById('tip-amount');
  if (tipInput) {
    tipInput.value = '0';
  }
  
  // Update cart totals
  updateCartTotals();
  
  // Trigger cart updated event
  document.dispatchEvent(new CustomEvent('cart:updated'));
  
  // Show feedback
  showToast('Cart cleared', 'info');
}

// Update cart totals
function updateCartTotals() {
  // Calculate subtotal
  cart.subtotal = cart.items.reduce((sum, item) => sum + item.total, 0);
  
  // Calculate tax (8.25% of subtotal)
  cart.tax = cart.subtotal * 0.0825;
  
  // Calculate total
  cart.total = cart.subtotal + cart.tax + cart.tip - cart.discount;
  
  // Update UI
  updateCartUI();
}

// Update cart UI
function updateCartUI() {
  const cartItemsContainer = document.getElementById('cart-items');
  const subtotalEl = document.getElementById('cart-subtotal');
  const taxEl = document.getElementById('cart-tax');
  const discountEl = document.getElementById('cart-discount');
  const tipEl = document.getElementById('cart-tip');
  const totalEl = document.getElementById('cart-total');
  
  if (cartItemsContainer) {
    // Clear current items
    cartItemsContainer.innerHTML = '';
    
    // Add each item
    if (cart.items.length === 0) {
      cartItemsContainer.innerHTML = '<div class="text-center text-muted py-4">Your cart is empty</div>';
    } else {
      cart.items.forEach(item => {
        const itemHtml = `
          <div class="cart-item" data-id="${item.id}" data-type="${item.type}">
            <div class="cart-item-header">
              <span class="cart-item-name">${item.name}</span>
              <span class="cart-item-price">$${item.price.toFixed(2)}</span>
            </div>
            <div class="cart-item-controls">
              <button class="btn btn-sm btn-outline-secondary qty-decrease">-</button>
              <span class="cart-item-quantity">${item.quantity}</span>
              <button class="btn btn-sm btn-outline-secondary qty-increase">+</button>
              <span class="ms-auto">$${item.total.toFixed(2)}</span>
            </div>
            <button class="cart-item-remove">&times;</button>
          </div>
        `;
        cartItemsContainer.insertAdjacentHTML('beforeend', itemHtml);
      });
    }
  }
  
  // Update totals
  if (subtotalEl) subtotalEl.textContent = '$' + cart.subtotal.toFixed(2);
  if (taxEl) taxEl.textContent = '$' + cart.tax.toFixed(2);
  if (discountEl) discountEl.textContent = '$' + cart.discount.toFixed(2);
  if (tipEl) tipEl.textContent = '$' + cart.tip.toFixed(2);
  if (totalEl) totalEl.textContent = '$' + cart.total.toFixed(2);
  
  // Update checkout button state
  const checkoutBtn = document.getElementById('checkout-btn');
  if (checkoutBtn) {
    checkoutBtn.disabled = cart.items.length === 0 || !cart.client;
  }
}

// Initialize product selection
function initializeProductSelection() {
  // Category tab selection
  const categoryTabs = document.querySelectorAll('.category-tab');
  categoryTabs.forEach(tab => {
    tab.addEventListener('click', function() {
      // Remove active class from all tabs
      categoryTabs.forEach(t => t.classList.remove('active'));
      
      // Add active class to clicked tab
      this.classList.add('active');
      
      // Filter products by category
      const categoryId = this.getAttribute('data-category');
      filterProductsByCategory(categoryId);
    });
  });
  
  // Product card click handlers
  document.querySelectorAll('.product-card').forEach(card => {
    card.addEventListener('click', function() {
      const product = {
        id: this.getAttribute('data-id'),
        type: this.getAttribute('data-type'),
        name: this.getAttribute('data-name'),
        price: this.getAttribute('data-price')
      };
      
      addToCart(product);
    });
  });
}

// Filter products by category
function filterProductsByCategory(categoryId) {
  const productCards = document.querySelectorAll('.product-card');
  
  productCards.forEach(card => {
    const cardCategory = card.getAttribute('data-category');
    
    if (categoryId === 'all' || cardCategory === categoryId) {
      card.style.display = 'block';
    } else {
      card.style.display = 'none';
    }
  });
}

// Initialize client selection
function initializeClientSelection() {
  const clientSelect = document.getElementById('client-select');
  const selectedClientContainer = document.getElementById('selected-client');
  
  if (clientSelect) {
    clientSelect.addEventListener('change', function() {
      const clientId = this.value;
      
      if (clientId) {
        fetchClientDetails(clientId);
      } else {
        // Clear selected client
        cart.client = null;
        selectedClientContainer.innerHTML = '';
        
        // Update cart UI
        updateCartUI();
      }
    });
  }
}

// Fetch client details
function fetchClientDetails(clientId) {
  fetch(`/clients/${clientId}`)
    .then(response => response.json())
    .then(client => {
      // Update cart state
      cart.client = {
        id: client.id,
        name: client.first_name + ' ' + client.last_name,
        email: client.email,
        phone: client.phone,
        loyalty_points: client.loyalty_points
      };
      
      // Update UI
      const selectedClientContainer = document.getElementById('selected-client');
      if (selectedClientContainer) {
        selectedClientContainer.innerHTML = `
          <div class="client-name">${client.first_name} ${client.last_name}</div>
          <div class="client-info">${client.email} | ${client.phone || 'No phone'}</div>
          <div class="client-loyalty">Loyalty Points: ${client.loyalty_points}</div>
        `;
      }
      
      // Update cart UI
      updateCartUI();
      
      // Fetch client's appointments for today
      fetchClientAppointments(clientId);
    })
    .catch(error => {
      console.error('Error fetching client details:', error);
      showToast('Failed to load client details', 'error');
    });
}

// Fetch client appointments
function fetchClientAppointments(clientId) {
  // In a real app, this would fetch from the server
  // For now, we'll just show/hide the appropriate appointments in the list
  const appointmentCards = document.querySelectorAll('.appointment-card');
  
  appointmentCards.forEach(card => {
    const cardClientId = card.getAttribute('data-client-id');
    
    if (cardClientId === clientId) {
      card.style.display = 'block';
    } else {
      card.style.display = 'none';
    }
  });
}

// Initialize appointment selection
function initializeAppointmentSelection() {
  document.querySelectorAll('.appointment-card').forEach(card => {
    card.addEventListener('click', function() {
      // Remove selected class from all cards
      document.querySelectorAll('.appointment-card').forEach(c => {
        c.classList.remove('selected');
      });
      
      // Add selected class to clicked card
      this.classList.add('selected');
      
      // Get appointment details
      const appointmentId = this.getAttribute('data-id');
      
      // Update cart
      cart.appointment = {
        id: appointmentId
      };
      
      // Fetch appointment services and add to cart
      fetchAppointmentServices(appointmentId);
    });
  });
}

// Fetch appointment services
function fetchAppointmentServices(appointmentId) {
  fetch(`/appointments/${appointmentId}`)
    .then(response => response.json())
    .then(appointment => {
      // Clear existing items
      cart.items = [];
      
      // Add each service to the cart
      appointment.services.forEach(service => {
        addToCart({
          id: service.id,
          type: 'service',
          name: service.name,
          price: service.price
        });
      });
      
      // Update cart totals (addToCart already does this for each item)
      
      // Show feedback
      showToast('Appointment services added to cart', 'success');
    })
    .catch(error => {
      console.error('Error fetching appointment services:', error);
      showToast('Failed to load appointment services', 'error');
    });
}

// Initialize payment options
function initializePaymentOptions() {
  // Payment method selection
  const paymentTabs = document.querySelectorAll('.payment-method-tab');
  paymentTabs.forEach(tab => {
    tab.addEventListener('click', function() {
      // Remove active class from all tabs
      paymentTabs.forEach(t => t.classList.remove('active'));
      
      // Add active class to clicked tab
      this.classList.add('active');
      
      // Show relevant content
      const method = this.getAttribute('data-method');
      cart.paymentMethod = method;
      
      document.querySelectorAll('.payment-method-content').forEach(content => {
        if (content.getAttribute('data-method') === method) {
          content.style.display = 'block';
        } else {
          content.style.display = 'none';
        }
      });
    });
  });
  
  // Tip options
  const tipOptions = document.querySelectorAll('.tip-option');
  tipOptions.forEach(option => {
    option.addEventListener('click', function() {
      // Remove active class from all options
      tipOptions.forEach(o => o.classList.remove('active'));
      
      // Add active class to clicked option
      this.classList.add('active');
      
      // Get tip percentage
      const percentage = parseFloat(this.getAttribute('data-percentage'));
      
      if (percentage === -1) {
        // Custom tip amount
        document.getElementById('custom-tip-container').style.display = 'block';
        
        // Focus the input
        document.getElementById('tip-amount').focus();
      } else {
        // Calculate tip amount
        cart.tip = cart.subtotal * (percentage / 100);
        document.getElementById('custom-tip-container').style.display = 'none';
        
        // Update cart totals
        updateCartTotals();
      }
    });
  });
  
  // Custom tip input
  const tipInput = document.getElementById('tip-amount');
  if (tipInput) {
    tipInput.addEventListener('change', function() {
      const tip = parseFloat(this.value) || 0;
      cart.tip = tip;
      updateCartTotals();
    });
  }
  
  // Gift card lookup
  const giftCardLookupBtn = document.getElementById('gift-card-lookup');
  if (giftCardLookupBtn) {
    giftCardLookupBtn.addEventListener('click', function() {
      const giftCardCode = document.getElementById('gift-card-code').value;
      if (giftCardCode) {
        checkGiftCard(giftCardCode);
      }
    });
  }
}

// Check gift card balance
function checkGiftCard(code) {
  const formData = new FormData();
  formData.append('code', code);
  
  fetch('/giftcards/check', {
    method: 'POST',
    body: formData
  })
  .then(response => response.json())
  .then(data => {
    if (data.success) {
      // Show gift card details
      const giftCardDetailsEl = document.getElementById('gift-card-details');
      if (giftCardDetailsEl) {
        giftCardDetailsEl.innerHTML = `
          <div class="alert alert-success mb-3">
            <strong>Valid Gift Card</strong><br>
            Balance: $${data.gift_card.balance.toFixed(2)}
          </div>
        `;
      }
      
      // Store gift card code
      cart.giftCardCode = code;
      
      // Update checkout button state if needed
      updateCartUI();
      
      // Show feedback
      showToast('Gift card verified', 'success');
    } else {
      // Show error
      const giftCardDetailsEl = document.getElementById('gift-card-details');
      if (giftCardDetailsEl) {
        giftCardDetailsEl.innerHTML = `
          <div class="alert alert-danger mb-3">
            <strong>Error:</strong> ${data.error}
          </div>
        `;
      }
      
      // Clear gift card code
      cart.giftCardCode = null;
      
      // Show feedback
      showToast('Invalid gift card: ' + data.error, 'error');
    }
  })
  .catch(error => {
    console.error('Error checking gift card:', error);
    showToast('Failed to verify gift card', 'error');
  });
}

// Initialize checkout process
function initializeCheckout() {
  const checkoutBtn = document.getElementById('checkout-btn');
  if (checkoutBtn) {
    checkoutBtn.addEventListener('click', function() {
      if (validateCheckout()) {
        processCheckout();
      }
    });
  }
}

// Validate checkout
function validateCheckout() {
  if (!cart.client) {
    showToast('Please select a client', 'error');
    return false;
  }
  
  if (cart.items.length === 0) {
    showToast('Cart is empty', 'error');
    return false;
  }
  
  if (cart.paymentMethod === 'gift_card' && !cart.giftCardCode) {
    showToast('Please enter a gift card code', 'error');
    return false;
  }
  
  return true;
}

// Process checkout
function processCheckout() {
  // Prepare checkout data
  const checkoutData = {
    client_id: cart.client.id,
    appointment_id: cart.appointment ? cart.appointment.id : null,
    items: cart.items,
    subtotal: cart.subtotal,
    tax: cart.tax,
    tip: cart.tip,
    discount: cart.discount,
    total: cart.total,
    payment_method: cart.paymentMethod,
    gift_card_code: cart.giftCardCode,
    notes: cart.notes
  };
  
  // Send checkout request
  fetch('/pos/checkout', {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify(checkoutData)
  })
  .then(response => response.json())
  .then(data => {
    if (data.success) {
      // Show success message
      showTransactionSuccessModal(data.transaction_id, data.points_earned);
      
      // Clear the cart
      clearCart();
      
      // Update client loyalty points if available
      if (cart.client && data.points_earned) {
        const loyaltyPointsEl = document.querySelector('.client-loyalty');
        if (loyaltyPointsEl) {
          const currentPoints = parseInt(cart.client.loyalty_points || 0);
          const newPoints = currentPoints + data.points_earned;
          loyaltyPointsEl.textContent = `Loyalty Points: ${newPoints}`;
          
          // Update cart client state
          cart.client.loyalty_points = newPoints;
        }
      }
    } else {
      showToast('Checkout failed: ' + data.error, 'error');
    }
  })
  .catch(error => {
    console.error('Error processing checkout:', error);
    showToast('Checkout failed. Please try again.', 'error');
  });
}

// Show transaction success modal
function showTransactionSuccessModal(transactionId, pointsEarned) {
  // Create modal element
  const modalId = 'transaction-success-modal';
  const modalHtml = `
    <div class="modal fade" id="${modalId}" tabindex="-1" aria-labelledby="${modalId}-label" aria-hidden="true">
      <div class="modal-dialog">
        <div class="modal-content">
          <div class="modal-header bg-success text-white">
            <h5 class="modal-title" id="${modalId}-label">Transaction Complete</h5>
            <button type="button" class="btn-close btn-close-white" data-bs-dismiss="modal" aria-label="Close"></button>
          </div>
          <div class="modal-body">
            <div class="text-center mb-4">
              <i class="fas fa-check-circle text-success" style="font-size: 4rem;"></i>
              <h3 class="mt-3">Thank You!</h3>
              <p>Transaction #${transactionId} has been processed successfully.</p>
              ${pointsEarned ? `<p class="text-primary">Client earned ${pointsEarned} loyalty points!</p>` : ''}
            </div>
            <div class="d-grid gap-2">
              <button type="button" class="btn btn-primary" id="print-receipt-btn">
                <i class="fas fa-print me-2"></i> Print Receipt
              </button>
              <button type="button" class="btn btn-secondary" id="email-receipt-btn">
                <i class="fas fa-envelope me-2"></i> Email Receipt
              </button>
            </div>
          </div>
          <div class="modal-footer">
            <button type="button" class="btn btn-outline-secondary" data-bs-dismiss="modal">Close</button>
          </div>
        </div>
      </div>
    </div>
  `;
  
  // Add modal to body
  document.body.insertAdjacentHTML('beforeend', modalHtml);
  
  // Initialize modal
  const modal = new bootstrap.Modal(document.getElementById(modalId));
  modal.show();
  
  // Event listeners for modal buttons
  document.getElementById('print-receipt-btn').addEventListener('click', function() {
    printReceipt(transactionId);
  });
  
  document.getElementById('email-receipt-btn').addEventListener('click', function() {
    emailReceipt(transactionId);
  });
  
  // Clean up modal after it's hidden
  document.getElementById(modalId).addEventListener('hidden.bs.modal', function() {
    this.remove();
  });
}

// Print receipt
function printReceipt(transactionId) {
  // In a real app, this would open a print-friendly version of the receipt
  window.open(`/pos/receipt/${transactionId}`, '_blank');
}

// Email receipt
function emailReceipt(transactionId) {
  // In a real app, this would send an email with the receipt
  showToast('Receipt emailed to client', 'success');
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
