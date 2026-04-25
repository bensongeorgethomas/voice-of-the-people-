// Nearby Municipalities Feature for City Overview Map
console.log("municipalities.js loaded");

async function addNearbyMunicipalities(map) {
    try {
        const center = map.getCenter();
        const municipalityResponse = await fetch(
            `http://127.0.0.1:8003/municipalities/nearby?lat=${center.lat}&long=${center.lng}&limit=6`
        );

        if (!municipalityResponse.ok) {
            console.warn("Failed to fetch nearby municipalities");
            return;
        }

        const municipalities = await municipalityResponse.json();
        console.log("Loaded municipalities:", municipalities);

        municipalities.forEach(municipality => {
            // Create a custom icon for municipalities
            const municipalIcon = L.divIcon({
                className: 'municipal-marker',
                html: `<div style="
                    background: linear-gradient(135deg, #10b981 0%, #059669 100%);
                    width: 28px;
                    height: 28px;
                    border-radius: 50% 50% 50% 0;
                    transform: rotate(-45deg);
                    border: 3px solid white;
                    box-shadow: 0 4px 8px rgba(0,0,0,0.3);
                    display: flex;
                    align-items: center;
                    justify-content: center;
                ">
                    <span style="
                        transform: rotate(45deg);
                        color: white;
                        font-size: 18px;
                        font-weight: bold;
                    ">🏛️</span>
                </div>`,
                iconSize: [28, 28],
                iconAnchor: [14, 28],
                popupAnchor: [0, -28]
            });

            L.marker([municipality.lat, municipality.lng], {
                icon: municipalIcon
            }).addTo(map)
                .bindPopup(`
                <div class="font-sans">
                    <strong class="text-emerald-600 text-sm">${municipality.name}</strong><br>
                    <span class="text-xs text-slate-500">Type: ${municipality.type}</span><br>
                    <span class="text-[10px] text-slate-400">Distance: ${municipality.distance_km} km</span>
                </div>
            `);
        });
    } catch (error) {
        console.error("Error loading municipalities:", error);
    }
}

// Export for use in cityoverview.html
window.addNearbyMunicipalities = addNearbyMunicipalities;
