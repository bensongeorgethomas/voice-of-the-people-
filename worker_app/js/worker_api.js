const API_BASE = 'http://127.0.0.1:8003';
const WORKER_LOGIN_PAGE = 'worker_login.html';
let __authRedirectInFlight = false;

async function safeReadJson(response) {
    try {
        return await response.json();
    } catch {
        return null;
    }
}

function redirectToWorkerLogin() {
    if (__authRedirectInFlight) return;
    __authRedirectInFlight = true;
    const pathname = window.location.pathname || '';
    if (!pathname.endsWith(WORKER_LOGIN_PAGE)) {
        window.location.href = WORKER_LOGIN_PAGE;
    }
}

function clearWorkerSession() {
    localStorage.removeItem('token');
    localStorage.removeItem('worker_name');
    localStorage.removeItem('worker_email');
    localStorage.removeItem('worker_department');
    // Clear attendance / shift state so the timer resets on next login
    localStorage.removeItem('shift_start');
    localStorage.removeItem('attendance_date');
    localStorage.removeItem('attendance_checked_in');
    localStorage.removeItem('totalBreakMs');
    localStorage.removeItem('breakStart');
}

function handleAuthFailure(response) {
    if (response.status !== 401 && response.status !== 403) return false;
    clearWorkerSession();
    redirectToWorkerLogin();
    return true;
}

// Load shared mini chatbot widget once per page.
(function ensureCivicChatbot() {
    if (window.__civicChatbotLoaderAttached) return;
    window.__civicChatbotLoaderAttached = true;
    if (document.querySelector('script[data-civic-chatbot="1"]')) return;

    const path = (window.location.pathname || "").toLowerCase();
    const src = (path.includes("/userreports/") || path.includes("/worker_app/") || path.includes("/municipal_dashboard/"))
        ? "../js/civic_chatbot.js"
        : "js/civic_chatbot.js";

    const script = document.createElement("script");
    script.src = src;
    script.defer = true;
    script.setAttribute("data-civic-chatbot", "1");
    document.head.appendChild(script);
})();

// ==========================================
// AUTHENTICATION
// ==========================================

// Register Worker
async function registerWorker(name, email, password, phone, department) {
    try {
        const response = await fetch(`${API_BASE}/auth/register`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                name: name,
                email: email,
                password: password,
                phone: phone,
                role: "FieldWorker",
                department: department
            })
        });

        const data = await safeReadJson(response);
        if (!response.ok) {
            throw new Error(data?.detail || data?.message || 'Registration failed');
        }
        return data;
    } catch (error) {
        console.error('Registration error:', error);
        throw error;
    }
}

// Auth Guard - Redirects if not logged in
function authGuard() {
    const token = localStorage.getItem('token');
    if (!token) {
        redirectToWorkerLogin();
        return null;
    }
    return token;
}

// Common Headers
function getHeaders(options = {}) {
    const includeContentType = options.includeContentType !== false;
    const token = localStorage.getItem('token');
    const headers = {};
    if (token) {
        headers['Authorization'] = `Bearer ${token}`;
    }
    if (includeContentType) {
        headers['Content-Type'] = 'application/json';
    }
    return headers;
}

// Login
async function login(email, password) {
    try {
        const formData = new FormData();
        formData.append('username', email);
        formData.append('password', password);

        const response = await fetch(`${API_BASE}/auth/login`, {
            method: 'POST',
            body: formData
        });

        const data = await safeReadJson(response);
        if (!response.ok) {
            throw new Error(data?.detail || data?.message || 'Login failed');
        }

        // Use loose check for string 'FieldWorker'
        if (data.role !== 'FieldWorker') {
            throw new Error('Unauthorized: Field Workers only');
        }

        localStorage.setItem('token', data.access_token);
        localStorage.setItem('worker_name', data.name);
        if (data.email) {
            localStorage.setItem('worker_email', data.email);
        }
        if (data.department) {
            localStorage.setItem('worker_department', data.department);
        }
        return true;
    } catch (error) {
        console.error('Login error:', error);
        throw error;
    }
}

// Logout
async function logout() {
    // Stop the attendance timer using the dedicated stop function (defined in attendance.html)
    if (typeof window.__stopAttendanceTimer === 'function') {
        window.__stopAttendanceTimer();
    } else {
        // Fallback: clear by ID if the dedicated function isn't loaded
        if (window.__attendanceTimerInterval) {
            clearInterval(window.__attendanceTimerInterval);
            window.__attendanceTimerInterval = null;
        }
    }

    try {
        const token = localStorage.getItem('token');
        if (token) {
            // Hit backend to clear shift_start
            await fetch(`${API_BASE}/auth/logout`, {
                method: 'POST',
                headers: { 'Authorization': `Bearer ${token}` }
            });
        }
    } catch (e) {
        console.error('Logout error:', e);
    }

    clearWorkerSession();
    window.location.href = '/index.html';
}

// ==========================================
// TASKS & REPORTS
// ==========================================

// Fetch Assigned Tasks
async function fetchMyTasks() {
    try {
        const token = authGuard();
        if (!token) return [];

        console.log("fetchMyTasks: Fetching from API...");
        const [tasksResult, intelResult] = await Promise.allSettled([
            fetch(`${API_BASE}/reports/assigned/me`, { headers: getHeaders() }),
            fetch(`${API_BASE}/intelligence/worker/tasks`, { headers: getHeaders() })
        ]);
        console.log("fetchMyTasks: API responses received", { tasksResult, intelResult });

        let tasks = [];
        let intelTasks = [];

        if (tasksResult.status === 'fulfilled') {
            const response = tasksResult.value;
            if (handleAuthFailure(response)) return [];
            const parsedTasks = response.ok ? await safeReadJson(response) : [];
            tasks = Array.isArray(parsedTasks) ? parsedTasks : [];
        } else {
            console.error('Assigned tasks request failed:', tasksResult.reason);
        }

        if (intelResult.status === 'fulfilled') {
            const response = intelResult.value;
            if (handleAuthFailure(response)) return [];
            const parsedIntel = response.ok ? await safeReadJson(response) : [];
            intelTasks = Array.isArray(parsedIntel) ? parsedIntel : [];
        } else {
            console.error('Intelligence tasks request failed:', intelResult.reason);
        }

        const intelById = new Map(intelTasks.map((t) => [t.report_id, t]).filter(([id]) => id !== undefined && id !== null));

        return tasks.map((task) => {
            if (!task || typeof task !== 'object') return task;
            const intel = intelById.get(task.id);
            if (!intel) return task;

            return {
                ...task,
                // Core
                description: intel.summary || task.description,
                ai_priority: intel.priority || task.ai_priority,
                severity: intel.severity_score ? Math.round(intel.severity_score) : task.severity,
                // Expanded Intel
                department: intel.department,
                safety_flag: !!intel.safety_flag,
                labels: intel.labels || [], // New
                scene_description: intel.scene_description || null, // New
                incident_type: intel.incident_type || null, // New
                environmental_context: intel.environmental_context || null, // New
                root_cause_analysis: intel.root_cause_analysis || null // Ensure this passes if needed, though likely already in 'task.civic_analysis' 
            };
        });
    } catch (error) {
        console.error('Error fetching tasks:', error);
        return [];
    }
}

// Update Status
async function updateTaskStatus(reportId, newStatus) {
    try {
        const token = authGuard();
        if (!token) throw new Error('Not authenticated');

        const response = await fetch(`${API_BASE}/reports/${reportId}/status`, {
            method: 'PATCH',
            headers: getHeaders(),
            body: JSON.stringify({ status: newStatus })
        });

        if (handleAuthFailure(response)) {
            throw new Error('Session expired. Please log in again.');
        }

        const data = await safeReadJson(response);
        if (!response.ok) {
            throw new Error(data?.detail || data?.message || 'Failed to update status');
        }
        return data;
    } catch (error) {
        console.error('Error updating status:', error);
        throw error;
    }
}

// Upload Proof
async function uploadProof(reportId, file) {
    try {
        const token = authGuard();
        if (!token) throw new Error('Not authenticated');
        if (!file) throw new Error('No file selected');

        const formData = new FormData();
        formData.append('file', file);

        const response = await fetch(`${API_BASE}/reports/${reportId}/proof`, {
            method: 'POST',
            headers: {
                'Authorization': `Bearer ${token}`
            },
            body: formData
        });

        if (handleAuthFailure(response)) {
            throw new Error('Session expired. Please log in again.');
        }

        const data = await safeReadJson(response);
        if (!response.ok) {
            throw new Error(data?.detail || data?.message || 'Failed to upload proof');
        }
        return data;
    } catch (error) {
        console.error('Error uploading proof:', error);
        throw error;
    }
}

// Helper: Get Severity Color
function getSeverityColor(severity, aiPriority) {
    if (aiPriority === 'High') return 'bg-rose-500 text-white';
    if (severity >= 8) return 'bg-red-600 text-white';
    if (severity >= 5) return 'bg-orange-500 text-white';
    return 'bg-blue-500 text-white';
}

// Fetch Worker Stats
async function fetchWorkerStats() {
    try {
        const token = authGuard();
        if (!token) {
            return {
                total_assignments: 0,
                resolved_count: 0,
                pending_count: 0,
                completion_rate: 0
            };
        }

        const response = await fetch(`${API_BASE}/workers/stats/me`, { headers: getHeaders() });
        if (handleAuthFailure(response)) {
            return {
                total_assignments: 0,
                resolved_count: 0,
                pending_count: 0,
                completion_rate: 0
            };
        }

        const data = await safeReadJson(response);
        if (!response.ok) throw new Error(data?.detail || data?.message || 'Failed to fetch stats');
        return data || {
            total_assignments: 0,
            resolved_count: 0,
            pending_count: 0,
            completion_rate: 0
        };
    } catch (error) {
        console.error('Error fetching stats:', error);
        return {
            total_assignments: 0,
            resolved_count: 0,
            pending_count: 0,
            completion_rate: 0
        };
    }
}

// ==========================================
// GAMIFICATION LOGIC (MISSING PART FIXED)
// ==========================================

// Estimate XP for a task based on severity and priority
function estimateTaskXP(task) {
    let base = 50;
    if (task.severity) base += (task.severity * 10);
    if (task.ai_priority === 'High') base += 50;
    return base;
}

// Build the Fantasy Profile for the HUD
function buildWorkerFantasyProfile(stats, tasks) {
    const safeStats = stats && typeof stats === 'object' ? stats : {};
    const safeTasks = Array.isArray(tasks) ? tasks : [];

    // 1. Calculate XP (If backend doesn't track it, calculate from resolved)
    const xpPerResolve = 150;
    const resolvedCount = Number(safeStats.resolved_count) || 0;
    const totalAssignments = Number(safeStats.total_assignments) || 0;
    const completionRateRaw = Number(safeStats.completion_rate) || 0;
    const completionRate = Math.max(0, Math.min(100, Math.round(completionRateRaw)));
    const currentXp = resolvedCount * xpPerResolve;

    // 2. Level Logic
    // Level 1: 0-1000, Level 2: 1000-2000, etc.
    const level = Math.floor(currentXp / 1000) + 1;
    const nextLevelXp = level * 1000;
    const currentLevelBase = (level - 1) * 1000;
    const levelProgress = currentXp - currentLevelBase;

    // Prevent division by zero
    const progressPercent = Math.min(100, Math.max(0, (levelProgress / 1000) * 100));

    // 3. Rank Titles
    const ranks = ["Rookie", "Scout", "Field Agent", "Specialist", "Vanguard", "Elite", "Legend"];
    // Increase rank every 2 levels
    const rankIndex = Math.min(ranks.length - 1, Math.floor((level - 1) / 2));
    const rankTitle = ranks[rankIndex];

    // 4. Skills (Mocked based on real stats)
    const skills = [
        { name: "Efficiency", value: completionRate, icon: "speed" },
        { name: "Reliability", value: 85 + (resolvedCount % 15), icon: "verified" },
        { name: "Endurance", value: Math.min(100, (totalAssignments * 5)), icon: "battery_charging_full" },
        { name: "Precision", value: 92, icon: "hub" }
    ];

    // 5. Accomplishments (Badges)
    const accomplishments = [
        { name: "First Response", detail: "Resolve 1st Task", icon: "flag", unlocked: resolvedCount >= 1 },
        { name: "Problem Solver", detail: "Resolve 5 Tasks", icon: "build", unlocked: resolvedCount >= 5 },
        { name: "City Guardian", detail: "Resolve 25 Tasks", icon: "shield", unlocked: resolvedCount >= 25 },
        { name: "Speed Demon", detail: "100% Completion", icon: "bolt", unlocked: completionRate >= 95 && totalAssignments > 5 }
    ];

    return {
        totalXp: currentXp,
        rankTitle: rankTitle,
        levelInfo: {
            level: level,
            currentLevelXp: currentXp,
            nextLevelXp: nextLevelXp,
            progressPercent: progressPercent
        },
        unlockedCount: accomplishments.filter(a => a.unlocked).length,
        taskCount: safeTasks.length,
        accomplishments: accomplishments
    };
}

// ==========================================
// DYNAMIC SIDEBAR
// ==========================================
function loadWorkerSidebar() {
    const container = document.getElementById('worker-sidebar-container');
    if (!container) return;

    fetch('sidebar.html')
        .then(response => {
            if (!response.ok) throw new Error('Network response was not ok');
            return response.text();
        })
        .then(html => {
            container.innerHTML = html;

            // Apply active highlighing based on current URL path
            const currentPath = window.location.pathname.split('/').pop() || 'task_list.html';
            const basePath = currentPath.split('?')[0];

            const links = container.querySelectorAll('.nav-link');
            links.forEach(link => {
                const allowedPages = (link.getAttribute('data-page') || '').split(' ');
                const isReview = basePath.startsWith('review') && allowedPages.includes('review.html');
                
                if (allowedPages.includes(basePath) || isReview) {
                    link.classList.remove('text-slate-500', 'hover:bg-slate-50');
                    link.classList.add('bg-blue-50', 'text-blue-600');
                    const icon = link.querySelector('.icon');
                    if (icon && ['calendar_month', 'event_busy', 'payments', 'assignment'].includes(icon.innerText.trim())) {
                        icon.classList.add('filled');
                    }
                }
            });
        })
        .catch(error => {
            console.error('Failed to load sidebar structure from sidebar.html:', error);
            container.innerHTML = '<div class="p-4 text-sm text-red-500">Failed to load sidebar. Please ensure you are running this app through a local web server (like Live Server or Python HTTP Server) rather than directly from the file system (file://) so it can securely fetch sidebar.html</div>';
        });
}

document.addEventListener('DOMContentLoaded', () => {
    loadWorkerSidebar();
});
