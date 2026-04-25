const MESSAGES_API_BASE = "http://127.0.0.1:8003";
const MESSAGES_POLL_INTERVAL_MS = 5000;

(function initMessagingModule() {
    const state = {
        me: null,
        contacts: [],
        selectedContactId: null,
        pollHandle: null,
        config: {
            allowedRoles: [],
            loginRedirect: "/userreports/userlogin.html",
            forbiddenRedirect: "/userreports/userpage.html",
            emptyContactsText: "No available contacts for your role.",
            pageTitle: "Messages"
        }
    };

    function normalizeRole(role) {
        return String(role || "").trim();
    }

    function roleLabel(role) {
        const normalized = normalizeRole(role);
        if (normalized === "MunicipalAdmin") return "Municipal Admin";
        if (normalized === "FieldWorker") return "Field Worker";
        return normalized || "User";
    }

    function escapeHtml(text) {
        return String(text || "")
            .replace(/&/g, "&amp;")
            .replace(/</g, "&lt;")
            .replace(/>/g, "&gt;")
            .replace(/"/g, "&quot;")
            .replace(/'/g, "&#39;");
    }

    function getAuthToken() {
        return localStorage.getItem("token") || localStorage.getItem("access_token");
    }

    function buildHeaders(extra = {}) {
        const token = getAuthToken();
        const headers = { ...extra };
        if (token) {
            headers.Authorization = `Bearer ${token}`;
        }
        return headers;
    }

    function redirectTo(path) {
        window.location.href = path;
    }

    function formatTime(isoText) {
        if (!isoText) return "";
        const parsed = new Date(isoText);
        if (Number.isNaN(parsed.getTime())) return "";
        return parsed.toLocaleString([], {
            month: "short",
            day: "numeric",
            hour: "2-digit",
            minute: "2-digit"
        });
    }

    async function apiGet(path) {
        const response = await fetch(`${MESSAGES_API_BASE}${path}`, {
            headers: buildHeaders()
        });
        if (response.status === 401 || response.status === 403) {
            redirectTo(state.config.loginRedirect);
            return null;
        }
        if (!response.ok) {
            const data = await response.json().catch(() => ({}));
            throw new Error(data.detail || `Request failed: ${response.status}`);
        }
        return response.json();
    }

    async function apiPost(path, body) {
        const response = await fetch(`${MESSAGES_API_BASE}${path}`, {
            method: "POST",
            headers: buildHeaders({ "Content-Type": "application/json" }),
            body: JSON.stringify(body)
        });
        if (response.status === 401 || response.status === 403) {
            const data = await response.json().catch(() => ({}));
            throw new Error(data.detail || "Not authorized");
        }
        if (!response.ok) {
            const data = await response.json().catch(() => ({}));
            throw new Error(data.detail || `Request failed: ${response.status}`);
        }
        return response.json();
    }

    function setText(id, value) {
        const element = document.getElementById(id);
        if (element) {
            element.textContent = value;
        }
    }

    function setHtml(id, value) {
        const element = document.getElementById(id);
        if (element) {
            element.innerHTML = value;
        }
    }

    function findContactById(contactId) {
        return state.contacts.find((entry) => entry.id === contactId) || null;
    }

    function renderContacts() {
        const container = document.getElementById("contact-list");
        const emptyEl = document.getElementById("contacts-empty");
        if (!container) return;

        if (!state.contacts.length) {
            container.innerHTML = "";
            if (emptyEl) {
                emptyEl.textContent = state.config.emptyContactsText;
                emptyEl.classList.remove("hidden");
            }
            setText("conversation-title", "No contact selected");
            setText("conversation-meta", state.config.emptyContactsText);
            setHtml("message-stream", `<p class="text-sm text-slate-500">${escapeHtml(state.config.emptyContactsText)}</p>`);
            return;
        }

        if (emptyEl) emptyEl.classList.add("hidden");

        container.innerHTML = state.contacts.map((contact) => {
            const isActive = contact.id === state.selectedContactId;
            const cardClasses = isActive
                ? "border-primary bg-blue-50/80 text-slate-900"
                : "border-slate-200 bg-white text-slate-700 hover:border-blue-300";
            return `
                <button
                    type="button"
                    data-contact-id="${contact.id}"
                    class="w-full text-left border rounded-xl px-3 py-3 transition ${cardClasses}"
                >
                    <p class="font-semibold truncate">${escapeHtml(contact.name || "Unknown User")}</p>
                    <p class="text-xs text-slate-500">${escapeHtml(roleLabel(contact.role))}</p>
                </button>
            `;
        }).join("");

        container.querySelectorAll("button[data-contact-id]").forEach((button) => {
            button.addEventListener("click", () => {
                const id = Number(button.getAttribute("data-contact-id"));
                if (!Number.isFinite(id)) return;
                if (id === state.selectedContactId) return;
                state.selectedContactId = id;
                renderContacts();
                loadConversation();
            });
        });
    }

    function renderMessages(messages) {
        const stream = document.getElementById("message-stream");
        if (!stream) return;

        if (!Array.isArray(messages) || !messages.length) {
            stream.innerHTML = `
                <div class="h-full flex items-center justify-center text-center">
                    <p class="text-sm text-slate-500">No messages yet. Start the conversation.</p>
                </div>
            `;
            return;
        }

        stream.innerHTML = messages.map((message) => {
            const mine = state.me && message.sender_id === state.me.id;
            const wrapper = mine ? "justify-end" : "justify-start";
            const bubble = mine
                ? "bg-primary text-white rounded-br-md"
                : "bg-white border border-slate-200 text-slate-800 rounded-bl-md";
            const sender = mine ? "You" : (message.sender_name || "User");
            return `
                <div class="flex ${wrapper}">
                    <div class="max-w-[78%]">
                        <div class="text-[11px] text-slate-500 mb-1 ${mine ? "text-right" : "text-left"}">
                            ${escapeHtml(sender)} • ${escapeHtml(formatTime(message.created_at))}
                        </div>
                        <div class="px-3 py-2 rounded-2xl ${bubble} break-words whitespace-pre-wrap">
                            ${escapeHtml(message.content)}
                        </div>
                    </div>
                </div>
            `;
        }).join("");

        stream.scrollTop = stream.scrollHeight;
    }

    async function loadConversation() {
        if (!state.selectedContactId) return;
        const contact = findContactById(state.selectedContactId);
        setText("conversation-title", contact ? contact.name : "Conversation");
        setText("conversation-meta", contact ? roleLabel(contact.role) : "Loading...");

        try {
            const messages = await apiGet(`/messages?with_user_id=${state.selectedContactId}&limit=500`);
            if (messages === null) return;
            renderMessages(messages);
            setText("chat-status", `Synced at ${new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" })}`);
        } catch (error) {
            console.error("Failed to load messages:", error);
            setHtml("message-stream", `<p class="text-sm text-rose-500">${escapeHtml(error.message)}</p>`);
        }
    }

    async function loadContacts() {
        try {
            const contacts = await apiGet("/messages/contacts");
            if (contacts === null) return;
            state.contacts = Array.isArray(contacts) ? contacts : [];
            if (!state.selectedContactId && state.contacts.length) {
                state.selectedContactId = state.contacts[0].id;
            } else if (state.selectedContactId && !findContactById(state.selectedContactId)) {
                state.selectedContactId = state.contacts.length ? state.contacts[0].id : null;
            }
            renderContacts();
            if (state.selectedContactId) {
                await loadConversation();
            }
        } catch (error) {
            console.error("Failed to load contacts:", error);
            setText("contacts-empty", error.message || "Failed to load contacts");
            const emptyEl = document.getElementById("contacts-empty");
            if (emptyEl) emptyEl.classList.remove("hidden");
        }
    }

    async function loadMe() {
        const me = await apiGet("/auth/me");
        if (me === null) return null;
        state.me = me;
        setText("current-user-name", me.name || "User");
        setText("current-user-role", roleLabel(me.role));
        return me;
    }

    function startPolling() {
        if (state.pollHandle) {
            clearInterval(state.pollHandle);
        }
        state.pollHandle = setInterval(() => {
            if (!state.selectedContactId) return;
            loadConversation().catch(() => null);
        }, MESSAGES_POLL_INTERVAL_MS);
    }

    function stopPolling() {
        if (state.pollHandle) {
            clearInterval(state.pollHandle);
            state.pollHandle = null;
        }
    }

    function bindComposer() {
        const form = document.getElementById("message-form");
        const input = document.getElementById("message-input");
        if (!form || !input) return;

        form.addEventListener("submit", async (event) => {
            event.preventDefault();
            const text = String(input.value || "").trim();
            if (!text || !state.selectedContactId) return;

            const submitBtn = document.getElementById("send-btn");
            if (submitBtn) submitBtn.disabled = true;
            input.disabled = true;

            try {
                await apiPost("/messages", {
                    recipient_id: state.selectedContactId,
                    content: text
                });
                input.value = "";
                await loadConversation();
            } catch (error) {
                console.error("Failed to send message:", error);
                alert(error.message || "Failed to send message");
            } finally {
                input.disabled = false;
                if (submitBtn) submitBtn.disabled = false;
                input.focus();
            }
        });
    }

    function guardRoleAccess() {
        const token = getAuthToken();
        if (!token) {
            redirectTo(state.config.loginRedirect);
            return false;
        }

        const currentRole = normalizeRole(localStorage.getItem("role"));
        if (Array.isArray(state.config.allowedRoles) && state.config.allowedRoles.length) {
            if (currentRole && !state.config.allowedRoles.includes(currentRole)) {
                redirectTo(state.config.forbiddenRedirect);
                return false;
            }
        }

        if (currentRole === "MunicipalAdmin") {
            const approval = normalizeRole(localStorage.getItem("approval_status"));
            if (approval && approval !== "Approved") {
                redirectTo(state.config.loginRedirect);
                return false;
            }
        }

        return true;
    }

    async function initMessagesPage() {
        const pageConfig = window.MESSAGE_PAGE_CONFIG || {};
        state.config = { ...state.config, ...pageConfig };

        setText("page-title", state.config.pageTitle || "Messages");

        if (!guardRoleAccess()) return;
        bindComposer();
        const me = await loadMe();
        if (!me) return;
        if (Array.isArray(state.config.allowedRoles) && state.config.allowedRoles.length) {
            if (!state.config.allowedRoles.includes(normalizeRole(me.role))) {
                redirectTo(state.config.forbiddenRedirect);
                return;
            }
        }
        await loadContacts();
        startPolling();
    }

    window.addEventListener("beforeunload", stopPolling);
    document.addEventListener("DOMContentLoaded", initMessagesPage);
})();
