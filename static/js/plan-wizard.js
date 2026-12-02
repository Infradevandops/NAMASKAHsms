/**
 * Plan Wizard JavaScript
 * Handles 5-step onboarding flow with plan selection and balance checking
 */

let currentStep = 1;
let selectedPlan = null;
let areaCodeEnabled = false;
let userBalance = 0;

// Initialize wizard
document.addEventListener('DOMContentLoaded', async () => {
    await fetchUserBalance();
    updateProgressBar();
});

// Step navigation
function nextStep() {
    if (validateStep(currentStep)) {
        currentStep++;
        updateProgressBar();
        scrollToTop();
    }
}

function previousStep() {
    if (currentStep > 1) {
        currentStep--;
        updateProgressBar();
        scrollToTop();
    }
}

function updateProgressBar() {
    // Hide all steps
    document.querySelectorAll('.step').forEach(step => {
        step.classList.remove('active');
    });

    // Show current step
    document.getElementById(`step${currentStep}`).classList.add('active');

    // Update progress indicators
    document.querySelectorAll('.progress-step').forEach((step, index) => {
        step.classList.remove('active', 'completed');
        if (index + 1 === currentStep) {
            step.classList.add('active');
        } else if (index + 1 < currentStep) {
            step.classList.add('completed');
        }
    });

    // Update step-specific content
    if (currentStep === 3) {
        updateBalanceDisplay();
    } else if (currentStep === 4) {
        updateReviewSummary();
    }
}

// Plan selection
function selectPlan(plan) {
    selectedPlan = plan;
    document.querySelectorAll('.plan-card').forEach(card => {
        card.classList.remove('selected');
    });
    event.target.closest('.plan-card').classList.add('selected');
    document.getElementById('step1Next').disabled = false;
}

// Area code handling
function updateAreaCodeCost() {
    areaCodeEnabled = document.getElementById('areaCodeEnabled').checked;
    updateBalanceDisplay();
}

// Balance checking
async function fetchUserBalance() {
    try {
        const response = await fetch('/api/wallet/balance');
        const data = await response.json();
        userBalance = parseFloat(data.balance) || 0;
        updateBalanceDisplay();
    } catch (error) {
        console.error('Error fetching balance:', error);
        userBalance = 0;
    }
}

function updateBalanceDisplay() {
    const balanceElement = document.getElementById('balanceAmount');
    const messageElement = document.getElementById('balanceMessage');
    const balanceCheck = document.getElementById('balanceCheck');

    balanceElement.textContent = `$${userBalance.toFixed(2)}`;

    const planCost = getPlanCost(selectedPlan);
    const totalCost = areaCodeEnabled ? planCost + 0.25 : planCost;

    if (userBalance >= totalCost) {
        balanceCheck.classList.remove('insufficient');
        balanceCheck.classList.add('sufficient');
        messageElement.innerHTML = `✓ Sufficient balance for ${selectedPlan} plan${areaCodeEnabled ? ' + area code selection' : ''}`;
        document.getElementById('step3Next').disabled = false;
    } else {
        balanceCheck.classList.remove('sufficient');
        balanceCheck.classList.add('insufficient');
        const shortfall = (totalCost - userBalance).toFixed(2);
        messageElement.innerHTML = `✗ Insufficient balance. Need $${shortfall} more. <a href="/wallet">Add credits</a>`;
        document.getElementById('step3Next').disabled = true;
    }
}

function getPlanCost(plan) {
    const costs = {
        'freemium': 0,
        'pro': 25,
        'custom': 35,
    };
    return costs[plan] || 0;
}

// Review summary
function updateReviewSummary() {
    const summary = document.getElementById('reviewSummary');
    const planCost = getPlanCost(selectedPlan);
    const areaCodeCost = areaCodeEnabled ? 0.25 : 0;
    const totalCost = planCost + areaCodeCost;

    summary.innerHTML = `
        <h3>Your Selection</h3>
        <p><strong>Plan:</strong> ${selectedPlan.charAt(0).toUpperCase() + selectedPlan.slice(1)}</p>
        <p><strong>Plan Cost:</strong> $${planCost.toFixed(2)}/month</p>
        ${areaCodeEnabled ? `<p><strong>Area Code Selection:</strong> +$${areaCodeCost.toFixed(2)}</p>` : ''}
        <p><strong>Total Monthly Cost:</strong> $${totalCost.toFixed(2)}</p>
        <p><strong>Your Balance:</strong> $${userBalance.toFixed(2)}</p>
        <p><strong>Balance After:</strong> $${(userBalance - totalCost).toFixed(2)}</p>
    `;
}

// Validation
function validateStep(step) {
    switch (step) {
        case 1:
            if (!selectedPlan) {
                alert('Please select a plan');
                return false;
            }
            return true;
        case 2:
            return true;
        case 3:
            const planCost = getPlanCost(selectedPlan);
            const totalCost = areaCodeEnabled ? planCost + 0.25 : planCost;
            if (userBalance < totalCost) {
                alert('Insufficient balance');
                return false;
            }
            return true;
        default:
            return true;
    }
}

// Confirm plan
async function confirmPlan() {
    try {
        const response = await fetch('/api/tiers/upgrade', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                tier: selectedPlan,
                area_code_enabled: areaCodeEnabled,
            }),
        });

        if (response.ok) {
            window.location.href = '/dashboard';
        } else {
            alert('Error confirming plan');
        }
    } catch (error) {
        console.error('Error confirming plan:', error);
        alert('Error confirming plan');
    }
}

// Utility
function scrollToTop() {
    document.querySelector('.wizard-content').scrollIntoView({ behavior: 'smooth' });
}
