// ✅ V2 Configuration - SECURE endpoints
const API_URL = 'http://localhost:8001';
let currentUser = null;
let currentToken = null;
let selectedPlanId = null;

// Initialize app
document.addEventListener('DOMContentLoaded', function() {
    checkAuth();
});

// ============= AUTH FUNCTIONS =============

function testAuth() {
    console.log('Testing auth with token:', currentToken.substring(0, 20) + '...');
    fetch(`${API_URL}/auth/test`, {
        headers: {
            'Authorization': `Bearer ${currentToken}`
        }
    })
    .then(response => response.json())
    .then(data => {
        console.log('Test auth response:', data);
        alert('Auth test result: ' + JSON.stringify(data));
    })
    .catch(error => {
        console.error('Test auth error:', error);
        alert('Test auth error: ' + error.message);
    });
}

function login() {
    const username = document.getElementById('login-username').value;
    const password = document.getElementById('login-password').value;
    const errorDiv = document.getElementById('login-error');

    if (!username || !password) {
        errorDiv.textContent = 'Заполните все поля';
        errorDiv.style.display = 'block';
        return;
    }

    // ✅ HTTPS in production!
    fetch(`${API_URL}/auth/login`, {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
        },
        body: JSON.stringify({
            username: username,
            password: password
        })
    })
    .then(response => {
        if (!response.ok) throw new Error(`HTTP ${response.status}`);
        return response.json();
    })
    .then(data => {
        if (data.access_token) {
            currentToken = data.access_token;
            currentUser = {
                id: data.user_id,
                role: data.role,
                username: username
            };
            localStorage.setItem('token', currentToken);
            localStorage.setItem('user', JSON.stringify(currentUser));
            
            errorDiv.style.display = 'none';
            showAlert(`✅ Добро пожаловать, ${username}!`, 'success');
            showDashboard();
            loadPlans();
        } else {
            errorDiv.textContent = data.detail || 'Неверные учетные данные';
            errorDiv.style.display = 'block';
        }
    })
    .catch(error => {
        console.error('Login error:', error);
        errorDiv.textContent = 'Ошибка соединения: ' + error.message;
        errorDiv.style.display = 'block';
    });
}

function register() {
    const username = document.getElementById('register-username').value;
    const email = document.getElementById('register-email').value;
    const password = document.getElementById('register-password').value;
    const role = document.getElementById('register-role').value;
    const errorDiv = document.getElementById('register-error');

    if (!username || !email || !password) {
        errorDiv.textContent = 'Заполните все поля';
        errorDiv.style.display = 'block';
        return;
    }

    fetch(`${API_URL}/auth/register`, {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
        },
        body: JSON.stringify({
            username: username,
            email: email,
            password: password,
            role: role
        })
    })
    .then(response => {
        if (!response.ok) throw new Error(`HTTP ${response.status}`);
        return response.json();
    })
    .then(data => {
        if (data.id) {
            errorDiv.style.display = 'none';
            showAlert('✅ Регистрация успешна! Теперь войдите', 'success');
            document.getElementById('register-username').value = '';
            document.getElementById('register-email').value = '';
            document.getElementById('register-password').value = '';
            showLogin();
        } else {
            errorDiv.textContent = data.detail || 'Ошибка регистрации';
            errorDiv.style.display = 'block';
        }
    })
    .catch(error => {
        console.error('Register error:', error);
        errorDiv.textContent = 'Ошибка соединения: ' + error.message;
        errorDiv.style.display = 'block';
    });
}

function logout() {
    currentToken = null;
    currentUser = null;
    localStorage.removeItem('token');
    localStorage.removeItem('user');
    showLogin();
    showAlert('Вы вышли из системы', 'info');
}

function checkAuth() {
    const token = localStorage.getItem('token');
    const user = localStorage.getItem('user');
    
    // Debug logging
    console.log('Checking auth - token exists:', !!token, 'user exists:', !!user);
    
    if (token && user) {
        currentToken = token;
        currentUser = JSON.parse(user);
        console.log('Auth check passed, user:', currentUser.username);
        showDashboard();
        loadPlans();
        loadStats();
    } else {
        console.log('Auth check failed, showing login');
        showLogin();
    }
}

// ============= UI FUNCTIONS =============

function showLogin() {
    document.getElementById('login-section').style.display = 'block';
    document.getElementById('register-section').style.display = 'none';
    document.getElementById('dashboard-section').style.display = 'none';
    updateUserInfo();
}

function showRegister() {
    document.getElementById('login-section').style.display = 'none';
    document.getElementById('register-section').style.display = 'block';
    document.getElementById('dashboard-section').style.display = 'none';
}

function showDashboard() {
    document.getElementById('login-section').style.display = 'none';
    document.getElementById('register-section').style.display = 'none';
    document.getElementById('dashboard-section').style.display = 'block';
    updateUserInfo();
}

function updateUserInfo() {
    if (currentUser) {
        let roleEmoji = '👤';
        if (currentUser.role === 'planner') roleEmoji = '📋';
        else if (currentUser.role === 'master') roleEmoji = '🔧';
        else if (currentUser.role === 'operator') roleEmoji = '⚙️';
        
        document.getElementById('user-info').textContent = 
            `${roleEmoji} ${currentUser.username} (${currentUser.role})`;
    } else {
        document.getElementById('user-info').textContent = 'Не авторизован';
    }
}

function showAlert(message, type = 'info') {
    const alertDiv = document.createElement('div');
    alertDiv.className = `alert alert-${type} alert-dismissible fade show`;
    alertDiv.role = 'alert';
    alertDiv.innerHTML = `
        ${message}
        <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
    `;
    
    const container = document.querySelector('.container');
    container.insertBefore(alertDiv, container.firstChild);
    
    setTimeout(() => alertDiv.remove(), 5000);
}

function escapeHtml(text) {
    if (!text) return '';
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

// ============= PLAN FUNCTIONS =============

function createPlan(event) {
    event.preventDefault();
    
    const title = document.getElementById('plan-title').value.trim();
    const description = document.getElementById('plan-description').value.trim();
    const planned_quantity = parseInt(document.getElementById('plan-quantity').value);
    const errorDiv = document.getElementById('create-plan-error');

    // ✅ Frontend validation
    if (!title || title.length < 3) {
        errorDiv.textContent = 'Название должно быть минимум 3 символа';
        errorDiv.style.display = 'block';
        return;
    }

    if (planned_quantity < 1 || planned_quantity > 1000000) {
        errorDiv.textContent = 'Количество должно быть от 1 до 1000000';
        errorDiv.style.display = 'block';
        return;
    }

    // ✅ Role check on frontend (server will also check)
    if (!currentUser || !['planner', 'master'].includes(currentUser.role)) {
        errorDiv.textContent = 'Только планировщик и мастер могут создавать планы';
        errorDiv.style.display = 'block';
        return;
    }

    fetch(`${API_URL}/plans/`, {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
            'Authorization': `Bearer ${currentToken}`
        },
        body: JSON.stringify({
            title: title,
            description: description,
            planned_quantity: planned_quantity
        })
    })
    .then(response => {
        if (!response.ok) throw new Error(`HTTP ${response.status}`);
        return response.json();
    })
    .then(data => {
        if (data.id) {
            errorDiv.style.display = 'none';
            showAlert('✅ План успешно создан', 'success');
            document.getElementById('plan-title').value = '';
            document.getElementById('plan-description').value = '';
            document.getElementById('plan-quantity').value = '';
            loadPlans();
            loadStats();
        } else {
            errorDiv.textContent = data.detail || 'Ошибка создания плана';
            errorDiv.style.display = 'block';
        }
    })
    .catch(error => {
        console.error('Error creating plan:', error);
        errorDiv.textContent = 'Ошибка: ' + error.message;
        errorDiv.style.display = 'block';
    });
}

function loadPlans() {
    if (!currentToken) {
        console.warn('No token available for loadPlans');
        return;
    }

    console.log('Loading plans with token:', currentToken.substring(0, 20) + '...');
    fetch(`${API_URL}/plans/`, {
        headers: {
            'Authorization': `Bearer ${currentToken}`
        }
    })
    .then(response => {
        console.log('Plans response status:', response.status);
        if (!response.ok) {
            return response.text().then(text => {
                console.error('Response text:', text);
                throw new Error(`HTTP ${response.status}: ${text}`);
            });
        }
        return response.json();
    })
    .then(data => {
        console.log('Plans data received:', data);
        displayPlans(data);
    })
    .catch(error => {
        console.error('Error loading plans:', error);
    });
}

function displayPlans(plans) {
    const plansList = document.getElementById('plans-list');
    
    if (!plans || plans.length === 0) {
        plansList.innerHTML = '<div class="col-12"><p class="text-muted">📭 Нет планов</p></div>';
        return;
    }

    plansList.innerHTML = plans.map(plan => `
        <div class="col-md-6 mb-3">
            <div class="card ${selectedPlanId === plan.id ? 'border-primary border-3' : ''}" 
                 style="cursor: pointer;" onclick="selectPlan(${plan.id})">
                <div class="card-body">
                    <h5 class="card-title">📋 ${escapeHtml(plan.title)}</h5>
                    <p class="card-text text-muted">${escapeHtml(plan.description || 'Нет описания')}</p>
                    <div class="mb-2">
                        <span class="badge bg-info">Кол-во: ${plan.planned_quantity}</span>
                        <span class="badge bg-${getStatusColor(plan.status)}">${plan.status}</span>
                    </div>
                    <small class="text-muted">
                        ID: ${plan.id} | 
                        Создан: ${new Date(plan.created_at).toLocaleDateString('ru-RU')}
                    </small>
                    <div class="mt-2">
                        <button class="btn btn-sm btn-outline-danger" 
                                onclick="deletePlan(${plan.id}, event)">
                            🗑️ Удалить
                        </button>
                    </div>
                </div>
            </div>
        </div>
    `).join('');
}

function selectPlan(planId) {
    selectedPlanId = planId;
    document.getElementById('selected-plan').style.display = 'block';
    loadOperations(planId);
    window.scrollTo(0, document.getElementById('selected-plan').offsetTop);
}

function deletePlan(planId, event) {
    event.stopPropagation();
    if (!confirm('⚠️ Удалить план? (Будут удалены все операции)')) return;

    fetch(`${API_URL}/plans/${planId}`, {
        method: 'DELETE',
        headers: {
            'Authorization': `Bearer ${currentToken}`
        }
    })
    .then(response => {
        if (!response.ok) throw new Error(`HTTP ${response.status}`);
        return response.json();
    })
    .then(data => {
        showAlert('✅ План удален', 'success');
        selectedPlanId = null;
        document.getElementById('selected-plan').style.display = 'none';
        loadPlans();
        loadStats();
    })
    .catch(error => {
        console.error('Error deleting plan:', error);
        showAlert('❌ Ошибка: ' + error.message, 'danger');
    });
}

function searchPlans() {
    const query = document.getElementById('search-query').value.trim();
    
    if (!query) {
        showAlert('Введите поисковый запрос', 'warning');
        return;
    }

    // ✅ Параметризованный запрос - ЗАЩИЩЕНО от SQL injection
    fetch(`${API_URL}/plans/search?q=${encodeURIComponent(query)}`, {
        headers: {
            'Authorization': `Bearer ${currentToken}`
        }
    })
    .then(response => {
        if (!response.ok) throw new Error(`HTTP ${response.status}`);
        return response.json();
    })
    .then(data => {
        const resultsDiv = document.getElementById('search-results');
        resultsDiv.style.display = 'block';
        resultsDiv.innerHTML = '<h5>📌 Результаты поиска:</h5>' + 
            (data.length > 0 
                ? data.map(plan => `<p>📋 <strong>${escapeHtml(plan.title)}</strong> (${plan.status})</p>`).join('')
                : '<p class="text-muted">Ничего не найдено</p>'
            );
        showAlert('✅ Результаты загружены', 'info');
    })
    .catch(error => {
        console.error('Error searching plans:', error);
        showAlert('❌ Ошибка при поиске: ' + error.message, 'danger');
    });
}

// ============= OPERATION FUNCTIONS =============

function loadOperations(planId) {
    fetch(`${API_URL}/plans/${planId}/operations`, {
        headers: {
            'Authorization': `Bearer ${currentToken}`
        }
    })
    .then(response => {
        if (!response.ok) throw new Error(`HTTP ${response.status}`);
        return response.json();
    })
    .then(data => {
        displayOperations(data);
    })
    .catch(error => console.error('Error loading operations:', error));
}

function displayOperations(operations) {
    const operationsList = document.getElementById('operations-list');
    
    if (!operations || operations.length === 0) {
        operationsList.innerHTML = '<p class="text-muted">⚙️ Нет операций</p>';
        return;
    }

    operationsList.innerHTML = operations.map(op => {
        let canEdit = currentUser.role === 'master' || currentUser.role === 'planner';
        let canComplete = currentUser.role === 'operator';
        
        return `
            <div class="card mb-2 border-${getStatusColor(op.status)}">
                <div class="card-body">
                    <div class="d-flex justify-content-between align-items-center">
                        <div>
                            <h6 class="mb-1">⚙️ ${escapeHtml(op.operation_name)}</h6>
                            <small class="text-muted">
                                Часов: ${op.planned_hours || 'не указано'} | 
                                Статус: <span class="badge bg-${getStatusColor(op.status)}">${op.status}</span>
                            </small>
                        </div>
                        <div class="btn-group btn-group-sm">
                            ${canComplete && op.status !== 'completed' ? `
                                <button class="btn btn-success" onclick="completeOperation(${op.id})">
                                    ✓ Завершить
                                </button>
                            ` : ''}
                        </div>
                    </div>
                </div>
            </div>
        `;
    }).join('');
}

function addOperationForm() {
    const btn = document.getElementById('add-op-btn');
    const form = document.getElementById('add-operation-form');
    
    if (form.style.display === 'none') {
        form.style.display = 'block';
        btn.innerHTML = '⬆️ Скрыть форму';
    } else {
        cancelAddOperation();
    }
}

function cancelAddOperation() {
    document.getElementById('add-operation-form').style.display = 'none';
    document.getElementById('add-op-btn').innerHTML = '➕ Добавить операцию';
    document.getElementById('operation-name').value = '';
    document.getElementById('operation-hours').value = '';
}

function addOperation(event) {
    event.preventDefault();
    
    const operationName = document.getElementById('operation-name').value.trim();
    const plannedHours = parseInt(document.getElementById('operation-hours').value) || null;
    
    if (!operationName || operationName.length < 3) {
        showAlert('Название должно быть минимум 3 символа', 'warning');
        return;
    }

    if (!selectedPlanId) {
        showAlert('Выберите план', 'warning');
        return;
    }

    // ✅ Role check (server will also check)
    if (!currentUser || currentUser.role !== 'master') {
        showAlert('Только мастер может добавлять операции', 'warning');
        return;
    }

    fetch(`${API_URL}/operations/${selectedPlanId}`, {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
            'Authorization': `Bearer ${currentToken}`
        },
        body: JSON.stringify({
            operation_name: operationName,
            planned_hours: plannedHours
        })
    })
    .then(response => {
        if (!response.ok) throw new Error(`HTTP ${response.status}`);
        return response.json();
    })
    .then(data => {
        if (data.id) {
            showAlert('✅ Операция добавлена', 'success');
            cancelAddOperation();
            loadOperations(selectedPlanId);
            loadStats();
        } else {
            showAlert('❌ ' + (data.detail || 'Ошибка'), 'danger');
        }
    })
    .catch(error => {
        console.error('Error adding operation:', error);
        showAlert('❌ Ошибка: ' + error.message, 'danger');
    });
}

function completeOperation(operationId) {
    fetch(`${API_URL}/operations/${operationId}/status`, {
        method: 'PUT',
        headers: {
            'Content-Type': 'application/json',
            'Authorization': `Bearer ${currentToken}`
        },
        body: JSON.stringify({
            status: 'completed'
        })
    })
    .then(response => {
        if (!response.ok) throw new Error(`HTTP ${response.status}`);
        return response.json();
    })
    .then(data => {
        if (data.id) {
            showAlert('✅ Операция завершена', 'success');
            if (selectedPlanId) {
                loadOperations(selectedPlanId);
            }
            loadStats();
        } else {
            showAlert('❌ ' + (data.detail || 'Ошибка'), 'danger');
        }
    })
    .catch(error => {
        console.error('Error completing operation:', error);
        showAlert('❌ Ошибка: ' + error.message, 'danger');
    });
}

// ============= STATS FUNCTIONS =============

function loadStats() {
    if (!currentToken) return;

    fetch(`${API_URL}/plans/`, {
        headers: {
            'Authorization': `Bearer ${currentToken}`
        }
    })
    .then(response => {
        if (!response.ok) throw new Error(`HTTP ${response.status}`);
        return response.json();
    })
    .then(plans => {
        let activePlans = 0;
        let inProgress = 0;
        let completed = 0;

        plans.forEach(plan => {
            if (plan.status === 'created' || plan.status === 'in_progress') {
                activePlans++;
            }
            if (plan.status === 'in_progress') {
                inProgress++;
            }
            if (plan.status === 'completed') {
                completed++;
            }
        });

        document.getElementById('stats-active-plans').textContent = activePlans;
        document.getElementById('stats-in-progress').textContent = inProgress;
        document.getElementById('stats-completed').textContent = completed;
        document.getElementById('stats-total-ops').textContent = plans.length;
    })
    .catch(error => console.error('Error loading stats:', error));
}

// ============= UTILITIES =============

function getStatusColor(status) {
    const colors = {
        'created': 'secondary',
        'pending': 'secondary',
        'in_progress': 'warning',
        'completed': 'success'
    };
    return colors[status] || 'light';
}
