/**
 * Appointment Selection Module
 * 
 * This script provides functionality to select appointments in the calendar view
 * and perform actions on them.
 */

document.addEventListener('DOMContentLoaded', function() {
    // Variables
    let selectionMode = false;
    let selectedAppointments = [];
    
    // Handle select appointment button click
    document.getElementById('select-appointment-btn')?.addEventListener('click', function() {
        toggleSelectionMode();
    });
    
    // Toggle selection mode
    function toggleSelectionMode() {
        selectionMode = !selectionMode;
        
        if (selectionMode) {
            // Enter selection mode
            document.body.classList.add('selection-mode');
            
            // Add a message to indicate selection mode is active
            const selectionIndicator = document.createElement('div');
            selectionIndicator.id = 'selection-indicator';
            selectionIndicator.className = 'alert alert-info position-fixed top-0 start-50 translate-middle-x mt-3 py-2 px-3';
            selectionIndicator.innerHTML = '<i class="fas fa-hand-pointer me-2"></i>Selection mode active: Click on appointments to select them';
            document.body.appendChild(selectionIndicator);
            
            // Add selectable class to all appointments
            document.querySelectorAll('.appointment-card').forEach(card => {
                card.classList.add('selectable');
            });
            
            // Change the select button appearance
            const selectBtn = document.getElementById('select-appointment-btn');
            if (selectBtn) {
                selectBtn.classList.add('active');
                selectBtn.querySelector('i').classList.remove('fa-hand-pointer');
                selectBtn.querySelector('i').classList.add('fa-times');
                selectBtn.querySelector('span').textContent = 'Cancel';
            }
            
            // Add action buttons panel
            addSelectionActionPanel();
        } else {
            // Exit selection mode
            exitSelectionMode();
        }
    }
    
    // Exit selection mode
    function exitSelectionMode() {
        selectionMode = false;
        document.body.classList.remove('selection-mode');
        
        // Remove the selection indicator
        const selectionIndicator = document.getElementById('selection-indicator');
        if (selectionIndicator) {
            document.body.removeChild(selectionIndicator);
        }
        
        // Remove the action panel
        const actionPanel = document.getElementById('selection-action-panel');
        if (actionPanel) {
            document.body.removeChild(actionPanel);
        }
        
        // Remove selectable class from all appointments
        document.querySelectorAll('.appointment-card').forEach(card => {
            card.classList.remove('selectable');
            card.classList.remove('selected');
        });
        
        // Reset the select button appearance
        const selectBtn = document.getElementById('select-appointment-btn');
        if (selectBtn) {
            selectBtn.classList.remove('active');
            selectBtn.querySelector('i').classList.remove('fa-times');
            selectBtn.querySelector('i').classList.add('fa-hand-pointer');
            selectBtn.querySelector('span').textContent = 'Select';
        }
        
        // Clear selected appointments
        selectedAppointments = [];
    }
    
    // Add selection action panel
    function addSelectionActionPanel() {
        const actionPanel = document.createElement('div');
        actionPanel.id = 'selection-action-panel';
        actionPanel.className = 'position-fixed bottom-0 start-50 translate-middle-x mb-3 py-2 px-3 bg-white shadow rounded';
        actionPanel.innerHTML = `
            <div class="d-flex align-items-center">
                <span class="me-3" id="selection-count">0 selected</span>
                <button class="btn btn-sm btn-outline-primary me-2" id="bulk-checkin">
                    <i class="fas fa-sign-in-alt me-1"></i>Check In
                </button>
                <button class="btn btn-sm btn-outline-success me-2" id="bulk-checkout">
                    <i class="fas fa-sign-out-alt me-1"></i>Check Out
                </button>
                <button class="btn btn-sm btn-outline-info me-2" id="bulk-pos">
                    <i class="fas fa-cash-register me-1"></i>Add to POS
                </button>
                <button class="btn btn-sm btn-outline-danger" id="bulk-cancel">
                    <i class="fas fa-calendar-times me-1"></i>Cancel
                </button>
            </div>
        `;
        document.body.appendChild(actionPanel);
        
        // Add event listeners to the action buttons
        document.getElementById('bulk-checkin')?.addEventListener('click', function() {
            bulkCheckIn();
        });
        
        document.getElementById('bulk-checkout')?.addEventListener('click', function() {
            bulkCheckOut();
        });
        
        document.getElementById('bulk-pos')?.addEventListener('click', function() {
            bulkAddToPOS();
        });
        
        document.getElementById('bulk-cancel')?.addEventListener('click', function() {
            bulkCancel();
        });
    }
    
    // Handle appointment selection
    document.addEventListener('click', function(e) {
        if (!selectionMode) return;
        
        const appointmentCard = e.target.closest('.appointment-card');
        if (!appointmentCard) return;
        
        // Toggle selection
        if (appointmentCard.classList.contains('selected')) {
            appointmentCard.classList.remove('selected');
            
            // Remove from selection array
            const appointmentId = appointmentCard.getAttribute('data-appointment-id');
            selectedAppointments = selectedAppointments.filter(id => id !== appointmentId);
        } else {
            appointmentCard.classList.add('selected');
            
            // Add to selection array
            const appointmentId = appointmentCard.getAttribute('data-appointment-id');
            selectedAppointments.push(appointmentId);
        }
        
        // Update selection count
        document.getElementById('selection-count').textContent = selectedAppointments.length + ' selected';
        
        // Prevent default click behavior in selection mode
        e.preventDefault();
        e.stopPropagation();
    });
    
    // Bulk actions
    function bulkCheckIn() {
        if (selectedAppointments.length === 0) {
            showToast('No appointments selected', 'warning');
            return;
        }
        
        if (confirm(`Check in ${selectedAppointments.length} appointment(s)?`)) {
            // Perform check-in for each appointment
            selectedAppointments.forEach(appointmentId => {
                checkInAppointment(appointmentId);
            });
            
            showToast(`${selectedAppointments.length} appointment(s) checked in`, 'success');
            exitSelectionMode();
        }
    }
    
    function bulkCheckOut() {
        if (selectedAppointments.length === 0) {
            showToast('No appointments selected', 'warning');
            return;
        }
        
        if (confirm(`Check out ${selectedAppointments.length} appointment(s)?`)) {
            // Perform check-out for each appointment
            selectedAppointments.forEach(appointmentId => {
                checkOutAppointment(appointmentId);
            });
            
            showToast(`${selectedAppointments.length} appointment(s) checked out`, 'success');
            exitSelectionMode();
        }
    }
    
    function bulkAddToPOS() {
        if (selectedAppointments.length === 0) {
            showToast('No appointments selected', 'warning');
            return;
        }
        
        if (confirm(`Add ${selectedAppointments.length} appointment(s) to POS?`)) {
            // Create a form to submit multiple appointment IDs
            const form = document.createElement('form');
            form.method = 'POST';
            form.action = '/pos/add-appointments';
            
            // Add each appointment ID as a hidden field
            selectedAppointments.forEach(appointmentId => {
                const input = document.createElement('input');
                input.type = 'hidden';
                input.name = 'appointment_ids[]';
                input.value = appointmentId;
                form.appendChild(input);
            });
            
            // Add CSRF token if needed
            const csrfToken = document.querySelector('meta[name="csrf-token"]')?.getAttribute('content');
            if (csrfToken) {
                const csrfInput = document.createElement('input');
                csrfInput.type = 'hidden';
                csrfInput.name = 'csrf_token';
                csrfInput.value = csrfToken;
                form.appendChild(csrfInput);
            }
            
            // Submit the form
            document.body.appendChild(form);
            form.submit();
        }
    }
    
    function bulkCancel() {
        if (selectedAppointments.length === 0) {
            showToast('No appointments selected', 'warning');
            return;
        }
        
        if (confirm(`Cancel ${selectedAppointments.length} appointment(s)? This cannot be undone.`)) {
            // Perform cancellation for each appointment
            selectedAppointments.forEach(appointmentId => {
                cancelAppointment(appointmentId);
            });
            
            showToast(`${selectedAppointments.length} appointment(s) cancelled`, 'success');
            exitSelectionMode();
        }
    }
    
    // Utility functions
    function showToast(message, type = 'info') {
        const toast = document.createElement('div');
        toast.className = `toast bg-${type} text-white`;
        toast.setAttribute('role', 'alert');
        toast.setAttribute('aria-live', 'assertive');
        toast.setAttribute('aria-atomic', 'true');
        toast.innerHTML = `
            <div class="toast-body">
                ${message}
            </div>
        `;
        
        const toastContainer = document.querySelector('.toast-container');
        if (toastContainer) {
            toastContainer.appendChild(toast);
        } else {
            const container = document.createElement('div');
            container.className = 'toast-container position-fixed top-0 end-0 p-3';
            container.appendChild(toast);
            document.body.appendChild(container);
        }
        
        const bsToast = new bootstrap.Toast(toast);
        bsToast.show();
        
        // Remove after it's hidden
        toast.addEventListener('hidden.bs.toast', function() {
            toast.remove();
        });
    }
});