// 🤖 AI-Assisted Frontend JavaScript
// Generated with Claude 3.5 Sonnet

const API_BASE = 'http://localhost:8002';
let token = null;
let currentUser = null;

// ✅ Initialize
document.addEventListener('DOMContentLoaded', () => {
    const storedToken = sessionStorage.getItem('token');
    console.log('Page loaded. Stored token:', storedToken ? storedToken.substring(0, 20) + '...' : 'NO TOKEN');
    
    if (storedToken) {
        token = storedToken;
        currentUser = JSON.parse(sessionStorage.getItem('user'));
        console.log('Restored session:', currentUser);
        showDashboard();
    } else {
        console.log('No session found, showing login');
        showLogin();
    }
});

// ✅ Login Handler
document.getElementById('login-form')?.addEventListener('submit', async (e) => {
    e.preventDefault();
    const username = document.getElementById('username').value;
    const password = document.getElementById('password').value;

    try {
        const response = await fetch(`${API_BASE}/auth/login`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ username, password })
        });

        if (response.ok) {
            const data = await response.json();
            token = data.access_token;
            currentUser = { id: data.user_id, role: data.role, username };
            
            // 🤖 Security: Store in sessionStorage (not localStorage)
            sessionStorage.setItem('token', token);
            sessionStorage.setItem('user', JSON.stringify(currentUser));
            
            console.log('Login successful:', currentUser);
            showSuccess('Login successful');
            showDashboard();
        } else {
            const errorData = await response.json();
            showError(`Login failed: ${errorData.detail || response.status}`);
            console.error('Login error:', errorData);
        }
    } catch (error) {
        showError('Login failed: ' + error.message);
        console.error('Login error:', error);
    }
});

// ✅ Show Dashboard
function showDashboard() {
    document.getElementById('login-section').style.display = 'none';
    document.getElementById('dashboard').style.display = 'block';
    document.getElementById('auth-status').innerHTML = `Logged in as: <strong>${currentUser.username}</strong> (${currentUser.role})`;
    
    // Attach event handlers to form elements
    attachFormHandlers();
    
    loadPlans();
}

// ✅ Attach Form Handlers
function attachFormHandlers() {
    const planForm = document.getElementById('plan-form');
    if (planForm) {
        // Remove any existing listeners by cloning
        const newForm = planForm.cloneNode(true);
        planForm.parentNode.replaceChild(newForm, planForm);
        
        // Add new handler
        document.getElementById('plan-form').addEventListener('submit', handleCreatePlan);
    }
}

// ✅ Create Plan Handler
async function handleCreatePlan(e) {
    e.preventDefault();
    console.log('Form submit event triggered');
    
    const plan = {
        title: document.getElementById('plan-title').value,
        description: document.getElementById('plan-description').value,
        planned_quantity: parseInt(document.getElementById('plan-quantity').value)
    };
    
    console.log('Plan data:', plan);
    console.log('Token before request:', token ? token.substring(0, 20) + '...' : 'NO TOKEN');

    try {
        const requestUrl = `${API_BASE}/plans/`;
        console.log('Sending POST to:', requestUrl);
        
        const response = await fetch(requestUrl, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'Authorization': `Bearer ${token}`
            },
            body: JSON.stringify(plan)
        });

        console.log('Response status:', response.status);
        
        if (response.ok) {
            showSuccess('Plan created successfully');
            document.getElementById('plan-form').reset();
            document.getElementById('plan-form').style.display = 'none';
            loadPlans();
        } else {
            const errorData = await response.json().catch(() => ({detail: 'Unknown error'}));
            console.error('Create plan error:', response.status, errorData);
            showError(`Failed to create plan: ${errorData.detail || response.status}`);
        }
    } catch (error) {
        console.error('Create plan exception:', error);
        showError('Failed to create plan: ' + error.message);
    }
}

// ✅ Show Login
function showLogin() {
    document.getElementById('login-section').style.display = 'block';
    document.getElementById('dashboard').style.display = 'none';
    token = null;
    currentUser = null;
}

// ✅ Load Plans
async function loadPlans() {
    console.log('Loading plans... Token:', token ? token.substring(0, 20) + '...' : 'NO TOKEN');
    
    try {
        const response = await fetch(`${API_BASE}/plans/`, {
            headers: { 'Authorization': `Bearer ${token}` }
        });

        console.log('Plans response status:', response.status);
        
        if (response.ok) {
            const plans = await response.json();
            console.log('Plans loaded:', plans);
            const plansList = document.getElementById('plans-list');
            plansList.innerHTML = '';
            
            if (plans.length === 0) {
                plansList.innerHTML = '<p>No production plans yet</p>';
                return;
            }
            
            plans.forEach(plan => {
                const planDiv = document.createElement('div');
                planDiv.className = 'plan-item';
                planDiv.innerHTML = `
                    <h4>${plan.title}</h4>
                    <p>Quantity: ${plan.planned_quantity} | Status: ${plan.status}</p>
                    <p>${plan.description || 'No description'}</p>
                `;
                plansList.appendChild(planDiv);
            });
        } else {
            const errorData = await response.json();
            console.error('Load plans error:', response.status, errorData);
            showError(`Failed to load plans: ${errorData.detail || response.status}`);
        }
    } catch (error) {
        console.error('Load plans error:', error);
        showError('Failed to load plans: ' + error.message);
    }
}

// ✅ UI Helpers
document.getElementById('new-plan-btn')?.addEventListener('click', () => {
    document.getElementById('plan-form').style.display = 'flex';
});

document.getElementById('logout-btn')?.addEventListener('click', () => {
    sessionStorage.clear();
    showLogin();
});

function showError(message) {
    const errorDiv = document.getElementById('error-message');
    if (errorDiv) {
        errorDiv.textContent = message;
        errorDiv.className = 'error';
        errorDiv.style.display = 'block';
        console.error('Error:', message);
        // Auto-hide error after 5 seconds
        setTimeout(() => {
            errorDiv.style.display = 'none';
        }, 5000);
    }
}

function showSuccess(message) {
    const errorDiv = document.getElementById('error-message');
    if (errorDiv) {
        errorDiv.textContent = message;
        errorDiv.className = 'success';
        errorDiv.style.display = 'block';
        console.log('Success:', message);
        // Auto-hide success after 3 seconds
        setTimeout(() => {
            errorDiv.style.display = 'none';
        }, 3000);
    }
}
