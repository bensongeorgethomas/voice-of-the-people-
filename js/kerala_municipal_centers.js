(() => {
    // ==========================================
    // KERALA MUNICIPALITY & CORPORATION DATA
    // ==========================================
    const municipalityCenters = [
        // --- CORPORATIONS (6) ---
        { name: "Thiruvananthapuram Corporation", lat: 8.5241, lng: 76.9366, type: "Corporation" },
        { name: "Kochi Corporation", lat: 9.9312, lng: 76.2673, type: "Corporation" },
        { name: "Kozhikode Corporation", lat: 11.2588, lng: 75.7804, type: "Corporation" },
        { name: "Kollam Corporation", lat: 8.8932, lng: 76.6141, type: "Corporation" },
        { name: "Thrissur Corporation", lat: 10.5276, lng: 76.2144, type: "Corporation" },
        { name: "Kannur Corporation", lat: 11.8745, lng: 75.3704, type: "Corporation" },

        // --- MUNICIPALITIES (Major List) ---
        // Thiruvananthapuram District
        { name: "Neyyattinkara Municipality", lat: 8.4000, lng: 77.0833, type: "Municipality" },
        { name: "Nedumangad Municipality", lat: 8.6044, lng: 77.0019, type: "Municipality" },
        { name: "Attingal Municipality", lat: 8.6961, lng: 76.8143, type: "Municipality" },
        { name: "Varkala Municipality", lat: 8.7379, lng: 76.7163, type: "Municipality" },

        // Kollam District
        { name: "Paravur Municipality", lat: 8.8144, lng: 76.6713, type: "Municipality" },
        { name: "Punalur Municipality", lat: 9.0100, lng: 76.9300, type: "Municipality" },
        { name: "Karunagappally Municipality", lat: 9.0607, lng: 76.5348, type: "Municipality" },
        { name: "Kottarakkara Municipality", lat: 9.0000, lng: 76.7833, type: "Municipality" },

        // Pathanamthitta District
        { name: "Pathanamthitta Municipality", lat: 9.2667, lng: 76.7833, type: "Municipality" },
        { name: "Thiruvalla Municipality", lat: 9.3833, lng: 76.5667, type: "Municipality" },
        { name: "Adoor Municipality", lat: 9.1557, lng: 76.7329, type: "Municipality" },
        { name: "Pandalam Municipality", lat: 9.2290, lng: 76.6755, type: "Municipality" },

        // Alappuzha District
        { name: "Alappuzha Municipality", lat: 9.4981, lng: 76.3388, type: "Municipality" },
        { name: "Kayamkulam Municipality", lat: 9.1760, lng: 76.4990, type: "Municipality" },
        { name: "Cherthala Municipality", lat: 9.6890, lng: 76.3360, type: "Municipality" },
        { name: "Mavelikkara Municipality", lat: 9.2560, lng: 76.5400, type: "Municipality" },
        { name: "Chengannur Municipality", lat: 9.3170, lng: 76.6160, type: "Municipality" },
        { name: "Haripad Municipality", lat: 9.2940, lng: 76.4580, type: "Municipality" },

        // Kottayam District
        { name: "Kottayam Municipality", lat: 9.5916, lng: 76.5222, type: "Municipality" },
        { name: "Pala Municipality", lat: 9.7086, lng: 76.6835, type: "Municipality" },
        { name: "Changanassery Municipality", lat: 9.4440, lng: 76.5470, type: "Municipality" },
        { name: "Vaikom Municipality", lat: 9.7490, lng: 76.3950, type: "Municipality" },
        { name: "Ettumanoor Municipality", lat: 9.6670, lng: 76.5610, type: "Municipality" },
        { name: "Erattupetta Municipality", lat: 9.6920, lng: 76.7880, type: "Municipality" },

        // Idukki District
        { name: "Thodupuzha Municipality", lat: 9.8960, lng: 76.7120, type: "Municipality" },
        { name: "Kattappana Municipality", lat: 9.7430, lng: 77.1180, type: "Municipality" },

        // Ernakulam District
        { name: "Aluva Municipality", lat: 10.1076, lng: 76.3516, type: "Municipality" },
        { name: "Kalamassery Municipality", lat: 10.0540, lng: 76.3150, type: "Municipality" },
        { name: "Thrikkakara Municipality", lat: 10.0330, lng: 76.3260, type: "Municipality" },
        { name: "Thrippunithura Municipality", lat: 9.9500, lng: 76.3500, type: "Municipality" },
        { name: "Maradu Municipality", lat: 9.9400, lng: 76.3200, type: "Municipality" },
        { name: "North Paravur Municipality", lat: 10.1470, lng: 76.2280, type: "Municipality" },
        { name: "Angamaly Municipality", lat: 10.1960, lng: 76.3860, type: "Municipality" },
        { name: "Perumbavoor Municipality", lat: 10.1140, lng: 76.4780, type: "Municipality" },
        { name: "Muvattupuzha Municipality", lat: 9.9890, lng: 76.5790, type: "Municipality" },
        { name: "Kothamangalam Municipality", lat: 10.0630, lng: 76.6320, type: "Municipality" },
        { name: "Piravom Municipality", lat: 9.8700, lng: 76.4600, type: "Municipality" },

        // Thrissur District
        { name: "Chalakudy Municipality", lat: 10.3070, lng: 76.3330, type: "Municipality" },
        { name: "Irinjalakuda Municipality", lat: 10.3440, lng: 76.2080, type: "Municipality" },
        { name: "Kodungallur Municipality", lat: 10.2240, lng: 76.2020, type: "Municipality" },
        { name: "Guruvayur Municipality", lat: 10.5950, lng: 76.0360, type: "Municipality" },
        { name: "Kunnamkulam Municipality", lat: 10.6500, lng: 76.0680, type: "Municipality" },
        { name: "Chavakkad Municipality", lat: 10.5890, lng: 76.0350, type: "Municipality" },
        { name: "Wadakkanchery Municipality", lat: 10.6620, lng: 76.2300, type: "Municipality" },

        // Palakkad District
        { name: "Palakkad Municipality", lat: 10.7867, lng: 76.6548, type: "Municipality" },
        { name: "Shornur Municipality", lat: 10.7620, lng: 76.2760, type: "Municipality" },
        { name: "Ottappalam Municipality", lat: 10.7730, lng: 76.3760, type: "Municipality" },
        { name: "Chittur-Thathamangalam", lat: 10.6970, lng: 76.7190, type: "Municipality" },
        { name: "Mannarkkad Municipality", lat: 10.9850, lng: 76.4600, type: "Municipality" },
        { name: "Pattambi Municipality", lat: 10.8120, lng: 76.1840, type: "Municipality" },

        // Malappuram District
        { name: "Malappuram Municipality", lat: 11.0510, lng: 76.0711, type: "Municipality" },
        { name: "Manjeri Municipality", lat: 11.1200, lng: 76.1200, type: "Municipality" },
        { name: "Ponnani Municipality", lat: 10.7760, lng: 75.9260, type: "Municipality" },
        { name: "Tirur Municipality", lat: 10.9160, lng: 75.9240, type: "Municipality" },
        { name: "Perinthalmanna Municipality", lat: 10.9750, lng: 76.2260, type: "Municipality" },
        { name: "Nilambur Municipality", lat: 11.2750, lng: 76.2230, type: "Municipality" },
        { name: "Kottakkal Municipality", lat: 10.9990, lng: 76.0020, type: "Municipality" },

        // Kozhikode District
        { name: "Vatakara Municipality", lat: 11.6080, lng: 75.5920, type: "Municipality" },
        { name: "Koyilandy Municipality", lat: 11.4390, lng: 75.6950, type: "Municipality" },
        { name: "Ramanattukara Municipality", lat: 11.1820, lng: 75.8650, type: "Municipality" },
        { name: "Koduvally Municipality", lat: 11.3530, lng: 75.9120, type: "Municipality" },
        { name: "Mukkam Municipality", lat: 11.3190, lng: 75.9860, type: "Municipality" },

        // Wayanad District
        { name: "Kalpetta Municipality", lat: 11.6100, lng: 76.0830, type: "Municipality" },
        { name: "Sultan Bathery Municipality", lat: 11.6660, lng: 76.2620, type: "Municipality" },
        { name: "Mananthavady Municipality", lat: 11.8030, lng: 76.0050, type: "Municipality" },

        // Kannur District
        { name: "Thalassery Municipality", lat: 11.7491, lng: 75.4890, type: "Municipality" },
        { name: "Taliparamba Municipality", lat: 12.0400, lng: 75.3580, type: "Municipality" },
        { name: "Payyanur Municipality", lat: 12.1020, lng: 75.2070, type: "Municipality" },
        { name: "Mattanur Municipality", lat: 11.9300, lng: 75.5750, type: "Municipality" },
        { name: "Koothuparamba Municipality", lat: 11.8300, lng: 75.5600, type: "Municipality" },

        // Kasaragod District
        { name: "Kasaragod Municipality", lat: 12.5102, lng: 74.9852, type: "Municipality" },
        { name: "Kanhangad Municipality", lat: 12.3160, lng: 75.0730, type: "Municipality" },
        { name: "Nileshwaram Municipality", lat: 12.2540, lng: 75.1050, type: "Municipality" }
    ];

    // Standardize lat/lng to avoid confusion
    const STATIC_CENTERS = municipalityCenters.map((center) => ({
        ...center,
        lon: center.lng, // Helper for distance calculation
        source: "KeralaStaticList"
    }));

    function isMunicipalityCenter(center) {
        const type = String(center?.type || "").trim().toLowerCase();
        const name = String(center?.name || "").trim().toLowerCase();
        if (type.includes("corporation") || name.includes("corporation")) return false;
        if (!type) return name.includes("municipality");
        return type === "municipality" || name.includes("municipality");
    }

    // ==========================================
    // DATA ACCESS FUNCTIONS (Optimized)
    // ==========================================

    // FIX: Removed the slow API call logic. Now returns static data instantly.
    async function fetchAll(options = {}) {
        const includeCorporations = Boolean(options?.includeCorporations);
        if (includeCorporations) return STATIC_CENTERS;
        return STATIC_CENTERS.filter(isMunicipalityCenter);
    }

    function normalizeCenterLon(center) {
        if (typeof center?.lon === "number") return center.lon;
        if (typeof center?.lng === "number") return center.lng;
        return null;
    }

    function haversineDistanceKm(lat1, lon1, lat2, lon2) {
        const toRad = (value) => (value * Math.PI) / 180;
        const R = 6371; // Earth radius in km
        const dLat = toRad(lat2 - lat1);
        const dLon = toRad(lon2 - lon1);
        const a = Math.sin(dLat / 2) * Math.sin(dLat / 2)
            + Math.cos(toRad(lat1)) * Math.cos(toRad(lat2))
            * Math.sin(dLon / 2) * Math.sin(dLon / 2);
        const c = 2 * Math.atan2(Math.sqrt(a), Math.sqrt(1 - a));
        return R * c;
    }

    function findNearest(lat, lon, centers, limit = 5, options = {}) {
        const includeCorporations = Boolean(options?.includeCorporations);
        const sourceCenters = includeCorporations
            ? (centers || [])
            : (centers || []).filter(isMunicipalityCenter);
        return sourceCenters
            .map((center) => {
                const centerLon = normalizeCenterLon(center);
                return {
                    ...center,
                    lon: centerLon,
                    lng: centerLon,
                    distance_km: haversineDistanceKm(lat, lon, center.lat, centerLon)
                };
            })
            .filter((center) => typeof center.lon === "number")
            .sort((a, b) => a.distance_km - b.distance_km)
            .slice(0, limit);
    }

    function createOfficeIcon() {
        if (typeof L === "undefined") return null;
        return L.divIcon({
            className: "custom-div-icon",
            html: '<span class="material-symbols-outlined text-3xl text-slate-700 drop-shadow-md bg-white rounded-full p-1 border border-slate-300">account_balance</span>',
            iconSize: [36, 36],
            iconAnchor: [18, 18],
            popupAnchor: [0, -20]
        });
    }

    // -----------------------------------------------------------------
    // ADD MARKERS TO MAP (Safe Helper)
    // -----------------------------------------------------------------
    function addMarkersToMap(map, centers = STATIC_CENTERS) {
        if (!map || typeof L === "undefined") return [];

        const officeIcon = createOfficeIcon();
        const markers = [];

        centers.forEach((center) => {
            const lon = normalizeCenterLon(center);
            if (typeof center.lat !== "number" || typeof lon !== "number") return;

            const marker = L.marker([center.lat, lon], officeIcon ? { icon: officeIcon } : undefined)
                .addTo(map)
                .bindPopup(`
                    <div class="text-center font-display">
                        <span class="text-[10px] uppercase font-bold text-slate-400 tracking-widest">${center.type || "Municipality"}</span>
                        <h3 class="text-sm font-black text-slate-800">${center.name}</h3>
                        <button onclick="window.__keralaMapRef && window.__keralaMapRef.setView([${center.lat}, ${lon}], 14)" class="text-xs text-primary mt-1 hover:underline">Zoom Here</button>
                    </div>
                `);

            markers.push(marker);
        });

        // Store reference for popup actions
        window.__keralaMapRef = map;
        return markers;
    }

    // Expose Global Object
    window.KeralaMunicipalCenters = {
        municipalityCenters: STATIC_CENTERS,
        fetchAll,
        findNearest,
        addMarkersToMap
    };
})();
