(function () {
    if (window.__civicChatbotInitialized) return;
    window.__civicChatbotInitialized = true;

    const API_BASE = "http://127.0.0.1:8003";

    // ─── Language Configuration ───────────────────────────────────────────────
    const LANGUAGES = {
        "en-IN": { name: "English",   nativeName: "English"   },
        "hi-IN": { name: "Hindi",     nativeName: "हिन्दी"      },
        "ml-IN": { name: "Malayalam", nativeName: "മലയാളം"     },
        "ta-IN": { name: "Tamil",     nativeName: "தமிழ்"      },
        "te-IN": { name: "Telugu",    nativeName: "తెలుగు"     },
        "kn-IN": { name: "Kannada",   nativeName: "ಕನ್ನಡ"      },
        "bn-IN": { name: "Bengali",   nativeName: "বাংলা"      },
        "mr-IN": { name: "Marathi",   nativeName: "मराठी"      },
        "gu-IN": { name: "Gujarati",  nativeName: "ગુજરાતી"    },
        "pa-IN": { name: "Punjabi",   nativeName: "ਪੰਜਾਬੀ"    },
        "or-IN": { name: "Odia",      nativeName: "ଓଡ଼ିଆ"      }
    };

    // Translations for all hardcoded UI/fallback strings
    // Add more languages as needed — keys match LANGUAGES above
    const T = {
        "en-IN": {
            ready: "Civic Assistant ready. Type 'help' for commands.",
            empty: "Please type a request.",
            ctxError: "Could not load chatbot context from server.",
            noHear: "Sorry, I could not hear that properly.",
            voiceError: "Voice services unavailable. Please try again.",
            locUnavail: "Location unavailable. Allow browser location permission and try again.",
            locFail: "Could not refresh nearby municipal locations right now.",
            locating: "Locating...",
            nearbyBtn: "Use my current location for nearby municipals",
            noNearby: "No nearby municipal locations found.",
            nearbyTitle: "Nearby municipal locations:",
            noWorkers: "No free workers currently.",
            workersTitle: "Free workers:",
            noRoleAccess: "Nearby municipal locations are not included in your role view.",
            noTasks: "You have no active tasks assigned.",
            noTasksNav: "You have no active tasks assigned. No destinations to navigate to.",
            taskDest: "🧭 Your Task Destinations:",
            taskNav: "Type the task number (e.g., \"1\") for full details & directions.",
            taskNotFound: (n, total) => `Task #${n} not found. You have ${total} active tasks.`,
            yourTasks: "Your Active Assignments:",
            taskTypeTip: "Type a number for full details, or type \"where to go\" for directions.",
            noFeedback: "No recent report found for feedback.",
            feedbackError: "Could not load your report feedback.",
            helpAdmin: "Try: overview, risk score, user problems, free workers, safety checks.",
            helpMuni: "Try: user problems, free workers, urgent problems.",
            helpWorker: "Try: safety checks, critical tasks, where to go.",
            helpCitizen: "Try: free workers, nearby municipal locations, my report feedback.",
            greetWorker: (name) => `Namaskaram ${name}. Please select your preferred language from the top. How can I assist you with your tasks today?`,
            adminFallback: "Admin queries: overview, risk score, user problems, free workers, safety checks.",
            muniFallback: "Municipal queries: user problems, urgent problems, free workers.",
            workerFallback: "Worker queries: tasks, where to go, safety checks, critical tasks.",
            citizenFallback: "Citizen queries: free workers, nearby municipal locations, report status.",
            voiceOn: "🔊 Voice On",
            voiceOff: "🔇 Voice Off",
            transcribing: "Transcribing...",
            inputPlaceholder: "Ask about priority, hotspot, tasks...",
            noProblems: "No active user problems.",
            urgentProblems: "Urgent user problems:",
            allProblems: "User problems:",
            noAlerts: "No critical safety alerts.",
            safetyAlerts: "Safety alerts:",
            criticalTasks: (n) => `Critical tasks: ${n}`,
            riskScore: (s) => `Municipality risk score: ${s}`,
            overview: (r, p, w, n, c) => `Risk score: ${r}\nOpen user problems: ${p}\nFree workers: ${w}\nNearby municipal locations: ${n}\nCritical safety tasks: ${c}`,
            noCoords: "(Exact coordinates unavailable)",
            taskDetail: (id) => `Task #${id}:`,
            taskDesc: "📝 Description:",
            taskStatus: "📊 Status:",
            taskPriority: "Priority:",
            taskAI: "🤖 AI Action:",
            taskAIAnalysis: "🤖 AI Analysis:",
            taskSafety: "Safety:",
            taskSafetyFlagged: "⚠️ Flagged",
            taskSafetyStd: "Standard",
            taskDest2: "📍 Destination:",
            taskDirections: "🧭 Get Directions (Google Maps)",
            taskViewMap: "📌 View on Map",
        },
        "ml-IN": {
            ready: "സിവിക് അസിസ്റ്റന്റ് തയ്യാർ. കമാൻഡുകൾക്ക് 'help' ടൈപ്പ് ചെയ്യുക.",
            empty: "ദയവായി ഒരു അഭ്യർത്ഥന ടൈപ്പ് ചെയ്യുക.",
            ctxError: "സർവറിൽ നിന്ന് ഡേറ്റ ലോഡ് ചെയ്യാൻ കഴിഞ്ഞില്ല.",
            noHear: "ക്ഷമിക്കണം, ഞാൻ ശരിയായി കേൾക്കാൻ കഴിഞ്ഞില്ല.",
            voiceError: "ശബ്ദ സേവനം ലഭ്യമല്ല. വീണ്ടും ശ്രമിക്കുക.",
            locUnavail: "ലൊക്കേഷൻ ലഭ്യമല്ല. ബ്രൗസർ ലൊക്കേഷൻ അനുമതി നൽകി വീണ്ടും ശ്രമിക്കുക.",
            locFail: "ഇപ്പോൾ അടുത്തുള്ള മുനിസിപ്പൽ ഓഫീസുകൾ റിഫ്രഷ് ചെയ്യാൻ കഴിഞ്ഞില്ല.",
            locating: "ലൊക്കേഷൻ കണ്ടെത്തുന്നു...",
            nearbyBtn: "അടുത്തുള്ള മുനിസിപ്പൽ ഓഫീസ് കാണാൻ എന്റെ ലൊക്കേഷൻ ഉപയോഗിക്കുക",
            noNearby: "അടുത്തുള്ള മുനിസിപ്പൽ ഓഫീസുകൾ കണ്ടെത്തിയില്ല.",
            nearbyTitle: "അടുത്തുള്ള മുനിസിപ്പൽ ഓഫീസുകൾ:",
            noWorkers: "ഇപ്പോൾ ലഭ്യമായ ജോലിക്കാർ ഇല്ല.",
            workersTitle: "ലഭ്യമായ ജോലിക്കാർ:",
            noRoleAccess: "അടുത്തുള്ള മുനിസിപ്പൽ ഓഫീസുകൾ നിങ്ങളുടെ റോൾ വ്യൂവിൽ ഉൾപ്പെടുന്നില്ല.",
            noTasks: "നിങ്ങൾക്ക് നിലവിൽ ടാസ്‌ക്കുകൾ നൽകിയിട്ടില്ല.",
            noTasksNav: "നിങ്ങൾക്ക് നിലവിൽ ടാസ്‌ക്കുകൾ ഇല്ല. നാവിഗേറ്റ് ചെയ്യാൻ ലൊക്കേഷൻ ഇല്ല.",
            taskDest: "🧭 നിങ്ങളുടെ ടാസ്‌ക് ലൊക്കേഷനുകൾ:",
            taskNav: "വിശദ വിവരങ്ങൾക്ക് നമ്പർ ടൈപ്പ് ചെയ്യുക (ഉദാ: \"1\").",
            taskNotFound: (n, total) => `ടാസ്‌ക് #${n} കണ്ടെത്തിയില്ല. നിങ്ങൾക്ക് ${total} ടാസ്‌ക്കുകൾ ഉണ്ട്.`,
            yourTasks: "നിങ്ങളുടെ ടാസ്‌ക്കുകൾ:",
            taskTypeTip: "വിശദ വിവരങ്ങൾക്ക് ഒരു നമ്പർ ടൈപ്പ് ചെയ്യുക, അല്ലെങ്കിൽ \"where to go\" ടൈപ്പ് ചെയ്യുക.",
            noFeedback: "ഫീഡ്‌ബാക്കിനായി സമീപകാല റിപ്പോർട്ട് ഒന്നും കണ്ടെത്തിയില്ല.",
            feedbackError: "നിങ്ങളുടെ റിപ്പോർട്ട് ഫീഡ്‌ബാക്ക് ലോഡ് ചെയ്യാൻ കഴിഞ്ഞില്ല.",
            helpAdmin: "ശ്രമിക്കുക: overview, risk score, user problems, free workers, safety checks.",
            helpMuni: "ശ്രമിക്കുക: user problems, free workers, urgent problems.",
            helpWorker: "ശ്രമിക്കുക: safety checks, critical tasks, where to go.",
            helpCitizen: "ശ്രമിക്കുക: free workers, nearby municipal locations, my report feedback.",
            greetWorker: (name) => `നമസ്കാരം ${name}. മുകളിൽ നിന്ന് നിങ്ങളുടെ ഭാഷ തിരഞ്ഞെടുക്കുക. ഇന്ന് ഞാൻ നിങ്ങളെ എങ്ങനെ സഹായിക്കണം?`,
            adminFallback: "അഡ്മിൻ ചോദ്യങ്ങൾ: overview, risk score, user problems, free workers, safety checks.",
            muniFallback: "മുനിസിപ്പൽ ചോദ്യങ്ങൾ: user problems, urgent problems, free workers.",
            workerFallback: "ജോലിക്കാർക്കുള്ള ചോദ്യങ്ങൾ: tasks, where to go, safety checks, critical tasks.",
            citizenFallback: "പൗര ചോദ്യങ്ങൾ: free workers, nearby municipal locations, report status.",
            voiceOn: "🔊 ശബ്ദം ഓൺ",
            voiceOff: "🔇 ശബ്ദം ഓഫ്",
            transcribing: "ട്രാൻസ്ക്രൈബ് ചെയ്യുന്നു...",
            inputPlaceholder: "പ്രശ്നം, ടാസ്‌ക്, ലൊക്കേഷൻ ചോദിക്കൂ...",
            noProblems: "സജീവ പ്രശ്നങ്ങൾ ഇല്ല.",
            urgentProblems: "അടിയന്തര പ്രശ്നങ്ങൾ:",
            allProblems: "ഉപഭോക്തൃ പ്രശ്നങ്ങൾ:",
            noAlerts: "ഗുരുതരമായ സേഫ്റ്റി അലേർട്ടുകൾ ഇല്ല.",
            safetyAlerts: "സേഫ്റ്റി അലേർട്ടുകൾ:",
            criticalTasks: (n) => `ഗുരുതര ടാസ്‌ക്കുകൾ: ${n}`,
            riskScore: (s) => `മുനിസിപ്പാലിറ്റി റിസ്ക് സ്കോർ: ${s}`,
            overview: (r, p, w, n, c) => `റിസ്ക് സ്കോർ: ${r}\nതുറന്ന പ്രശ്നങ്ങൾ: ${p}\nലഭ്യമായ ജോലിക്കാർ: ${w}\nഅടുത്ത ഓഫീസുകൾ: ${n}\nഗുരുതര ടാസ്‌ക്കുകൾ: ${c}`,
            noCoords: "(കൃത്യമായ കോർഡിനേറ്റ്സ് ലഭ്യമല്ല)",
            taskDetail: (id) => `ടാസ്‌ക് #${id}:`,
            taskDesc: "📝 വിവരണം:",
            taskStatus: "📊 നില:",
            taskPriority: "മുൻഗണന:",
            taskAI: "🤖 AI നിർദ്ദേശം:",
            taskAIAnalysis: "🤖 AI വിശകലനം:",
            taskSafety: "സുരക്ഷ:",
            taskSafetyFlagged: "⚠️ അടയാളപ്പെടുത്തിയിട്ടുണ്ട്",
            taskSafetyStd: "സാധാരണ",
            taskDest2: "📍 ലക്ഷ്യസ്ഥാനം:",
            taskDirections: "🧭 ദിശ കാണുക (Google Maps)",
            taskViewMap: "📌 മാപ്പിൽ കാണുക",
        },
        "hi-IN": {
            ready: "सिविक असिस्टेंट तैयार है। कमांड के लिए 'help' टाइप करें।",
            empty: "कृपया एक अनुरोध टाइप करें।",
            ctxError: "सर्वर से डेटा लोड नहीं हो सका।",
            noHear: "क्षमा करें, मैं ठीक से सुन नहीं पाया।",
            voiceError: "वॉइस सेवा उपलब्ध नहीं है। फिर से प्रयास करें।",
            locUnavail: "लोकेशन उपलब्ध नहीं। ब्राउज़र लोकेशन अनुमति दें और फिर प्रयास करें।",
            locFail: "अभी पास के नगर पालिका कार्यालय रिफ्रेश नहीं हो सके।",
            locating: "लोकेशन ढूंढ रहे हैं...",
            nearbyBtn: "नगर पालिकाओं के लिए मेरी वर्तमान लोकेशन उपयोग करें",
            noNearby: "पास में कोई नगर पालिका कार्यालय नहीं मिला।",
            nearbyTitle: "पास के नगर पालिका कार्यालय:",
            noWorkers: "अभी कोई मुक्त कार्यकर्ता नहीं है।",
            workersTitle: "मुक्त कार्यकर्ता:",
            noRoleAccess: "पास के नगर पालिका स्थान आपके रोल व्यू में शामिल नहीं हैं।",
            noTasks: "आपके पास कोई सक्रिय कार्य नहीं है।",
            noTasksNav: "आपके पास कोई सक्रिय कार्य नहीं है। नेविगेट करने के लिए कोई गंतव्य नहीं।",
            taskDest: "🧭 आपके कार्य गंतव्य:",
            taskNav: "पूरी जानकारी के लिए नंबर टाइप करें (जैसे \"1\")।",
            taskNotFound: (n, total) => `कार्य #${n} नहीं मिला। आपके ${total} सक्रिय कार्य हैं।`,
            yourTasks: "आपके सक्रिय कार्य:",
            taskTypeTip: "पूरी जानकारी के लिए नंबर टाइप करें, या \"where to go\" टाइप करें।",
            noFeedback: "फ़ीडबैक के लिए कोई हाल की रिपोर्ट नहीं मिली।",
            feedbackError: "आपकी रिपोर्ट फ़ीडबैक लोड नहीं हो सकी।",
            helpAdmin: "प्रयास करें: overview, risk score, user problems, free workers, safety checks.",
            helpMuni: "प्रयास करें: user problems, free workers, urgent problems.",
            helpWorker: "प्रयास करें: safety checks, critical tasks, where to go.",
            helpCitizen: "प्रयास करें: free workers, nearby municipal locations, my report feedback.",
            greetWorker: (name) => `नमस्कार ${name}। ऊपर से अपनी पसंदीदा भाषा चुनें। आज मैं आपके कार्यों में कैसे मदद कर सकता हूँ?`,
            adminFallback: "एडमिन प्रश्न: overview, risk score, user problems, free workers, safety checks.",
            muniFallback: "नगर पालिका प्रश्न: user problems, urgent problems, free workers.",
            workerFallback: "कार्यकर्ता प्रश्न: tasks, where to go, safety checks, critical tasks.",
            citizenFallback: "नागरिक प्रश्न: free workers, nearby municipal locations, report status.",
            voiceOn: "🔊 आवाज़ चालू",
            voiceOff: "🔇 आवाज़ बंद",
            transcribing: "ट्रांसक्राइब हो रहा है...",
            inputPlaceholder: "प्राथमिकता, हॉटस्पॉट, कार्य के बारे में पूछें...",
            noProblems: "कोई सक्रिय उपयोगकर्ता समस्याएं नहीं।",
            urgentProblems: "अत्यावश्यक समस्याएं:",
            allProblems: "उपयोगकर्ता समस्याएं:",
            noAlerts: "कोई गंभीर सुरक्षा चेतावनी नहीं।",
            safetyAlerts: "सुरक्षा चेतावनी:",
            criticalTasks: (n) => `महत्वपूर्ण कार्य: ${n}`,
            riskScore: (s) => `नगर पालिका जोखिम स्कोर: ${s}`,
            overview: (r, p, w, n, c) => `जोखिम स्कोर: ${r}\nखुली समस्याएं: ${p}\nमुक्त कार्यकर्ता: ${w}\nपास के स्थान: ${n}\nमहत्वपूर्ण कार्य: ${c}`,
            noCoords: "(सटीक निर्देशांक उपलब्ध नहीं)",
            taskDetail: (id) => `कार्य #${id}:`,
            taskDesc: "📝 विवरण:",
            taskStatus: "📊 स्थिति:",
            taskPriority: "प्राथमिकता:",
            taskAI: "🤖 AI सुझाव:",
            taskAIAnalysis: "🤖 AI विश्लेषण:",
            taskSafety: "सुरक्षा:",
            taskSafetyFlagged: "⚠️ चिह्नित",
            taskSafetyStd: "सामान्य",
            taskDest2: "📍 गंतव्य:",
            taskDirections: "🧭 दिशाएं देखें (Google Maps)",
            taskViewMap: "📌 मानचित्र पर देखें",
        }
    };

    // Fallback to English for any key not translated in a given language
    function t(langCode, key, ...args) {
        const langT = T[langCode] || T["en-IN"];
        const val = langT[key] !== undefined ? langT[key] : (T["en-IN"][key]);
        if (typeof val === "function") return val(...args);
        return val;
    }

    function getActiveLang() {
        const el = document.getElementById("civic-chatbot-lang");
        return el ? el.value : "en-IN";
    }

    function getLanguageName(code) {
        return LANGUAGES[code]?.name || "English";
    }

    // ─── Auth & API Helpers ────────────────────────────────────────────────────
    function getToken() {
        return localStorage.getItem("token") || localStorage.getItem("access_token");
    }

    function getRole() {
        const savedRole = localStorage.getItem("role");
        if (savedRole) return savedRole;
        const path = (window.location.pathname || "").toLowerCase();
        if (path.includes("admin_dashboard") || path.includes("/admin")) return "Admin";
        if (path.includes("municipal_dashboard")) return "MunicipalAdmin";
        if (path.includes("worker_app")) return "FieldWorker";
        return "Citizen";
    }

    function getAuthHeaders() {
        const token = getToken();
        return token ? { Authorization: `Bearer ${token}` } : {};
    }

    async function fetchJson(path, options = {}) {
        const requestOptions = {
            method: options.method || "GET",
            headers: {
                ...getAuthHeaders(),
                "Content-Type": "application/json",
                ...(options.headers || {})
            }
        };
        if (options.body !== undefined) requestOptions.body = options.body;
        const response = await fetch(`${API_BASE}${path}`, requestOptions);
        if (!response.ok) throw new Error(`HTTP ${response.status}`);
        return response.json();
    }

    // ─── Geo Context ───────────────────────────────────────────────────────────
    function getStoredGeoContext() {
        const raw = localStorage.getItem("user_geo_context");
        if (!raw) return null;
        try {
            const context = JSON.parse(raw);
            const lat = Number(context.lat);
            const lng = Number(context.lng);
            if (Number.isFinite(lat) && Number.isFinite(lng)) return { lat, lng };
        } catch (_err) {}
        return null;
    }

    function getStoredReportContext() {
        const raw = localStorage.getItem("last_report_context");
        if (!raw) return null;
        try {
            const context = JSON.parse(raw);
            const lat = Number(context?.lat);
            const lng = Number(context?.lng);
            if (Number.isFinite(lat) && Number.isFinite(lng)) return { lat, lng };
        } catch (_err) {}
        return null;
    }

    async function ensureGeoContext(forceRefresh = false) {
        const cached = getStoredGeoContext();
        if (!forceRefresh && cached) return cached;
        if (!navigator.geolocation) return null;

        return new Promise((resolve) => {
            navigator.geolocation.getCurrentPosition(
                (position) => {
                    const loc = {
                        lat: Number(position.coords.latitude),
                        lng: Number(position.coords.longitude)
                    };
                    if (Number.isFinite(loc.lat) && Number.isFinite(loc.lng)) {
                        localStorage.setItem("user_geo_context", JSON.stringify({
                            ...loc, source: "chatbot", captured_at: new Date().toISOString()
                        }));
                        resolve(loc);
                        return;
                    }
                    resolve(null);
                },
                () => resolve(null),
                { enableHighAccuracy: false, timeout: 4000, maximumAge: 5 * 60 * 1000 }
            );
        });
    }

    async function buildChatbotContextPath() {
        const geoContext = getStoredGeoContext() || await ensureGeoContext();
        if (geoContext) return `/intelligence/chatbot/context?latitude=${geoContext.lat}&longitude=${geoContext.lng}`;
        const reportContext = getStoredReportContext();
        if (reportContext) return `/intelligence/chatbot/context?latitude=${reportContext.lat}&longitude=${reportContext.lng}`;
        return "/intelligence/chatbot/context";
    }

    function shouldForceMunicipalitiesOnly() {
        return (window.location.pathname || "").toLowerCase().includes("userreports");
    }

    function filterMunicipalitiesOnly(locations) {
        return (Array.isArray(locations) ? locations : []).filter((location) => {
            const type = String(location?.type || "").trim().toLowerCase();
            const name = String(location?.name || "").trim().toLowerCase();
            if (type.includes("corporation") || name.includes("corporation")) return false;
            if (!type) return !name || name.includes("municipality");
            return type === "municipality" || name.includes("municipality");
        });
    }

    // ─── Styles ────────────────────────────────────────────────────────────────
    function addStyles() {
        const style = document.createElement("style");
        style.textContent = `
            .civic-chatbot-wrap {
                position: fixed;
                right: 16px;
                bottom: 16px;
                z-index: 9999;
                font-family: "Public Sans", sans-serif;
                display: flex;
                flex-direction: column;
                align-items: flex-end;
            }
            .civic-chatbot-launcher {
                min-width: 220px;
                max-width: 280px;
                padding: 10px 12px;
                border: none;
                border-radius: 14px;
                background: linear-gradient(135deg, #0f172a 0%, #1e40af 100%);
                color: #fff;
                cursor: pointer;
                box-shadow: 0 14px 34px rgba(15, 23, 42, 0.35);
                display: flex;
                align-items: center;
                gap: 10px;
                text-align: left;
            }
            .civic-chatbot-launcher:hover {
                transform: translateY(-1px);
                transition: transform 140ms ease;
            }
            .civic-chatbot-launcher-mark {
                width: 30px;
                height: 30px;
                border-radius: 8px;
                background: rgba(255, 255, 255, 0.16);
                display: flex;
                align-items: center;
                justify-content: center;
                font-size: 12px;
                font-weight: 800;
                letter-spacing: 0.04em;
            }
            .civic-chatbot-launcher-copy {
                display: flex;
                flex-direction: column;
                line-height: 1.15;
            }
            .civic-chatbot-launcher-title {
                font-size: 12px;
                font-weight: 800;
                letter-spacing: 0.03em;
            }
            .civic-chatbot-launcher-sub {
                margin-top: 2px;
                font-size: 11px;
                color: rgba(255, 255, 255, 0.8);
            }
            .civic-chatbot-panel {
                width: 340px;
                max-width: calc(100vw - 24px);
                height: 480px;
                background: #fff;
                border: 1px solid #e2e8f0;
                border-radius: 14px;
                box-shadow: 0 20px 40px rgba(15, 23, 42, 0.22);
                display: block;
                overflow: hidden;
                margin-bottom: 12px;
                opacity: 0;
                transform: translateY(8px) scale(0.985);
                pointer-events: none;
                transition: opacity 160ms ease, transform 160ms ease;
            }
            .civic-chatbot-panel.is-open {
                opacity: 1;
                transform: translateY(0) scale(1);
                pointer-events: auto;
            }
            .civic-chatbot-head {
                background: linear-gradient(135deg, #0f172a 0%, #1e293b 100%);
                color: #fff;
                padding: 10px 14px;
                font-size: 13px;
                font-weight: 700;
                display: flex;
                justify-content: space-between;
                align-items: center;
                gap: 6px;
            }
            .civic-chatbot-head-left {
                display: flex;
                align-items: center;
                gap: 6px;
                flex: 1;
                min-width: 0;
            }
            .civic-chatbot-head-right {
                display: flex;
                align-items: center;
                gap: 5px;
                flex-shrink: 0;
            }
            .civic-chatbot-body {
                height: 340px;
                overflow-y: auto;
                padding: 12px;
                background: #f8fafc;
            }
            .civic-chatbot-msg {
                margin-bottom: 10px;
                display: flex;
            }
            .civic-chatbot-msg.user { justify-content: flex-end; }
            .civic-chatbot-bubble {
                max-width: 85%;
                padding: 8px 10px;
                border-radius: 10px;
                line-height: 1.45;
                font-size: 12px;
                white-space: pre-wrap;
            }
            .civic-chatbot-msg.bot .civic-chatbot-bubble {
                background: #e2e8f0;
                color: #0f172a;
            }
            .civic-chatbot-msg.user .civic-chatbot-bubble {
                background: #2463eb;
                color: #fff;
            }
            .civic-chatbot-foot {
                padding: 10px;
                border-top: 1px solid #e2e8f0;
                display: flex;
                flex-direction: column;
                gap: 8px;
                background: #fff;
            }
            .civic-chatbot-input-row {
                display: flex;
                gap: 8px;
            }
            .civic-chatbot-input {
                flex: 1;
                border: 1px solid #cbd5e1;
                border-radius: 8px;
                padding: 8px;
                font-size: 12px;
                outline: none;
            }
            .civic-chatbot-send {
                border: none;
                background: #2463eb;
                color: #fff;
                border-radius: 8px;
                padding: 0 12px;
                font-size: 12px;
                font-weight: 700;
                cursor: pointer;
            }
            .civic-chatbot-mic {
                border: none;
                background: #e2e8f0;
                color: #0f172a;
                border-radius: 8px;
                padding: 0 10px;
                font-size: 14px;
                cursor: pointer;
                transition: background 0.2s;
            }
            .civic-chatbot-mic.recording {
                background: #ef4444;
                color: #fff;
                animation: civic-pulse 1s infinite alternate;
            }
            @keyframes civic-pulse {
                from { transform: scale(1); }
                to { transform: scale(1.1); }
            }
            .civic-chatbot-lang {
                background: transparent;
                border: 1px solid rgba(255,255,255,0.3);
                color: #fff;
                border-radius: 4px;
                font-size: 11px;
                padding: 2px 4px;
                outline: none;
                cursor: pointer;
                max-width: 90px;
            }
            .civic-chatbot-lang option {
                background: #0f172a;
                color: #fff;
            }
            .civic-chatbot-voice-toggle {
                border: 1px solid rgba(255,255,255,0.3);
                background: transparent;
                color: #fff;
                border-radius: 4px;
                font-size: 11px;
                padding: 2px 5px;
                cursor: pointer;
                white-space: nowrap;
                transition: background 0.2s;
            }
            .civic-chatbot-voice-toggle.voice-active {
                background: rgba(34,197,94,0.25);
                border-color: rgba(34,197,94,0.6);
            }
            .civic-chatbot-geo-btn {
                border: 1px solid #bfdbfe;
                background: #eff6ff;
                color: #1d4ed8;
                border-radius: 8px;
                padding: 7px 10px;
                font-size: 11px;
                font-weight: 700;
                cursor: pointer;
                width: 100%;
                text-align: center;
            }
            .civic-chatbot-geo-btn:disabled {
                opacity: 0.7;
                cursor: default;
            }
            .civic-chatbot-close {
                border: none;
                background: rgba(255, 255, 255, 0.12);
                color: #fff;
                cursor: pointer;
                font-size: 14px;
                width: 24px;
                height: 24px;
                border-radius: 6px;
                flex-shrink: 0;
            }
            .civic-chatbot-thinking {
                display: flex;
                align-items: center;
                gap: 4px;
                padding: 6px 10px;
                background: #e2e8f0;
                border-radius: 10px;
                max-width: 60px;
            }
            .civic-chatbot-thinking span {
                width: 6px; height: 6px;
                border-radius: 50%;
                background: #94a3b8;
                animation: civic-bounce 1.2s infinite ease-in-out;
            }
            .civic-chatbot-thinking span:nth-child(2) { animation-delay: 0.2s; }
            .civic-chatbot-thinking span:nth-child(3) { animation-delay: 0.4s; }
            @keyframes civic-bounce {
                0%, 80%, 100% { transform: scale(0); opacity: 0.4; }
                40% { transform: scale(1); opacity: 1; }
            }
            @media (max-width: 640px) {
                .civic-chatbot-wrap { right: 12px; bottom: 12px; }
                .civic-chatbot-panel { width: calc(100vw - 24px); height: 460px; }
                .civic-chatbot-launcher { min-width: 0; width: calc(100vw - 24px); max-width: calc(100vw - 24px); }
            }
        `;
        document.head.appendChild(style);
    }

    // ─── Widget Creation ───────────────────────────────────────────────────────
    function createWidget() {
        addStyles();
        const role = getRole();

        const wrap = document.createElement("div");
        wrap.className = "civic-chatbot-wrap";
        wrap.innerHTML = `
            <div class="civic-chatbot-panel" id="civic-chatbot-panel">
                <div class="civic-chatbot-head">
                    <div class="civic-chatbot-head-left">
                        <span>Civic Assistant (${role})</span>
                    </div>
                    <div class="civic-chatbot-head-right">
                        <select id="civic-chatbot-lang" class="civic-chatbot-lang">
                            <option value="en-IN">English</option>
                            <option value="hi-IN">हिन्दी</option>
                            <option value="ml-IN" selected>മലയാളം</option>
                            <option value="ta-IN">தமிழ்</option>
                            <option value="te-IN">తెలుగు</option>
                            <option value="kn-IN">ಕನ್ನಡ</option>
                            <option value="bn-IN">বাংলা</option>
                            <option value="mr-IN">मराठी</option>
                            <option value="gu-IN">ગુજરાતી</option>
                            <option value="pa-IN">ਪੰਜਾਬੀ</option>
                            <option value="or-IN">ଓଡ଼ିଆ</option>
                        </select>
                        <button id="civic-chatbot-voice-toggle" class="civic-chatbot-voice-toggle" type="button" title="Toggle auto-speak">🔇 Off</button>
                        <button class="civic-chatbot-close" id="civic-chatbot-close" type="button">✕</button>
                    </div>
                </div>
                <div class="civic-chatbot-body" id="civic-chatbot-body"></div>
                <div class="civic-chatbot-foot">
                    <div class="civic-chatbot-input-row">
                        <button id="civic-chatbot-mic" class="civic-chatbot-mic" type="button" title="Hold to record audio">🎤</button>
                        <input id="civic-chatbot-input" class="civic-chatbot-input" type="text" placeholder="Ask about priority, hotspot, tasks..." />
                        <button id="civic-chatbot-send" class="civic-chatbot-send" type="button">Send</button>
                    </div>
                    <button id="civic-chatbot-nearby" class="civic-chatbot-geo-btn" type="button">Use my current location for nearby municipals</button>
                </div>
            </div>
            <button id="civic-chatbot-btn" class="civic-chatbot-launcher" type="button">
                <span class="civic-chatbot-launcher-mark">AI</span>
                <span class="civic-chatbot-launcher-copy">
                    <span class="civic-chatbot-launcher-title">Civic Assistant</span>
                    <span class="civic-chatbot-launcher-sub">Role-aware help and intelligence</span>
                </span>
            </button>
        `;
        document.body.appendChild(wrap);

        const panel       = document.getElementById("civic-chatbot-panel");
        const body        = document.getElementById("civic-chatbot-body");
        const btn         = document.getElementById("civic-chatbot-btn");
        const closeBtn    = document.getElementById("civic-chatbot-close");
        const input       = document.getElementById("civic-chatbot-input");
        const send        = document.getElementById("civic-chatbot-send");
        const micBtn      = document.getElementById("civic-chatbot-mic");
        const langSelect  = document.getElementById("civic-chatbot-lang");
        const nearbyBtn   = document.getElementById("civic-chatbot-nearby");
        const voiceToggle = document.getElementById("civic-chatbot-voice-toggle");

        // ── Voice State ──────────────────────────────────────────────────
        let isRecording   = false;
        let mediaRecorder = null;
        let audioChunks   = [];
        let currentAudio  = null;
        let autoSpeak     = false;   // controlled by the 🔊 toggle
        let sttTriggered  = false;   // true when the current message came from mic

        function updateVoiceToggleUI() {
            const lang = getActiveLang();
            if (autoSpeak) {
                voiceToggle.textContent = t(lang, "voiceOn");
                voiceToggle.classList.add("voice-active");
            } else {
                voiceToggle.textContent = t(lang, "voiceOff");
                voiceToggle.classList.remove("voice-active");
            }
        }

        voiceToggle.addEventListener("click", () => {
            autoSpeak = !autoSpeak;
            updateVoiceToggleUI();
        });

        // Update nearby button + input placeholder text when language changes
        langSelect.addEventListener("change", () => {
            const lang = langSelect.value;
            nearbyBtn.textContent = t(lang, "nearbyBtn");
            input.placeholder = t(lang, "inputPlaceholder");
            updateVoiceToggleUI();
        });

        // ── Audio Playback ───────────────────────────────────────────────
        function playAudioStream(audioBlob) {
            if (currentAudio) {
                currentAudio.pause();
                currentAudio = null;
            }
            const audioUrl = URL.createObjectURL(audioBlob);
            currentAudio = new Audio(audioUrl);
            currentAudio.play().catch(e => console.warn("Audio playback failed:", e));
        }

        // ── TTS via Sarvam ───────────────────────────────────────────────
        async function speakViaSarvam(text) {
            const langCode = langSelect.value;
            if (!text || !text.trim()) return;
            // Strip HTML tags before TTS (links etc.)
            const plainText = text.replace(/<[^>]+>/g, "");
            try {
                const response = await fetch(`${API_BASE}/intelligence/chatbot/tts`, {
                    method: "POST",
                    headers: { "Content-Type": "application/json", ...getAuthHeaders() },
                    body: JSON.stringify({ text: plainText, language_code: langCode })
                });
                if (!response.ok) throw new Error(`TTS HTTP ${response.status}`);
                const audioBlob = await response.blob();
                playAudioStream(audioBlob);
            } catch (err) {
                console.error("Sarvam TTS failed:", err);
            }
        }

        // ── Message Rendering ────────────────────────────────────────────
        function showThinking() {
            const row = document.createElement("div");
            row.className = "civic-chatbot-msg bot";
            row.id = "civic-thinking-indicator";
            row.innerHTML = `<div class="civic-chatbot-thinking"><span></span><span></span><span></span></div>`;
            body.appendChild(row);
            body.scrollTop = body.scrollHeight;
        }

        function hideThinking() {
            const el = document.getElementById("civic-thinking-indicator");
            if (el) el.remove();
        }

        function pushMessage(text, user) {
            const row = document.createElement("div");
            row.className = `civic-chatbot-msg ${user ? "user" : "bot"}`;
            row.innerHTML = `<div class="civic-chatbot-bubble">${text}</div>`;
            body.appendChild(row);
            body.scrollTop = body.scrollHeight;
        }

        function formatNearbyLocations(nearby) {
            const lang = getActiveLang();
            const sample = nearby.slice(0, 5).map((m) => `${m.name} - ${m.distance_km} km`);
            return sample.length
                ? `${t(lang, "nearbyTitle")}\n${sample.join("\n")}`
                : t(lang, "noNearby");
        }

        // ── Nearby Location Button ───────────────────────────────────────
        async function showNearbyFromCurrentLocation() {
            if (!nearbyBtn) return;
            const lang = getActiveLang();
            const previousLabel = t(lang, "nearbyBtn");
            nearbyBtn.disabled = true;
            nearbyBtn.textContent = t(lang, "locating");

            try {
                const geo = await ensureGeoContext(true);
                if (!geo) {
                    pushMessage(t(lang, "locUnavail"), false);
                    return;
                }

                const context = await fetchJson(`/intelligence/chatbot/context?latitude=${geo.lat}&longitude=${geo.lng}`);
                const nearbyRaw = context?.nearby_municipal_locations || [];
                const nearby = shouldForceMunicipalitiesOnly()
                    ? filterMunicipalitiesOnly(nearbyRaw)
                    : nearbyRaw;
                const roleNow = getRole();

                if (!nearby.length && (roleNow === "MunicipalAdmin" || roleNow === "FieldWorker")) {
                    pushMessage(t(lang, "noRoleAccess"), false);
                    return;
                }
                pushMessage(formatNearbyLocations(nearby), false);
            } catch {
                pushMessage(t(lang, "locFail"), false);
            } finally {
                nearbyBtn.disabled = false;
                nearbyBtn.textContent = previousLabel;
            }
        }

        // ── Core Bot Reply Logic ─────────────────────────────────────────
        async function getBotReply(message) {
            const q     = message.trim().toLowerCase();
            const lang  = getActiveLang();
            const langName = getLanguageName(lang);
            const roleNow = getRole();

            if (!q) return t(lang, "empty");

            // ── 1. Try backend AI reply endpoint first (with language context) ──
            try {
                // We send the language so the AI knows to respond in that language.
                // We also prefix the message with a language instruction if not English,
                // so even if the backend doesn't read language_code the AI will respond correctly.
                let messageForAI = message.trim();
                if (lang !== "en-IN") {
                    messageForAI = `[IMPORTANT: You MUST respond entirely in ${langName} language. Do not use English. Do not mix languages.]\n${messageForAI}`;
                }

                const quickReplyResponse = await fetchJson("/intelligence/chatbot/reply", {
                    method: "POST",
                    body: JSON.stringify({
                        message: messageForAI,
                        original_message: message.trim(),
                        language_code: lang,
                        language_name: langName,
                        role: roleNow
                    })
                });
                const quickReply = quickReplyResponse?.reply;
                if (typeof quickReply === "string" && quickReply.trim()) {
                    return quickReply;
                }
            } catch (_err) {
                // fall through to local context handling
            }

            // ── 2. Load context & serve structured local response ──────────────
            let context = null;
            try {
                context = await fetchJson(await buildChatbotContextPath());
            } catch {
                return t(lang, "ctxError");
            }

            // Help command
            if (q.includes("help")) {
                if (roleNow === "Admin")         return t(lang, "helpAdmin");
                if (roleNow === "MunicipalAdmin") return t(lang, "helpMuni");
                if (roleNow === "FieldWorker")    return t(lang, "helpWorker");
                return t(lang, "helpCitizen");
            }

            // ── Admin ────────────────────────────────────────────────────────
            if (roleNow === "Admin") {
                const insights = context?.admin_insights   || {};
                const problems = context?.user_problems    || [];
                const workers  = context?.available_workers || [];
                const safety   = context?.worker_safety_checks || {};
                const nearby   = context?.nearby_municipal_locations || [];

                if (q.includes("overview") || q.includes("everything")) {
                    return t(lang, "overview",
                        insights.municipality_risk_score ?? "N/A",
                        problems.length, workers.length, nearby.length,
                        safety.critical_task_count ?? 0);
                }
                if (q.includes("risk")) {
                    return t(lang, "riskScore", insights.municipality_risk_score ?? "N/A");
                }
                if (q.includes("problem")) {
                    const sample = problems.slice(0, 5).map((p) => `#${p.report_id} ${p.category} (${p.priority})`);
                    return sample.length ? `${t(lang,"allProblems")}\n${sample.join("\n")}` : t(lang,"noProblems");
                }
                if (q.includes("worker")) {
                    const sample = workers.slice(0, 6).map((w) => `${w.name} (${w.phone || "No phone"})`);
                    return sample.length ? `${t(lang,"workersTitle")}\n${sample.join("\n")}` : t(lang,"noWorkers");
                }
                if (q.includes("safety")) {
                    const alerts = safety?.alerts || [];
                    const sample = alerts.slice(0, 5).map((a) => `#${a.report_id}: ${a.summary}`);
                    return sample.length ? `${t(lang,"safetyAlerts")}\n${sample.join("\n")}` : t(lang,"noAlerts");
                }
                if (q.includes("near") || q.includes("municipal") || q.includes("office") || q.includes("location")) {
                    const sample = nearby.slice(0, 6).map((m) => `${m.name} - ${m.distance_km} km`);
                    return sample.length ? `${t(lang,"nearbyTitle")}\n${sample.join("\n")}` : t(lang,"noNearby");
                }
                return t(lang, "adminFallback");
            }

            // ── Municipal Admin ──────────────────────────────────────────────
            if (roleNow === "MunicipalAdmin") {
                const problems = context?.user_problems    || [];
                const workers  = context?.available_workers || [];
                if (q.includes("problem") || q.includes("urgent")) {
                    const urgent = problems.filter((p) => p.priority === "High").slice(0, 6)
                        .map((p) => `#${p.report_id} ${p.category} (${p.priority})`);
                    if (urgent.length) return `${t(lang,"urgentProblems")}\n${urgent.join("\n")}`;
                    const all = problems.slice(0, 6).map((p) => `#${p.report_id} ${p.category} (${p.priority})`);
                    return all.length ? `${t(lang,"allProblems")}\n${all.join("\n")}` : t(lang,"noProblems");
                }
                if (q.includes("worker") || q.includes("free")) {
                    const sample = workers.slice(0, 8).map((w) => `${w.name} (${w.phone || "No phone"})`);
                    return sample.length ? `${t(lang,"workersTitle")}\n${sample.join("\n")}` : t(lang,"noWorkers");
                }
                return t(lang, "muniFallback");
            }

            // ── Field Worker ─────────────────────────────────────────────────
            if (roleNow === "FieldWorker") {
                const safety   = context?.worker_safety_checks || {};
                const alerts   = safety?.alerts || [];
                const allTasks = context?.all_tasks || [];

                // Numeric selection → full task detail
                if (/^\d+$/.test(q)) {
                    const index = parseInt(q, 10) - 1;
                    if (index >= 0 && index < allTasks.length) {
                        const task = allTasks[index];
                        const locationName = task.location || "Unknown Location";
                        let reply = `${t(lang,"taskDetail", task.report_id)} ${task.category || task.incident_type || "Issue"}\n`;
                        reply += `${t(lang,"taskDesc")} ${task.description || "-"}\n`;
                        reply += `${t(lang,"taskStatus")} ${task.status || "Pending"} | ${t(lang,"taskPriority")} ${task.priority || "Low"}\n`;
                        if (task.recommended_actions) {
                            reply += `${t(lang,"taskAI")} ${task.recommended_actions}\n`;
                        } else if (task.ai_analysis && typeof task.ai_analysis === "string") {
                            reply += `${t(lang,"taskAIAnalysis")} ${task.ai_analysis.substring(0, 120)}...\n`;
                        }
                        reply += `${t(lang,"taskSafety")} ${task.safety_flag ? t(lang,"taskSafetyFlagged") : t(lang,"taskSafetyStd")}\n\n`;
                        reply += `${t(lang,"taskDest2")} ${locationName}\n`;
                        if (task.lat && task.long) {
                            reply += `🧭 <a href="https://www.google.com/maps/dir/?api=1&destination=${task.lat},${task.long}" target="_blank" style="color:#60a5fa;text-decoration:underline;font-weight:bold;">${t(lang,"taskDirections")}</a>\n`;
                            reply += `📌 <a href="https://www.google.com/maps?q=${task.lat},${task.long}" target="_blank" style="color:#60a5fa;text-decoration:underline;">${t(lang,"taskViewMap")}</a>`;
                        } else {
                            reply += t(lang, "noCoords");
                        }
                        return reply;
                    }
                    return t(lang, "taskNotFound", q, allTasks.length);
                }

                // Navigation / where to go
                if (q.includes("where") || q.includes("go") || q.includes("destination") ||
                    q.includes("navigate") || q.includes("direction") || q.includes("route") || q.includes("map") ||
                    q.includes("എങ്ങോട്ട്") || q.includes("ദിശ") || q.includes("नेविगेट") || q.includes("कहाँ")) {
                    if (!allTasks.length) return t(lang, "noTasksNav");
                    const destinations = allTasks.map((t2, i) => {
                        const locationName = t2.location || "Unknown Location";
                        const navLink = (t2.lat && t2.long)
                            ? `<a href="https://www.google.com/maps/dir/?api=1&destination=${t2.lat},${t2.long}" target="_blank" style="color:#60a5fa;text-decoration:underline;">Navigate</a>`
                            : "(No location)";
                        return `${i + 1}. 📍 ${locationName} — ${t2.category || "Issue"} (${t2.priority || "Low"}) ${navLink}`;
                    }).join("\n");
                    return `${t(lang,"taskDest")}\n${destinations}\n\n${t(lang,"taskNav")}`;
                }

                // Safety / critical checks
                if (q.includes("safety") || q.includes("critical") || q.includes("check") ||
                    q.includes("സുരക്ഷ") || q.includes("सुरक्षा")) {
                    const sample = alerts.slice(0, 6).map((a) => `#${a.report_id}: ${a.summary}`);
                    return `${t(lang,"criticalTasks", safety.critical_task_count || 0)}\n${sample.length ? sample.join("\n") : t(lang,"noAlerts")}`;
                }

                // Task list
                if (q.includes("task") || q.includes("list") || q.includes("work") ||
                    q.includes("pani") || q.includes("ടാസ്ക്") || q.includes("काम") || q.includes("कार्य")) {
                    if (!allTasks.length) return t(lang, "noTasks");
                    const list = allTasks.map((t2, i) => {
                        const locationName = t2.location || "Unknown";
                        const desc = t2.description ? `- ${t2.description.substring(0, 30)}...` : "";
                        return `${i + 1}. [${t2.status || "Pending"}] ${t2.category || t2.incident_type || "Issue"}${desc} (${t2.priority || "Low"}) 📍${locationName} #${t2.report_id}`;
                    }).join("\n");
                    return `${t(lang,"yourTasks")}\n${list}\n\n${t(lang,"taskTypeTip")}`;
                }
                return t(lang, "workerFallback");
            }

            // ── Citizen ──────────────────────────────────────────────────────
            const workers  = context?.available_workers || [];
            const nearbyRaw = context?.nearby_municipal_locations || [];
            const nearby = shouldForceMunicipalitiesOnly()
                ? filterMunicipalitiesOnly(nearbyRaw)
                : nearbyRaw;

            if (q.includes("worker") || q.includes("free")) {
                const sample = workers.slice(0, 6).map((w) => `${w.name} (${w.phone || "No phone"})`);
                return sample.length ? `${t(lang,"workersTitle")}\n${sample.join("\n")}` : t(lang,"noWorkers");
            }
            if (q.includes("near") || q.includes("municipal") || q.includes("office") || q.includes("location")) {
                const sample = nearby.slice(0, 5).map((m) => `${m.name} - ${m.distance_km} km`);
                return sample.length ? `${t(lang,"nearbyTitle")}\n${sample.join("\n")}` : t(lang,"noNearby");
            }
            if (q.includes("status") || q.includes("priority") || q.includes("duplicate") || q.includes("spam")) {
                try {
                    const contextRaw = localStorage.getItem("last_report_context");
                    const localCtx = contextRaw ? JSON.parse(contextRaw) : null;
                    const ticketId = localCtx?.ticket_id ? Number(localCtx.ticket_id) : null;
                    if (ticketId) {
                        const feedback = await fetchJson(`/intelligence/citizen/reports/${ticketId}`);
                        return `Category: ${feedback.auto_detected_category}\nPriority: ${feedback.expected_priority}\nDuplicate: ${feedback.duplicate_alert ? "Possible match" : "No"}\nSpam check: ${feedback.spam_warning ? "Needs review" : "No"}`;
                    }
                } catch {
                    return t(lang, "feedbackError");
                }
                return t(lang, "noFeedback");
            }
            return t(lang, "citizenFallback");
        }

        // ── Send Message Flow ────────────────────────────────────────────
        async function sendMessage(textOverride = null, fromMic = false) {
            const text = textOverride !== null ? textOverride : input.value.trim();
            if (!text) return;

            pushMessage(text, true);
            if (textOverride === null) input.value = "";

            showThinking();
            const reply = await getBotReply(text);
            hideThinking();
            pushMessage(reply, false);

            // Auto-speak:
            // - Always speak if the message came from the microphone (STT)
            // - Speak if the user has the voice toggle ON
            if (fromMic || autoSpeak) {
                speakViaSarvam(reply);
            }
        }

        // ── Panel Open/Close ─────────────────────────────────────────────
        let hasOpenedOnce = false;
        function setPanelOpen(open) {
            if (open) {
                panel.classList.add("is-open");
                if (!hasOpenedOnce && role === "FieldWorker") {
                    hasOpenedOnce = true;
                    const lang = getActiveLang();
                    const userName = localStorage.getItem("name") || "Sir/Madam";
                    pushMessage(t(lang, "greetWorker", userName), false);
                }
            } else {
                panel.classList.remove("is-open");
            }
        }

        btn.addEventListener("click", () => setPanelOpen(!panel.classList.contains("is-open")));
        closeBtn.addEventListener("click", () => setPanelOpen(false));
        send.addEventListener("click", () => sendMessage(null, false));
        input.addEventListener("keydown", (e) => {
            if (e.key === "Enter") { e.preventDefault(); sendMessage(null, false); }
        });

        // ── STT (Speech-to-Text) Recording ──────────────────────────────
        async function startRecording() {
            try {
                const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
                mediaRecorder = new MediaRecorder(stream);
                audioChunks = [];

                mediaRecorder.addEventListener("dataavailable", event => {
                    audioChunks.push(event.data);
                });

                mediaRecorder.addEventListener("stop", async () => {
                    const audioBlob = new Blob(audioChunks, { type: mediaRecorder.mimeType || "audio/webm" });
                    stream.getTracks().forEach(track => track.stop());

                    const langCode = langSelect.value;
                    const formData = new FormData();
                    let ext = "webm";
                    if (audioBlob.type.includes("mp4"))  ext = "mp4";
                    else if (audioBlob.type.includes("wav"))  ext = "wav";
                    else if (audioBlob.type.includes("ogg"))  ext = "ogg";

                    formData.append("file", audioBlob, `speech.${ext}`);
                    formData.append("language_code", langCode);

                    const lang = getActiveLang();
                    try {
                        input.placeholder = t(lang, "transcribing");
                        const response = await fetch(`${API_BASE}/intelligence/chatbot/stt`, {
                            method: "POST",
                            headers: getAuthHeaders(),
                            body: formData
                        });

                        if (!response.ok) throw new Error("STT failed");

                        const data = await response.json();
                        if (data.transcript) {
                            // fromMic = true → reply will always be spoken back
                            await sendMessage(data.transcript, true);
                        } else {
                            pushMessage(t(lang, "noHear"), false);
                        }
                    } catch (err) {
                        console.error("STT Error", err);
                        pushMessage(t(lang, "voiceError"), false);
                    } finally {
                        input.placeholder = t(getActiveLang(), "inputPlaceholder");
                    }
                });

                mediaRecorder.start();
                isRecording = true;
                micBtn.classList.add("recording");
            } catch (err) {
                console.error("Failed to start recording:", err);
                alert("Please enable microphone permissions to use voice chat.");
            }
        }

        function stopRecording() {
            if (mediaRecorder && mediaRecorder.state !== "inactive") mediaRecorder.stop();
            isRecording = false;
            micBtn.classList.remove("recording");
        }

        if (micBtn) {
            micBtn.addEventListener("mousedown", startRecording);
            micBtn.addEventListener("mouseup", stopRecording);
            micBtn.addEventListener("mouseleave", () => { if (isRecording) stopRecording(); });
            micBtn.addEventListener("touchstart", (e) => { e.preventDefault(); startRecording(); });
            micBtn.addEventListener("touchend", (e) => { e.preventDefault(); stopRecording(); });
            micBtn.addEventListener("touchcancel", () => { if (isRecording) stopRecording(); });
        }

        if (nearbyBtn) nearbyBtn.addEventListener("click", showNearbyFromCurrentLocation);

        // Initialize UI text based on default language (ml-IN)
        const initLang = langSelect.value;
        nearbyBtn.textContent = t(initLang, "nearbyBtn");
        input.placeholder = t(initLang, "inputPlaceholder");
        updateVoiceToggleUI();

        pushMessage(t(initLang, "ready"), false);
    }

    if (document.readyState === "loading") {
        document.addEventListener("DOMContentLoaded", createWidget);
    } else {
        createWidget();
    }
})();