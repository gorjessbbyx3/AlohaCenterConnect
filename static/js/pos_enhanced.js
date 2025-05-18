/**
 * Enhanced POS System for Aloha Light Center
 * Features:
 * - Split payments across multiple payment methods
 * - Tipping system with percentage suggestions
 * - Loyalty points redemption
 * - Digital receipts (email/SMS)
 * - Favorites bar for quick access
 * - Visual receipt preview
 */

document.addEventListener('DOMContentLoaded', function() {
    console.log('Enhanced POS system initialized');
    
    // DOM elements
    const categoryTabs = document.querySelectorAll('.category-tab');
    const itemCards = document.querySelectorAll('.item-card');
    const cartItemsContainer = document.querySelector('.cart-items');
    const subtotalElement = document.getElementById('subtotal');
    const taxElement = document.getElementById('tax');
    const tipAmountElement = document.getElementById('tip-amount');
    const totalElement = document.getElementById('total');
    const clearCartBtn = document.getElementById('clear-cart-btn');
    const checkoutBtn = document.getElementById('checkout-btn');
    const splitPaymentBtn = document.getElementById('split-payment-btn');
    const addTipBtn = document.getElementById('add-tip-btn');
    const clientSearchInput = document.getElementById('client-search');
    const searchResults = document.querySelector('.search-results');
    const selectedClientContainer = document.querySelector('.selected-client');
    const clearClientBtn = document.querySelector('.clear-client-btn');
    const newClientBtn = document.getElementById('new-client-btn');
    const favoritesContainer = document.getElementById('favorites-container');
    const manageFavoritesBtn = document.getElementById('manage-favorites-btn');
    const orgOptions = document.querySelectorAll('.org-option');
    
    // Receipt Preview instance
    const receiptPreview = new ReceiptPreview('receipt-preview-container');
    
    // State
    let cartItems = [];
    let selectedClient = null;
    let selectedOrg = 'nonprofit';
    let tipAmount = 0;
    let loyaltyPointsRedeemed = 0;
    let favorites = [];
    
    // Load favorites from server
    function loadFavorites() {
        fetch('/api/pos/favorites')
            .then(response => response.json())
            .then(data => {
                favorites = data.favorites || [];
                renderFavorites();
            })
            .catch(error => {
                console.error('Error loading favorites:', error);
                showToast('Error loading favorites', 'danger');
            });
    }
    
    // Render favorites in the favorites bar
    function renderFavorites() {
        if (favorites.length === 0) {
            favoritesContainer.innerHTML = '<div class="no-favorites">No favorites added yet</div>';
            return;
        }
        
        favoritesContainer.innerHTML = '';
        favorites.forEach(favorite => {
            const favoriteElement = document.createElement('div');
            favoriteElement.className = 'favorite-item';
            favoriteElement.dataset.id = favorite.item_id;
            favoriteElement.dataset.type = favorite.item_type;
            
            favoriteElement.innerHTML = `
                <div class="favorite-name">${favorite.name}</div>
                <div class="favorite-price">$${parseFloat(favorite.price).toFixed(2)}</div>
            `;
            
            favoriteElement.addEventListener('click', () => {
                addItemToCart({
                    id: favorite.item_id,
                    type: favorite.item_type,
                    name: favorite.name,
                    price: favorite.price
                });
            });
            
            favoritesContainer.appendChild(favoriteElement);
        });
    }
    
    // Initialize organization selection
    orgOptions.forEach(option => {
        option.addEventListener('click', () => {
            orgOptions.forEach(o => o.classList.remove('selected'));
            option.classList.add('selected');
            selectedOrg = option.dataset.org;
            
            // Update receipt preview
            receiptPreview.setOrganization(selectedOrg);
            
            showToast(`Payment will be processed under ${option.querySelector('.org-name').textContent}`, 'info');
        });
    });
    
    // Category filtering
    categoryTabs.forEach(tab => {
        tab.addEventListener('click', () => {
            const category = tab.dataset.category;
            
            // Update active tab
            categoryTabs.forEach(t => t.classList.remove('active'));
            tab.classList.add('active');
            
            // Filter items
            itemCards.forEach(card => {
                if (category === 'all' || card.dataset.category === category) {
                    card.style.display = 'flex';
                } else {
                    card.style.display = 'none';
                }
            });
        });
    });
    
    // Add items to cart
    itemCards.forEach(card => {
        card.addEventListener('click', () => {
            const itemId = card.dataset.itemId;
            const itemType = card.dataset.itemType;
            const itemName = card.querySelector('.item-name').textContent;
            const itemPrice = parseFloat(card.querySelector('.item-price').textContent.replace('$', ''));
            
            addItemToCart({
                id: itemId,
                type: itemType,
                name: itemName,
                price: itemPrice
            });
        });
    });
    
    // Add item to cart function
    function addItemToCart(item) {
        // Check if item is already in cart
        const existingItemIndex = cartItems.findIndex(i => 
            i.id === item.id && i.type === item.type
        );
        
        if (existingItemIndex > -1) {
            // Increment quantity
            cartItems[existingItemIndex].quantity += 1;
        } else {
            // Add new item
            cartItems.push({
                id: item.id,
                type: item.type,
                name: item.name,
                price: item.price,
                quantity: 1
            });
        }
        
        renderCart();
        updateTotals();
        showToast(`${item.name} added to cart`, 'success');
    }
    
    // Render cart items
    function renderCart() {
        cartItemsContainer.innerHTML = '';
        
        if (cartItems.length === 0) {
            cartItemsContainer.innerHTML = '<div class="text-center py-4 text-muted">Cart is empty</div>';
            return;
        }
        
        cartItems.forEach((item, index) => {
            const cartItemElement = document.createElement('div');
            cartItemElement.className = 'cart-item';
            
            cartItemElement.innerHTML = `
                <div class="cart-item-info">
                    <div class="cart-item-name">${item.name}</div>
                    <div class="cart-item-price">$${item.price.toFixed(2)} each</div>
                </div>
                <div class="cart-item-actions">
                    <div class="quantity-control">
                        <button class="quantity-btn decrease-btn">-</button>
                        <input type="text" class="quantity-input" value="${item.quantity}" readonly>
                        <button class="quantity-btn increase-btn">+</button>
                    </div>
                    <button class="remove-item-btn">
                        <i class="fas fa-trash-alt"></i>
                    </button>
                </div>
            `;
            
            // Quantity control
            const decreaseBtn = cartItemElement.querySelector('.decrease-btn');
            const increaseBtn = cartItemElement.querySelector('.increase-btn');
            const removeBtn = cartItemElement.querySelector('.remove-item-btn');
            
            decreaseBtn.addEventListener('click', () => {
                if (item.quantity > 1) {
                    item.quantity -= 1;
                    renderCart();
                    updateTotals();
                }
            });
            
            increaseBtn.addEventListener('click', () => {
                item.quantity += 1;
                renderCart();
                updateTotals();
            });
            
            removeBtn.addEventListener('click', () => {
                cartItems.splice(index, 1);
                renderCart();
                updateTotals();
                showToast(`${item.name} removed from cart`, 'info');
            });
            
            cartItemsContainer.appendChild(cartItemElement);
        });
        
        // Update receipt preview
        receiptPreview.setItems(cartItems);
    }
    
    // Update totals function
    function updateTotals() {
        const subtotal = cartItems.reduce((sum, item) => sum + (item.price * item.quantity), 0);
        const tax = subtotal * 0.04; // 4% tax
        const total = subtotal + tax + tipAmount - loyaltyPointsRedeemed * 0.10; // $0.10 per point
        
        subtotalElement.textContent = `$${subtotal.toFixed(2)}`;
        taxElement.textContent = `$${tax.toFixed(2)}`;
        totalElement.textContent = `$${total.toFixed(2)}`;
        
        // Update split payment modal
        if (document.getElementById('split-payment-total')) {
            document.getElementById('split-payment-total').textContent = `$${total.toFixed(2)}`;
            document.getElementById('split-payment-remaining').textContent = `$${total.toFixed(2)}`;
        }
        
        // Update receipt preview tip
        receiptPreview.setTip(tipAmount);
        
        // Update receipt preview loyalty discount
        receiptPreview.setLoyaltyDiscount(loyaltyPointsRedeemed);
        
        // Update checkout buttons state
        checkoutBtn.disabled = cartItems.length === 0;
        splitPaymentBtn.disabled = cartItems.length === 0;
        addTipBtn.disabled = cartItems.length === 0;
    }
    
    // Clear cart
    clearCartBtn.addEventListener('click', () => {
        if (cartItems.length === 0) return;
        
        // Confirm clear
        if (confirm('Are you sure you want to clear the cart?')) {
            cartItems = [];
            renderCart();
            updateTotals();
            showToast('Cart cleared', 'info');
        }
    });
    
    // Client search
    clientSearchInput.addEventListener('input', debounce(function() {
        const query = this.value.trim();
        
        if (query.length < 2) {
            searchResults.style.display = 'none';
            return;
        }
        
        // Search clients
        fetch(`/api/clients/search?q=${encodeURIComponent(query)}`)
            .then(response => response.json())
            .then(data => {
                if (data.clients && data.clients.length > 0) {
                    renderSearchResults(data.clients);
                } else {
                    searchResults.innerHTML = '<div class="search-result-item">No clients found</div>';
                    searchResults.style.display = 'block';
                }
            })
            .catch(error => {
                console.error('Error searching clients:', error);
                searchResults.innerHTML = '<div class="search-result-item">Error searching clients</div>';
                searchResults.style.display = 'block';
            });
    }, 300));
    
    // Render search results
    function renderSearchResults(clients) {
        searchResults.innerHTML = '';
        
        clients.forEach(client => {
            const resultItem = document.createElement('div');
            resultItem.className = 'search-result-item';
            resultItem.innerHTML = `
                <div class="client-name">${client.first_name} ${client.last_name}</div>
                <div class="client-email">${client.email || ''}</div>
            `;
            
            resultItem.addEventListener('click', () => {
                selectClient(client);
                searchResults.style.display = 'none';
                clientSearchInput.value = '';
            });
            
            searchResults.appendChild(resultItem);
        });
        
        searchResults.style.display = 'block';
    }
    
    // Select client
    function selectClient(client) {
        selectedClient = client;
        
        const initials = `${client.first_name.charAt(0)}${client.last_name.charAt(0)}`;
        
        selectedClientContainer.querySelector('.client-avatar').textContent = initials;
        selectedClientContainer.querySelector('.client-name').textContent = `${client.first_name} ${client.last_name}`;
        selectedClientContainer.querySelector('.client-email').textContent = client.email || '';
        selectedClientContainer.querySelector('.client-loyalty span').textContent = `${client.loyalty_points || 0} points`;
        
        selectedClientContainer.style.display = 'flex';
        
        // Update receipt preview
        receiptPreview.setClient(client);
        
        showToast(`Client ${client.first_name} ${client.last_name} selected`, 'success');
    }
    
    // Clear selected client
    clearClientBtn.addEventListener('click', () => {
        selectedClient = null;
        selectedClientContainer.style.display = 'none';
        
        // Update receipt preview
        receiptPreview.setClient(null);
        
        showToast('Client cleared', 'info');
    });
    
    // Split payment functionality
    const addPaymentMethodBtn = document.getElementById('add-payment-method-btn');
    const processSpitPaymentBtn = document.getElementById('process-split-payment-btn');
    const splitPaymentMethodsContainer = document.getElementById('split-payment-methods');
    const paymentMethodTemplate = document.getElementById('payment-method-template');
    
    // Add payment method
    addPaymentMethodBtn.addEventListener('click', () => {
        const total = parseFloat(document.getElementById('total').textContent.replace('$', ''));
        const remaining = parseFloat(document.getElementById('split-payment-remaining').textContent.replace('$', ''));
        
        if (remaining <= 0) {
            showToast('Total amount has been covered', 'warning');
            return;
        }
        
        // Clone template
        const paymentMethod = paymentMethodTemplate.content.cloneNode(true);
        const amountInput = paymentMethod.querySelector('.payment-amount');
        
        // Set default amount to remaining
        amountInput.value = remaining.toFixed(2);
        amountInput.max = remaining;
        
        // Add event listeners
        const methodSelect = paymentMethod.querySelector('.payment-method-select');
        const paymentDetails = paymentMethod.querySelector('.payment-details');
        const removeBtn = paymentMethod.querySelector('.remove-payment-btn');
        
        methodSelect.addEventListener('change', () => {
            updatePaymentMethodFields(methodSelect, paymentDetails);
        });
        
        amountInput.addEventListener('input', () => {
            updateSplitPaymentProgress();
        });
        
        removeBtn.addEventListener('click', (e) => {
            e.target.closest('.payment-method').remove();
            updateSplitPaymentProgress();
        });
        
        // Initialize fields based on selected method
        updatePaymentMethodFields(methodSelect, paymentDetails);
        
        // Add to container
        splitPaymentMethodsContainer.appendChild(paymentMethod);
        
        // Update progress
        updateSplitPaymentProgress();
    });
    
    // Update payment method fields based on selected method
    function updatePaymentMethodFields(select, detailsContainer) {
        const method = select.value;
        detailsContainer.innerHTML = '';
        
        switch(method) {
            case 'credit':
                detailsContainer.innerHTML = `
                    <div class="form-group">
                        <label>Last 4 Digits</label>
                        <input type="text" class="form-control" maxlength="4" pattern="\\d*">
                    </div>
                `;
                break;
            case 'check':
                detailsContainer.innerHTML = `
                    <div class="form-group">
                        <label>Check #</label>
                        <input type="text" class="form-control">
                    </div>
                `;
                break;
            case 'gift_card':
                detailsContainer.innerHTML = `
                    <div class="form-group">
                        <label>Gift Card Code</label>
                        <input type="text" class="form-control" placeholder="Enter code">
                    </div>
                `;
                break;
            // cash doesn't need additional fields
        }
    }
    
    // Update split payment progress
    function updateSplitPaymentProgress() {
        const total = parseFloat(document.getElementById('split-payment-total').textContent.replace('$', ''));
        const methodElements = splitPaymentMethodsContainer.querySelectorAll('.payment-method');
        
        let covered = 0;
        methodElements.forEach(element => {
            const amountInput = element.querySelector('.payment-amount');
            covered += parseFloat(amountInput.value) || 0;
        });
        
        const remaining = Math.max(0, total - covered);
        const progressPercent = Math.min(100, (covered / total) * 100);
        
        document.getElementById('split-payment-remaining').textContent = `$${remaining.toFixed(2)}`;
        document.getElementById('split-payment-progress').style.width = `${progressPercent}%`;
        
        // Enable/disable process button
        processSpitPaymentBtn.disabled = remaining > 0.01; // Allow for small rounding errors
    }
    
    // Process split payment
    processSpitPaymentBtn.addEventListener('click', () => {
        const methodElements = splitPaymentMethodsContainer.querySelectorAll('.payment-method');
        const paymentMethods = [];
        
        methodElements.forEach(element => {
            const methodType = element.querySelector('.payment-method-select').value;
            const amount = parseFloat(element.querySelector('.payment-amount').value);
            
            let details = {};
            const detailsInput = element.querySelector('.payment-details input');
            if (detailsInput) {
                details.value = detailsInput.value;
            }
            
            paymentMethods.push({
                method: methodType,
                amount: amount,
                details: details
            });
        });
        
        // Process payment
        const paymentData = {
            client_id: selectedClient ? selectedClient.id : null,
            items: cartItems,
            organization: selectedOrg,
            tip_amount: tipAmount,
            loyalty_points_redeemed: loyaltyPointsRedeemed,
            payment_methods: paymentMethods
        };
        
        console.log('Processing split payment:', paymentData);
        
        fetch('/api/pos/process-split-payment', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify(paymentData)
        })
        .then(response => response.json())
        .then(data => {
            if (data.success) {
                showToast('Payment processed successfully!', 'success');
                
                // Clear cart
                cartItems = [];
                renderCart();
                updateTotals();
                
                // Reset tip and loyalty
                tipAmount = 0;
                loyaltyPointsRedeemed = 0;
                
                // Close modal
                const modal = bootstrap.Modal.getInstance(document.getElementById('split-payment-modal'));
                modal.hide();
                
                // Show receipt or confirmation
                if (data.receipt_url) {
                    window.open(data.receipt_url, '_blank');
                }
            } else {
                showToast(`Error: ${data.message}`, 'danger');
            }
        })
        .catch(error => {
            console.error('Payment error:', error);
            showToast('Payment processing error', 'danger');
        });
    });
    
    // Loyalty points redemption
    const redeemPointsBtn = document.getElementById('redeem-points-btn');
    
    if (redeemPointsBtn) {
        redeemPointsBtn.addEventListener('click', () => {
            if (!selectedClient) {
                showToast('Please select a client first', 'warning');
                return;
            }
            
            const availablePoints = selectedClient.loyalty_points || 0;
            
            if (availablePoints < 1) {
                showToast('Client has no loyalty points to redeem', 'warning');
                return;
            }
            
            // Open redemption modal
            const pointsToRedeem = prompt(`Enter points to redeem (Available: ${availablePoints}):`, "0");
            
            if (pointsToRedeem === null) return; // User cancelled
            
            const points = parseInt(pointsToRedeem);
            
            if (isNaN(points) || points < 0) {
                showToast('Invalid points amount', 'danger');
                return;
            }
            
            if (points > availablePoints) {
                showToast(`Client only has ${availablePoints} points available`, 'danger');
                return;
            }
            
            loyaltyPointsRedeemed = points;
            updateTotals();
            
            const discountAmount = points * 0.10; // $0.10 per point
            showToast(`Redeemed ${points} points for $${discountAmount.toFixed(2)} discount`, 'success');
        });
    }
    
    // Tipping functionality
    const tipModal = document.getElementById('tip-modal');
    const tipPercentButtons = document.querySelectorAll('.tip-percent-btn');
    const tipFixedButtons = document.querySelectorAll('.tip-fixed-btn');
    const customTipInput = document.getElementById('custom-tip-amount');
    const tipModalSubtotal = document.getElementById('tip-modal-subtotal');
    const tipModalAmount = document.getElementById('tip-modal-amount');
    const tipModalTotal = document.getElementById('tip-modal-total');
    const applyTipBtn = document.getElementById('apply-tip-btn');
    
    let currentTipAmount = 0;
    
    // Show current subtotal when opening tip modal
    if (tipModal) {
        tipModal.addEventListener('show.bs.modal', function() {
            const subtotal = parseFloat(subtotalElement?.textContent?.replace('$', '') || 0);
            if (tipModalSubtotal) {
                tipModalSubtotal.textContent = `$${subtotal.toFixed(2)}`;
            }
            
            // Set current tip amount
            currentTipAmount = tipAmount;
            if (tipModalAmount) {
                tipModalAmount.textContent = `$${currentTipAmount.toFixed(2)}`;
            }
            
            // Calculate new total
            const tax = parseFloat(taxElement?.textContent?.replace('$', '') || 0);
            const newTotal = subtotal + tax + currentTipAmount;
            if (tipModalTotal) {
                tipModalTotal.textContent = `$${newTotal.toFixed(2)}`;
            }
            
            // Reset buttons
            if (tipPercentButtons) {
                tipPercentButtons.forEach(btn => btn.classList.remove('active'));
            }
            if (tipFixedButtons) {
                tipFixedButtons.forEach(btn => btn.classList.remove('active'));
            }
            if (customTipInput) {
                customTipInput.value = '';
            }
        });
    }
    
    // Handle percentage tip buttons
    if (tipPercentButtons && tipPercentButtons.length > 0) {
        tipPercentButtons.forEach(btn => {
            btn.addEventListener('click', function() {
                const percent = parseFloat(this.dataset.percent);
                const subtotal = parseFloat(tipModalSubtotal?.textContent?.replace('$', '') || 0);
                
                if (tipPercentButtons) tipPercentButtons.forEach(b => b.classList.remove('active'));
                if (tipFixedButtons) tipFixedButtons.forEach(b => b.classList.remove('active'));
                this.classList.add('active');
                if (customTipInput) customTipInput.value = '';
                
                // Calculate tip
                currentTipAmount = (subtotal * percent / 100);
                if (tipModalAmount) {
                    tipModalAmount.textContent = `$${currentTipAmount.toFixed(2)}`;
                }
                
                // Update total
                const tax = parseFloat(taxElement?.textContent?.replace('$', '') || 0);
                const newTotal = subtotal + tax + currentTipAmount;
                if (tipModalTotal) {
                    tipModalTotal.textContent = `$${newTotal.toFixed(2)}`;
                }
            });
        });
    }
    
    // Handle fixed amount tip buttons
    if (tipFixedButtons && tipFixedButtons.length > 0) {
        tipFixedButtons.forEach(btn => {
            btn.addEventListener('click', function() {
                const amount = parseFloat(this.dataset.amount);
                const subtotal = parseFloat(tipModalSubtotal?.textContent?.replace('$', '') || 0);
                
                if (tipPercentButtons) tipPercentButtons.forEach(b => b.classList.remove('active'));
                if (tipFixedButtons) tipFixedButtons.forEach(b => b.classList.remove('active'));
                this.classList.add('active');
                if (customTipInput) customTipInput.value = '';
                
                // Set tip
                currentTipAmount = amount;
                if (tipModalAmount) {
                    tipModalAmount.textContent = `$${currentTipAmount.toFixed(2)}`;
                }
                
                // Update total
                const tax = parseFloat(taxElement?.textContent?.replace('$', '') || 0);
                const newTotal = subtotal + tax + currentTipAmount;
                if (tipModalTotal) {
                    tipModalTotal.textContent = `$${newTotal.toFixed(2)}`;
                }
            });
        });
    }
    
    // Handle custom tip amount
    if (customTipInput) {
        customTipInput.addEventListener('input', function() {
            if (this.value === '') return;
            
            // Remove active state from all buttons
            if (tipPercentButtons) tipPercentButtons.forEach(btn => btn.classList.remove('active'));
            if (tipFixedButtons) tipFixedButtons.forEach(btn => btn.classList.remove('active'));
            
            const amount = parseFloat(this.value);
            if (isNaN(amount)) return;
            
            const subtotal = parseFloat(tipModalSubtotal?.textContent?.replace('$', '') || 0);
            
            // Set tip
            currentTipAmount = amount;
            if (tipModalAmount) {
                tipModalAmount.textContent = `$${currentTipAmount.toFixed(2)}`;
            }
            
            // Update total
            const tax = parseFloat(taxElement?.textContent?.replace('$', '') || 0);
            const newTotal = subtotal + tax + currentTipAmount;
            if (tipModalTotal) {
                tipModalTotal.textContent = `$${newTotal.toFixed(2)}`;
            }
        });
    }
    
    // Apply tip button
    if (applyTipBtn) {
        applyTipBtn.addEventListener('click', function() {
            tipAmount = currentTipAmount;
            
            // Update UI
            if (tipAmountElement) {
                tipAmountElement.textContent = `$${tipAmount.toFixed(2)}`;
            }
            
            // Show tip section if applicable
            const tipSection = document.getElementById('tip-section');
            if (tipSection) {
                tipSection.style.display = tipAmount > 0 ? 'flex' : 'none';
            }
            
            updateTotals();
            
            // Close modal
            const bsModal = bootstrap.Modal.getInstance(tipModal);
            if (bsModal) bsModal.hide();
            
            // Show toast
            showToast(`Tip added: $${tipAmount.toFixed(2)}`, 'success');
        });
    }
    
    // Add reset tip button
    const resetTipBtn = document.getElementById('reset-tip-btn');
    if (resetTipBtn) {
        resetTipBtn.addEventListener('click', function() {
            tipAmount = 0;
            currentTipAmount = 0;
            
            // Update UI elements
            if (tipAmountElement) {
                tipAmountElement.textContent = `$${tipAmount.toFixed(2)}`;
            }
            
            const tipSection = document.getElementById('tip-section');
            if (tipSection) {
                tipSection.style.display = tipAmount > 0 ? 'flex' : 'none';
            }
            
            updateTotals();
            
            // Close modal if open
            const bsModal = bootstrap.Modal.getInstance(tipModal);
            if (bsModal) bsModal.hide();
            
            // Show toast
            showToast('Tip removed', 'info');
        });
    }
    
    // Digital receipt options
    const receiptOptionBtns = document.querySelectorAll('.receipt-option-btn');
    
    receiptOptionBtns.forEach(btn => {
        btn.addEventListener('click', () => {
            receiptOptionBtns.forEach(b => b.classList.remove('active'));
            btn.classList.add('active');
        });
    });
    
    // Toast notification function
    function showToast(message, type = 'info') {
        const toastContainer = document.querySelector('.toast-container') || createToastContainer();
        
        const toast = document.createElement('div');
        toast.className = `toast align-items-center text-white bg-${type} border-0`;
        toast.setAttribute('role', 'alert');
        toast.setAttribute('aria-live', 'assertive');
        toast.setAttribute('aria-atomic', 'true');
        
        toast.innerHTML = `
            <div class="d-flex">
                <div class="toast-body">
                    ${message}
                </div>
                <button type="button" class="btn-close btn-close-white me-2 m-auto" data-bs-dismiss="toast" aria-label="Close"></button>
            </div>
        `;
        
        toastContainer.appendChild(toast);
        
        const bsToast = new bootstrap.Toast(toast, {
            autohide: true,
            delay: 3000
        });
        
        bsToast.show();
        
        // Remove toast after it's hidden
        toast.addEventListener('hidden.bs.toast', () => {
            toast.remove();
        });
    }
    
    // Create toast container if it doesn't exist
    function createToastContainer() {
        const container = document.createElement('div');
        container.className = 'toast-container position-fixed top-0 end-0 p-3';
        document.body.appendChild(container);
        return container;
    }
    
    // Debounce function for search input
    function debounce(func, wait) {
        let timeout;
        return function executedFunction(...args) {
            const later = () => {
                clearTimeout(timeout);
                func.apply(this, args);
            };
            clearTimeout(timeout);
            timeout = setTimeout(later, wait);
        };
    }
    
    // Initialize first payment method in split payment modal
    document.getElementById('split-payment-modal').addEventListener('show.bs.modal', () => {
        // Clear previous payment methods
        splitPaymentMethodsContainer.innerHTML = '';
        
        // Add the first payment method
        addPaymentMethodBtn.click();
    });
    
    // Initialize the receipt preview with current organization
    receiptPreview.setOrganization(selectedOrg);
    
    // Initialize favorites
    loadFavorites();
    
    // Initial cart render
    renderCart();
    updateTotals();
});