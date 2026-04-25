
// Access Control Guard
// Include this script on pages that require specific roles or protection

(function () {
    const token = localStorage.getItem('access_token');
    if (!token) {
        // Not logged in -> Redirect to login
        // Adjust path based on where this script is included from
        // Assuming this is used in root-level or sublevel files
        // We start with a check if we are already on the login page to avoid loops
        if (!window.location.href.includes('userlogin.html') && !window.location.href.includes('usersignup.html')) {
            window.location.href = '/html/userreports/userlogin.html'; // Absolute path approach or robust relative path needed
        }
        return;
    }

    const role = localStorage.getItem('role');
    const currentPath = window.location.pathname.toLowerCase();

    // RESTRICTION: Citizens cannot access pages OUTSIDE of 'userreports'
    if (role === 'Citizen') {
        if (!currentPath.includes('userreports')) {
            // User is outside their allowed zone
            alert("Restricted Access: Citizens are limited to the User Reports area.");
            // Redirect to their home base
            // We need to resolve the path correctly. 
            // If we are in root (d:/html/), userreports is ./userreports/
            // If we are deep, we might need absolute path logic or relative.
            // Safe bet:
            window.location.href = "/html/userreports/userpage.html";
        }
    }
})();
