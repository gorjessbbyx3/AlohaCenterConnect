/**
 * Receipt Preview Generator
 * Generates a visual preview of the receipt during checkout
 */

class ReceiptPreview {
    constructor(containerId) {
        this.container = document.getElementById(containerId);
        this.items = [];
        this.client = null;
        this.subtotal = 0;
        this.tax = 0;
        this.tip = 0;
        this.discount = 0;
        this.loyaltyPointsEarned = 0;
        this.loyaltyPointsRedeemed = 0;
        this.organization = 'nonprofit';
    }

    setClient(client) {
        this.client = client;
        this.render();
        return this;
    }

    setItems(items) {
        this.items = items;
        this.calculateTotals();
        this.render();
        return this;
    }

    setOrganization(org) {
        this.organization = org;
        this.render();
        return this;
    }

    setTip(amount) {
        this.tip = parseFloat(amount) || 0;
        this.calculateTotals();
        this.render();
        return this;
    }

    setLoyaltyDiscount(points) {
        this.loyaltyPointsRedeemed = parseInt(points) || 0;
        this.discount = this.loyaltyPointsRedeemed * 0.10; // $0.10 per point
        this.calculateTotals();
        this.render();
        return this;
    }

    calculateTotals() {
        // Calculate subtotal
        this.subtotal = this.items.reduce((sum, item) => sum + (item.price * item.quantity), 0);

        // Calculate tax (4%)
        this.tax = this.subtotal * 0.04;

        // Calculate loyalty points earned (1 point per dollar)
        this.loyaltyPointsEarned = Math.floor(this.subtotal);

        // Calculate total
        this.total = this.subtotal + this.tax + this.tip - this.discount;

        return this;
    }

    formatCurrency(amount) {
        return '$' + amount.toFixed(2);
    }

    generateLogo() {
        const orgName = this.organization === 'nonprofit' ? 'Aloha Healing Center' : 'Aloha Center LLC';
        return `
            <div class="receipt-logo">
                <div class="receipt-logo-icon">
                    <i class="fas ${this.organization === 'nonprofit' ? 'fa-heart' : 'fa-building'}"></i>
                </div>
                <div class="receipt-logo-text">
                    <h2>${orgName}</h2>
                    <p>123 Healing Path, Honolulu, HI 96814</p>
                </div>
            </div>
        `;
    }

    render() {
        if (!this.container) return;

        const now = new Date();
        const dateFormatted = now.toLocaleDateString('en-US', { 
            weekday: 'long', 
            year: 'numeric', 
            month: 'long', 
            day: 'numeric' 
        });
        const timeFormatted = now.toLocaleTimeString('en-US', { 
            hour: '2-digit', 
            minute: '2-digit' 
        });

        let html = `
            <div class="receipt-preview">
                ${this.generateLogo()}
                
                <div class="receipt-header">
                    <div class="receipt-title">Receipt</div>
                    <div class="receipt-date">${dateFormatted} at ${timeFormatted}</div>
                </div>
        `;

        // Client section
        if (this.client) {
            html += `
                <div class="receipt-client">
                    <div class="receipt-section-title">CLIENT</div>
                    <div class="receipt-client-name">${this.client.first_name} ${this.client.last_name}</div>
                    <div class="receipt-client-email">${this.client.email || ''}</div>
                </div>
            `;
        }

        // Items section
        html += `
            <div class="receipt-items">
                <div class="receipt-section-title">ITEMS</div>
                <table class="receipt-items-table">
                    <thead>
                        <tr>
                            <th class="item-name">Item</th>
                            <th class="item-qty">Qty</th>
                            <th class="item-price">Price</th>
                            <th class="item-total">Total</th>
                        </tr>
                    </thead>
                    <tbody>
        `;

        // Add each item
        this.items.forEach(item => {
            const itemTotal = item.price * item.quantity;
            html += `
                <tr>
                    <td class="item-name">${item.name}</td>
                    <td class="item-qty">${item.quantity}</td>
                    <td class="item-price">${this.formatCurrency(item.price)}</td>
                    <td class="item-total">${this.formatCurrency(itemTotal)}</td>
                </tr>
            `;
        });

        html += `
                    </tbody>
                </table>
            </div>
        `;

        // Totals section
        html += `
            <div class="receipt-totals">
                <div class="totals-row">
                    <div class="totals-label">Subtotal</div>
                    <div class="totals-value">${this.formatCurrency(this.subtotal)}</div>
                </div>
                <div class="totals-row">
                    <div class="totals-label">Tax (4%)</div>
                    <div class="totals-value">${this.formatCurrency(this.tax)}</div>
                </div>
        `;

        // Add tip if applicable
        if (this.tip > 0) {
            html += `
                <div class="totals-row">
                    <div class="totals-label">Tip</div>
                    <div class="totals-value">${this.formatCurrency(this.tip)}</div>
                </div>
            `;
        }

        // Add loyalty discount if applicable
        if (this.discount > 0) {
            html += `
                <div class="totals-row discount-row">
                    <div class="totals-label">Loyalty Discount (${this.loyaltyPointsRedeemed} points)</div>
                    <div class="totals-value">-${this.formatCurrency(this.discount)}</div>
                </div>
            `;
        }

        // Add loyalty points earned
        if (this.loyaltyPointsEarned > 0) {
            html += `
                <div class="totals-row loyalty-row">
                    <div class="totals-label">Loyalty Points Earned</div>
                    <div class="totals-value">${this.loyaltyPointsEarned} points</div>
                </div>
            `;
        }

        // Add total
        html += `
                <div class="totals-row total-row">
                    <div class="totals-label">Total</div>
                    <div class="totals-value">${this.formatCurrency(this.total)}</div>
                </div>
            </div>
        `;

        // Add footer
        html += `
            <div class="receipt-footer">
                <p>Thank you for visiting Aloha Light Center!</p>
                <p>For appointments and inquiries: (808) 555-1234</p>
                <p class="receipt-id">Transaction #: ${Math.floor(Math.random() * 10000).toString().padStart(4, '0')}</p>
            </div>
        </div>
        `;

        this.container.innerHTML = html;
    }
}

// Export for use in other modules
window.ReceiptPreview = ReceiptPreview;