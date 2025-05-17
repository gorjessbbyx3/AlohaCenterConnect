/**
 * Grant Details JavaScript
 * 
 * This script provides advanced functionality for the grant details page:
 * - Interactive charts and visualizations
 * - Form validations and dynamic calculations
 * - PDF and document generation functions
 * - Client document linking
 * - Service-specific goal tracking
 * - Financial reporting tools
 */

document.addEventListener('DOMContentLoaded', function() {
    console.log('Grant details page initialized');
    
    // Initialize all interactive components
    initializeTabs();
    initializeCharts();
    initializeForms();
    initializeDocumentHandling();
    initializeCalculators();
    initializeReportGenerator();
    initializeServiceTracking();
    initializeMilestones();
    initializeImpactMetrics();
});

// Global chart variables
let budgetChart, serviceDistributionChart, goalProgressChart, budgetProgressChart, quarterlyExpensesChart, 
    impactMetricsChart, milestoneTimelineChart, demographicsChart;

/**
 * Initialize all tabs and handle tab visibility
 */
function initializeTabs() {
    // Handle tab changes and update UI elements
    const tabs = document.querySelectorAll('button[data-bs-toggle="tab"]');
    tabs.forEach(tab => {
        tab.addEventListener('shown.bs.tab', function (event) {
            // Redraw charts when tabs change
            redrawAllCharts();
            
            // Update URL hash for direct linking to tabs
            const hash = event.target.getAttribute('data-bs-target');
            if (history.pushState) {
                history.pushState(null, null, hash);
            } else {
                location.hash = hash;
            }
        });
    });
    
    // Handle direct navigation to tabs via URL hash
    if (location.hash) {
        const tabToActivate = document.querySelector(`button[data-bs-target="${location.hash}"]`);
        if (tabToActivate) {
            const bsTab = new bootstrap.Tab(tabToActivate);
            bsTab.show();
        }
    }
}

/**
 * Initialize all chart visualizations
 */
function initializeCharts() {
    // Budget Utilization Chart
    const budgetChartContext = document.getElementById('budgetChart');
    if (budgetChartContext) {
        budgetChart = createDoughnutChart(
            budgetChartContext, 
            ['Spent', 'Remaining'], 
            [spentAmount, remainingAmount], 
            ['#4e73df', '#1cc88a']
        );
    }
    
    // Service Distribution Chart
    const serviceChartContext = document.getElementById('serviceDistributionChart');
    if (serviceChartContext) {
        serviceDistributionChart = createPieChart(
            serviceChartContext, 
            serviceLabels, 
            serviceData, 
            ['#4e73df', '#1cc88a', '#36b9cc', '#f6c23e', '#e74a3b']
        );
    }
    
    // Goal Progress Chart
    const goalChartContext = document.getElementById('goalProgressChart');
    if (goalChartContext) {
        goalProgressChart = createStackedBarChart(
            goalChartContext, 
            goalLabels, 
            [
                {
                    label: 'Target',
                    data: goalTargets,
                    backgroundColor: 'rgba(78, 115, 223, 0.3)',
                    borderColor: 'rgba(78, 115, 223, 1)'
                },
                {
                    label: 'Progress',
                    data: goalProgress,
                    backgroundColor: 'rgba(28, 200, 138, 0.7)',
                    borderColor: 'rgba(28, 200, 138, 1)'
                }
            ]
        );
    }
    
    // Budget Progress Chart
    const budgetProgressChartContext = document.getElementById('budgetProgressChart');
    if (budgetProgressChartContext) {
        budgetProgressChart = createLineChart(
            budgetProgressChartContext, 
            monthLabels, 
            [
                {
                    label: 'Budget',
                    data: budgetByMonth,
                    borderColor: 'rgba(78, 115, 223, 1)'
                },
                {
                    label: 'Actual',
                    data: actualByMonth,
                    borderColor: 'rgba(28, 200, 138, 1)'
                }
            ]
        );
    }
    
    // Quarterly Expenses Chart
    const quarterlyChartContext = document.getElementById('quarterlyExpensesChart');
    if (quarterlyChartContext) {
        quarterlyExpensesChart = createBarChart(
            quarterlyChartContext, 
            ['Q1', 'Q2', 'Q3', 'Q4'], 
            quarterlyExpenses, 
            ['rgba(78, 115, 223, 0.7)', 'rgba(28, 200, 138, 0.7)', 'rgba(246, 194, 62, 0.7)', 'rgba(54, 185, 204, 0.7)']
        );
    }
    
    // Initialize Impact Metrics Chart
    const impactMetricsChartContext = document.getElementById('impactMetricsChart');
    if (impactMetricsChartContext) {
        impactMetricsChart = createRadarChart(
            impactMetricsChartContext,
            ['Clients Served', 'Sessions Delivered', 'Avg. Satisfaction', 'Communities Reached', 'Sessions Per Client'],
            [
                {
                    label: 'Current',
                    data: [75, 120, 4.8, 5, 3.2],
                    backgroundColor: 'rgba(78, 115, 223, 0.2)',
                    borderColor: 'rgba(78, 115, 223, 1)'
                },
                {
                    label: 'Target',
                    data: [100, 150, 4.5, 8, 4.0],
                    backgroundColor: 'rgba(28, 200, 138, 0.2)',
                    borderColor: 'rgba(28, 200, 138, 1)'
                }
            ]
        );
    }
    
    // Initialize Milestone Timeline Chart
    const milestoneTimelineChartContext = document.getElementById('milestoneTimelineChart');
    if (milestoneTimelineChartContext) {
        milestoneTimelineChart = createTimelineChart(
            milestoneTimelineChartContext,
            ['Grant Approval', 'Q1 Report Due', 'Mid-Grant Review', 'Q2 Report Due', 'Community Event', 'Q3 Report Due', 'Final Evaluation', 'Final Report Due'],
            [20, 40, 50, 70, 75, 100, 120, 130]
        );
    }
    
    // Initialize Demographics Chart
    const demographicsChartContext = document.getElementById('demographicsChart');
    if (demographicsChartContext) {
        demographicsChart = createPieChart(
            demographicsChartContext,
            ['Underserved Communities', 'Youth', 'Seniors', 'Veterans', 'People with Disabilities', 'Other'],
            [35, 20, 15, 10, 15, 5],
            ['#4e73df', '#1cc88a', '#36b9cc', '#f6c23e', '#e74a3b', '#858796']
        );
    }
}

/**
 * Create a doughnut chart
 */
function createDoughnutChart(context, labels, data, backgroundColors) {
    return new Chart(context, {
        type: 'doughnut',
        data: {
            labels: labels,
            datasets: [{
                data: data,
                backgroundColor: backgroundColors,
                hoverBackgroundColor: backgroundColors.map(color => adjustColor(color, -20)),
                hoverBorderColor: "rgba(234, 236, 244, 1)",
            }]
        },
        options: {
            maintainAspectRatio: false,
            cutout: '70%',
            plugins: {
                legend: {
                    display: true,
                    position: 'bottom'
                }
            }
        }
    });
}

/**
 * Create a pie chart
 */
function createPieChart(context, labels, data, backgroundColors) {
    return new Chart(context, {
        type: 'pie',
        data: {
            labels: labels,
            datasets: [{
                data: data,
                backgroundColor: backgroundColors,
                hoverBackgroundColor: backgroundColors.map(color => adjustColor(color, -20)),
                hoverBorderColor: "rgba(234, 236, 244, 1)",
            }]
        },
        options: {
            maintainAspectRatio: false,
            plugins: {
                legend: {
                    display: true,
                    position: 'bottom'
                }
            }
        }
    });
}

/**
 * Create a bar chart
 */
function createBarChart(context, labels, data, backgroundColors) {
    return new Chart(context, {
        type: 'bar',
        data: {
            labels: labels,
            datasets: [{
                label: 'Expenses',
                data: data,
                backgroundColor: backgroundColors,
                borderColor: backgroundColors.map(color => adjustColor(color, -20)),
                borderWidth: 1
            }]
        },
        options: {
            maintainAspectRatio: false,
            scales: {
                y: {
                    beginAtZero: true
                }
            }
        }
    });
}

/**
 * Create a stacked bar chart
 */
function createStackedBarChart(context, labels, datasets) {
    return new Chart(context, {
        type: 'bar',
        data: {
            labels: labels,
            datasets: datasets
        },
        options: {
            maintainAspectRatio: false,
            scales: {
                y: {
                    beginAtZero: true
                }
            }
        }
    });
}

/**
 * Create a line chart
 */
function createLineChart(context, labels, datasets) {
    const lineDatasets = datasets.map(dataset => {
        return {
            label: dataset.label,
            data: dataset.data,
            borderColor: dataset.borderColor,
            borderWidth: 2,
            pointBackgroundColor: dataset.borderColor,
            tension: 0.4,
            fill: false
        };
    });
    
    return new Chart(context, {
        type: 'line',
        data: {
            labels: labels,
            datasets: lineDatasets
        },
        options: {
            maintainAspectRatio: false,
            scales: {
                y: {
                    beginAtZero: true
                }
            }
        }
    });
}

/**
 * Create a radar chart for impact metrics
 */
function createRadarChart(context, labels, datasets) {
    return new Chart(context, {
        type: 'radar',
        data: {
            labels: labels,
            datasets: datasets
        },
        options: {
            elements: {
                line: {
                    borderWidth: 3
                }
            },
            scales: {
                r: {
                    angleLines: {
                        display: true
                    },
                    suggestedMin: 0
                }
            }
        }
    });
}

/**
 * Create a timeline chart (horizontal bar chart)
 */
function createTimelineChart(context, labels, daysFromStart) {
    // Calculate today marker position (days from start of grant)
    const today = calculateDaysFromGrantStart();
    
    return new Chart(context, {
        type: 'bar',
        data: {
            labels: labels,
            datasets: [{
                label: 'Timeline',
                data: daysFromStart,
                backgroundColor: daysFromStart.map(day => day < today ? 'rgba(78, 115, 223, 0.7)' : 'rgba(246, 194, 62, 0.7)'),
                borderColor: daysFromStart.map(day => day < today ? 'rgba(78, 115, 223, 1)' : 'rgba(246, 194, 62, 1)'),
                borderWidth: 1
            }]
        },
        options: {
            indexAxis: 'y',
            elements: {
                bar: {
                    borderWidth: 2,
                }
            },
            plugins: {
                annotation: {
                    annotations: {
                        line1: {
                            type: 'line',
                            xMin: today,
                            xMax: today,
                            borderColor: 'red',
                            borderWidth: 2,
                            label: {
                                content: 'Today',
                                enabled: true,
                                position: 'top'
                            }
                        }
                    }
                }
            }
        }
    });
}

/**
 * Redraw all charts when tab changes
 */
function redrawAllCharts() {
    // Update and redraw all charts
    const charts = [
        budgetChart, 
        serviceDistributionChart, 
        goalProgressChart, 
        budgetProgressChart, 
        quarterlyExpensesChart,
        impactMetricsChart,
        milestoneTimelineChart,
        demographicsChart
    ];
    
    charts.forEach(chart => {
        if (chart) {
            chart.update();
        }
    });
}

/**
 * Initialize all forms with validations and dynamic calculations
 */
function initializeForms() {
    // Add Goal Form
    initializeGoalForm('goal-service', 'goal-target', 'goal-amount', 'calculated-total');
    
    // Update Goal Form
    initializeGoalForm('update-goal-service', 'update-goal-target', 'update-goal-amount', 'update-calculated-total');
    
    // Update Goal Form - Set the correct action URL
    const updateGoalForm = document.getElementById('updateGoalForm');
    if (updateGoalForm) {
        const goalIdInput = document.getElementById('update-goal-id');
        updateGoalForm.addEventListener('submit', function() {
            const goalId = goalIdInput.value;
            this.action = updateGoalActionUrl.replace('0', goalId);
        });
    }
    
    // Form validation for all forms
    const forms = document.querySelectorAll('.needs-validation');
    Array.from(forms).forEach(form => {
        form.addEventListener('submit', function(event) {
            if (!form.checkValidity()) {
                event.preventDefault();
                event.stopPropagation();
            }
            form.classList.add('was-validated');
        }, false);
    });
    
    // Default dates to today
    const dateInputs = document.querySelectorAll('input[type="date"]');
    dateInputs.forEach(input => {
        if (!input.value) {
            const today = new Date().toISOString().split('T')[0];
            input.value = today;
        }
    });
    
    // Client testimony form
    initializeClientTestimonyForm();
    
    // Financial report form
    initializeFinancialReportForm();
}

/**
 * Initialize goal form with service price calculation
 */
function initializeGoalForm(serviceSelectId, targetInputId, amountInputId, totalDisplayId) {
    const serviceSelect = document.getElementById(serviceSelectId);
    const targetInput = document.getElementById(targetInputId);
    const amountInput = document.getElementById(amountInputId);
    const totalDisplay = document.getElementById(totalDisplayId);
    
    if (serviceSelect && targetInput && amountInput && totalDisplay) {
        const calculateTotal = function() {
            const selectedOption = serviceSelect.options[serviceSelect.selectedIndex];
            if (selectedOption && selectedOption.dataset.price && targetInput.value) {
                const price = parseFloat(selectedOption.dataset.price);
                const target = parseInt(targetInput.value);
                const total = price * target;
                totalDisplay.textContent = total.toFixed(2);
                amountInput.value = total.toFixed(2);
            }
        };
        
        serviceSelect.addEventListener('change', calculateTotal);
        targetInput.addEventListener('input', calculateTotal);
    }
}

/**
 * Initialize client testimony form with document linking
 */
function initializeClientTestimonyForm() {
    // Auto-populate client name when selecting from dropdown
    const testimonyClient = document.getElementById('testimony-client');
    const testimonyClientName = document.getElementById('testimony-client-name');
    
    if (testimonyClient && testimonyClientName) {
        testimonyClient.addEventListener('change', function() {
            const selectedOption = testimonyClient.options[testimonyClient.selectedIndex];
            if (selectedOption && selectedOption.value !== '') {
                testimonyClientName.value = selectedOption.textContent;
                
                // Load client documents based on selection
                loadClientDocuments(selectedOption.value);
            }
        });
    }
}

/**
 * Load client documents based on client ID
 */
function loadClientDocuments(clientId) {
    // This would be an AJAX call to get client documents in a real implementation
    const clientDocumentSelect = document.getElementById('client-document');
    if (clientDocumentSelect) {
        // Clear existing options
        while (clientDocumentSelect.options.length > 1) {
            clientDocumentSelect.remove(1);
        }
        
        // Add sample documents based on client ID
        const sampleDocuments = {
            '1': [
                {id: '101', name: 'Initial Intake Form.pdf'},
                {id: '102', name: 'Progress Notes - May 2025.pdf'},
                {id: '103', name: 'Discharge Summary.pdf'}
            ],
            '2': [
                {id: '201', name: 'Client Satisfaction Survey.pdf'},
                {id: '202', name: 'Treatment Plan.pdf'}
            ],
            '3': [
                {id: '301', name: 'Liability Waiver.pdf'},
                {id: '302', name: 'Service Agreement.pdf'}
            ]
        };
        
        // Add documents to select dropdown
        if (sampleDocuments[clientId]) {
            sampleDocuments[clientId].forEach(doc => {
                const option = document.createElement('option');
                option.value = doc.id;
                option.textContent = doc.name;
                clientDocumentSelect.appendChild(option);
            });
        }
    }
}

/**
 * Initialize financial report form
 */
function initializeFinancialReportForm() {
    const reportTypeSelect = document.getElementById('report-type');
    const dateInputs = document.getElementById('date-range-inputs');
    const taxYearSelect = document.getElementById('tax-year-select');
    
    if (reportTypeSelect && dateInputs && taxYearSelect) {
        reportTypeSelect.addEventListener('change', function() {
            const reportType = this.value;
            
            // Show/hide appropriate inputs based on report type
            if (reportType === 'tax') {
                dateInputs.style.display = 'none';
                taxYearSelect.style.display = 'block';
            } else {
                dateInputs.style.display = 'flex';
                taxYearSelect.style.display = 'none';
            }
        });
    }
}

/**
 * Initialize document handling functions
 */
function initializeDocumentHandling() {
    // Link client document modal
    const linkClientSelect = document.getElementById('link-client');
    if (linkClientSelect) {
        linkClientSelect.addEventListener('change', function() {
            const clientId = this.value;
            if (clientId) {
                // Load client documents for linking
                loadClientDocuments(clientId);
            }
        });
    }
    
    // Document upload preview
    const documentFile = document.getElementById('document-file');
    const documentPreview = document.getElementById('document-preview');
    
    if (documentFile && documentPreview) {
        documentFile.addEventListener('change', function() {
            const file = this.files[0];
            if (file) {
                const reader = new FileReader();
                reader.onload = function(e) {
                    // Display file preview based on type
                    if (file.type.includes('image')) {
                        documentPreview.innerHTML = `<img src="${e.target.result}" class="img-thumbnail" alt="Document Preview">`;
                    } else if (file.type.includes('pdf')) {
                        documentPreview.innerHTML = `<div class="pdf-preview"><i class="fas fa-file-pdf fa-4x text-danger"></i><p class="mt-2">${file.name}</p></div>`;
                    } else {
                        documentPreview.innerHTML = `<div class="file-preview"><i class="fas fa-file fa-4x text-primary"></i><p class="mt-2">${file.name}</p></div>`;
                    }
                };
                reader.readAsDataURL(file);
            }
        });
    }
}

/**
 * Initialize calculators and dynamic content
 */
function initializeCalculators() {
    // Service impact calculator
    const impactServiceSelect = document.getElementById('impact-service');
    const impactSessionsInput = document.getElementById('impact-sessions');
    const impactClientsOutput = document.getElementById('impact-clients');
    const impactCostOutput = document.getElementById('impact-cost');
    const impactProgressOutput = document.getElementById('impact-progress');
    
    if (impactServiceSelect && impactSessionsInput && impactClientsOutput && impactCostOutput && impactProgressOutput) {
        const calculateImpact = function() {
            const selectedOption = impactServiceSelect.options[impactServiceSelect.selectedIndex];
            const sessions = parseInt(impactSessionsInput.value) || 0;
            
            if (selectedOption && selectedOption.dataset.price) {
                const price = parseFloat(selectedOption.dataset.price);
                const clientsPerSession = parseFloat(selectedOption.dataset.clients) || 1;
                
                // Calculate impact metrics
                const totalClients = Math.round(sessions * clientsPerSession);
                const totalCost = sessions * price;
                const costPerClient = totalClients > 0 ? totalCost / totalClients : 0;
                
                // Update display
                impactClientsOutput.textContent = totalClients;
                impactCostOutput.textContent = formatCurrency(totalCost);
                impactProgressOutput.textContent = `$${costPerClient.toFixed(2)} per client`;
            }
        };
        
        impactServiceSelect.addEventListener('change', calculateImpact);
        impactSessionsInput.addEventListener('input', calculateImpact);
    }
}

/**
 * Initialize report generator
 */
function initializeReportGenerator() {
    // Report section toggles
    const reportSectionCheckboxes = document.querySelectorAll('#report-sections input[type="checkbox"]');
    reportSectionCheckboxes.forEach(checkbox => {
        checkbox.addEventListener('change', function() {
            const sectionName = this.value;
            const previewSection = document.querySelector(`.report-preview-section.${sectionName}`);
            if (previewSection) {
                previewSection.style.display = this.checked ? 'block' : 'none';
            }
        });
    });
    
    // Report type selection
    const reportTypeSelect = document.getElementById('report-type');
    if (reportTypeSelect) {
        reportTypeSelect.addEventListener('change', function() {
            const reportType = this.value;
            const previewTitle = document.querySelector('.report-preview-title');
            if (previewTitle) {
                previewTitle.textContent = reportType.charAt(0).toUpperCase() + reportType.slice(1) + ' Report';
            }
            
            // Update checked sections based on report type
            updateReportSections(reportType);
        });
    }
}

/**
 * Update report sections based on report type
 */
function updateReportSections(reportType) {
    const sectionMappings = {
        'summary': {
            'overview': true,
            'goals': true,
            'finances': true,
            'testimonials': false,
            'attachments': false
        },
        'detailed': {
            'overview': true,
            'goals': true,
            'finances': true,
            'testimonials': true,
            'attachments': true
        },
        'financial': {
            'overview': true,
            'goals': false,
            'finances': true,
            'testimonials': false,
            'attachments': false
        },
        'impact': {
            'overview': true,
            'goals': true,
            'finances': false,
            'testimonials': true,
            'attachments': false
        }
    };
    
    if (sectionMappings[reportType]) {
        for (const section in sectionMappings[reportType]) {
            setCheckboxState(section, sectionMappings[reportType][section]);
        }
    }
}

/**
 * Set checkbox state and update display
 */
function setCheckboxState(name, checked) {
    const checkbox = document.getElementById(`include-${name}`);
    if (checkbox) {
        checkbox.checked = checked;
        const previewSection = document.querySelector(`.report-preview-section.${name}`);
        if (previewSection) {
            previewSection.style.display = checked ? 'block' : 'none';
        }
    }
}

/**
 * Initialize service tracking integration
 */
function initializeServiceTracking() {
    // Service selection in goal forms
    const goalService = document.getElementById('goal-service');
    const goalServiceDescription = document.getElementById('goal-service-description');
    
    if (goalService && goalServiceDescription) {
        goalService.addEventListener('change', function() {
            const selectedOption = goalService.options[goalService.selectedIndex];
            if (selectedOption && selectedOption.dataset.description) {
                goalServiceDescription.textContent = selectedOption.dataset.description;
            } else {
                goalServiceDescription.textContent = '';
            }
        });
    }
}

/**
 * Initialize milestone tracking
 */
function initializeMilestones() {
    // Milestone completion toggle
    const milestoneCompletionToggles = document.querySelectorAll('.milestone-completion');
    milestoneCompletionToggles.forEach(toggle => {
        toggle.addEventListener('change', function() {
            const milestoneId = this.dataset.milestoneId;
            const milestoneCard = document.getElementById(`milestone-${milestoneId}`);
            
            if (milestoneCard) {
                if (this.checked) {
                    milestoneCard.classList.add('milestone-completed');
                } else {
                    milestoneCard.classList.remove('milestone-completed');
                }
                
                // Update milestone status via AJAX (mocked for demo)
                updateMilestoneStatus(milestoneId, this.checked);
            }
        });
    });
}

/**
 * Update milestone status (mock implementation)
 */
function updateMilestoneStatus(milestoneId, completed) {
    console.log(`Updating milestone ${milestoneId} status to: ${completed ? 'Completed' : 'In Progress'}`);
    // This would be an AJAX call in a real implementation
}

/**
 * Initialize impact metrics
 */
function initializeImpactMetrics() {
    // Demographics filter for impact metrics
    const demographicsFilter = document.getElementById('demographics-filter');
    if (demographicsFilter) {
        demographicsFilter.addEventListener('change', function() {
            const demographic = this.value;
            
            // Update impact metrics based on selected demographic
            if (demographic && impactMetricsChart) {
                let demographicData;
                
                // Sample data based on demographic
                switch(demographic) {
                    case 'youth':
                        demographicData = [30, 45, 4.9, 3, 2.5];
                        break;
                    case 'seniors':
                        demographicData = [25, 40, 4.7, 2, 3.0];
                        break;
                    case 'underserved':
                        demographicData = [40, 60, 4.6, 4, 2.8];
                        break;
                    case 'veterans':
                        demographicData = [15, 30, 4.8, 2, 3.5];
                        break;
                    case 'disabilities':
                        demographicData = [20, 35, 4.9, 3, 3.2];
                        break;
                    default:
                        demographicData = [75, 120, 4.8, 5, 3.2]; // All demographics
                }
                
                // Update chart data
                impactMetricsChart.data.datasets[0].data = demographicData;
                impactMetricsChart.update();
                
                // Update impact summary cards
                updateImpactSummaryCards(demographic, demographicData);
            }
        });
    }
}

/**
 * Update impact summary cards based on demographic selection
 */
function updateImpactSummaryCards(demographic, data) {
    const clientsServedEl = document.getElementById('impact-clients-served');
    const satisfactionEl = document.getElementById('impact-satisfaction');
    const communitiesEl = document.getElementById('impact-communities');
    
    if (clientsServedEl && satisfactionEl && communitiesEl) {
        clientsServedEl.textContent = data[0];
        satisfactionEl.textContent = data[2] + '/5.0';
        communitiesEl.textContent = data[3];
    }
}

/**
 * Calculate days from grant start (for timeline chart)
 */
function calculateDaysFromGrantStart() {
    // This would normally use actual grant start date from the server
    // For demo purposes, we'll use a fixed value
    return 75; // 75 days from grant start
}

/**
 * Utility: Format currency
 */
function formatCurrency(amount) {
    return new Intl.NumberFormat('en-US', {
        style: 'currency',
        currency: 'USD',
        minimumFractionDigits: 2
    }).format(amount);
}

/**
 * Utility: Adjust color brightness
 */
function adjustColor(color, amount) {
    // Parse the color if it's in hex format
    let r, g, b;
    
    if (color.startsWith('#')) {
        const hex = color.slice(1);
        r = parseInt(hex.slice(0, 2), 16);
        g = parseInt(hex.slice(2, 4), 16);
        b = parseInt(hex.slice(4, 6), 16);
    } else if (color.startsWith('rgba')) {
        const match = color.match(/rgba\((\d+),\s*(\d+),\s*(\d+),\s*([\d.]+)\)/);
        if (match) {
            r = parseInt(match[1]);
            g = parseInt(match[2]);
            b = parseInt(match[3]);
        }
    } else if (color.startsWith('rgb')) {
        const match = color.match(/rgb\((\d+),\s*(\d+),\s*(\d+)\)/);
        if (match) {
            r = parseInt(match[1]);
            g = parseInt(match[2]);
            b = parseInt(match[3]);
        }
    }
    
    // Adjust the color
    r = Math.max(0, Math.min(255, r + amount));
    g = Math.max(0, Math.min(255, g + amount));
    b = Math.max(0, Math.min(255, b + amount));
    
    // Return the adjusted color
    return `rgb(${r}, ${g}, ${b})`;
}