/**
 * Enhanced POS System Features
 * 
 * This script adds advanced functionality to the POS system:
 * - Split payment processing
 * - Tipping
 * - Loyalty points
 * - Digital receipts
 * - POS favorites
 */

document.addEventListener('DOMContentLoaded', function() {
    // Initialize variables
    let cartTotal = 0;
    let tipAmount = 0;
    let loyaltyDiscount = 0;
    let selectedClient = null;
    let splitPaymentMethods = [];
    
    // Elements
    const addTipBtn = document.getElementById('add-tip-btn');
    const tipAmountEl = document.getElementById('tip-amount');
    const loyaltyRow = document.getElementById('loyalty-row');
    const loyaltyDiscountEl = document.getElementById('loyalty-discount');
    const splitPaymentBtn = document.getElementById('split-payment-btn');
    const sendReceiptCheck = document.getElementById('send-receipt-check');
    const checkoutBtn = document.getElementById('checkout-btn');
    const manageFavoritesBtn = document.getElementById('manage-favorites-btn');
    const favoritesContainer = document.getElementById('favorites-container');
    
    // Initialize tooltips and popovers
    const tooltipTriggerList = document.querySelectorAll('[data-bs-toggle="tooltip"]');
    const tooltipList = [...tooltipTriggerList].map(tooltipTriggerEl => new bootstrap.Tooltip(tooltipTriggerEl));
    
    // Load POS favorites
    loadFavorites();
    
    // Event Listeners
    if (manageFavoritesBtn) {
        manageFavoritesBtn.addEventListener('click', openManageFavoritesModal);
    }
    
    // Client Selection Handler - Update for loyalty points
    document.addEventListener('client-selected', function(e) {
        selectedClient = e.detail;
        
        if (selectedClient && selectedClient.loyalty_points > 0) {
            loyaltyRow.style.display = 'flex';
            document.getElementById('available-points').textContent = selectedClient.loyalty_points;
            document.getElementById('max-points').textContent = selectedClient.loyalty_points;
            
            // Update the range input max value
            const pointsSlider = document.getElementById('points-to-redeem');
            if (pointsSlider) {
                pointsSlider.max = selectedClient.loyalty_points;
                pointsSlider.value = 0;
                updatePointsRedemptionDisplay();
            }
        } else {
            loyaltyRow.style.display = 'none';
        }
    });
    
    // Cart Update Handler - Update for tips and split payments
    document.addEventListener('cart-updated', function(e) {
        cartTotal = e.detail.total;
        
        // Update split payment modal
        document.getElementById('split-payment-total').textContent = '$' + cartTotal.toFixed(2);
        document.getElementById('split-payment-remaining').textContent = '$' + cartTotal.toFixed(2);
        
        // Update tip suggestions based on subtotal
        const subtotal = e.detail.subtotal;
        updateTipSuggestions(subtotal);
        
        // Enable/disable checkout and split buttons
        const hasItems = e.detail.itemCount > 0;
        splitPaymentBtn.disabled = !hasItems;
        checkoutBtn.disabled = !hasItems;
    });
    
    // Tip Modal Functionality
    if (addTipBtn) {
        addTipBtn.addEventListener('click', function() {
            // Populate current tip amount in the custom field
            document.getElementById('custom-tip-amount').value = tipAmount.toFixed(2);
        });
    }
    
    // Tip suggestions
    const tipSuggestions = document.querySelectorAll('.tip-suggestion');
    tipSuggestions.forEach(btn => {
        btn.addEventListener('click', function() {
            const percent = parseFloat(this.dataset.percent);
            const subtotal = getCartSubtotal();
            const suggestedTip = subtotal * (percent / 100);
            
            document.getElementById('custom-tip-amount').value = suggestedTip.toFixed(2);
        });
    });
    
    // Apply tip button
    const applyTipBtn = document.getElementById('apply-tip-btn');
    if (applyTipBtn) {
        applyTipBtn.addEventListener('click', function() {
            const tipInput = document.getElementById('custom-tip-amount');
            const newTipAmount = parseFloat(tipInput.value) || 0;
            
            setTipAmount(newTipAmount);
            
            // Close the modal
            const tipModal = bootstrap.Modal.getInstance(document.getElementById('tip-modal'));
            tipModal.hide();
        });
    }
    
    // Points redemption slider
    const pointsSlider = document.getElementById('points-to-redeem');
    if (pointsSlider) {
        pointsSlider.addEventListener('input', updatePointsRedemptionDisplay);
    }
    
    // Apply points button
    const applyPointsBtn = document.getElementById('apply-points-btn');
    if (applyPointsBtn) {
        applyPointsBtn.addEventListener('click', applyLoyaltyPoints);
    }
    
    // Split Payment Modal
    const addPaymentMethodBtn = document.getElementById('add-payment-method-btn');
    if (addPaymentMethodBtn) {
        addPaymentMethodBtn.addEventListener('click', addPaymentMethod);
    }
    
    // Process split payment button
    const processSplitPaymentBtn = document.getElementById('process-split-payment-btn');
    if (processSplitPaymentBtn) {
        processSplitPaymentBtn.addEventListener('click', processSplitPayment);
    }
    
    // Digital receipt type toggle
    const receiptTypeRadios = document.querySelectorAll('input[name="receipt-type"]');
    receiptTypeRadios.forEach(radio => {
        radio.addEventListener('change', function() {
            const emailField = document.getElementById('receipt-email-field');
            const phoneField = document.getElementById('receipt-phone-field');
            
            if (this.value === 'email') {
                emailField.style.display = 'block';
                phoneField.style.display = 'none';
            } else {
                emailField.style.display = 'none';
                phoneField.style.display = 'block';
            }
        });
    });
    
    // Send receipt button
    const sendReceiptBtn = document.getElementById('send-receipt-btn');
    if (sendReceiptBtn) {
        sendReceiptBtn.addEventListener('click', sendDigitalReceipt);
    }
    
    // Checkout button - Modified to handle digital receipts
    if (checkoutBtn) {
        checkoutBtn.addEventListener('click', function() {
            const shouldSendReceipt = sendReceiptCheck.checked;
            
            // If sending receipt is enabled, show receipt modal
            if (shouldSendReceipt && selectedClient) {
                // Pre-fill with client email
                document.getElementById('receipt-email-address').value = selectedClient.email;
                
                // Show receipt modal
                const receiptModal = new bootstrap.Modal(document.getElementById('receipt-modal'));
                receiptModal.show();
            } else {
                // Process checkout directly
                processCheckout('direct');
            }
        });
    }
    
    // Manage favorites modal
    const favoriteTypeSelect = document.getElementById('favorite-type');
    if (favoriteTypeSelect) {
        favoriteTypeSelect.addEventListener('change', updateFavoriteItemOptions);
    }
    
    // Add to favorites button
    const addToFavoritesBtn = document.getElementById('add-to-favorites-btn');
    if (addToFavoritesBtn) {
        addToFavoritesBtn.addEventListener('click', addToFavorites);
    }
    
    // Initialize favorite items dropdown
    updateFavoriteItemOptions();
    
    // Helper Functions
    
    // Load POS favorites from the server
    function loadFavorites() {
        fetch('/api/pos/favorites')
            .then(response => response.json())
            .then(favorites => {
                renderFavorites(favorites);
                renderFavoritesList(favorites);
            })
            .catch(error => console.error('Error loading favorites:', error));
    }
    
    // Render favorites in the top bar
    function renderFavorites(favorites) {
        if (!favoritesContainer) return;
        
        if (favorites.length === 0) {
            favoritesContainer.innerHTML = '<div class="no-favorites">No favorites added yet</div>';
            return;
        }
        
        favoritesContainer.innerHTML = '';
        
        favorites.forEach(favorite => {
            const favoriteBtn = document.createElement('button');
            favoriteBtn.className = 'favorite-item';
            favoriteBtn.setAttribute('data-item-id', favorite.itemId);
            favoriteBtn.setAttribute('data-item-type', favorite.itemType);
            
            // Create price display
            const priceDisplay = favorite.price ? `$${favorite.price.toFixed(2)}` : '';
            
            favoriteBtn.innerHTML = `
                <div class="favorite-name">${favorite.name}</div>
                <div class="favorite-price">${priceDisplay}</div>
            `;
            
            favoriteBtn.addEventListener('click', function() {
                // Add this item to the cart
                const itemData = {
                    id: favorite.itemId,
                    type: favorite.itemType,
                    name: favorite.name,
                    price: favorite.price || 0,
                    duration: favorite.duration || 0
                };
                
                // Dispatch event to add item to cart
                document.dispatchEvent(new CustomEvent('add-to-cart', { 
                    detail: itemData 
                }));
            });
            
            favoritesContainer.appendChild(favoriteBtn);
        });
    }
    
    // Render favorites in the management modal
    function renderFavoritesList(favorites) {
        const favoritesList = document.getElementById('favorites-list');
        if (!favoritesList) return;
        
        const noFavoritesMessage = document.getElementById('no-favorites-message');
        
        if (favorites.length === 0) {
            if (noFavoritesMessage) noFavoritesMessage.style.display = 'block';
            return;
        }
        
        if (noFavoritesMessage) noFavoritesMessage.style.display = 'none';
        
        // Clear existing items except the message
        const existingItems = favoritesList.querySelectorAll('.favorite-list-item');
        existingItems.forEach(item => item.remove());
        
        // Add sortable list
        const sortableList = document.createElement('div');
        sortableList.className = 'sortable-favorites-list';
        sortableList.id = 'sortable-favorites';
        
        favorites.forEach(favorite => {
            const listItem = document.createElement('div');
            listItem.className = 'favorite-list-item';
            listItem.setAttribute('data-id', favorite.id);
            
            listItem.innerHTML = `
                <div class="favorite-list-item-drag"><i class="fas fa-grip-lines"></i></div>
                <div class="favorite-list-item-content">
                    <div class="favorite-list-item-name">${favorite.name}</div>
                    <div class="favorite-list-item-type">${favorite.itemType}</div>
                </div>
                <button class="btn btn-sm btn-outline-danger remove-favorite-btn" data-id="${favorite.id}">
                    <i class="fas fa-trash"></i>
                </button>
            `;
            
            sortableList.appendChild(listItem);
        });
        
        favoritesList.appendChild(sortableList);
        
        // Initialize draggable functionality
        initSortableFavorites();
        
        // Add event listeners for delete buttons
        const removeButtons = favoritesList.querySelectorAll('.remove-favorite-btn');
        removeButtons.forEach(btn => {
            btn.addEventListener('click', function() {
                const favoriteId = this.getAttribute('data-id');
                removeFavorite(favoriteId);
            });
        });
    }
    
    // Initialize sortable favorites
    function initSortableFavorites() {
        // This would typically use a library like SortableJS
        // For this implementation, we'll use a placeholder
        console.log('Sortable favorites would be initialized here');
        // In a real implementation:
        // new Sortable(document.getElementById('sortable-favorites'), {
        //     animation: 150,
        //     onEnd: function() { saveFavoritesOrder(); }
        // });
    }
    
    // Save favorites order after drag and drop
    function saveFavoritesOrder() {
        const favoritesList = document.getElementById('sortable-favorites');
        if (!favoritesList) return;
        
        const favorites = [];
        const items = favoritesList.querySelectorAll('.favorite-list-item');
        
        items.forEach((item, index) => {
            favorites.push({
                id: parseInt(item.getAttribute('data-id')),
                position: index
            });
        });
        
        fetch('/api/pos/favorites/reorder', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({ favorites: favorites })
        })
        .then(response => response.json())
        .then(data => {
            if (data.success) {
                showToast('Favorites order updated', 'success');
                loadFavorites();
            } else {
                showToast('Error updating favorites order', 'error');
            }
        })
        .catch(error => {
            console.error('Error:', error);
            showToast('Error updating favorites order', 'error');
        });
    }
    
    // Remove a favorite
    function removeFavorite(favoriteId) {
        fetch(`/api/pos/favorites/${favoriteId}`, {
            method: 'DELETE',
        })
        .then(response => response.json())
        .then(data => {
            if (data.success) {
                showToast('Favorite removed', 'success');
                loadFavorites();
            } else {
                showToast('Error removing favorite', 'error');
            }
        })
        .catch(error => {
            console.error('Error:', error);
            showToast('Error removing favorite', 'error');
        });
    }
    
    // Open manage favorites modal
    function openManageFavoritesModal() {
        updateFavoriteItemOptions();
        const modal = new bootstrap.Modal(document.getElementById('manage-favorites-modal'));
        modal.show();
    }
    
    // Update the favorite item options based on type selection
    function updateFavoriteItemOptions() {
        const favoriteType = document.getElementById('favorite-type').value;
        const favoriteItemSelect = document.getElementById('favorite-item');
        const addToFavoritesBtn = document.getElementById('add-to-favorites-btn');
        
        if (!favoriteItemSelect) return;
        
        // Clear existing options except the first one
        while (favoriteItemSelect.options.length > 1) {
            favoriteItemSelect.remove(1);
        }
        
        // Reset the button state
        if (addToFavoritesBtn) {
            addToFavoritesBtn.disabled = true;
        }
        
        // Get the items based on type
        let items = [];
        if (favoriteType === 'service') {
            const serviceCards = document.querySelectorAll('.item-card[data-item-type="service"]');
            serviceCards.forEach(card => {
                items.push({
                    id: card.getAttribute('data-item-id'),
                    name: card.querySelector('.item-name').textContent
                });
            });
        } else if (favoriteType === 'package') {
            const packageCards = document.querySelectorAll('.item-card[data-item-type="package"]');
            packageCards.forEach(card => {
                items.push({
                    id: card.getAttribute('data-item-id'),
                    name: card.querySelector('.item-name').textContent
                });
            });
        }
        
        // Sort items by name
        items.sort((a, b) => a.name.localeCompare(b.name));
        
        // Add options to select
        items.forEach(item => {
            const option = document.createElement('option');
            option.value = item.id;
            option.textContent = item.name;
            favoriteItemSelect.appendChild(option);
        });
        
        // Add change event to the select
        favoriteItemSelect.addEventListener('change', function() {
            if (addToFavoritesBtn) {
                addToFavoritesBtn.disabled = this.value === '';
            }
        });
    }
    
    // Add item to favorites
    function addToFavorites() {
        const itemType = document.getElementById('favorite-type').value;
        const itemId = document.getElementById('favorite-item').value;
        const itemName = document.getElementById('favorite-item').options[document.getElementById('favorite-item').selectedIndex].text;
        
        if (!itemId) {
            showToast('Please select an item', 'error');
            return;
        }
        
        fetch('/api/pos/favorites', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({
                itemType: itemType,
                itemId: itemId,
                name: itemName
            })
        })
        .then(response => response.json())
        .then(data => {
            if (data.success) {
                showToast('Item added to favorites', 'success');
                loadFavorites();
                
                // Reset the form
                document.getElementById('favorite-item').value = '';
                document.getElementById('add-to-favorites-btn').disabled = true;
            } else {
                showToast(data.error || 'Error adding to favorites', 'error');
            }
        })
        .catch(error => {
            console.error('Error:', error);
            showToast('Error adding to favorites', 'error');
        });
    }
    
    // Update tip suggestions based on subtotal
    function updateTipSuggestions(subtotal) {
        const tipSuggestions = document.querySelectorAll('.tip-suggestion');
        tipSuggestions.forEach(btn => {
            const percent = parseFloat(btn.dataset.percent);
            const amount = subtotal * (percent / 100);
            btn.innerHTML = `${percent}% <small>($${amount.toFixed(2)})</small>`;
        });
    }
    
    // Get current cart subtotal
    function getCartSubtotal() {
        const subtotalElement = document.getElementById('subtotal');
        if (!subtotalElement) return 0;
        
        const subtotalText = subtotalElement.textContent;
        return parseFloat(subtotalText.replace('$', '')) || 0;
    }
    
    // Set tip amount and update totals
    function setTipAmount(amount) {
        tipAmount = amount;
        tipAmountEl.textContent = '$' + tipAmount.toFixed(2);
        
        // Update cart total
        updateTotal();
    }
    
    // Update points redemption display
    function updatePointsRedemptionDisplay() {
        const pointsSlider = document.getElementById('points-to-redeem');
        const pointsRedeeming = document.getElementById('points-redeeming');
        const pointsDiscountValue = document.getElementById('points-discount-value');
        
        if (!pointsSlider || !pointsRedeeming || !pointsDiscountValue) return;
        
        const points = parseInt(pointsSlider.value) || 0;
        pointsRedeeming.textContent = points;
        
        // Calculate discount (1 point = $0.10)
        const discountAmount = points * 0.10;
        pointsDiscountValue.textContent = '$' + discountAmount.toFixed(2);
    }
    
    // Apply loyalty points to the current transaction
    function applyLoyaltyPoints() {
        if (!selectedClient) {
            showToast('No client selected', 'error');
            return;
        }
        
        const pointsSlider = document.getElementById('points-to-redeem');
        if (!pointsSlider) return;
        
        const pointsToRedeem = parseInt(pointsSlider.value) || 0;
        if (pointsToRedeem <= 0) {
            showToast('Please select points to redeem', 'info');
            return;
        }
        
        // Calculate discount
        const discountAmount = pointsToRedeem * 0.10;
        
        // Ensure discount doesn't exceed total
        if (discountAmount > cartTotal) {
            showToast('Discount cannot exceed total amount', 'error');
            return;
        }
        
        // Set loyalty discount
        loyaltyDiscount = discountAmount;
        loyaltyDiscountEl.textContent = '-$' + loyaltyDiscount.toFixed(2);
        loyaltyRow.style.display = 'flex';
        
        // Update cart total
        updateTotal();
        
        // Close the modal
        const loyaltyModal = bootstrap.Modal.getInstance(document.getElementById('loyalty-modal'));
        loyaltyModal.hide();
        
        // Show success message
        showToast(`${pointsToRedeem} points redeemed for $${loyaltyDiscount.toFixed(2)} discount`, 'success');
    }
    
    // Update the total amount with tip and loyalty discount
    function updateTotal() {
        const subtotalElement = document.getElementById('subtotal');
        const taxElement = document.getElementById('tax');
        const totalElement = document.getElementById('total');
        
        if (!subtotalElement || !taxElement || !totalElement) return;
        
        const subtotal = parseFloat(subtotalElement.textContent.replace('$', '')) || 0;
        const tax = parseFloat(taxElement.textContent.replace('$', '')) || 0;
        
        // Calculate new total
        const newTotal = subtotal + tax + tipAmount - loyaltyDiscount;
        cartTotal = newTotal;
        
        // Update display
        totalElement.textContent = '$' + newTotal.toFixed(2);
        
        // Dispatch cart-updated event
        document.dispatchEvent(new CustomEvent('cart-updated-with-extras', { 
            detail: { 
                total: newTotal,
                tip: tipAmount,
                loyaltyDiscount: loyaltyDiscount
            } 
        }));
    }
    
    // Add a payment method to the split payment form
    function addPaymentMethod() {
        const splitPaymentMethods = document.getElementById('split-payment-methods');
        if (!splitPaymentMethods) return;
        
        const template = document.getElementById('payment-method-template');
        if (!template) return;
        
        // Clone the template
        const paymentMethod = template.content.cloneNode(true);
        splitPaymentMethods.appendChild(paymentMethod);
        
        // Add event listeners to the new payment method
        const newMethod = splitPaymentMethods.lastElementChild;
        
        // Payment method change
        const methodSelect = newMethod.querySelector('.payment-method-select');
        methodSelect.addEventListener('change', function() {
            updatePaymentMethodDetails(newMethod);
        });
        
        // Amount change
        const amountInput = newMethod.querySelector('.payment-amount');
        amountInput.addEventListener('input', updateSplitPaymentTotals);
        
        // Remove button
        const removeBtn = newMethod.querySelector('.remove-payment-btn');
        removeBtn.addEventListener('click', function() {
            newMethod.remove();
            updateSplitPaymentTotals();
        });
        
        // Initialize the payment method details
        updatePaymentMethodDetails(newMethod);
        
        // Update totals
        updateSplitPaymentTotals();
    }
    
    // Update the details section based on payment method
    function updatePaymentMethodDetails(methodElement) {
        const methodType = methodElement.querySelector('.payment-method-select').value;
        const detailsSection = methodElement.querySelector('.payment-details');
        
        if (!detailsSection) return;
        
        // Clear current content
        detailsSection.innerHTML = '';
        
        // Add specific fields based on method
        if (methodType === 'gift_card') {
            detailsSection.innerHTML = `
                <div class="form-group">
                    <label>Gift Card Code</label>
                    <input type="text" class="form-control gift-card-code" placeholder="Enter code">
                </div>
            `;
        } else if (methodType === 'check') {
            detailsSection.innerHTML = `
                <div class="form-group">
                    <label>Check Number</label>
                    <input type="text" class="form-control check-number" placeholder="Check #">
                </div>
            `;
        }
    }
    
    // Update the split payment totals
    function updateSplitPaymentTotals() {
        const splitMethods = document.querySelectorAll('.payment-method');
        const totalAmount = cartTotal;
        let currentTotal = 0;
        
        // Sum all payment methods
        splitMethods.forEach(method => {
            const amountInput = method.querySelector('.payment-amount');
            const amount = parseFloat(amountInput.value) || 0;
            currentTotal += amount;
        });
        
        const remaining = totalAmount - currentTotal;
        
        // Update progress bar
        const progressBar = document.getElementById('split-payment-progress');
        const progressPercentage = Math.min(100, (currentTotal / totalAmount) * 100);
        progressBar.style.width = progressPercentage + '%';
        
        // Change color based on status
        if (Math.abs(remaining) < 0.01) {
            progressBar.className = 'progress-bar bg-success';
        } else if (currentTotal > totalAmount) {
            progressBar.className = 'progress-bar bg-danger';
        } else {
            progressBar.className = 'progress-bar';
        }
        
        // Update remaining text
        document.getElementById('split-payment-remaining').textContent = '$' + Math.abs(remaining).toFixed(2);
        
        // Enable/disable submit button
        const submitBtn = document.getElementById('process-split-payment-btn');
        if (submitBtn) {
            submitBtn.disabled = Math.abs(remaining) > 0.01;
        }
    }
    
    // Process a split payment
    function processSplitPayment() {
        const splitMethods = document.querySelectorAll('.payment-method');
        const payments = [];
        
        // Collect all payment methods
        splitMethods.forEach(method => {
            const methodType = method.querySelector('.payment-method-select').value;
            const amount = parseFloat(method.querySelector('.payment-amount').value) || 0;
            
            const payment = {
                method: methodType,
                amount: amount
            };
            
            // Add method-specific details
            if (methodType === 'gift_card') {
                const codeInput = method.querySelector('.gift-card-code');
                if (codeInput) {
                    payment.giftCardCode = codeInput.value;
                }
            } else if (methodType === 'check') {
                const checkNumberInput = method.querySelector('.check-number');
                if (checkNumberInput) {
                    payment.checkNumber = checkNumberInput.value;
                }
            }
            
            payments.push(payment);
        });
        
        // Prepare data for submission
        const data = {
            clientId: selectedClient ? selectedClient.id : null,
            payments: payments,
            tipAmount: tipAmount,
            loyaltyPointsRedeemed: loyaltyDiscount > 0 ? Math.round(loyaltyDiscount / 0.10) : 0
        };
        
        // Call process-checkout with split payment
        processCheckout('split', data);
    }
    
    // Send digital receipt
    function sendDigitalReceipt(transactionId) {
        const receiptType = document.querySelector('input[name="receipt-type"]:checked').value;
        let recipient;
        
        if (receiptType === 'email') {
            recipient = document.getElementById('receipt-email-address').value;
            if (!recipient || !isValidEmail(recipient)) {
                showToast('Please enter a valid email address', 'error');
                return;
            }
        } else if (receiptType === 'sms') {
            recipient = document.getElementById('receipt-phone-number').value;
            if (!recipient) {
                showToast('Please enter a phone number', 'error');
                return;
            }
            // Simple validation - a more robust solution would use a library
            recipient = recipient.replace(/\D/g, '');
            if (recipient.length < 10) {
                showToast('Please enter a valid phone number', 'error');
                return;
            }
        }
        
        const data = {
            transactionId: transactionId,
            receiptType: receiptType,
            recipient: recipient
        };
        
        // Send receipt API call
        fetch('/api/pos/send-receipt', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify(data)
        })
        .then(response => response.json())
        .then(data => {
            if (data.success) {
                showToast('Receipt sent successfully', 'success');
                
                // Close modal
                const receiptModal = bootstrap.Modal.getInstance(document.getElementById('receipt-modal'));
                if (receiptModal) receiptModal.hide();
            } else {
                showToast(data.error || 'Error sending receipt', 'error');
            }
        })
        .catch(error => {
            console.error('Error:', error);
            showToast('Error sending receipt', 'error');
        });
    }
    
    // Process checkout based on type (direct or split)
    function processCheckout(type, splitData = null) {
        // Get client ID
        if (!selectedClient) {
            showToast('Please select a client', 'error');
            return;
        }
        
        // Get cart items
        const cartItems = [];
        document.querySelectorAll('.cart-item').forEach(item => {
            const itemId = item.getAttribute('data-item-id');
            const itemType = item.getAttribute('data-item-type');
            const itemName = item.querySelector('.cart-item-name').textContent;
            const quantity = parseInt(item.querySelector('.quantity-input').value) || 1;
            const itemPrice = parseFloat(item.getAttribute('data-price')) || 0;
            
            cartItems.push({
                id: itemId,
                type: itemType,
                name: itemName,
                price: itemPrice,
                quantity: quantity
            });
        });
        
        if (cartItems.length === 0) {
            showToast('Cart is empty', 'error');
            return;
        }
        
        // Get selected organization
        const selectedOrg = document.querySelector('.org-option.selected').getAttribute('data-org');
        
        // Prepare data for API
        const checkoutData = {
            clientId: selectedClient.id,
            items: cartItems,
            orgType: selectedOrg,
            tipAmount: tipAmount,
            loyaltyPointsRedeemed: loyaltyDiscount > 0 ? Math.round(loyaltyDiscount / 0.10) : 0,
            loyaltyPointsEarned: Math.floor(cartTotal)  // 1 point per dollar spent
        };
        
        // Add split payment data if applicable
        if (type === 'split' && splitData) {
            checkoutData.paymentMethod = 'split';
            checkoutData.payments = splitData.payments;
        } else {
            // For direct checkout
            checkoutData.paymentMethod = 'credit';  // Default to credit
        }
        
        // Process checkout API call
        const apiEndpoint = type === 'split' ? 
            '/api/pos/split-payment' : 
            '/pos/checkout_with_org';
        
        fetch(apiEndpoint, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify(checkoutData)
        })
        .then(response => response.json())
        .then(data => {
            if (data.success) {
                showToast('Payment processed successfully', 'success');
                
                // Send receipt if requested
                if (sendReceiptCheck.checked && data.transaction && data.transaction.id) {
                    // If receipt modal is not already open, open it
                    if (type === 'split' || !document.getElementById('receipt-modal').classList.contains('show')) {
                        // Pre-fill with client email
                        document.getElementById('receipt-email-address').value = selectedClient.email;
                        
                        // Open receipt modal
                        const receiptModal = new bootstrap.Modal(document.getElementById('receipt-modal'));
                        receiptModal.show();
                        
                        // Store transaction ID for the send receipt function
                        document.getElementById('send-receipt-btn').setAttribute('data-transaction-id', data.transaction.id);
                    }
                } else {
                    // Reset cart and checkout form
                    resetCheckout();
                }
                
                // Close modals
                closeAllModals();
            } else {
                showToast(data.error || 'Error processing payment', 'error');
            }
        })
        .catch(error => {
            console.error('Error:', error);
            showToast('Error processing payment', 'error');
        });
    }
    
    // Reset the checkout form after successful payment
    function resetCheckout() {
        // Clear cart
        document.getElementById('clear-cart-btn').click();
        
        // Reset tip and loyalty discount
        tipAmount = 0;
        loyaltyDiscount = 0;
        tipAmountEl.textContent = '$0.00';
        loyaltyDiscountEl.textContent = '$0.00';
        loyaltyRow.style.display = 'none';
        
        // Reset payment buttons
        splitPaymentBtn.disabled = true;
        checkoutBtn.disabled = true;
        
        // Clear client selection
        document.querySelector('.clear-client-btn').click();
        selectedClient = null;
    }
    
    // Close all open modals
    function closeAllModals() {
        document.querySelectorAll('.modal').forEach(modalEl => {
            const modal = bootstrap.Modal.getInstance(modalEl);
            if (modal) modal.hide();
        });
    }
    
    // Show a toast notification
    function showToast(message, type = 'info') {
        // Create toast container if it doesn't exist
        let toastContainer = document.querySelector('.toast-container');
        if (!toastContainer) {
            toastContainer = document.createElement('div');
            toastContainer.className = 'toast-container position-fixed top-0 end-0 p-3';
            document.body.appendChild(toastContainer);
        }
        
        // Create toast element
        const toastEl = document.createElement('div');
        toastEl.className = `toast align-items-center text-white bg-${type === 'error' ? 'danger' : type}`;
        toastEl.setAttribute('role', 'alert');
        toastEl.setAttribute('aria-live', 'assertive');
        toastEl.setAttribute('aria-atomic', 'true');
        
        toastEl.innerHTML = `
            <div class="d-flex">
                <div class="toast-body">
                    ${message}
                </div>
                <button type="button" class="btn-close btn-close-white me-2 m-auto" data-bs-dismiss="toast" aria-label="Close"></button>
            </div>
        `;
        
        // Add to container
        toastContainer.appendChild(toastEl);
        
        // Initialize and show toast
        const toast = new bootstrap.Toast(toastEl, { delay: 3000 });
        toast.show();
        
        // Remove after hiding
        toastEl.addEventListener('hidden.bs.toast', function() {
            toastEl.remove();
        });
    }
    
    // Email validation helper
    function isValidEmail(email) {
        const re = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
        return re.test(email);
    }
});