/**
 * Dashboard Animations and Micro-Interactions
 * Enhances the dashboard with beautiful animations and interactive elements
 */

document.addEventListener('DOMContentLoaded', function() {
    console.log('Dashboard animations initialized');
    
    // Apply initial animations to dashboard elements
    initializeAnimations();
    
    // Initialize interactive elements
    initializeInteractiveElements();
    
    // Initialize animated counter
    initializeCounters();
    
    // Initialize revenue goal progress bar
    initializeRevenueGoal();
    
    // Initialize live data indicators
    initializeLiveIndicators();
    
    // Initialize tile hover effects
    initializeTileEffects();
    
    // Setup sticky note
    initializeStickyNote();
});

/**
 * Initialize all animations on page load
 */
function initializeAnimations() {
    // Welcome section animation
    const welcome = document.querySelector('.dashboard-welcome');
    if (welcome) {
        welcome.classList.add('animated', 'fade-in');
    }
    
    // Add slide-in animations to metric tiles with delays
    const metricTiles = document.querySelectorAll('.dashboard-metrics .dashboard-tile');
    metricTiles.forEach((tile, index) => {
        tile.classList.add('animated', 'slide-in-up');
        tile.style.animationDelay = `${index * 0.1}s`;
    });
    
    // Add fade-in animations to dashboard tiles with delays
    const dashboardTiles = document.querySelectorAll('.dashboard-tiles .dashboard-tile');
    dashboardTiles.forEach((tile, index) => {
        tile.classList.add('animated', 'fade-in');
        tile.style.animationDelay = `${0.3 + (index * 0.1)}s`;
    });
    
    // Animate quick actions
    const quickActions = document.querySelectorAll('.quick-actions .btn');
    quickActions.forEach((btn, index) => {
        btn.classList.add('animated', 'slide-in-right');
        btn.style.animationDelay = `${0.5 + (index * 0.1)}s`;
    });
}

/**
 * Initialize counters for numeric values
 */
function initializeCounters() {
    const counters = document.querySelectorAll('.dashboard-tile-value');
    
    counters.forEach(counter => {
        const target = parseFloat(counter.innerText.replace(/[^\d.-]/g, ''));
        const prefix = counter.innerText.match(/^\D+/) || '';
        const suffix = counter.innerText.match(/\D+$/) || '';
        const isDecimal = counter.innerText.includes('.');
        const decimal = isDecimal ? counter.innerText.split('.')[1].length : 0;
        
        // Reset counter
        counter.innerText = prefix + '0' + (isDecimal ? '.0' : '') + suffix;
        
        // Animate counter
        let startTimestamp = null;
        const duration = 1500; // ms
        
        function step(timestamp) {
            if (!startTimestamp) startTimestamp = timestamp;
            
            const progress = Math.min((timestamp - startTimestamp) / duration, 1);
            const value = progress * target;
            
            counter.innerText = prefix + (isDecimal ? value.toFixed(decimal) : Math.floor(value)) + suffix;
            
            if (progress < 1) {
                window.requestAnimationFrame(step);
            }
        }
        
        window.requestAnimationFrame(step);
    });
}

/**
 * Initialize revenue goal progress bar
 */
function initializeRevenueGoal() {
    const revenuePercentage = document.querySelector('.dashboard-tile.teal .dashboard-tile-value');
    if (!revenuePercentage) return;
    
    const percentage = parseFloat(revenuePercentage.innerText);
    
    // Create progress bar
    const progressBar = document.createElement('div');
    progressBar.className = 'revenue-goal-progress';
    
    const progressBarInner = document.createElement('div');
    progressBarInner.className = 'revenue-goal-bar';
    progressBar.appendChild(progressBarInner);
    
    // Add progress bar after the percentage display
    revenuePercentage.parentNode.appendChild(progressBar);
    
    // Animate progress bar
    setTimeout(() => {
        progressBarInner.style.width = `${percentage}%`;
    }, 500);
}

/**
 * Initialize interactive elements
 */
function initializeInteractiveElements() {
    // Add live indicators
    const appointmentTile = document.querySelector('.dashboard-tiles .dashboard-tile:nth-child(2) .dashboard-tile-title');
    if (appointmentTile) {
        const liveIndicator = document.createElement('span');
        liveIndicator.className = 'live-indicator';
        appointmentTile.prepend(liveIndicator);
    }
    
    // Add room status indicators
    const roomItems = document.querySelectorAll('.room-item');
    roomItems.forEach(room => {
        const status = room.querySelector('.room-status');
        if (status) {
            const indicator = document.createElement('span');
            indicator.className = 'room-status-indicator';
            status.prepend(indicator);
        }
    });
    
    // Add hover effects to quick action buttons
    const actionButtons = document.querySelectorAll('.quick-actions .btn');
    actionButtons.forEach(btn => {
        btn.addEventListener('mouseenter', function() {
            this.classList.add('pulse');
        });
        
        btn.addEventListener('mouseleave', function() {
            this.classList.remove('pulse');
        });
    });
    
    // Add financial card hover effect
    const financialCards = document.querySelectorAll('.financial-summary .card');
    financialCards.forEach(card => {
        card.addEventListener('mouseenter', function() {
            this.classList.add('float');
        });
        
        card.addEventListener('mouseleave', function() {
            this.classList.remove('float');
        });
    });
}

/**
 * Initialize live data indicators with pulse effects
 */
function initializeLiveIndicators() {
    // Add pulse animation to notification badge
    const notificationBadge = document.querySelector('.notification-badge');
    if (notificationBadge && notificationBadge.innerText !== '0') {
        notificationBadge.classList.add('pulse');
    }
    
    // Add live updating time to dashboard
    const welcomeSubtext = document.querySelector('.welcome-subtext');
    if (welcomeSubtext) {
        setInterval(() => {
            const now = new Date();
            const formattedTime = now.toLocaleDateString('en-US', {
                weekday: 'long',
                year: 'numeric',
                month: 'long',
                day: 'numeric',
                hour: '2-digit',
                minute: '2-digit',
                second: '2-digit'
            });
            welcomeSubtext.innerText = formattedTime;
            welcomeSubtext.classList.add('pulse');
            
            setTimeout(() => {
                welcomeSubtext.classList.remove('pulse');
            }, 1000);
        }, 60000); // Update every minute
    }
}

/**
 * Initialize tile hover effects
 */
function initializeTileEffects() {
    // Add hover animations to the dashboard tiles
    const allTiles = document.querySelectorAll('.dashboard-tile');
    
    allTiles.forEach(tile => {
        // When mouse enters the tile
        tile.addEventListener('mouseenter', function(e) {
            // Highlight the tile header icon
            const icon = this.querySelector('.dashboard-tile-icon');
            if (icon) {
                icon.style.transform = 'rotate(15deg)';
                icon.style.color = '#3498db';
            }
            
            // Add shadow effect
            this.style.boxShadow = '0 10px 20px rgba(0, 0, 0, 0.1)';
            this.style.transform = 'translateY(-5px)';
        });
        
        // When mouse leaves the tile
        tile.addEventListener('mouseleave', function() {
            // Reset the tile icon
            const icon = this.querySelector('.dashboard-tile-icon');
            if (icon) {
                icon.style.transform = 'rotate(0deg)';
                icon.style.color = '';
            }
            
            // Reset shadow effect
            this.style.boxShadow = '';
            this.style.transform = '';
        });
    });
    
    // Add special effect to the financial summary tile
    const financialTile = document.querySelector('.dashboard-tile:has(.financial-summary)');
    if (financialTile) {
        financialTile.addEventListener('mouseenter', function() {
            this.classList.add('glow');
        });
        
        financialTile.addEventListener('mouseleave', function() {
            this.classList.remove('glow');
        });
    }
}

/**
 * Initialize sticky note with automatic saving
 */
function initializeStickyNote() {
    const textarea = document.getElementById('sticky-note-content');
    const saveBtn = document.getElementById('save-note-btn');
    
    if (!textarea || !saveBtn) return;
    
    // Auto-save functionality
    let typingTimer;
    const doneTypingInterval = 2000; // time in ms, 2 seconds
    
    textarea.addEventListener('keyup', function() {
        clearTimeout(typingTimer);
        
        if (textarea.value) {
            typingTimer = setTimeout(saveNote, doneTypingInterval);
        }
    });
    
    // Manual save
    saveBtn.addEventListener('click', function() {
        saveNote();
        showSavedConfirmation();
    });
    
    // Save note function
    function saveNote() {
        const noteContent = textarea.value;
        
        // Add a visual feedback for saving
        textarea.classList.add('pulse');
        setTimeout(() => {
            textarea.classList.remove('pulse');
        }, 1000);
        
        // Send to server
        fetch('/save-note', {  // Fixed endpoint URL
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({
                content: noteContent
            })
        })
        .then(response => {
            if (!response.ok) {
                throw new Error('Network response was not ok');
            }
            return response.json().catch(() => {
                // If the response isn't JSON, return a simple object
                return { success: true };
            });
        })
        .then(data => {
            console.log('Note saved successfully:', data);
        })
        .catch(error => {
            console.error('Error saving note:', error);
        });
    }
    
    // Show saved confirmation
    function showSavedConfirmation() {
        const confirmation = document.createElement('div');
        confirmation.className = 'alert alert-success position-fixed start-50 translate-middle-x';
        confirmation.style.top = '20px';
        confirmation.style.zIndex = '1050';
        confirmation.style.width = 'auto';
        confirmation.style.padding = '10px 20px';
        confirmation.style.borderRadius = '5px';
        confirmation.style.boxShadow = '0 4px 6px rgba(0, 0, 0, 0.1)';
        confirmation.innerHTML = '<i class="fas fa-check-circle me-2"></i> Note saved successfully!';
        
        document.body.appendChild(confirmation);
        
        // Add enter animation
        confirmation.style.opacity = '0';
        confirmation.style.transform = 'translateY(-20px)';
        confirmation.style.transition = 'all 0.3s ease';
        
        setTimeout(() => {
            confirmation.style.opacity = '1';
            confirmation.style.transform = 'translateY(0)';
        }, 10);
        
        // Remove after delay
        setTimeout(() => {
            confirmation.style.opacity = '0';
            confirmation.style.transform = 'translateY(-20px)';
            
            setTimeout(() => {
                document.body.removeChild(confirmation);
            }, 300);
        }, 3000);
    }
}

// Function to create ripple effect on buttons
function createRipple(event) {
    const button = event.currentTarget;
    
    const circle = document.createElement('span');
    const diameter = Math.max(button.clientWidth, button.clientHeight);
    const radius = diameter / 2;
    
    circle.style.width = circle.style.height = `${diameter}px`;
    circle.style.left = `${event.clientX - button.offsetLeft - radius}px`;
    circle.style.top = `${event.clientY - button.offsetTop - radius}px`;
    circle.classList.add('ripple');
    
    const ripple = button.getElementsByClassName('ripple')[0];
    
    if (ripple) {
        ripple.remove();
    }
    
    button.appendChild(circle);
}

// Add ripple effect to all buttons
const buttons = document.querySelectorAll('.btn');
buttons.forEach(button => {
    button.addEventListener('click', createRipple);
});