/*
   src/web/app.js
   State management, API integration, and interactive rendering.
*/

window.onerror = function(message, source, lineno, colno, error) {
    fetch('/api/log', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ message: `Error: ${message} at ${source}:${lineno}:${colno}` })
    });
};


// Application State
const state = {
    employees: [],
    activeEmployee: null,
    activeTab: 'dashboard',
    requests: [],
    pendingApprovals: [],
    balance: null
};

// DOM Elements
const elements = {
    employeeSelect: document.getElementById('employee-select'),
    
    // Login elements
    loginBackdrop: document.getElementById('login-backdrop'),
    loginForm: document.getElementById('login-form'),
    loginEmail: document.getElementById('login-email'),
    loginPassword: document.getElementById('login-password'),
    loginSubmitBtn: document.getElementById('login-submit-btn'),
    forgotPasswordLink: document.getElementById('forgot-password-link'),
    
    // Sidebar user card elements
    sidebarUserCard: document.getElementById('sidebar-user-card'),
    sidebarUserAvatar: document.getElementById('sidebar-user-avatar'),
    sidebarUserName: document.getElementById('sidebar-user-name'),
    sidebarUserRole: document.getElementById('sidebar-user-role'),
    logoutBtn: document.getElementById('logout-btn'),

    navItems: document.querySelectorAll('.nav-item'),
    tabContents: document.querySelectorAll('.tab-content'),
    
    // Sidebar profile info
    profileAvatar: document.getElementById('profile-avatar'),
    profileName: document.getElementById('profile-name'),
    profileRole: document.getElementById('profile-role'),
    pendingCountBadge: document.getElementById('pending-count'),
    
    // Header
    pageTitleText: document.getElementById('page-title-text'),
    pageSubtitleText: document.getElementById('page-subtitle-text'),
    currentDateSpan: document.getElementById('current-date'),
    currentYearSpan: document.getElementById('current-year'),
    
    // Balance cards
    casualLeft: document.getElementById('casual-left'),
    casualUsed: document.getElementById('casual-used'),
    casualTotal: document.getElementById('casual-total'),
    casualRing: document.getElementById('casual-ring'),
    
    sickLeft: document.getElementById('sick-left'),
    sickUsed: document.getElementById('sick-used'),
    sickTotal: document.getElementById('sick-total'),
    sickRing: document.getElementById('sick-ring'),
    
    annualLeft: document.getElementById('annual-left'),
    annualUsed: document.getElementById('annual-used'),
    annualTotal: document.getElementById('annual-total'),
    annualRing: document.getElementById('annual-ring'),
    
    // Form and tables
    leaveRequestForm: document.getElementById('leave-request-form'),
    startDateInput: document.getElementById('start-date'),
    endDateInput: document.getElementById('end-date'),
    leaveTypeSelect: document.getElementById('leave-type'),
    reasonTextarea: document.getElementById('reason'),
    daysCalcBox: document.getElementById('days-calc-box'),
    calcDaysVal: document.getElementById('calc-days-val'),
    submitBtn: document.getElementById('submit-btn'),
    
    // Dedicated Form and fields
    dedicatedRequestForm: document.getElementById('dedicated-request-form'),
    dedicatedStartDateInput: document.getElementById('dedicated-start-date'),
    dedicatedEndDateInput: document.getElementById('dedicated-end-date'),
    dedicatedLeaveTypeSelect: document.getElementById('dedicated-leave-type'),
    dedicatedReasonTextarea: document.getElementById('dedicated-reason'),
    dedicatedDaysCalcBox: document.getElementById('dedicated-days-calc-box'),
    dedicatedCalcDaysVal: document.getElementById('dedicated-calc-days-val'),
    dedicatedSubmitBtn: document.getElementById('dedicated-submit-btn'),
    
    recentRequestsContainer: document.getElementById('recent-requests-container'),
    historyTableBody: document.getElementById('history-table-body'),
    pendingApprovalsContainer: document.getElementById('pending-approvals-container'),
    
    toastWrapper: document.getElementById('toast-wrapper'),
    viewAllHistoryBtn: document.getElementById('view-all-history-btn'),
    
    // Profiles Tab & Modal Elements
    profilesTableBody: document.getElementById('profiles-table-body'),
    addProfileBtn: document.getElementById('add-profile-btn'),
    profileModal: document.getElementById('profile-modal'),
    modalTitle: document.getElementById('modal-title'),
    modalCloseBtn: document.getElementById('modal-close-btn'),
    modalCancelBtn: document.getElementById('modal-cancel-btn'),
    modalEmployeeId: document.getElementById('modal-employee-id'),
    modalName: document.getElementById('modal-name'),
    modalEmail: document.getElementById('modal-email'),
    modalDept: document.getElementById('modal-dept'),
    modalRole: document.getElementById('modal-role'),
    modalPassword: document.getElementById('modal-password'),
    profileForm: document.getElementById('profile-form'),
    modalSubmitBtn: document.getElementById('modal-submit-btn'),
    
    // Change Password Modal Elements
    changePwdModal: document.getElementById('change-pwd-modal'),
    changePwdForm: document.getElementById('change-pwd-form'),
    changePwdCurrent: document.getElementById('change-pwd-current'),
    changePwdNew: document.getElementById('change-pwd-new'),
    changePwdConfirm: document.getElementById('change-pwd-confirm'),
    openChangePwdBtn: document.getElementById('open-change-pwd-btn'),
    changePwdCloseBtn: document.getElementById('change-pwd-close-btn'),
    changePwdCancelBtn: document.getElementById('change-pwd-cancel-btn'),
    changePwdSubmitBtn: document.getElementById('change-pwd-submit-btn')
};

// API Base URL (Relative as we serve frontend and backend from same origin)
const API_BASE = '/api';

// Circular progress ring setup
const CIRCUMFERENCE = 2 * Math.PI * 50; // Radius = 50, Circ ≈ 314.159
elements.casualRing.style.strokeDasharray = `${CIRCUMFERENCE} ${CIRCUMFERENCE}`;
elements.sickRing.style.strokeDasharray = `${CIRCUMFERENCE} ${CIRCUMFERENCE}`;
elements.annualRing.style.strokeDasharray = `${CIRCUMFERENCE} ${CIRCUMFERENCE}`;

// Initialize App
document.addEventListener('DOMContentLoaded', async () => {
    // Set current date in header
    const today = new Date();
    elements.currentDateSpan.textContent = today.toLocaleDateString('en-US', { 
        weekday: 'short', year: 'numeric', month: 'short', day: 'numeric' 
    });
    elements.currentYearSpan.textContent = today.getFullYear();
    
    // Verify DOM elements
    const nullElements = [];
    for (const [key, value] of Object.entries(elements)) {
        if (value === null) {
            nullElements.push(key);
        }
    }
    if (nullElements.length > 0) {
        fetch('/api/log', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ message: `Null DOM elements: ${nullElements.join(', ')}` })
        });
    }

    // Check if session exists in localStorage
    const savedUser = localStorage.getItem('currentUser');
    
    // Load employee list
    await loadEmployees();
    
    // Register event listeners
    registerEventListeners();

    if (savedUser) {
        try {
            const parsedUser = JSON.parse(savedUser);
            // Refresh with latest from state.employees list if available
            const latestUser = state.employees.find(emp => emp.id === parsedUser.id) || parsedUser;
            await setActiveEmployee(latestUser);
            elements.loginBackdrop.style.display = 'none';
        } catch (e) {
            localStorage.removeItem('currentUser');
            elements.loginBackdrop.style.display = 'flex';
        }
    } else {
        elements.loginBackdrop.style.display = 'flex';
    }
});

// Register Event Listeners
function registerEventListeners() {
    // Profile Switcher
    elements.employeeSelect.addEventListener('change', async (e) => {
        const empId = parseInt(e.target.value);
        const selected = state.employees.find(emp => emp.id === empId);
        if (selected) {
            await setActiveEmployee(selected);
        }
    });
    
    // Navigation Tab Switching
    elements.navItems.forEach(item => {
        item.addEventListener('click', (e) => {
            e.preventDefault();
            const tabId = item.getAttribute('data-tab');
            switchTab(tabId);
        });
    });
    
    // View All link on Dashboard
    elements.viewAllHistoryBtn.addEventListener('click', (e) => {
        e.preventDefault();
        switchTab('history');
    });
    
    // Live Working Days Calculation on Form
    const dateChangeHandler = () => {
        const start = elements.startDateInput.value;
        const end = elements.endDateInput.value;
        const days = countWorkingDays(start, end);
        
        if (days > 0) {
            elements.calcDaysVal.textContent = `${days} working day${days > 1 ? 's' : ''}`;
            elements.daysCalcBox.style.display = 'block';
        } else {
            elements.daysCalcBox.style.display = 'none';
        }
    };
    
    elements.startDateInput.addEventListener('change', dateChangeHandler);
    elements.endDateInput.addEventListener('change', dateChangeHandler);
    
    // Dedicated Form Submission & Live Calculation
    const dedicatedDateChangeHandler = () => {
        const start = elements.dedicatedStartDateInput.value;
        const end = elements.dedicatedEndDateInput.value;
        const days = countWorkingDays(start, end);
        
        if (days > 0) {
            elements.dedicatedCalcDaysVal.textContent = `${days} working day${days > 1 ? 's' : ''}`;
            elements.dedicatedDaysCalcBox.style.display = 'block';
        } else {
            elements.dedicatedDaysCalcBox.style.display = 'none';
        }
    };
    
    elements.dedicatedStartDateInput.addEventListener('change', dedicatedDateChangeHandler);
    elements.dedicatedEndDateInput.addEventListener('change', dedicatedDateChangeHandler);
    
    elements.dedicatedRequestForm.addEventListener('submit', async (e) => {
        e.preventDefault();
        await submitLeaveRequest(true);
    });
    
    // History filters
    document.querySelectorAll('.filter-btn').forEach(btn => {
        btn.addEventListener('click', (e) => {
            document.querySelectorAll('.filter-btn').forEach(b => b.classList.remove('active'));
            btn.classList.add('active');
            filterHistory(btn.getAttribute('data-filter'));
        });
    });
    
    // Profile Modal Listeners
    elements.addProfileBtn.addEventListener('click', () => {
        openProfileModal();
    });
    
    elements.modalCloseBtn.addEventListener('click', () => {
        closeProfileModal();
    });
    
    elements.modalCancelBtn.addEventListener('click', () => {
        closeProfileModal();
    });
    
    elements.profileModal.addEventListener('click', (e) => {
        if (e.target === elements.profileModal) {
            closeProfileModal();
        }
    });

    elements.profileForm.addEventListener('submit', async (e) => {
        e.preventDefault();
        await saveProfile();
    });

    // Login Form Listener
    elements.loginForm.addEventListener('submit', async (e) => {
        e.preventDefault();
        const email = elements.loginEmail.value.trim();
        const password = elements.loginPassword.value.trim();
        await handleLogin(email, password);
    });

    // Forgot Password Link Listener
    elements.forgotPasswordLink.addEventListener('click', (e) => {
        e.preventDefault();
        showToast(
            "Forgot Password?", 
            "For security reasons, please contact your Manager or HR Administrator to reset your password.", 
            "info"
        );
    });

    // Logout Button Listener
    elements.logoutBtn.addEventListener('click', () => {
        handleLogout();
    });

    // Change Password Modal Listeners
    elements.openChangePwdBtn.addEventListener('click', () => {
        elements.changePwdForm.reset();
        elements.changePwdModal.style.display = 'flex';
    });

    elements.changePwdCloseBtn.addEventListener('click', () => {
        elements.changePwdModal.style.display = 'none';
    });

    elements.changePwdCancelBtn.addEventListener('click', () => {
        elements.changePwdModal.style.display = 'none';
    });

    elements.changePwdModal.addEventListener('click', (e) => {
        if (e.target === elements.changePwdModal) {
            elements.changePwdModal.style.display = 'none';
        }
    });

    elements.changePwdForm.addEventListener('submit', async (e) => {
        e.preventDefault();
        await saveNewPassword();
    });
}

// Fetch Employees
async function loadEmployees() {
    try {
        const res = await fetch(`${API_BASE}/employees`);
        if (!res.ok) throw new Error("Failed to fetch employees");
        state.employees = await res.json();
        
        // Populate select list
        elements.employeeSelect.innerHTML = state.employees.map(emp => 
            `<option value="${emp.id}">${emp.name} (${emp.role})</option>`
        ).join('');
    } catch (err) {
        showToast("Error", err.message, "error");
    }
}

// Set Active Employee
async function setActiveEmployee(employee) {
    state.activeEmployee = employee;
    
    // Update sidebar profile
    elements.profileName.textContent = employee.name;
    elements.profileRole.textContent = `${employee.department} • ${employee.role}`;
    
    // Generate Initials Avatar
    const initials = employee.name.split(' ').map(n => n[0]).join('').substring(0, 2).toUpperCase();
    elements.profileAvatar.textContent = initials;
    
    // Update sidebar user card
    elements.sidebarUserName.textContent = employee.name;
    elements.sidebarUserRole.textContent = employee.role;
    elements.sidebarUserAvatar.textContent = initials;

    // Set selection value if different
    if (elements.employeeSelect.value !== employee.id.toString()) {
        elements.employeeSelect.value = employee.id;
    }
    
    // Toggle Manager tab visibility
    const managerItems = document.querySelectorAll('.manager-only');
    if (employee.role === 'manager') {
        managerItems.forEach(item => {
            // Respect sidebar item layout vs block
            if (item.classList.contains('nav-item')) {
                item.style.display = 'flex';
            } else {
                item.style.display = 'block';
            }
        });
        await loadPendingApprovals();
    } else {
        managerItems.forEach(item => item.style.display = 'none');
        // If current tab is approvals or profiles, switch back to dashboard
        if (state.activeTab === 'approvals' || state.activeTab === 'profiles') {
            switchTab('dashboard');
        }
    }
    
    // Load Employee Specific Data
    await refreshEmployeeData();
}

// Switch tabs
function switchTab(tabId) {
    state.activeTab = tabId;
    
    // Update navigation active state
    elements.navItems.forEach(item => {
        if (item.getAttribute('data-tab') === tabId) {
            item.classList.add('active');
        } else {
            item.classList.remove('active');
        }
    });
    
    // Update tab content displays
    elements.tabContents.forEach(content => {
        if (content.id === `${tabId}-tab`) {
            content.classList.add('active');
        } else {
            content.classList.remove('active');
        }
    });
    
    // Update titles
    const titles = {
        dashboard: { title: "Dashboard", subtitle: "Overview of your leave balances and status" },
        request: { title: "Submit Leave Request", subtitle: "Apply for casual, sick, or annual leave" },
        history: { title: "Leave History", subtitle: "Full record of your leave requests and status updates" },
        approvals: { title: "Manager Approvals", subtitle: "Approve or reject leave requests submitted by team members" },
        profiles: { title: "Manage Profiles", subtitle: "Create, update, and delete employee/manager records" }
    };
    
    if (titles[tabId]) {
        elements.pageTitleText.textContent = titles[tabId].title;
        elements.pageSubtitleText.textContent = titles[tabId].subtitle;
    }
    
    if (tabId === 'profiles') {
        renderProfilesTable();
    }
    
    // Scroll content to top
    window.scrollTo({ top: 0, behavior: 'smooth' });
}

// Fetch balances and request history
async function refreshEmployeeData() {
    if (!state.activeEmployee) return;
    
    const empId = state.activeEmployee.id;
    
    try {
        // Fetch Balance
        const balanceRes = await fetch(`${API_BASE}/balance?emp_id=${empId}`);
        if (!balanceRes.ok) throw new Error("Failed to load balance");
        state.balance = await balanceRes.json();
        renderBalances(state.balance);
        
        // Fetch History
        const requestsRes = await fetch(`${API_BASE}/requests?emp_id=${empId}`);
        if (!requestsRes.ok) throw new Error("Failed to load request history");
        state.requests = await requestsRes.json();
        renderHistory(state.requests);
        renderRecentRequests(state.requests);
        
    } catch (err) {
        showToast("Error Loading Data", err.message, "error");
    }
}

// Fetch Pending Approvals (Manager view)
async function loadPendingApprovals() {
    if (!state.activeEmployee || state.activeEmployee.role !== 'manager') return;
    
    try {
        const res = await fetch(`${API_BASE}/pending`);
        if (!res.ok) throw new Error("Failed to load pending approvals");
        state.pendingApprovals = await res.json();
        
        // Update count badge
        elements.pendingCountBadge.textContent = state.pendingApprovals.length;
        elements.pendingCountBadge.style.display = state.pendingApprovals.length > 0 ? 'inline-block' : 'none';
        
        renderPendingApprovals(state.pendingApprovals);
    } catch (err) {
        showToast("Error", err.message, "error");
    }
}

// Render Leave Balances
function renderBalances(bal) {
    // Casual Leave
    const casualUsedVal = bal.casual_used;
    const casualTotalVal = bal.casual_total;
    const casualLeftVal = Math.max(0, casualTotalVal - casualUsedVal);
    elements.casualLeft.textContent = casualLeftVal;
    elements.casualUsed.textContent = casualUsedVal;
    elements.casualTotal.textContent = casualTotalVal;
    setProgress(elements.casualRing, casualLeftVal / casualTotalVal);
    
    // Sick Leave
    const sickUsedVal = bal.sick_used;
    const sickTotalVal = bal.sick_total;
    const sickLeftVal = Math.max(0, sickTotalVal - sickUsedVal);
    elements.sickLeft.textContent = sickLeftVal;
    elements.sickUsed.textContent = sickUsedVal;
    elements.sickTotal.textContent = sickTotalVal;
    setProgress(elements.sickRing, sickLeftVal / sickTotalVal);
    
    // Annual Leave
    const annualUsedVal = bal.annual_used;
    const annualTotalVal = bal.annual_total;
    const annualLeftVal = Math.max(0, annualTotalVal - annualUsedVal);
    elements.annualLeft.textContent = annualLeftVal;
    elements.annualUsed.textContent = annualUsedVal;
    elements.annualTotal.textContent = annualTotalVal;
    setProgress(elements.annualRing, annualLeftVal / annualTotalVal);
}

// Set Progress on Ring
function setProgress(circleElement, percent) {
    // Clamp percent between 0 and 1
    const p = Math.max(0, Math.min(1, percent));
    const offset = CIRCUMFERENCE - (p * CIRCUMFERENCE);
    circleElement.style.strokeDashoffset = offset;
}

// Render Recent Requests (Dashboard Card)
function renderRecentRequests(reqs) {
    const recent = reqs.slice(0, 4); // Get top 4 recent requests
    
    if (recent.length === 0) {
        elements.recentRequestsContainer.innerHTML = `
            <div class="empty-state">
                <i class="fa-solid fa-folder-open"></i>
                <p>No recent requests found</p>
            </div>`;
        return;
    }
    
    elements.recentRequestsContainer.innerHTML = recent.map(req => {
        const badgeClass = getBadgeClass(req.status);
        const iconClass = getIconClass(req.leave_type);
        return `
            <div class="request-item">
                <div class="req-left">
                    <div class="req-type-row">
                        <i class="${iconClass}" style="color: ${getLeaveColor(req.leave_type)}"></i>
                        <span class="req-type">${req.leave_type} Leave</span>
                        <span class="req-days">${req.days} Day${req.days > 1 ? 's' : ''}</span>
                    </div>
                    <span class="req-dates">${formatDate(req.start_date)} → ${formatDate(req.end_date)}</span>
                </div>
                <div class="req-right">
                    <span class="status-badge ${badgeClass}">${req.status}</span>
                </div>
            </div>`;
    }).join('');
}

// Render Full Leave History (History Tab Table)
function renderHistory(reqs) {
    if (reqs.length === 0) {
        elements.historyTableBody.innerHTML = `
            <tr>
                <td colspan="8" style="text-align: center; padding: 40px; color: var(--text-muted);">
                    <i class="fa-solid fa-hourglass-empty" style="font-size: 2rem; margin-bottom: 12px; display: block; opacity: 0.3;"></i>
                    No leave requests found in history
                </td>
            </tr>`;
        return;
    }
    
    elements.historyTableBody.innerHTML = reqs.map(req => {
        const badgeClass = getBadgeClass(req.status);
        const canCancel = req.status === 'PENDING';
        
        let actionsHtml = '';
        if (canCancel) {
            actionsHtml = `
                <button class="btn btn-secondary btn-sm cancel-req-btn" data-req-id="${req.id}">
                    <i class="fa-solid fa-ban"></i> Cancel
                </button>`;
        }
        
        const approvedByText = req.approved_by ? `Manager #${req.approved_by}` : '—';
        
        return `
            <tr class="history-row" data-status="${req.status}">
                <td>#${req.id}</td>
                <td><strong>${capitalize(req.leave_type)}</strong></td>
                <td>${formatDate(req.start_date)} to ${formatDate(req.end_date)}</td>
                <td>${req.days} working day${req.days > 1 ? 's' : ''}</td>
                <td style="max-width: 250px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap;" title="${req.reason}">${req.reason}</td>
                <td><span class="status-badge ${badgeClass}">${req.status}</span></td>
                <td>${approvedByText}</td>
                <td class="actions-cell">${actionsHtml}</td>
            </tr>`;
    }).join('');
    
    // Bind click events to Cancel buttons
    document.querySelectorAll('.cancel-req-btn').forEach(btn => {
        btn.addEventListener('click', async (e) => {
            const reqId = btn.getAttribute('data-req-id');
            if (confirm(`Are you sure you want to cancel leave request #${reqId}?`)) {
                await cancelLeaveRequest(reqId);
            }
        });
    });
}

// Render Pending Approvals (Manager view)
function renderPendingApprovals(pending) {
    if (pending.length === 0) {
        elements.pendingApprovalsContainer.innerHTML = `
            <div class="empty-state" style="grid-column: 1 / -1; padding: 60px;">
                <i class="fa-solid fa-square-check" style="color: var(--secondary); font-size: 3rem;"></i>
                <h3>All Clear!</h3>
                <p>No pending leave requests require your action.</p>
            </div>`;
        return;
    }
    
    elements.pendingApprovalsContainer.innerHTML = pending.map(req => {
        const nameInitials = req.employee_name.split(' ').map(n => n[0]).join('').toUpperCase();
        return `
            <div class="approval-card">
                <div class="approval-card-header">
                    <div class="avatar">${nameInitials}</div>
                    <div>
                        <h4>${req.employee_name}</h4>
                        <p>${req.department || 'Staff'} • Employee ID #${req.employee_id}</p>
                    </div>
                </div>
                <div class="approval-details">
                    <div class="approval-detail-row">
                        <span>Leave Type</span>
                        <strong>${req.leave_type}</strong>
                    </div>
                    <div class="approval-detail-row">
                        <span>Period</span>
                        <strong>${formatDate(req.start_date)} to ${formatDate(req.end_date)}</strong>
                    </div>
                    <div class="approval-detail-row">
                        <span>Working Days</span>
                        <strong>${req.days} days</strong>
                    </div>
                    <div class="approval-reason">
                        "${req.reason}"
                    </div>
                </div>
                <div class="approval-actions">
                    <button class="btn btn-danger reject-btn" data-req-id="${req.id}"><i class="fa-solid fa-xmark"></i> Reject</button>
                    <button class="btn btn-success approve-btn" data-req-id="${req.id}"><i class="fa-solid fa-check"></i> Approve</button>
                </div>
            </div>`;
    }).join('');
    
    // Bind events to Approve / Reject buttons
    document.querySelectorAll('.approve-btn').forEach(btn => {
        btn.addEventListener('click', async () => {
            const reqId = btn.getAttribute('data-req-id');
            await handleApprovalAction(reqId, 'approve');
        });
    });
    
    document.querySelectorAll('.reject-btn').forEach(btn => {
        btn.addEventListener('click', async () => {
            const reqId = btn.getAttribute('data-req-id');
            await handleApprovalAction(reqId, 'reject');
        });
    });
}

// Handle Approve / Reject Actions
async function handleApprovalAction(requestId, action) {
    if (!state.activeEmployee || state.activeEmployee.role !== 'manager') return;
    
    try {
        const res = await fetch(`${API_BASE}/${action}`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                manager_id: state.activeEmployee.id,
                request_id: parseInt(requestId)
            })
        });
        
        const data = await res.json();
        
        if (!res.ok) {
            throw new Error(data.error || `Failed to ${action} request`);
        }
        
        showToast("Success", `Request #${requestId} has been ${action === 'approve' ? 'APPROVED' : 'REJECTED'}.`, "success");
        
        // Reload approvals list
        await loadPendingApprovals();
        // If manager is viewing their own data as well, reload it
        await refreshEmployeeData();
        
    } catch (err) {
        showToast("Action Failed", err.message, "error");
    }
}

async function submitLeaveRequest(isDedicated = false) {
    if (!state.activeEmployee) return;
    
    const leaveType = isDedicated ? elements.dedicatedLeaveTypeSelect.value : elements.leaveTypeSelect.value;
    const start = isDedicated ? elements.dedicatedStartDateInput.value : elements.startDateInput.value;
    const end = isDedicated ? elements.dedicatedEndDateInput.value : elements.endDateInput.value;
    const reason = isDedicated ? elements.dedicatedReasonTextarea.value.trim() : elements.reasonTextarea.value.trim();
    
    const submitBtn = isDedicated ? elements.dedicatedSubmitBtn : elements.submitBtn;
    const requestForm = isDedicated ? elements.dedicatedRequestForm : elements.leaveRequestForm;
    const calcBox = isDedicated ? elements.dedicatedDaysCalcBox : elements.daysCalcBox;

    // Local pre-validation
    if (new Date(start) > new Date(end)) {
        showToast("Validation Error", "Start date must be on or before end date.", "error");
        return;
    }
    
    if (new Date(start) < new Date(new Date().setHours(0,0,0,0))) {
        showToast("Validation Error", "Start date cannot be in the past.", "error");
        return;
    }
    
    // Check if weekend days count is 0
    const workingDays = countWorkingDays(start, end);
    if (workingDays === 0) {
        showToast("Validation Error", "The selected date range falls entirely on weekends.", "error");
        return;
    }
    
    try {
        // Set loading state on submit button
        submitBtn.disabled = true;
        submitBtn.innerHTML = `<i class="fa-solid fa-circle-notch fa-spin"></i> Submitting...`;
        
        const res = await fetch(`${API_BASE}/submit`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                employee_id: state.activeEmployee.id,
                leave_type: leaveType,
                start_date: start,
                end_date: end,
                reason: reason
            })
        });
        
        const data = await res.json();
        
        if (!res.ok) {
            throw new Error(data.error || "Submission failed");
        }
        
        showToast(
            "Success", 
            `Leave request #${data.request_id} submitted for ${data.days} working days.`, 
            "success"
        );
        
        // Clear form
        requestForm.reset();
        calcBox.style.display = 'none';
        
        // Sync both forms
        if (isDedicated) {
            elements.leaveRequestForm.reset();
            elements.daysCalcBox.style.display = 'none';
        } else {
            elements.dedicatedRequestForm.reset();
            elements.dedicatedDaysCalcBox.style.display = 'none';
        }
        
        // Refresh balances, histories, and approvals
        await refreshEmployeeData();
        if (state.activeEmployee.role === 'manager') {
            await loadPendingApprovals();
        }
        
        // Switch to history tab to view submission
        switchTab('history');
        
    } catch (err) {
        showToast("Submission Failed", err.message, "error");
    } finally {
        submitBtn.disabled = false;
        submitBtn.innerHTML = `<span>Submit Request</span> <i class="fa-solid fa-arrow-right"></i>`;
    }
}

// Cancel Leave Request
async function cancelLeaveRequest(requestId) {
    if (!state.activeEmployee) return;
    
    try {
        const res = await fetch(`${API_BASE}/cancel`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                employee_id: state.activeEmployee.id,
                request_id: parseInt(requestId)
            })
        });
        
        const data = await res.json();
        
        if (!res.ok) {
            throw new Error(data.error || "Cancellation failed");
        }
        
        showToast("Cancelled", `Request #${requestId} cancelled. Refunded ${data.refunded_days} days.`, "success");
        
        // Refresh balance & history
        await refreshEmployeeData();
        
        // If employee is manager, refresh approvals list just in case
        if (state.activeEmployee.role === 'manager') {
            await loadPendingApprovals();
        }
    } catch (err) {
        showToast("Cancellation Failed", err.message, "error");
    }
}

// Filter History Rows
function filterHistory(filter) {
    const rows = document.querySelectorAll('.history-row');
    rows.forEach(row => {
        const status = row.getAttribute('data-status');
        if (filter === 'all' || status === filter) {
            row.style.display = 'table-row';
        } else {
            row.style.display = 'none';
        }
    });
}

// Utility: Count working days (excluding Saturday & Sunday)
function countWorkingDays(startDateStr, endDateStr) {
    if (!startDateStr || !endDateStr) return 0;
    const start = new Date(startDateStr);
    const end = new Date(endDateStr);
    if (start > end) return 0;
    
    let count = 0;
    let cur = new Date(start);
    while (cur <= end) {
        const day = cur.getDay(); // 0 = Sunday, 6 = Saturday
        if (day !== 0 && day !== 6) {
            count++;
        }
        cur.setDate(cur.getDate() + 1);
    }
    return count;
}

// Toast Notification helper
function showToast(title, message, type = 'info') {
    const toast = document.createElement('div');
    toast.className = `toast ${type}`;
    
    const iconClass = type === 'success' ? 'fa-solid fa-circle-check' : 
                      type === 'error' ? 'fa-solid fa-triangle-exclamation' : 
                      'fa-solid fa-circle-info';
                      
    toast.innerHTML = `
        <div class="toast-icon"><i class="${iconClass}"></i></div>
        <div class="toast-content">
            <div class="toast-title">${title}</div>
            <div class="toast-message">${message}</div>
        </div>
        <button class="toast-close"><i class="fa-solid fa-xmark"></i></button>
    `;
    
    elements.toastWrapper.appendChild(toast);
    
    // Close button event
    const closeBtn = toast.querySelector('.toast-close');
    closeBtn.addEventListener('click', () => removeToast(toast));
    
    // Auto remove after 5 seconds
    setTimeout(() => {
        removeToast(toast);
    }, 5000);
}

function removeToast(toast) {
    toast.classList.add('removing');
    toast.addEventListener('transitionend', () => {
        toast.remove();
    });
}

// Helper: Status Badges
function getBadgeClass(status) {
    switch (status.toUpperCase()) {
        case 'PENDING': return 'pending';
        case 'APPROVED': return 'approved';
        case 'REJECTED': return 'rejected';
        case 'CANCELLED': return 'cancelled';
        default: return 'cancelled';
    }
}

// Helper: FontAwesome icons for leave types
function getIconClass(type) {
    switch (type.toLowerCase()) {
        case 'casual': return 'fa-solid fa-umbrella-beach';
        case 'sick': return 'fa-solid fa-kit-medical';
        case 'annual': return 'fa-solid fa-plane';
        default: return 'fa-solid fa-calendar';
    }
}

// Helper: Color code for leave types
function getLeaveColor(type) {
    switch (type.toLowerCase()) {
        case 'casual': return 'var(--primary)';
        case 'sick': return 'var(--secondary)';
        case 'annual': return 'var(--tertiary)';
        default: return 'var(--text-main)';
    }
}

// Helper: Capitalize String
function capitalize(str) {
    return str.charAt(0).toUpperCase() + str.slice(1);
}

// Helper: Format Date string (YYYY-MM-DD) to friendly format
function formatDate(dateStr) {
    if (!dateStr) return '';
    const date = new Date(dateStr);
    return date.toLocaleDateString('en-US', { month: 'short', day: 'numeric', year: 'numeric' });
}


/* ── Profile Management CRUD Helpers ────────────────────────────── */

// Render Profiles Table
function renderProfilesTable() {
    fetch('/api/log', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ message: `renderProfilesTable called. Employees count: ${state.employees.length}` })
    });
    if (state.employees.length === 0) {
        elements.profilesTableBody.innerHTML = `
            <tr>
                <td colspan="7" style="text-align: center; padding: 40px; color: var(--text-muted);">
                    No profiles found.
                </td>
            </tr>`;
        return;
    }

    elements.profilesTableBody.innerHTML = state.employees.map(emp => {
        const isActive = state.activeEmployee && state.activeEmployee.id === emp.id;
        const activeBadge = isActive ? ' <span class="badge" style="background-color: var(--primary); font-size: 0.75rem; padding: 2px 6px; border-radius: 4px; display: inline-block; margin-left: 6px;">You</span>' : '';
        
        return `
            <tr>
                <td>#${emp.id}</td>
                <td><strong>${emp.name}</strong>${activeBadge}</td>
                <td>${emp.email}</td>
                <td>${emp.department}</td>
                <td><span class="status-badge ${emp.role === 'manager' ? 'approved' : 'pending'}" style="text-transform: capitalize;">${emp.role}</span></td>
                <td>${formatDate(emp.created_at)}</td>
                <td class="actions-cell">
                    <button class="action-btn-icon edit edit-profile-btn" data-emp-id="${emp.id}" title="Edit Profile">
                        <i class="fa-solid fa-pencil"></i>
                    </button>
                    <button class="action-btn-icon delete delete-profile-btn" data-emp-id="${emp.id}" title="Delete Profile">
                        <i class="fa-solid fa-trash-can"></i>
                    </button>
                </td>
            </tr>`;
    }).join('');

    // Bind Edit Buttons
    document.querySelectorAll('.edit-profile-btn').forEach(btn => {
        btn.addEventListener('click', () => {
            const empId = parseInt(btn.getAttribute('data-emp-id'));
            openProfileModal(empId);
        });
    });

    // Bind Delete Buttons
    document.querySelectorAll('.delete-profile-btn').forEach(btn => {
        btn.addEventListener('click', async () => {
            const empId = parseInt(btn.getAttribute('data-emp-id'));
            const emp = state.employees.find(e => e.id === empId);
            if (emp) {
                if (confirm(`Are you sure you want to delete profile for ${emp.name}? All their leave requests and balances will be permanently removed.`)) {
                    await deleteProfile(empId);
                }
            }
        });
    });
}

// Open Profile Modal (Create or Edit Mode)
function openProfileModal(employeeId = null) {
    elements.profileForm.reset();
    elements.modalPassword.value = "";
    
    if (employeeId) {
        const emp = state.employees.find(e => e.id === employeeId);
        if (!emp) return;
        
        elements.modalTitle.textContent = "Edit Employee Profile";
        elements.modalEmployeeId.value = emp.id;
        elements.modalName.value = emp.name;
        elements.modalEmail.value = emp.email;
        elements.modalDept.value = emp.department;
        elements.modalRole.value = emp.role;
    } else {
        elements.modalTitle.textContent = "Create Employee Profile";
        elements.modalEmployeeId.value = "";
    }
    
    elements.profileModal.style.display = 'flex';
}

// Close Profile Modal
function closeProfileModal() {
    elements.profileModal.style.display = 'none';
}

// Save Profile (Create / Update API call)
async function saveProfile() {
    if (!state.activeEmployee) return;

    const empIdStr = elements.modalEmployeeId.value;
    const name = elements.modalName.value.trim();
    const email = elements.modalEmail.value.trim();
    const department = elements.modalDept.value.trim();
    const role = elements.modalRole.value;
    const password = elements.modalPassword.value.trim();

    const payload = {
        manager_id: state.activeEmployee.id,
        name,
        email,
        department,
        role
    };

    if (password) {
        payload.password = password;
    }

    const isEdit = !!empIdStr;
    const endpoint = isEdit ? '/employees/update' : '/employees/create';
    
    if (isEdit) {
        payload.employee_id = parseInt(empIdStr);
    }

    try {
        elements.modalSubmitBtn.disabled = true;
        elements.modalSubmitBtn.textContent = "Saving...";

        const res = await fetch(`${API_BASE}${endpoint}`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(payload)
        });

        const data = await res.json();

        if (!res.ok) {
            throw new Error(data.error || "Failed to save profile");
        }

        showToast("Success", `Profile for ${name} saved successfully.`, "success");
        closeProfileModal();

        const currentActiveId = state.activeEmployee ? state.activeEmployee.id : null;

        await loadEmployeesListOnly();
        
        let newActiveEmployee = null;
        if (currentActiveId) {
            newActiveEmployee = state.employees.find(e => e.id === currentActiveId);
        }
        
        if (!newActiveEmployee && state.employees.length > 0) {
            newActiveEmployee = state.employees[0];
        }

        if (newActiveEmployee) {
            await setActiveEmployee(newActiveEmployee);
        }

        if (state.activeTab === 'profiles') {
            renderProfilesTable();
        }

    } catch (err) {
        showToast("Error Saving Profile", err.message, "error");
    } finally {
        elements.modalSubmitBtn.disabled = false;
        elements.modalSubmitBtn.textContent = "Save Profile";
    }
}

// Delete Profile API call
async function deleteProfile(employeeId) {
    if (!state.activeEmployee) return;

    try {
        const res = await fetch(`${API_BASE}/employees/delete`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ 
                manager_id: state.activeEmployee.id,
                employee_id: employeeId 
            })
        });

        const data = await res.json();

        if (!res.ok) {
            throw new Error(data.error || "Failed to delete profile");
        }

        showToast("Success", "Profile deleted successfully.", "success");

        const wasActive = state.activeEmployee && state.activeEmployee.id === employeeId;

        await loadEmployeesListOnly();

        if (wasActive) {
            if (state.employees.length > 0) {
                await setActiveEmployee(state.employees[0]);
            } else {
                state.activeEmployee = null;
                elements.profileName.textContent = "No Profiles";
                elements.profileRole.textContent = "—";
                elements.profileAvatar.textContent = "??";
            }
        } else {
            const currentActiveId = state.activeEmployee ? state.activeEmployee.id : null;
            if (currentActiveId) {
                const found = state.employees.find(e => e.id === currentActiveId);
                if (found) {
                    await setActiveEmployee(found);
                }
            }
        }

        if (state.activeTab === 'profiles') {
            renderProfilesTable();
        }

    } catch (err) {
        showToast("Error Deleting Profile", err.message, "error");
    }
}

// Helper to load employees without switching active user automatically
async function loadEmployeesListOnly() {
    try {
        const res = await fetch(`${API_BASE}/employees`);
        if (!res.ok) throw new Error("Failed to fetch employees");
        state.employees = await res.json();
        
        elements.employeeSelect.innerHTML = state.employees.map(emp => 
            `<option value="${emp.id}">${emp.name} (${emp.role})</option>`
        ).join('');
    } catch (err) {
        showToast("Error", err.message, "error");
    }
}

// Handle Login
async function handleLogin(email, password) {
    try {
        elements.loginSubmitBtn.disabled = true;
        elements.loginSubmitBtn.innerHTML = `<span>Signing In...</span> <i class="fa-solid fa-circle-notch fa-spin"></i>`;
        
        const res = await fetch(`${API_BASE}/login`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ email, password })
        });
        
        const data = await res.json();
        
        if (!res.ok) {
            throw new Error(data.error || "Login failed");
        }
        
        // Save session to localStorage
        localStorage.setItem('currentUser', JSON.stringify(data));
        
        // Reload employee lists
        await loadEmployees();
        
        // Set active user profile
        await setActiveEmployee(data);
        
        // Clear and hide login overlay
        elements.loginForm.reset();
        elements.loginBackdrop.style.display = 'none';
        
        showToast("Welcome", `Logged in successfully as ${data.name}!`, "success");
    } catch (err) {
        showToast("Login Failed", err.message, "error");
    } finally {
        elements.loginSubmitBtn.disabled = false;
        elements.loginSubmitBtn.innerHTML = `<span>Sign In</span> <i class="fa-solid fa-right-to-bracket"></i>`;
    }
}

// Handle Logout
function handleLogout() {
    localStorage.removeItem('currentUser');
    state.activeEmployee = null;
    elements.loginBackdrop.style.display = 'flex';
    showToast("Signed Out", "You have been logged out successfully.", "success");
}

// Save New Password API call
async function saveNewPassword() {
    if (!state.activeEmployee) return;

    const currentPassword = elements.changePwdCurrent.value.trim();
    const newPassword = elements.changePwdNew.value.trim();
    const confirmPassword = elements.changePwdConfirm.value.trim();

    if (newPassword.length < 6) {
        showToast("Validation Error", "New password must be at least 6 characters long.", "error");
        return;
    }

    if (newPassword !== confirmPassword) {
        showToast("Validation Error", "New password and confirmation do not match.", "error");
        return;
    }

    try {
        elements.changePwdSubmitBtn.disabled = true;
        elements.changePwdSubmitBtn.textContent = "Updating...";

        const res = await fetch(`${API_BASE}/change-password`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                employee_id: state.activeEmployee.id,
                current_password: currentPassword,
                new_password: newPassword
            })
        });

        const data = await res.json();

        if (!res.ok) {
            throw new Error(data.error || "Failed to update password");
        }

        showToast("Success", "Password updated successfully.", "success");
        elements.changePwdModal.style.display = 'none';
        elements.changePwdForm.reset();

    } catch (err) {
        showToast("Change Password Failed", err.message, "error");
    } finally {
        elements.changePwdSubmitBtn.disabled = false;
        elements.changePwdSubmitBtn.textContent = "Update Password";
    }
}

