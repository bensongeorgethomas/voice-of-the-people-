// Admin Guard Script
// Usage: Include this script in the <head> of admin-only pages.
// It will immediately redirect if the user is not an Admin.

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

(function () {
    const token = localStorage.getItem('token') || localStorage.getItem('access_token');
    const role = localStorage.getItem('role');
    const approvalStatus = localStorage.getItem('approval_status');

    // 1. Check if logged in
    if (!token) {
        console.warn("AdminGuard: No token found. Redirecting to login.");
        window.location.href = '/index.html'; // Root-relative path to handle any depth
        return;
    }

    // 2. Role-based access by area
    const path = (window.location.pathname || window.location.href).toLowerCase();
    const isMunicipalArea = path.includes('municipal_dashboard');

    const allowedRoles = isMunicipalArea
        ? ['MunicipalAdmin']
        : ['Admin'];

    if (!allowedRoles.includes(role)) {
        console.warn("AdminGuard: Access denied for role:", role);
        alert("Access Denied: Admin privileges required.");
        window.location.href = '/userreports/userpage.html';
        return;
    }

    if (isMunicipalArea && role === 'MunicipalAdmin' && approvalStatus !== 'Approved') {
        console.warn("AdminGuard: MunicipalAdmin is not approved.");
        alert("Your municipal admin account is not approved.");
        window.location.href = '/index.html';
        return;
    }

    console.log("AdminGuard: Access granted.");
})();

function logout() {
    localStorage.clear();
    // Use root-relative path so this works from /municipal_dashboard/ or root
    window.location.href = '/index.html';
}
