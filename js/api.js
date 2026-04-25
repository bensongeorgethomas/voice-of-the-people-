// The API is usually on the same host/port. If not, fallback to 8003.
const API_URL = (window.location.port === "8003" || window.location.port === "5500") 
    ? window.location.origin 
    : "http://127.0.0.1:8003";

// Load shared mini chatbot widget once per page.
(function ensureCivicChatbot() {
    if (window.__civicChatbotLoaderAttached) return;
    window.__civicChatbotLoaderAttached = true;
    if (document.querySelector('script[src*="civic_chatbot.js"]')) return;

    const path = (window.location.pathname || "").toLowerCase();
    const src = (path.includes("/admin/") || path.includes("/userreports/") || path.includes("/worker_app/") || path.includes("/municipal_dashboard/"))
        ? "../js/civic_chatbot.js"
        : "js/civic_chatbot.js";

    const script = document.createElement("script");
    script.src = src;
    script.defer = true;
    script.setAttribute("data-civic-chatbot", "1");
    document.head.appendChild(script);
})();

function getAuthToken() {
    return localStorage.getItem('token') || localStorage.getItem('access_token');
}

function withAuthHeaders(headers = {}) {
    const token = getAuthToken();
    if (!token) return headers;
    return { ...headers, 'Authorization': `Bearer ${token}` };
}

function saveUserGeoContext(lat, lng, source = 'browser') {
    const latitude = Number(lat);
    const longitude = Number(lng);
    if (!Number.isFinite(latitude) || !Number.isFinite(longitude)) return null;

    const payload = {
        lat: latitude,
        lng: longitude,
        source,
        captured_at: new Date().toISOString()
    };
    localStorage.setItem('user_geo_context', JSON.stringify(payload));
    return payload;
}

function captureUserLocationForChatbot(options = {}) {
    const timeoutMs = Number(options.timeoutMs || 4000);
    const maximumAgeMs = Number(options.maximumAgeMs || 5 * 60 * 1000);

    return new Promise((resolve) => {
        if (!navigator.geolocation) {
            resolve(null);
            return;
        }

        navigator.geolocation.getCurrentPosition(
            (position) => {
                const saved = saveUserGeoContext(
                    position.coords.latitude,
                    position.coords.longitude,
                    'browser'
                );
                resolve(saved);
            },
            () => resolve(null),
            {
                enableHighAccuracy: false,
                timeout: timeoutMs,
                maximumAge: maximumAgeMs
            }
        );
    });
}

window.captureUserLocationForChatbot = captureUserLocationForChatbot;

async function login(email, password) {
    const formData = new FormData();
    formData.append('username', email);
    formData.append('password', password);

    try {
        const response = await fetch(`${API_URL}/auth/login`, {
            method: 'POST',
            body: formData
        });

        if (!response.ok) {
            const data = await response.json();
            handleError(data);
        }

        const data = await response.json();
        localStorage.setItem('access_token', data.access_token);
        localStorage.setItem('token', data.access_token); // FIX: Sync for other pages
        localStorage.setItem('role', data.role);
        localStorage.setItem('name', data.name);
        if (data.approval_status) {
            localStorage.setItem('approval_status', data.approval_status);
        } else {
            localStorage.removeItem('approval_status');
        }
        captureUserLocationForChatbot({ timeoutMs: 3500 }).catch(() => null);
        return data;
    } catch (error) {
        console.error("Login Error:", error);
        throw error;
    }
}

async function register(name, email, phone, password, role = "Citizen") {
    try {
        const response = await fetch(`${API_URL}/auth/register`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                name: name,
                email: email,
                phone: phone,
                password: password,
                role: role
            })
        });

        if (!response.ok) {
            const data = await response.json();
            handleError(data);
        }

        return await response.json();
    } catch (error) {
        console.error("Registration Error:", error);
        throw error;
    }
}

async function submitReport(category, description, severity, lat, long, imageFile) {
    const token = getAuthToken();

    if (!token) {
        alert("Please login first!");
        window.location.href = "userlogin.html";
        return;
    }

    const formData = new FormData();
    formData.append('category', category);
    formData.append('description', description);
    formData.append('severity', severity);
    formData.append('lat', lat || 0);
    formData.append('long', long || 0);
    if (imageFile) {
        formData.append('image', imageFile);
    }

    try {
        const response = await fetch(`${API_URL}/reports`, {
            method: 'POST',
            headers: withAuthHeaders(),
            body: formData
        });

        if (!response.ok) {
            const data = await response.json();
            handleError(data);
        }

        return await response.json();
    } catch (error) {
        console.error("Report Submission Error:", error);
        throw error;
    }
}

async function verifyReport(reportId, action, rating, reason) {
    const token = getAuthToken();

    // Construct body based on action
    const body = {
        action: action
    };
    if (rating) body.rating = rating;
    if (reason) body.reason = reason;

    try {
        const response = await fetch(`${API_URL}/reports/${reportId}/verify`, {
            method: 'POST',
            headers: {
                ...withAuthHeaders(),
                'Content-Type': 'application/json'
            },
            body: JSON.stringify(body)
        });

        if (!response.ok) {
            const data = await response.json();
            handleError(data);
        }
        return await response.json();
    } catch (error) {
        console.error("Verification Error:", error);
        throw error;
    }
}

function handleError(data) {
    let msg = 'An error occurred';
    if (data.detail) {
        if (typeof data.detail === 'string') {
            msg = data.detail;
        } else if (Array.isArray(data.detail)) {
            msg = data.detail.map(err => `${err.loc.join('.')}: ${err.msg}`).join('\n');
        } else {
            msg = JSON.stringify(data.detail);
        }
    }
    throw new Error(msg);
}

// Global function for dashboard feeds
async function fetchPriorityFeed() {
    try {
        const response = await fetch(`${API_URL}/reports/priority`, {
            headers: withAuthHeaders()
        });

        if (response.status === 401) {
            // Let the stats call handle the redirect to avoid double refresh,
            // or we could redirect here too.
            return [];
        }

        if (!response.ok) return [];
        return await response.json();
    } catch (e) {
        console.error(e);
        return [];
    }
}

async function fetchDashboardStats() {
    try {
        const response = await fetch(`${API_URL}/stats`, {
            headers: withAuthHeaders()
        });

        if (response.status === 401) {
            console.warn("Session expired. Redirecting to login.");
            logout();
            return null;
        }

        if (!response.ok) return null;
        return await response.json();
    } catch (e) {
        console.error(e);
        return null;
    }
}

// Fetch all reports for complaints list and map
async function fetchAllReports() {
    try {
        const response = await fetch(`${API_URL}/reports`, {
            headers: withAuthHeaders()
        });
        if (!response.ok) return [];
        return await response.json();
    } catch (e) {
        console.error('Error fetching reports:', e);
        return [];
    }
}

// Fetch all reports submitted by the current user
async function fetchMyReports() {
    try {
        console.log('Fetching /reports/me...');
        const token = getAuthToken();
        console.log('Tokens present:', !!token);
        const response = await fetch(`${API_URL}/reports/me`, {
            headers: withAuthHeaders()
        });
        console.log('Response status:', response.status);
        if (!response.ok) {
            console.warn('Fallback: /reports/me failed, fetching all reports and filtering by email');
            // Fallback: Fetch all reports and filter
            const allReportsReq = await fetch(`${API_URL}/reports`, { headers: withAuthHeaders() });
            if (!allReportsReq.ok) return [];
            const allReports = await allReportsReq.json();

            // Try to get user email
            const meReq = await fetch(`${API_URL}/auth/me`, { headers: withAuthHeaders() });
            if (!meReq.ok) return [];
            const me = await meReq.json();

            return allReports.filter(r => r.user_email === me.email);
        }
        const data = await response.json();
        console.log(`Fetched ${data.length} reports for current user.`);
        return data;
    } catch (e) {
        console.error('Error fetching my reports:', e);
        return [];
    }
}


async function fetchNearbyMunicipalities(lat, lng) {
    try {
        const response = await fetch(`${API_URL}/municipalities/nearby?lat=${lat}&long=${lng}&limit=6`);
        if (!response.ok) return [];
        return await response.json();
    } catch (e) {
        console.error('Error fetching municipalities:', e);
        return [];

    }
}


async function fetchCorporations() {
    try {
        const response = await fetch(`${API_URL}/municipalities/corporations`);
        if (!response.ok) return [];
        return await response.json();
    } catch (e) {
        console.error('Error fetching corporations:', e);
        return [];
    }
}

async function fetchWorkers() {
    try {
        const response = await fetch(`${API_URL}/workers`, {
            headers: withAuthHeaders()
        });
        if (!response.ok) return [];
        return await response.json();
    } catch (e) {
        console.error('Error fetching workers:', e);
        return [];
    }
}

async function fetchUsers() {
    try {
        const response = await fetch(`${API_URL}/users`, {
            headers: withAuthHeaders()
        });
        if (!response.ok) return [];
        return await response.json();
    } catch (e) {
        console.error('Error fetching users:', e);
        return [];
    }
}

async function assignTask(reportId, workerId) {
    try {
        const response = await fetch(`${API_URL}/reports/${reportId}/assign`, {
            method: 'POST',
            headers: {
                ...withAuthHeaders(),
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({ worker_id: workerId })
        });

        if (!response.ok) {
            const data = await response.json();
            handleError(data);
        }
        return await response.json();
    } catch (error) {
        console.error("Assignment Error:", error);
        throw error;
    }
}

// Global User Profile Sync
async function loadAndDisplayUser() {
    const token = getAuthToken();

    // If no token, we can't fetch profile. 
    // If we are on a protected page, we might want to redirect, but for now just return.
    if (!token) return;

    try {
        const response = await fetch(`${API_URL}/auth/me`, {
            headers: withAuthHeaders()
        });

        if (!response.ok) {
            if (response.status === 401) {
                console.warn("Session expired. Clearing token.");
                localStorage.removeItem('token');
                localStorage.removeItem('access_token');
                // Optional: Redirect to login if strictly required
                // window.location.href = 'userlogin.html';
            }
            return;
        }

        const user = await response.json();

        // Update UI Elements by ID (preferred)
        const paramMap = {
            'sidebar-user-name': user.name,
            'header-user-name': user.name,
            'sidebar-user-role': user.role,
            'header-user-role': user.role
        };

        for (const [id, value] of Object.entries(paramMap)) {
            const el = document.getElementById(id);
            if (el) el.textContent = value;
        }

        // Fallback: Text replacement for elements without IDs (legacy support)
        // This effectively replaces "Alex Johnson" everywhere if IDs are missing
        document.querySelectorAll('p, h2, div, span').forEach(el => {
            if (el.children.length === 0 && el.textContent.trim() === 'Alex Johnson') {
                el.textContent = user.name;
            }
        });

    } catch (error) {
        console.error("Failed to sync user profile", error);
    }
}

// Global Logout Function
async function logout() {
    try {
        const token = getAuthToken();
        if (token) {
            await fetch(`${API_URL}/auth/logout`, {
                method: 'POST',
                headers: { 'Authorization': `Bearer ${token}` }
            });
        }
    } catch(e) {
        console.error('Logout API error:', e);
    }

    localStorage.clear(); // Clears all session data for the domain

    // Smart redirect based on current location
    const path = window.location.pathname;
    const isInSubdir = path.includes('/userreports/') ||
        path.includes('/worker_app/') ||
        path.includes('/municipal_dashboard/');

    window.location.href = '/index.html';
}

async function updateMunicipalApproval(userId, action) {
    try {
        const response = await fetch(`${API_URL}/users/${userId}/municipal-approval`, {
            method: 'PATCH',
            headers: {
                ...withAuthHeaders(),
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({ action })
        });

        if (!response.ok) {
            const data = await response.json();
            handleError(data);
        }

        return await response.json();
    } catch (error) {
        console.error("Municipal approval update error:", error);
        throw error;
    }
}

async function deleteUserApi(userId) {
    try {
        const response = await fetch(`${API_URL}/users/${userId}`, {
            method: 'DELETE',
            headers: withAuthHeaders()
        });

        if (!response.ok) {
            const data = await response.json();
            handleError(data);
        }

        return await response.json();
    } catch (error) {
        console.error("Delete user error:", error);
        throw error;
    }
}

// Role-based intelligence helpers
async function fetchAdminIntelligence() {
    try {
        const response = await fetch(`${API_URL}/intelligence/admin`, {
            headers: withAuthHeaders()
        });
        if (!response.ok) return null;
        return await response.json();
    } catch (e) {
        console.error('Error fetching admin intelligence:', e);
        return null;
    }
}

async function fetchMunicipalIntelligenceFeed() {
    try {
        const response = await fetch(`${API_URL}/intelligence/municipal/feed`, {
            headers: withAuthHeaders()
        });
        if (!response.ok) return [];
        return await response.json();
    } catch (e) {
        console.error('Error fetching municipal intelligence:', e);
        return [];
    }
}

async function fetchWorkerIntelligenceTasks() {
    try {
        const response = await fetch(`${API_URL}/intelligence/worker/tasks`, {
            headers: withAuthHeaders()
        });
        if (!response.ok) return [];
        return await response.json();
    } catch (e) {
        console.error('Error fetching worker intelligence:', e);
        return [];
    }
}

async function fetchCitizenFeedback(reportId) {
    try {
        const response = await fetch(`${API_URL}/intelligence/citizen/reports/${reportId}`, {
            headers: withAuthHeaders()
        });
        if (!response.ok) return null;
        return await response.json();
    } catch (e) {
        console.error('Error fetching citizen feedback:', e);
        return null;
    }
}
