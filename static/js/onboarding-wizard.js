/**
 * Plan Wizard - Frontend JavaScript
 * Handles multi-step onboarding flow with area code balance checking
 */

class PlanWizard {
  constructor() {
    this.currentStep = 1;
    this.selectedPlan = null;
    this.userBalance = 0;
    this.init();
  }

  init() {
    this.attachEventListeners();
    this.loadUserBalance();
  }

  attachEventListeners() {
    // Plan selection
    document.querySelectorAll('.plan-card').forEach(card => {
      card.addEventListener('click', (e) => this.selectPlan(e));
    });

    // Navigation
    document.querySelectorAll('[data-action="next"]').forEach(btn => {
      btn.addEventListener('click', () => this.nextStep());
    });

    document.querySelectorAll('[data-action="prev"]').forEach(btn => {
      btn.addEventListener('click', () => this.prevStep());
    });

    // Confirm
    document.querySelector('[data-action="confirm"]')?.addEventListener('click', () => {
      this.completePlan();
    });
  }

  async loadUserBalance() {
    try {
      const response = await fetch('/api/wallet/balance');
      const data = await response.json();
      this.userBalance = data.balance;
    } catch (error) {
      console.error('Failed to load balance:', error);
      this.userBalance = 0;
    }
  }

  selectPlan(event) {
    const card = event.currentTarget;
    const planId = card.dataset.plan;

    // Update selection
    document.querySelectorAll('.plan-card').forEach(c => c.classList.remove('selected'));
    card.classList.add('selected');

    this.selectedPlan = planId;
    document.querySelector('[data-action="next"]').disabled = false;
  }

  async checkAreaCodeAffordability() {
    if (!['payg', 'pro', 'custom'].includes(this.selectedPlan)) {
      return { can_select: false, reason: 'plan_does_not_include' };
    }

    try {
      const response = await fetch('/api/area-code/affordability', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          service_cost: 2.63, // Example cost
        }),
      });

      return await response.json();
    } catch (error) {
      console.error('Failed to check affordability:', error);
      return { can_select: false, reason: 'error' };
    }
  }

  async nextStep() {
    if (this.currentStep === 2 && !this.selectedPlan) {
      alert('Please select a plan');
      return;
    }

    if (this.currentStep === 4) {
      await this.updateAreaCodeDisplay();
    }

    if (this.currentStep === 5) {
      this.updateConfirmation();
    }

    this.currentStep++;
    this.render();
  }

  prevStep() {
    if (this.currentStep > 1) {
      this.currentStep--;
      this.render();
    }
  }

  async updateAreaCodeDisplay() {
    const affordability = await this.checkAreaCodeAffordability();
    const displayDiv = document.getElementById('areaCodeDisplay');

    if (affordability.can_select) {
      displayDiv.innerHTML = `
        <div class="balance-check success">
          <h4>✓ Area Code Selection Available</h4>
          <p>Your balance: $${affordability.current_balance.toFixed(2)}</p>
          <p>Service cost: $${affordability.service_cost.toFixed(2)}</p>
          <p>Area code fee: $${affordability.area_code_fee.toFixed(2)}</p>
          <p class="status">${affordability.will_be_charged ? 'Will be charged' : 'Fee waived due to low balance'}</p>
        </div>
      `;
    } else {
      displayDiv.innerHTML = `
        <div class="balance-check warning">
          <h4>Area Code Selection Not Available</h4>
          <p>Current balance: $${this.userBalance.toFixed(2)}</p>
          <p>Shortfall: $${(affordability.total_cost - this.userBalance).toFixed(2)}</p>
          <p><a href="/wallet">Add funds to enable area code selection</a></p>
        </div>
      `;
    }
  }

  updateConfirmation() {
    const plans = {
      freemium: { name: 'Freemium', price: '$0/mo', details: '$2.63 per SMS' },
      payg: { name: 'Pay-As-You-Go', price: '$0/mo', details: '$2.63 per SMS + Area Code Selection' },
      pro: { name: 'Pro', price: '$25/mo', details: '$15 monthly quota + Area Code Selection' },
      custom: { name: 'Custom', price: '$35/mo', details: '$25 monthly quota + Area Code Selection' }
    };

    const plan = plans[this.selectedPlan];
    document.getElementById('confirmPlanName').textContent = plan.name;
    document.getElementById('confirmPlanDetails').textContent = plan.details;
  }

  async completePlan() {
    try {
      const response = await fetch('/api/tiers/upgrade', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ tier: this.selectedPlan }),
      });

      if (response.ok) {
        window.location.href = '/dashboard';
      } else {
        alert('Failed to upgrade plan');
      }
    } catch (error) {
      console.error('Failed to complete plan:', error);
      alert('An error occurred');
    }
  }

  render() {
    // Update progress bar
    const progress = (this.currentStep / 5) * 100;
    document.getElementById('progressFill').style.width = progress + '%';
    document.getElementById('stepIndicator').textContent = `Step ${this.currentStep} of 5`;

    // Show/hide steps
    document.querySelectorAll('.step').forEach((step, idx) => {
      step.classList.toggle('active', idx + 1 === this.currentStep);
    });
  }
}

// Initialize on page load
document.addEventListener('DOMContentLoaded', () => {
  new PlanWizard();
});
