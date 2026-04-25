const API_BASE = 'http://127.0.0.1:8003';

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

// Auth Guard
function authGuard() {
    const token = localStorage.getItem('token');
    if (!token) {
        window.location.href = '/userreports/userlogin.html';
        return null;
    }
    return token;
}

// Common Headers
function getHeaders() {
    const token = authGuard();
    return {
        'Authorization': `Bearer ${token}`,
        'Content-Type': 'application/json'
    };
}

// Fetch Dashboard Stats
async function fetchDashboardStats() {
    try {
        const response = await fetch(`${API_BASE}/stats`, { headers: getHeaders() });
        if (response.status === 401) { logout(); return; }
        if (!response.ok) throw new Error('Failed to fetch stats');
        return await response.json();
    } catch (error) {
        console.error('Error fetching dashboard stats:', error);
        return { pending: 0, resolved: 0, high_priority: 0, active_workers: 0 };
    }
}

async function fetchMunicipalIntelligenceFeed() {
    try {
        const response = await fetch(`${API_BASE}/intelligence/municipal/feed`, { headers: getHeaders() });
        if (response.status === 401) { logout(); return; }
        if (!response.ok) throw new Error('Failed to fetch municipal intelligence');
        return await response.json();
    } catch (error) {
        console.error('Error fetching municipal intelligence:', error);
        return [];
    }
}

async function fetchReportsRaw() {
    const response = await fetch(`${API_BASE}/reports`, { headers: getHeaders() });
    if (response.status === 401) { logout(); throw new Error('Unauthorized'); }
    if (!response.ok) throw new Error('Failed to fetch reports');
    return await response.json();
}

// Fetch All Complaints
async function fetchComplaints() {
    try {
        const [reports, intelligence] = await Promise.all([
            fetchReportsRaw(),
            fetchMunicipalIntelligenceFeed()
        ]);
        const intelById = new Map(intelligence.map((row) => [row.report_id, row.action_view]));
        return reports.map((r) => ({
            ...r,
            action_view: intelById.get(r.id) || null
        }));
    } catch (error) {
        console.error('Error fetching complaints:', error);
        return [];
    }
}

async function fetchReportEvents(reportId) {
    try {
        const response = await fetch(`${API_BASE}/reports/${reportId}/events`, { headers: getHeaders() });
        if (response.status === 401) { logout(); throw new Error('Unauthorized'); }
        if (!response.ok) {
            const data = await response.json().catch(() => ({}));
            throw new Error(data.detail || 'Failed to fetch report events');
        }
        return await response.json();
    } catch (error) {
        console.error('Error fetching report events:', error);
        return [];
    }
}

// Fetch High Priority Issues (AI Feed)
async function fetchPriorityFeed() {
    try {
        const [reports, intelligence] = await Promise.all([
            fetchReportsRaw(),
            fetchMunicipalIntelligenceFeed()
        ]);
        const intelById = new Map(intelligence.map((row) => [row.report_id, row.action_view]));
        return reports
            .map((r) => ({
                ...r,
                action_view: intelById.get(r.id) || null
            }))
            .filter((r) => {
                const priority = r.action_view?.priority || r.ai_priority;
                return priority === 'High';
            })
            .slice(0, 5);
    } catch (error) {
        console.error('Error fetching priority feed:', error);
        return [];
    }
}

// Fetch Workers
async function fetchWorkers() {
    try {
        const response = await fetch(`${API_BASE}/workers`, { headers: getHeaders() });
        if (response.status === 401) { logout(); return; }
        if (!response.ok) throw new Error('Failed to fetch workers');
        return await response.json();
    } catch (error) {
        console.error('Error fetching workers:', error);
        return [];
    }
}

// Assign Task
async function assignTask(complaintId, workerId) {
    try {
        const response = await fetch(`${API_BASE}/reports/${complaintId}/assign`, {
            method: 'POST',
            headers: getHeaders(),
            body: JSON.stringify({ worker_id: workerId })
        });
        if (!response.ok) {
            const data = await response.json();
            throw new Error(data.detail || 'Failed to assign task');
        }
        return await response.json();
    } catch (error) {
        console.error('Error assigning task:', error);
        throw error;
    }
}

// Logout
function logout() {
    localStorage.clear(); // Single Sign-Out
    window.location.href = '/index.html';
}
