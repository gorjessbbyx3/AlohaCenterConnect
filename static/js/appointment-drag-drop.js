/**
 * Appointment Drag and Drop Functionality
 * 
 * This script provides drag and drop capabilities for appointments in the booking calendar,
 * allowing appointments to be moved between time slots and rooms.
 */

document.addEventListener('DOMContentLoaded', function() {
    let draggedAppointment = null;
    let originalPosition = null;
    let moveMode = false;
    
    // Enable move mode when clicking the move button in context menu
    document.querySelector('.move-appointment')?.addEventListener('click', function(e) {
        e.preventDefault();
        moveMode = true;
        
        // Close the context menu
        document.querySelector('.appointment-context-menu').style.display = 'none';
        
        // Add a message to indicate move mode is active
        const moveIndicator = document.createElement('div');
        moveIndicator.id = 'move-indicator';
        moveIndicator.className = 'alert alert-info position-fixed top-0 start-50 translate-middle-x mt-3 py-2 px-3';
        moveIndicator.innerHTML = '<i class="fas fa-arrows-alt me-2"></i>Move mode active: Click on an appointment and drag it to a new time slot';
        document.body.appendChild(moveIndicator);
        
        // Add draggable class to all appointments
        document.querySelectorAll('.appointment-card').forEach(card => {
            card.classList.add('draggable');
        });
    });
    
    // Handle drag start
    document.addEventListener('mousedown', function(e) {
        // Only allow dragging in move mode or if the appointment has the draggable class
        if (!moveMode && !e.target.closest('.draggable')) return;
        
        const appointmentCard = e.target.closest('.appointment-card');
        if (!appointmentCard) return;
        
        // Store the original element and its position
        draggedAppointment = appointmentCard;
        originalPosition = {
            parent: appointmentCard.parentNode,
            nextSibling: appointmentCard.nextSibling
        };
        
        // Create a visual clone for dragging
        const clone = appointmentCard.cloneNode(true);
        clone.id = 'dragging-clone';
        clone.style.position = 'absolute';
        clone.style.zIndex = '1000';
        clone.style.width = appointmentCard.offsetWidth + 'px';
        clone.style.opacity = '0.8';
        clone.style.pointerEvents = 'none';
        document.body.appendChild(clone);
        
        // Add dragging class to original element
        appointmentCard.classList.add('dragging');
        
        // Set initial position for the clone
        updateDragPosition(e, clone);
        
        // Prevent default behavior
        e.preventDefault();
    });
    
    // Handle dragging
    document.addEventListener('mousemove', function(e) {
        if (!draggedAppointment) return;
        
        const clone = document.getElementById('dragging-clone');
        if (clone) {
            updateDragPosition(e, clone);
        }
        
        // Highlight potential drop targets
        const timeSlot = getTimeSlotFromPosition(e.clientX, e.clientY);
        if (timeSlot) {
            // Remove highlight from all time slots
            document.querySelectorAll('.time-slot').forEach(slot => {
                slot.classList.remove('drag-over');
            });
            
            // Add highlight to the current time slot
            timeSlot.classList.add('drag-over');
        }
        
        e.preventDefault();
    });
    
    // Handle drop
    document.addEventListener('mouseup', function(e) {
        if (!draggedAppointment) return;
        
        // Remove the clone
        const clone = document.getElementById('dragging-clone');
        if (clone) {
            document.body.removeChild(clone);
        }
        
        // Find the drop target
        const timeSlot = getTimeSlotFromPosition(e.clientX, e.clientY);
        
        if (timeSlot) {
            // Get time and room information
            const time = timeSlot.getAttribute('data-time');
            const roomId = timeSlot.closest('.room-column').getAttribute('data-room-id');
            const appointmentId = draggedAppointment.getAttribute('data-appointment-id');
            
            // Make an AJAX call to update the appointment
            moveAppointment(appointmentId, roomId, time)
                .then(response => {
                    if (response.success) {
                        // Move was successful, leave the appointment in the new position
                        timeSlot.appendChild(draggedAppointment);
                        showToast('Appointment moved successfully', 'success');
                    } else {
                        // Move failed, return to original position
                        returnToOriginalPosition();
                        showToast(response.message || 'Failed to move appointment', 'danger');
                    }
                })
                .catch(error => {
                    console.error('Error moving appointment:', error);
                    returnToOriginalPosition();
                    showToast('Error moving appointment', 'danger');
                })
                .finally(() => {
                    // Clean up
                    draggedAppointment.classList.remove('dragging');
                    draggedAppointment = null;
                    originalPosition = null;
                    
                    // Remove highlights
                    document.querySelectorAll('.time-slot').forEach(slot => {
                        slot.classList.remove('drag-over');
                    });
                });
        } else {
            // No valid drop target, return to original position
            returnToOriginalPosition();
        }
        
        // Exit move mode if active
        if (moveMode) {
            exitMoveMode();
        }
    });
    
    // Handle escape key to cancel drag
    document.addEventListener('keydown', function(e) {
        if (e.key === 'Escape') {
            if (draggedAppointment) {
                // Remove the clone
                const clone = document.getElementById('dragging-clone');
                if (clone) {
                    document.body.removeChild(clone);
                }
                
                // Return to original position
                returnToOriginalPosition();
                
                // Clean up
                draggedAppointment.classList.remove('dragging');
                draggedAppointment = null;
                originalPosition = null;
                
                // Remove highlights
                document.querySelectorAll('.time-slot').forEach(slot => {
                    slot.classList.remove('drag-over');
                });
            }
            
            // Exit move mode if active
            if (moveMode) {
                exitMoveMode();
            }
        }
    });
    
    // Helper function to update the position of the dragged clone
    function updateDragPosition(e, element) {
        element.style.left = (e.clientX - element.offsetWidth / 2) + 'px';
        element.style.top = (e.clientY - element.offsetHeight / 2) + 'px';
    }
    
    // Helper function to get the time slot element at the given position
    function getTimeSlotFromPosition(x, y) {
        const elements = document.elementsFromPoint(x, y);
        return elements.find(el => el.classList.contains('time-slot'));
    }
    
    // Helper function to return the dragged appointment to its original position
    function returnToOriginalPosition() {
        if (originalPosition && draggedAppointment) {
            originalPosition.parent.insertBefore(draggedAppointment, originalPosition.nextSibling);
            draggedAppointment.classList.remove('dragging');
        }
    }
    
    // Helper function to exit move mode
    function exitMoveMode() {
        moveMode = false;
        
        // Remove the move indicator
        const moveIndicator = document.getElementById('move-indicator');
        if (moveIndicator) {
            document.body.removeChild(moveIndicator);
        }
        
        // Remove draggable class from all appointments
        document.querySelectorAll('.appointment-card').forEach(card => {
            card.classList.remove('draggable');
        });
    }
    
    // Function to move an appointment via AJAX
    async function moveAppointment(appointmentId, roomId, time) {
        try {
            const response = await fetch('/api/appointments/move', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({
                    appointment_id: appointmentId,
                    room_id: roomId,
                    start_time: time
                })
            });
            
            return await response.json();
        } catch (error) {
            console.error('Error moving appointment:', error);
            return { success: false, message: 'Network error' };
        }
    }
    
    // Helper function to show toast messages
    function showToast(message, type = 'info') {
        const toast = document.createElement('div');
        toast.className = `toast position-fixed bottom-0 end-0 m-3 bg-${type}`;
        toast.setAttribute('role', 'alert');
        toast.setAttribute('aria-live', 'assertive');
        toast.setAttribute('aria-atomic', 'true');
        
        toast.innerHTML = `
            <div class="toast-header">
                <strong class="me-auto">Appointment Calendar</strong>
                <button type="button" class="btn-close" data-bs-dismiss="toast" aria-label="Close"></button>
            </div>
            <div class="toast-body text-white">
                ${message}
            </div>
        `;
        
        document.body.appendChild(toast);
        
        // Initialize the Bootstrap toast
        const bsToast = new bootstrap.Toast(toast, { delay: 3000 });
        bsToast.show();
        
        // Remove the toast element after it's hidden
        toast.addEventListener('hidden.bs.toast', function() {
            document.body.removeChild(toast);
        });
    }
});