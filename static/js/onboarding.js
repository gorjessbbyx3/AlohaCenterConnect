/**
 * Onboarding Tutorial Script for Aloha Light Center
 * 
 * This script provides an interactive, step-by-step tutorial for new users
 * with playful tooltips and guided navigation.
 */

class OnboardingTutorial {
    constructor(options = {}) {
        // Default options
        this.options = {
            startDelay: 1000,
            tooltipDuration: 8000,
            tooltipClass: 'onboarding-tooltip',
            backdropClass: 'onboarding-backdrop',
            highlightClass: 'onboarding-highlight',
            buttonClass: 'onboarding-button',
            animationDuration: 400,
            skipStorageKey: 'onboardingSkipped',
            completedStorageKey: 'onboardingCompleted',
            ...options
        };

        // Initialize state
        this.currentStep = 0;
        this.isActive = false;
        this.steps = [];
        this.tooltipElement = null;
        this.backdropElement = null;
        this.targetElement = null;
        
        // Bind event handlers
        this.handleResize = this.handleResize.bind(this);
        this.handleKeyDown = this.handleKeyDown.bind(this);
        this.handleClick = this.handleClick.bind(this);
    }

    /**
     * Initialize the onboarding tutorial
     * @param {Array} steps - Array of tutorial steps
     */
    init(steps) {
        if (!steps || !steps.length) {
            console.error('No steps provided for onboarding tutorial');
            return;
        }

        this.steps = steps;

        // Check if tutorial was already completed or skipped
        if (localStorage.getItem(this.options.completedStorageKey) || 
            localStorage.getItem(this.options.skipStorageKey)) {
            return;
        }

        // Create welcome modal
        this.showWelcomeModal();
    }

    /**
     * Show welcome modal to start the onboarding tutorial
     */
    showWelcomeModal() {
        const welcomeModal = document.createElement('div');
        welcomeModal.className = 'onboarding-welcome-modal';
        welcomeModal.innerHTML = `
            <div class="onboarding-welcome-content">
                <h2>Welcome to Aloha Light Center!</h2>
                <p>Would you like a quick tour to help you get started?</p>
                <div class="onboarding-welcome-buttons">
                    <button id="onboarding-start" class="${this.options.buttonClass} onboarding-start-btn">
                        <i class="fas fa-play-circle"></i> Start Tour
                    </button>
                    <button id="onboarding-skip" class="${this.options.buttonClass} onboarding-skip-btn">
                        <i class="fas fa-times"></i> Skip
                    </button>
                </div>
            </div>
        `;

        document.body.appendChild(welcomeModal);

        // Add event listeners
        document.getElementById('onboarding-start').addEventListener('click', () => {
            welcomeModal.remove();
            this.startTutorial();
        });

        document.getElementById('onboarding-skip').addEventListener('click', () => {
            localStorage.setItem(this.options.skipStorageKey, 'true');
            welcomeModal.remove();
        });

        // Animate the modal
        setTimeout(() => {
            welcomeModal.classList.add('active');
        }, 50);
    }

    /**
     * Start the onboarding tutorial
     */
    startTutorial() {
        if (this.steps.length === 0) return;

        this.isActive = true;
        this.currentStep = 0;

        // Create backdrop
        this.createBackdrop();

        // Add event listeners
        window.addEventListener('resize', this.handleResize);
        document.addEventListener('keydown', this.handleKeyDown);

        // Start the tutorial after a short delay
        setTimeout(() => {
            this.showStep(this.currentStep);
        }, this.options.startDelay);
    }

    /**
     * Create semi-transparent backdrop
     */
    createBackdrop() {
        this.backdropElement = document.createElement('div');
        this.backdropElement.className = this.options.backdropClass;
        document.body.appendChild(this.backdropElement);
    }

    /**
     * Show a specific tutorial step
     * @param {Number} stepIndex - Index of the step to show
     */
    showStep(stepIndex) {
        if (stepIndex >= this.steps.length || !this.isActive) return;

        const step = this.steps[stepIndex];
        this.targetElement = null;

        // Find target element
        if (step.selector) {
            this.targetElement = document.querySelector(step.selector);
            if (!this.targetElement) {
                console.warn(`Target element "${step.selector}" not found, skipping step`);
                this.goToNextStep();
                return;
            }
        }

        // Create or update tooltip
        this.createTooltip(step);

        // Highlight the target element
        if (this.targetElement) {
            this.highlightElement(this.targetElement);
        }

        // Add click handler for the next button
        document.querySelector('.onboarding-next-btn').addEventListener('click', this.handleClick);
    }

    /**
     * Create or update the tooltip element
     * @param {Object} step - The step object
     */
    createTooltip(step) {
        // Remove existing tooltip if any
        if (this.tooltipElement) {
            this.tooltipElement.remove();
        }

        // Create tooltip element
        this.tooltipElement = document.createElement('div');
        this.tooltipElement.className = this.options.tooltipClass;
        
        // Add title and content
        const content = `
            <div class="onboarding-tooltip-header">
                <span class="onboarding-step-counter">Step ${this.currentStep + 1} of ${this.steps.length}</span>
                <button class="onboarding-close-btn"><i class="fas fa-times"></i></button>
            </div>
            <div class="onboarding-tooltip-content">
                <h3>${step.title}</h3>
                <p>${step.content}</p>
            </div>
            <div class="onboarding-tooltip-footer">
                ${this.currentStep > 0 ? 
                    `<button class="onboarding-prev-btn ${this.options.buttonClass}">
                        <i class="fas fa-arrow-left"></i> Previous
                    </button>` : ''}
                ${this.currentStep < this.steps.length - 1 ? 
                    `<button class="onboarding-next-btn ${this.options.buttonClass}">
                        Next <i class="fas fa-arrow-right"></i>
                    </button>` : 
                    `<button class="onboarding-finish-btn ${this.options.buttonClass}">
                        Finish <i class="fas fa-check"></i>
                    </button>`}
            </div>
        `;
        
        this.tooltipElement.innerHTML = content;
        document.body.appendChild(this.tooltipElement);

        // Position the tooltip
        this.positionTooltip();

        // Add event listeners
        this.tooltipElement.querySelector('.onboarding-close-btn').addEventListener('click', () => {
            this.endTutorial();
        });

        if (this.currentStep > 0) {
            this.tooltipElement.querySelector('.onboarding-prev-btn').addEventListener('click', () => {
                this.goToPrevStep();
            });
        }

        if (this.currentStep === this.steps.length - 1) {
            this.tooltipElement.querySelector('.onboarding-finish-btn').addEventListener('click', () => {
                this.endTutorial(true);
            });
        }

        // Add animation
        setTimeout(() => {
            this.tooltipElement.classList.add('active');
        }, 50);
    }

    /**
     * Position the tooltip relative to the target element
     */
    positionTooltip() {
        if (!this.tooltipElement) return;

        if (this.targetElement) {
            const targetRect = this.targetElement.getBoundingClientRect();
            const tooltipRect = this.tooltipElement.getBoundingClientRect();
            const viewportHeight = window.innerHeight;
            const viewportWidth = window.innerWidth;

            // Determine position (top, right, bottom, left)
            const step = this.steps[this.currentStep];
            const position = step.position || 'bottom';

            let top, left;

            switch (position) {
                case 'top':
                    top = targetRect.top - tooltipRect.height - 20;
                    left = targetRect.left + (targetRect.width / 2) - (tooltipRect.width / 2);
                    break;
                case 'right':
                    top = targetRect.top + (targetRect.height / 2) - (tooltipRect.height / 2);
                    left = targetRect.right + 20;
                    break;
                case 'bottom':
                    top = targetRect.bottom + 20;
                    left = targetRect.left + (targetRect.width / 2) - (tooltipRect.width / 2);
                    break;
                case 'left':
                    top = targetRect.top + (targetRect.height / 2) - (tooltipRect.height / 2);
                    left = targetRect.left - tooltipRect.width - 20;
                    break;
                default:
                    top = targetRect.bottom + 20;
                    left = targetRect.left + (targetRect.width / 2) - (tooltipRect.width / 2);
            }

            // Make sure tooltip is within viewport
            if (top < 10) top = 10;
            if (left < 10) left = 10;
            if (top + tooltipRect.height > viewportHeight - 10) {
                top = viewportHeight - tooltipRect.height - 10;
            }
            if (left + tooltipRect.width > viewportWidth - 10) {
                left = viewportWidth - tooltipRect.width - 10;
            }

            // Apply position
            this.tooltipElement.style.top = `${top}px`;
            this.tooltipElement.style.left = `${left}px`;

            // Add position class for arrow
            this.tooltipElement.className = `${this.options.tooltipClass} position-${position}`;
        } else {
            // Center tooltip if no target element
            const tooltipRect = this.tooltipElement.getBoundingClientRect();
            const top = (window.innerHeight - tooltipRect.height) / 2;
            const left = (window.innerWidth - tooltipRect.width) / 2;

            this.tooltipElement.style.top = `${top}px`;
            this.tooltipElement.style.left = `${left}px`;
            this.tooltipElement.className = this.options.tooltipClass;
        }

        // Add active class
        setTimeout(() => {
            this.tooltipElement.classList.add('active');
        }, 50);
    }

    /**
     * Highlight a target element by cutting a hole in the backdrop
     * @param {HTMLElement} element - The element to highlight
     */
    highlightElement(element) {
        if (!element || !this.backdropElement) return;

        const rect = element.getBoundingClientRect();
        const padding = 10; // Extra padding around the element

        this.backdropElement.style.setProperty('--highlight-top', `${rect.top - padding}px`);
        this.backdropElement.style.setProperty('--highlight-left', `${rect.left - padding}px`);
        this.backdropElement.style.setProperty('--highlight-width', `${rect.width + (padding * 2)}px`);
        this.backdropElement.style.setProperty('--highlight-height', `${rect.height + (padding * 2)}px`);
        this.backdropElement.classList.add('with-highlight');

        // Add highlight effect to the element
        element.classList.add(this.options.highlightClass);
    }

    /**
     * Go to the next step in the tutorial
     */
    goToNextStep() {
        if (this.currentStep >= this.steps.length - 1) {
            this.endTutorial(true);
            return;
        }

        // Remove highlight from previous element
        if (this.targetElement) {
            this.targetElement.classList.remove(this.options.highlightClass);
        }

        this.currentStep++;
        this.showStep(this.currentStep);

        // If the step has a URL, navigate to it
        const nextStep = this.steps[this.currentStep];
        if (nextStep.url && window.location.pathname !== nextStep.url) {
            window.location.href = nextStep.url;
        }
    }

    /**
     * Go to the previous step in the tutorial
     */
    goToPrevStep() {
        if (this.currentStep <= 0) return;

        // Remove highlight from previous element
        if (this.targetElement) {
            this.targetElement.classList.remove(this.options.highlightClass);
        }

        this.currentStep--;
        this.showStep(this.currentStep);

        // If the step has a URL, navigate to it
        const prevStep = this.steps[this.currentStep];
        if (prevStep.url && window.location.pathname !== prevStep.url) {
            window.location.href = prevStep.url;
        }
    }

    /**
     * End the tutorial
     * @param {Boolean} completed - Whether the tutorial was completed or skipped
     */
    endTutorial(completed = false) {
        this.isActive = false;

        // Remove tooltip
        if (this.tooltipElement) {
            this.tooltipElement.classList.remove('active');
            setTimeout(() => {
                this.tooltipElement.remove();
                this.tooltipElement = null;
            }, this.options.animationDuration);
        }

        // Remove backdrop
        if (this.backdropElement) {
            this.backdropElement.classList.remove('with-highlight');
            setTimeout(() => {
                this.backdropElement.remove();
                this.backdropElement = null;
            }, this.options.animationDuration);
        }

        // Remove highlight from target element
        if (this.targetElement) {
            this.targetElement.classList.remove(this.options.highlightClass);
            this.targetElement = null;
        }

        // Remove event listeners
        window.removeEventListener('resize', this.handleResize);
        document.removeEventListener('keydown', this.handleKeyDown);

        // Set storage flag if completed
        if (completed) {
            localStorage.setItem(this.options.completedStorageKey, 'true');
            
            // Show completion message
            this.showCompletionMessage();
        }
    }

    /**
     * Show a completion message when the tutorial is finished
     */
    showCompletionMessage() {
        const completionModal = document.createElement('div');
        completionModal.className = 'onboarding-completion-modal';
        completionModal.innerHTML = `
            <div class="onboarding-completion-content">
                <div class="onboarding-completion-icon">
                    <i class="fas fa-check-circle"></i>
                </div>
                <h2>Great job!</h2>
                <p>You've completed the tour of Aloha Light Center.</p>
                <p>You're now ready to start using the system!</p>
                <button class="onboarding-completion-btn ${this.options.buttonClass}">
                    <i class="fas fa-heart"></i> Get Started
                </button>
            </div>
        `;

        document.body.appendChild(completionModal);

        // Add event listener
        completionModal.querySelector('.onboarding-completion-btn').addEventListener('click', () => {
            completionModal.classList.remove('active');
            setTimeout(() => {
                completionModal.remove();
            }, this.options.animationDuration);
        });

        // Animate the modal
        setTimeout(() => {
            completionModal.classList.add('active');
        }, 50);
    }

    /**
     * Handle window resize event
     */
    handleResize() {
        if (!this.isActive) return;
        this.positionTooltip();
    }

    /**
     * Handle key down event
     * @param {KeyboardEvent} event - The keyboard event
     */
    handleKeyDown(event) {
        if (!this.isActive) return;

        switch (event.key) {
            case 'Escape':
                this.endTutorial();
                break;
            case 'ArrowRight':
            case 'Enter':
                this.goToNextStep();
                break;
            case 'ArrowLeft':
                this.goToPrevStep();
                break;
        }
    }

    /**
     * Handle click event on next/finish button
     */
    handleClick() {
        this.goToNextStep();
    }

    /**
     * Reset onboarding state (for testing)
     */
    reset() {
        localStorage.removeItem(this.options.completedStorageKey);
        localStorage.removeItem(this.options.skipStorageKey);
        console.log('Onboarding tutorial reset');
    }
}

// Create global instance
const onboarding = new OnboardingTutorial();

// Tutorial steps for dashboard page
const dashboardSteps = [
    {
        title: 'Welcome to your Dashboard',
        content: 'This is your command center for the entire wellness center. From here, you can quickly access all the key features of the system.',
        position: 'center',
        // No selector because this is a general introduction
    },
    {
        title: 'Today\'s Appointments',
        content: 'Here you can see all appointments scheduled for today. Click on any appointment to view details or check in clients.',
        selector: '.dashboard-appointments-widget',
        position: 'bottom'
    },
    {
        title: 'Quick Actions',
        content: 'These buttons provide one-click access to the most common tasks, such as creating new appointments or adding new clients.',
        selector: '.quick-actions',
        position: 'right'
    },
    {
        title: 'Recent Clients',
        content: 'View and access recently served clients to quickly find their information and history.',
        selector: '.recent-clients-widget',
        position: 'left'
    },
    {
        title: 'Notifications',
        content: 'Stay updated with important alerts and notifications here.',
        selector: '.notifications-widget',
        position: 'bottom'
    },
    {
        title: 'Sticky Notes',
        content: 'Keep track of important reminders and notes. These will persist across sessions.',
        selector: '.sticky-notes-widget',
        position: 'left'
    },
    {
        title: 'Main Navigation',
        content: 'Use this sidebar to navigate between different sections of the application.',
        selector: '.sidebar',
        position: 'right',
        url: '/'
    }
];

// Tutorial steps for appointments page
const appointmentsSteps = [
    {
        title: 'Appointments Calendar',
        content: 'This calendar provides an overview of all scheduled appointments. You can easily see which slots are available and which are booked.',
        selector: '.appointments-calendar',
        position: 'bottom',
        url: '/appointments'
    },
    {
        title: 'Appointment Filtering',
        content: 'Filter appointments by practitioner, room, service type, or date range to find exactly what you\'re looking for.',
        selector: '.appointments-filters',
        position: 'bottom'
    },
    {
        title: 'Create New Appointment',
        content: 'Click here to schedule a new appointment for a client.',
        selector: '.create-appointment-btn',
        position: 'left'
    },
    {
        title: 'Appointment Status',
        content: 'Different colors indicate the status of each appointment: scheduled, checked-in, completed, or cancelled.',
        selector: '.appointment-status-legend',
        position: 'right'
    }
];

// Tutorial steps for clients page
const clientsSteps = [
    {
        title: 'Client Management',
        content: 'Here you can view and manage all client information in one place.',
        selector: '.clients-table',
        position: 'top',
        url: '/clients'
    },
    {
        title: 'Search Clients',
        content: 'Quickly find clients by name, email, phone number, or any other information.',
        selector: '.client-search',
        position: 'bottom'
    },
    {
        title: 'Add New Client',
        content: 'Click here to add a new client to the system.',
        selector: '.add-client-btn',
        position: 'left'
    },
    {
        title: 'Client Details',
        content: 'Click on any client to view their detailed profile, including appointment history and notes.',
        selector: '.client-row',
        position: 'right'
    }
];

// Initialize onboarding based on current page
document.addEventListener('DOMContentLoaded', () => {
    // Determine which page we're on
    const pathname = window.location.pathname;
    
    if (pathname === '/' || pathname === '/dashboard') {
        onboarding.init(dashboardSteps);
    } else if (pathname.includes('/appointments')) {
        onboarding.init(appointmentsSteps);
    } else if (pathname.includes('/clients')) {
        onboarding.init(clientsSteps);
    }
});