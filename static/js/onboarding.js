/**
 * Onboarding Tutorial Script for Aloha Light Center
 * 
 * This script provides an interactive, step-by-step tutorial for new users
 * with playful tooltips and guided navigation.
 */

class OnboardingTutorial {
    constructor(options = {}) {
        // Configuration options
        this.options = {
            storageKey: 'alohaLightCenterOnboarding',
            completeKey: 'alohaLightCenterOnboardingComplete',
            tooltipClass: 'onboarding-tooltip',
            backdropClass: 'onboarding-backdrop',
            highlightClass: 'onboarding-highlight',
            activeClass: 'active',
            welcomeDelay: 1000,
            animationSpeed: 300,
            ...options
        };

        // Tutorial state
        this.currentStepIndex = 0;
        this.steps = [];
        this.tooltip = null;
        this.backdrop = null;
        this.currentElement = null;
        this.hasShownTutorial = this.getTutorialState();
        this.tutorialComplete = this.getCompletionState();

        // Bound methods for event listeners
        this.handleResize = this.handleResize.bind(this);
        this.handleKeyDown = this.handleKeyDown.bind(this);
        this.handleClick = this.handleClick.bind(this);
        this.goToNextStep = this.goToNextStep.bind(this);
        this.goToPrevStep = this.goToPrevStep.bind(this);
        this.skipTutorial = this.skipTutorial.bind(this);
    }

    /**
     * Initialize the onboarding tutorial
     * @param {Array} steps - Array of tutorial steps
     */
    init(steps) {
        // Don't initialize if the user has already completed the tutorial
        if (this.tutorialComplete && !this.isForcedShowing()) {
            return;
        }

        this.steps = steps;

        // Check if URL parameter is set to show onboarding
        if (this.isForcedShowing() || !this.hasShownTutorial) {
            setTimeout(() => {
                this.showWelcomeModal();
            }, this.options.welcomeDelay);
        }

        // Add event listener for resize
        window.addEventListener('resize', this.handleResize);
    }

    /**
     * Check if the URL has a parameter to force showing the tutorial
     */
    isForcedShowing() {
        const urlParams = new URLSearchParams(window.location.search);
        return urlParams.get('showOnboarding') === 'true';
    }

    /**
     * Get tutorial state from localStorage
     */
    getTutorialState() {
        return localStorage.getItem(this.options.storageKey) === 'true';
    }

    /**
     * Set tutorial state in localStorage
     */
    setTutorialState(hasShown) {
        localStorage.setItem(this.options.storageKey, hasShown.toString());
        this.hasShownTutorial = hasShown;
    }

    /**
     * Get completion state from localStorage
     */
    getCompletionState() {
        return localStorage.getItem(this.options.completeKey) === 'true';
    }

    /**
     * Set completion state in localStorage
     */
    setCompletionState(isComplete) {
        localStorage.setItem(this.options.completeKey, isComplete.toString());
        this.tutorialComplete = isComplete;
    }

    /**
     * Show welcome modal to start the onboarding tutorial
     */
    showWelcomeModal() {
        // Create welcome modal
        const welcomeModal = document.createElement('div');
        welcomeModal.className = 'onboarding-welcome-modal';
        
        welcomeModal.innerHTML = `
            <div class="onboarding-welcome-content">
                <h2>Welcome to Aloha Light Center!</h2>
                <p>Would you like a quick tour to help you get started?</p>
                <div class="onboarding-welcome-buttons">
                    <button class="onboarding-button onboarding-start-btn">Yes, show me around</button>
                    <button class="onboarding-button onboarding-skip-btn">Skip for now</button>
                </div>
            </div>
        `;
        
        document.body.appendChild(welcomeModal);
        
        // Add event listeners
        welcomeModal.querySelector('.onboarding-start-btn').addEventListener('click', () => {
            welcomeModal.remove();
            this.startTutorial();
        });
        
        welcomeModal.querySelector('.onboarding-skip-btn').addEventListener('click', () => {
            welcomeModal.remove();
            this.setTutorialState(true);
        });
        
        // Show modal with animation
        setTimeout(() => {
            welcomeModal.classList.add(this.options.activeClass);
        }, 50);
    }

    /**
     * Start the onboarding tutorial
     */
    startTutorial() {
        this.currentStepIndex = 0;
        this.createBackdrop();
        this.showStep(this.currentStepIndex);
        
        // Add key event listener
        document.addEventListener('keydown', this.handleKeyDown);
        
        // Set tutorial state
        this.setTutorialState(true);
    }

    /**
     * Create semi-transparent backdrop
     */
    createBackdrop() {
        this.backdrop = document.createElement('div');
        this.backdrop.className = this.options.backdropClass;
        document.body.appendChild(this.backdrop);
    }

    /**
     * Show a specific tutorial step
     * @param {Number} stepIndex - Index of the step to show
     */
    showStep(stepIndex) {
        if (stepIndex < 0 || stepIndex >= this.steps.length) {
            this.endTutorial(true);
            return;
        }
        
        const step = this.steps[stepIndex];
        
        // Find target element
        let targetElement = null;
        if (step.element) {
            if (typeof step.element === 'string') {
                targetElement = document.querySelector(step.element);
            } else {
                targetElement = step.element;
            }
        }
        
        // If element doesn't exist, try to navigate to it or skip
        if (!targetElement && step.page) {
            if (window.location.pathname !== step.page) {
                window.location.href = step.page;
                return;
            } else {
                // Try once more after a slight delay (for dynamic content)
                setTimeout(() => {
                    targetElement = document.querySelector(step.element);
                    if (!targetElement) {
                        this.goToNextStep();
                    } else {
                        this.showStep(stepIndex);
                    }
                }, 500);
                return;
            }
        } else if (!targetElement && !step.standalone) {
            // Skip steps with missing elements
            this.goToNextStep();
            return;
        }
        
        // Create or update tooltip
        this.createTooltip(step);
        
        // Highlight element
        if (targetElement) {
            this.currentElement = targetElement;
            this.highlightElement(targetElement);
        } else {
            this.backdrop.classList.remove('with-highlight');
            this.currentElement = null;
        }
        
        // Show tooltip with animation
        setTimeout(() => {
            if (this.tooltip) {
                this.tooltip.classList.add(this.options.activeClass);
            }
        }, 50);
        
        // Scroll to element
        if (targetElement) {
            targetElement.scrollIntoView({
                behavior: 'smooth',
                block: 'center'
            });
        }
    }

    /**
     * Create or update the tooltip element
     * @param {Object} step - The step object
     */
    createTooltip(step) {
        // Remove existing tooltip if it exists
        if (this.tooltip) {
            this.tooltip.remove();
        }
        
        // Create new tooltip
        this.tooltip = document.createElement('div');
        this.tooltip.className = this.options.tooltipClass;
        
        // Last step has a different button text
        const isLastStep = this.currentStepIndex === this.steps.length - 1;
        const nextButtonText = isLastStep ? 'Finish' : 'Next';
        const nextButtonIcon = isLastStep ? '✓' : '→';
        
        // Previous button only shows after first step
        const prevButton = this.currentStepIndex > 0
            ? `<button class="onboarding-button onboarding-skip-btn onboarding-prev-btn">← Back</button>`
            : '';
        
        this.tooltip.innerHTML = `
            <div class="onboarding-tooltip-header">
                <span class="onboarding-step-counter">Step ${this.currentStepIndex + 1} of ${this.steps.length}</span>
                <button class="onboarding-close-btn">✕</button>
            </div>
            <div class="onboarding-tooltip-content">
                <h3>${step.title}</h3>
                <p>${step.content}</p>
            </div>
            <div class="onboarding-tooltip-footer">
                ${prevButton}
                <button class="onboarding-button onboarding-next-btn">${nextButtonText} ${nextButtonIcon}</button>
            </div>
        `;
        
        document.body.appendChild(this.tooltip);
        
        // Add event listeners
        this.tooltip.querySelector('.onboarding-close-btn').addEventListener('click', this.skipTutorial);
        this.tooltip.querySelector('.onboarding-next-btn').addEventListener('click', this.goToNextStep);
        
        if (this.currentStepIndex > 0) {
            this.tooltip.querySelector('.onboarding-prev-btn').addEventListener('click', this.goToPrevStep);
        }
        
        // Position tooltip
        this.positionTooltip();
    }

    /**
     * Position the tooltip relative to the target element
     */
    positionTooltip() {
        if (!this.tooltip) return;
        
        const step = this.steps[this.currentStepIndex];
        const tooltipRect = this.tooltip.getBoundingClientRect();
        
        if (this.currentElement) {
            const elementRect = this.currentElement.getBoundingClientRect();
            const windowHeight = window.innerHeight;
            const windowWidth = window.innerWidth;
            
            // Determine best position (top, right, bottom, left)
            let position = step.position || 'bottom';
            
            // Remove all position classes
            this.tooltip.classList.remove('position-top', 'position-right', 'position-bottom', 'position-left');
            
            // Set position
            switch (position) {
                case 'top':
                    this.tooltip.style.left = `${elementRect.left + elementRect.width / 2 - tooltipRect.width / 2}px`;
                    this.tooltip.style.top = `${elementRect.top - tooltipRect.height - 20}px`;
                    break;
                case 'right':
                    this.tooltip.style.left = `${elementRect.right + 20}px`;
                    this.tooltip.style.top = `${elementRect.top + elementRect.height / 2 - tooltipRect.height / 2}px`;
                    break;
                case 'bottom':
                    this.tooltip.style.left = `${elementRect.left + elementRect.width / 2 - tooltipRect.width / 2}px`;
                    this.tooltip.style.top = `${elementRect.bottom + 20}px`;
                    break;
                case 'left':
                    this.tooltip.style.left = `${elementRect.left - tooltipRect.width - 20}px`;
                    this.tooltip.style.top = `${elementRect.top + elementRect.height / 2 - tooltipRect.height / 2}px`;
                    break;
            }
            
            // Add position class
            this.tooltip.classList.add(`position-${position}`);
            
            // Adjust if outside viewport
            const newRect = this.tooltip.getBoundingClientRect();
            
            if (newRect.left < 20) {
                this.tooltip.style.left = '20px';
            } else if (newRect.right > windowWidth - 20) {
                this.tooltip.style.left = `${windowWidth - tooltipRect.width - 20}px`;
            }
            
            if (newRect.top < 20) {
                this.tooltip.style.top = '20px';
            } else if (newRect.bottom > windowHeight - 20) {
                this.tooltip.style.top = `${windowHeight - tooltipRect.height - 20}px`;
            }
        } else {
            // Center in viewport for standalone tooltips
            this.tooltip.style.left = `${(window.innerWidth - tooltipRect.width) / 2}px`;
            this.tooltip.style.top = `${(window.innerHeight - tooltipRect.height) / 2}px`;
        }
    }

    /**
     * Highlight a target element by cutting a hole in the backdrop
     * @param {HTMLElement} element - The element to highlight
     */
    highlightElement(element) {
        if (!element || !this.backdrop) return;
        
        const rect = element.getBoundingClientRect();
        const padding = 10; // Padding around the highlighted element
        
        // Set CSS variables for the cutout
        this.backdrop.style.setProperty('--highlight-left', `${rect.left - padding}px`);
        this.backdrop.style.setProperty('--highlight-top', `${rect.top - padding}px`);
        this.backdrop.style.setProperty('--highlight-width', `${rect.width + padding * 2}px`);
        this.backdrop.style.setProperty('--highlight-height', `${rect.height + padding * 2}px`);
        
        // Add highlight class to backdrop
        this.backdrop.classList.add('with-highlight');
        
        // Add highlight class to element
        element.classList.add(this.options.highlightClass);
    }

    /**
     * Go to the next step in the tutorial
     */
    goToNextStep() {
        // Remove highlight from current element
        if (this.currentElement) {
            this.currentElement.classList.remove(this.options.highlightClass);
        }
        
        // Hide tooltip with animation
        if (this.tooltip) {
            this.tooltip.classList.remove(this.options.activeClass);
            setTimeout(() => {
                this.currentStepIndex++;
                this.showStep(this.currentStepIndex);
            }, this.options.animationSpeed);
        } else {
            this.currentStepIndex++;
            this.showStep(this.currentStepIndex);
        }
    }

    /**
     * Go to the previous step in the tutorial
     */
    goToPrevStep() {
        // Remove highlight from current element
        if (this.currentElement) {
            this.currentElement.classList.remove(this.options.highlightClass);
        }
        
        // Hide tooltip with animation
        if (this.tooltip) {
            this.tooltip.classList.remove(this.options.activeClass);
            setTimeout(() => {
                this.currentStepIndex--;
                this.showStep(this.currentStepIndex);
            }, this.options.animationSpeed);
        } else {
            this.currentStepIndex--;
            this.showStep(this.currentStepIndex);
        }
    }

    /**
     * Skip the tutorial
     */
    skipTutorial() {
        this.endTutorial(false);
    }

    /**
     * End the tutorial
     * @param {Boolean} completed - Whether the tutorial was completed or skipped
     */
    endTutorial(completed = false) {
        // Remove highlight from current element
        if (this.currentElement) {
            this.currentElement.classList.remove(this.options.highlightClass);
        }
        
        // Remove tooltip and backdrop with animation
        if (this.tooltip) {
            this.tooltip.classList.remove(this.options.activeClass);
            setTimeout(() => {
                if (this.tooltip) {
                    this.tooltip.remove();
                    this.tooltip = null;
                }
            }, this.options.animationSpeed);
        }
        
        if (this.backdrop) {
            this.backdrop.classList.remove(this.options.activeClass);
            setTimeout(() => {
                if (this.backdrop) {
                    this.backdrop.remove();
                    this.backdrop = null;
                }
            }, this.options.animationSpeed);
        }
        
        // Remove event listeners
        document.removeEventListener('keydown', this.handleKeyDown);
        window.removeEventListener('resize', this.handleResize);
        
        // Set completion state if completed
        if (completed) {
            this.setCompletionState(true);
            this.showCompletionMessage();
        }
    }

    /**
     * Show a completion message when the tutorial is finished
     */
    showCompletionMessage() {
        // Create completion modal
        const completionModal = document.createElement('div');
        completionModal.className = 'onboarding-completion-modal';
        
        completionModal.innerHTML = `
            <div class="onboarding-completion-content">
                <div class="onboarding-completion-icon">✓</div>
                <h2>You've completed the tour!</h2>
                <p>You're now ready to use Aloha Light Center.</p>
                <p>You can restart the tutorial anytime from the help menu.</p>
                <button class="onboarding-button onboarding-completion-btn">Get Started</button>
            </div>
        `;
        
        document.body.appendChild(completionModal);
        
        // Add event listener
        completionModal.querySelector('.onboarding-completion-btn').addEventListener('click', () => {
            completionModal.remove();
        });
        
        // Show modal with animation
        setTimeout(() => {
            completionModal.classList.add(this.options.activeClass);
        }, 50);
    }

    /**
     * Handle window resize event
     */
    handleResize() {
        this.positionTooltip();
    }

    /**
     * Handle key down event
     * @param {KeyboardEvent} event - The keyboard event
     */
    handleKeyDown(event) {
        switch (event.key) {
            case 'Escape':
                this.skipTutorial();
                break;
            case 'ArrowRight':
            case 'Enter':
                this.goToNextStep();
                break;
            case 'ArrowLeft':
                if (this.currentStepIndex > 0) {
                    this.goToPrevStep();
                }
                break;
        }
    }

    /**
     * Reset onboarding state (for testing)
     */
    reset() {
        localStorage.removeItem(this.options.storageKey);
        localStorage.removeItem(this.options.completeKey);
        this.hasShownTutorial = false;
        this.tutorialComplete = false;
        
        // Send request to server to reset as well (useful for session-based states)
        fetch('/onboarding/reset', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            }
        })
        .then(response => response.json())
        .then(data => {
            console.log('Onboarding reset:', data);
            // Reload the page to restart tutorial
            window.location.reload();
        })
        .catch(error => {
            console.error('Error resetting onboarding:', error);
        });
    }
}

// Global onboarding instance
const onboarding = new OnboardingTutorial();

// Define page-specific tutorials
document.addEventListener('DOMContentLoaded', function() {
    // Helper to get the current page name from URL
    const getCurrentPage = () => {
        const path = window.location.pathname;
        return path === '/' ? 'dashboard' : path.substring(1).split('/')[0];
    };
    
    // Current page
    const currentPage = getCurrentPage();
    
    // Define general steps for dashboard tutorial
    if (currentPage === 'dashboard' || currentPage === '') {
        const dashboardSteps = [
            {
                title: 'Welcome to Your Dashboard',
                content: 'This is your command center for the Aloha Light Center. Let\'s explore what you can do here.',
                standalone: true
            },
            {
                element: '.navbar',
                title: 'Navigation',
                content: 'Use this menu to navigate to different sections of the application.',
                position: 'bottom'
            },
            {
                element: '.appointment-calendar',
                title: 'Appointment Calendar',
                content: 'View and manage all your appointments in this calendar. Click on any time slot to create a new appointment.',
                position: 'right'
            },
            {
                element: '.dashboard-stats',
                title: 'Performance Overview',
                content: 'Get a quick overview of your center\'s performance metrics, including client visits and revenue.',
                position: 'bottom'
            },
            {
                element: '.upcoming-appointments',
                title: 'Upcoming Appointments',
                content: 'See all upcoming appointments at a glance. Click on any appointment to view details or make changes.',
                position: 'left'
            },
            {
                element: '.dashboard-notes',
                title: 'Quick Notes',
                content: 'Add important notes or reminders here. They\'ll stay visible on your dashboard for easy reference.',
                position: 'top'
            },
            {
                element: '.grants-widget',
                title: 'Grants Tracking',
                content: 'Monitor the status of your nonprofit grant programs, including progress toward goals and reporting deadlines.',
                position: 'left'
            }
        ];
        
        // Initialize onboarding with these steps
        onboarding.init(dashboardSteps);
    }
    
    // Define steps for appointments page
    else if (currentPage === 'appointments') {
        const appointmentSteps = [
            {
                title: 'Manage Appointments',
                content: 'This is where you can view and manage all client appointments.',
                standalone: true
            },
            {
                element: '.calendar-view-options',
                title: 'Calendar Views',
                content: 'Toggle between different calendar views to see your schedule by day, week, or month.',
                position: 'bottom'
            },
            {
                element: '.new-appointment-btn',
                title: 'Create Appointments',
                content: 'Click here to schedule a new appointment for a client.',
                position: 'right'
            },
            {
                element: '.appointment-filters',
                title: 'Filter Appointments',
                content: 'Use these filters to narrow down appointments by practitioner, service type, or status.',
                position: 'bottom'
            },
            {
                element: '.appointment-list',
                title: 'Appointment List',
                content: 'View all upcoming appointments here. Click on any appointment to edit, cancel, or check in clients.',
                position: 'right'
            }
        ];
        
        // Initialize onboarding with these steps
        onboarding.init(appointmentSteps);
    }
    
    // Define steps for clients page
    else if (currentPage === 'clients') {
        const clientsSteps = [
            {
                title: 'Client Management',
                content: 'This page helps you manage all your client information and history.',
                standalone: true
            },
            {
                element: '.client-search',
                title: 'Client Search',
                content: 'Quickly find clients by name, email, or phone number.',
                position: 'bottom'
            },
            {
                element: '.new-client-btn',
                title: 'Add New Clients',
                content: 'Create a new client record with all necessary contact information.',
                position: 'right'
            },
            {
                element: '.client-list',
                title: 'Client Directory',
                content: 'View all your clients here. Click on a client to see their full profile, history, and preferences.',
                position: 'top'
            },
            {
                element: '.client-tags',
                title: 'Client Tags',
                content: 'Organize clients with custom tags for better segmentation and targeted outreach.',
                position: 'left'
            }
        ];
        
        // Initialize onboarding with these steps
        onboarding.init(clientsSteps);
    }
    
    // Define steps for POS page
    else if (currentPage === 'pos') {
        const posSteps = [
            {
                title: 'Point of Sale',
                content: 'Process payments and sell products or services directly to clients.',
                standalone: true
            },
            {
                element: '.pos-client-select',
                title: 'Select Client',
                content: 'Choose the client making the purchase, or select "walk-in" for anonymous transactions.',
                position: 'bottom'
            },
            {
                element: '.pos-categories',
                title: 'Product Categories',
                content: 'Browse products and services by category for easier selection.',
                position: 'right'
            },
            {
                element: '.pos-cart',
                title: 'Shopping Cart',
                content: 'Items added to the transaction appear here. You can adjust quantities or remove items.',
                position: 'left'
            },
            {
                element: '.pos-payment-methods',
                title: 'Payment Methods',
                content: 'Select a payment method to complete the transaction.',
                position: 'top'
            },
            {
                element: '.pos-checkout-btn',
                title: 'Checkout',
                content: 'Complete the transaction and generate a receipt for the client.',
                position: 'left'
            }
        ];
        
        // Initialize onboarding with these steps
        onboarding.init(posSteps);
    }
    
    // Define steps for services page
    else if (currentPage === 'services') {
        const servicesSteps = [
            {
                title: 'Service Management',
                content: 'Create and manage all services and packages offered by your wellness center.',
                standalone: true
            },
            {
                element: '.services-tabs',
                title: 'Services & Packages',
                content: 'Toggle between individual services and bundled packages.',
                position: 'bottom'
            },
            {
                element: '.new-service-btn',
                title: 'Create Services',
                content: 'Add new services with details like duration, price, and description.',
                position: 'right'
            },
            {
                element: '.service-list',
                title: 'Service Directory',
                content: 'View and edit all your services here. Click on any service to update its details.',
                position: 'top'
            },
            {
                element: '.new-package-btn',
                title: 'Create Packages',
                content: 'Bundle multiple services together as special offers or treatment programs.',
                position: 'right'
            }
        ];
        
        // Initialize onboarding with these steps
        onboarding.init(servicesSteps);
    }
    
    // Define steps for grants page
    else if (currentPage === 'grants') {
        const grantsSteps = [
            {
                title: 'Grants Management',
                content: 'Track nonprofit grants, measure program outcomes, and prepare reports for funders.',
                standalone: true
            },
            {
                element: '.grants-overview',
                title: 'Grants Overview',
                content: 'See all active grants with progress toward goals and upcoming reporting deadlines.',
                position: 'bottom'
            },
            {
                element: '.new-grant-btn',
                title: 'Add New Grant',
                content: 'Create a new grant record with funding details, program goals, and reporting requirements.',
                position: 'right'
            },
            {
                element: '.grant-goals',
                title: 'Program Goals',
                content: 'Track progress toward service delivery and outcome targets for each grant.',
                position: 'top'
            },
            {
                element: '.grant-finances',
                title: 'Financial Tracking',
                content: 'Monitor grant expenses, remaining balances, and budget allocation across program areas.',
                position: 'left'
            },
            {
                element: '.grant-reports',
                title: 'Reports Generator',
                content: 'Generate customized reports for funders with program data, financial information, and client testimonials.',
                position: 'top'
            }
        ];
        
        // Initialize onboarding with these steps
        onboarding.init(grantsSteps);
    }
    
    // Define steps for reports page
    else if (currentPage === 'reports') {
        const reportsSteps = [
            {
                title: 'Reports & Analytics',
                content: 'Generate detailed reports and insights about your wellness center operations.',
                standalone: true
            },
            {
                element: '.report-types',
                title: 'Report Categories',
                content: 'Choose from different report types including financial, client, service, and grant reports.',
                position: 'right'
            },
            {
                element: '.date-range-selector',
                title: 'Date Range',
                content: 'Select the time period for your report data.',
                position: 'bottom'
            },
            {
                element: '.report-filters',
                title: 'Advanced Filters',
                content: 'Refine your reports with additional filters like service type, practitioner, or payment method.',
                position: 'top'
            },
            {
                element: '.report-preview',
                title: 'Report Preview',
                content: 'Preview your report data before exporting or printing.',
                position: 'left'
            },
            {
                element: '.export-options',
                title: 'Export Options',
                content: 'Download your report in various formats including PDF, Excel, or CSV.',
                position: 'top'
            }
        ];
        
        // Initialize onboarding with these steps
        onboarding.init(reportsSteps);
    }
    
    // Define steps for settings page
    else if (currentPage === 'settings') {
        const settingsSteps = [
            {
                title: 'System Settings',
                content: 'Customize your Aloha Light Center system to fit your specific needs.',
                standalone: true
            },
            {
                element: '.settings-tabs',
                title: 'Settings Categories',
                content: 'Navigate between different settings areas including general, users, rooms, and integrations.',
                position: 'right'
            },
            {
                element: '.general-settings',
                title: 'Center Information',
                content: 'Update your wellness center details like name, address, and contact information.',
                position: 'bottom'
            },
            {
                element: '.room-settings',
                title: 'Room Management',
                content: 'Configure treatment rooms and their availability for appointments.',
                position: 'top'
            },
            {
                element: '.user-settings',
                title: 'User Accounts',
                content: 'Manage staff accounts and their permissions within the system.',
                position: 'left'
            },
            {
                element: '.integration-settings',
                title: 'Third-Party Integrations',
                content: 'Connect with external services like Calendly, Stripe, or email providers.',
                position: 'right'
            }
        ];
        
        // Initialize onboarding with these steps
        onboarding.init(settingsSteps);
    }
    
    // Add onboarding reset button to help menu (if it exists)
    const helpMenu = document.querySelector('.help-menu');
    if (helpMenu) {
        const resetItem = document.createElement('a');
        resetItem.href = '#';
        resetItem.className = 'dropdown-item';
        resetItem.innerHTML = 'Restart Onboarding Tutorial';
        resetItem.addEventListener('click', function(e) {
            e.preventDefault();
            onboarding.reset();
        });
        
        helpMenu.appendChild(resetItem);
    }
});