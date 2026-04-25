/**
 * Shared Vision Analysis Renderer
 * Renders the civic intelligence analysis UI into a given container.
 * 
 * @param {HTMLElement|String} container - The DOM element or ID to render into.
 * @param {Object} data - The analysis data object (from /vision/status/...).
 */
function renderVisionAnalysis(container, data) {
    const target = typeof container === 'string' ? document.getElementById(container) : container;
    if (!target) {
        console.error('renderVisionAnalysis: Container not found');
        return;
    }

    const civic = data.civic_analysis || {};
    const severity = civic.severity || {};
    const impact = civic.public_safety_impact || {};
    const rootCause = civic.root_cause_analysis || {};
    const risks = civic.predictive_risks || [];
    const actions = civic.recommended_actions || [];
    const envCtx = civic.environmental_context || {};

    // Helper for severity class
    const getSeverityClass = (level) => {
        if (level <= 2) return 'minor';
        if (level <= 4) return 'moderate';
        if (level <= 6) return 'significant';
        if (level <= 8) return 'severe';
        return 'critical';
    };

    // Helper for formatting timeframe
    const formatTimeframe = (tf) => {
        return tf ? `(${tf})` : '';
    };

    // Construct HTML Structure
    const html = `
    <!-- Severity Banner -->
    <div class="result-card" style="border-left: 4px solid var(--vseverity-${getSeverityClass(severity.level || 0)}); margin-bottom: 20px;">
        <div class="results-header" style="margin-bottom: 15px;">
             <h3>📊 Analysis Report</h3>
             <div class="urgency-badge urgency-${(impact.urgency_label || data.urgency || 'routine').toLowerCase()}" style="margin-left: auto;">
                ${(impact.urgency_label || data.urgency || 'ROUTINE').toUpperCase()}
             </div>
        </div>
        
        <div class="severity-gauge">
            <div class="severity-fill severity-${getSeverityClass(severity.level || 0)}" style="width: ${(severity.level || 0) * 10}%"></div>
        </div>
        <div class="severity-info">
            <span class="severity-level">${severity.level || 0}/10</span>
            <span class="severity-label">${severity.label || 'Unknown'}</span>
        </div>
    </div>

    <!-- Scene & Evidence Grid -->
    <div class="results-grid">
        <div class="result-card scene-card">
            <h4>🏙️ Scene Analysis</h4>
            <p class="scene-description">${civic.scene_description || 'No description available.'}</p>
            <div class="scene-meta">
                <span class="incident-type-badge">${(civic.incident_type || 'other').replace(/_/g, ' ')}</span>
                <span class="location-type">${(envCtx.location_type || 'mixed').replace(/_/g, ' ')}</span>
            </div>
        </div>

        <div class="result-card">
            <h4>🖼️ Evidence</h4>
            <div class="thumbnail-wrapper">
                ${data.thumbnail
            ? `<img src="http://127.0.0.1:8003${data.thumbnail}" alt="Analysis Thumbnail" style="width:100%; height:auto; display:block;">`
            : `<div style="padding:20px; text-align:center; color:#64748b;">No thumbnail available</div>`
        }
            </div>
            <p class="file-info">${data.filename || ''}</p>
             <!-- Labels -->
            <div style="margin-top: 12px;">
                ${(data.labels || []).map(label => `<span class="label-tag">${label}</span>`).join('')}
            </div>
        </div>
    </div>

    <!-- Root Cause -->
    <div class="result-card cause-card">
        <h4>🔍 Root Cause Analysis</h4>
        <div class="cause-main">
            <strong>Probable Cause:</strong> ${rootCause.probable_cause || 'Unknown'}
        </div>
        ${rootCause.contributing_factors && rootCause.contributing_factors.length > 0 ? `
        <div class="cause-factors">
            <strong>Contributing Factors:</strong>
            <ul>${rootCause.contributing_factors.map(f => `<li>${f}</li>`).join('')}</ul>
        </div>` : ''}
        <div class="cause-confidence">
            <span class="confidence-badge conf-${rootCause.confidence || 'low'}">
                ${(rootCause.confidence || 'low').toUpperCase()} confidence
            </span>
        </div>
    </div>


    <!-- Risks & Impact Grid -->
    <div class="results-grid">
        <div class="result-card risks-card">
            <h4>⚠️ Predictive Risks</h4>
            <div class="risks-timeline">
                ${risks.length === 0 ? '<p class="no-data">No significant risks predicted.</p>' :
            risks.map(risk => `
                    <div class="risk-item risk-prob-${(risk.probability || 'low').toLowerCase()}">
                        <div class="risk-header">
                            <span class="risk-probability prob-${(risk.probability || 'low').toLowerCase()}">
                                ${(risk.probability || 'low').toUpperCase()}
                            </span>
                            <span class="risk-timeframe" style="color:var(--vtext-muted); font-size:0.75rem; margin-left:auto;">${risk.timeframe || ''}</span>
                        </div>
                        <p class="risk-desc" style="margin-bottom:4px; font-weight:500;">${risk.risk || ''}</p>
                        <p class="risk-mitigation" style="font-size:0.85rem; color:var(--vtext-secondary);">💡 ${risk.mitigation || 'No mitigation suggested.'}</p>
                    </div>
                    `).join('')
        }
            </div>
        </div>

        <div class="result-card impact-card">
            <h4>🛡️ Public Safety Impact</h4>
            <div class="impact-content">
                <div class="impact-stat" style="display:flex; align-items:center; gap:12px; margin-bottom:12px;">
                    <div class="impact-icon" style="font-size:1.5rem;">👥</div>
                    <div>
                        <div class="impact-label" style="font-size:0.8rem; color:var(--vtext-muted);">Affected Population</div>
                        <div class="impact-value" style="font-weight:600;">${impact.affected_population_estimate || 'Unknown'}</div>
                    </div>
                </div>
                ${impact.affected_services && impact.affected_services.length > 0 ? `
                <div class="impact-services">
                    <div class="impact-label" style="font-size:0.8rem; color:var(--vtext-muted); margin-bottom:4px;">Affected Services</div>
                    <div class="service-tags" style="display:flex; flex-wrap:wrap; gap:4px;">
                        ${impact.affected_services.map(s => `<span class="service-tag" style="background:rgba(255,255,255,0.05); padding:2px 8px; border-radius:4px; font-size:0.75rem;">${s}</span>`).join('')}
                    </div>
                </div>` : ''}
            </div>
        </div>
    </div>

    <!-- Content Safety -->
    <div class="result-card">
        <h4>🔒 Content Safety</h4>
        <div class="safesearch-status ${data.is_flagged ? 'flagged' : 'safe'}">
            ${data.is_flagged ? '⚠️ Content Flagged' : '✅ Content Safe'}
        </div>
        <div class="safesearch-details">
            ${data.safe_search ? Object.entries(data.safe_search).map(([key, value]) => `
                <div class="safesearch-row">
                    <span class="ss-label">${key}</span>
                    <span class="ss-value ss-${value.toLowerCase()}">${value}</span>
                </div>
            `).join('') : ''}
        </div>
    </div>

    <!-- Recommended Actions -->
    <div class="result-card actions-card">
        <h4>📋 Recommended Actions</h4>
        <div class="actions-list">
            ${actions.length === 0 ? '<p class="no-data">No specific actions recommended.</p>' :
            actions.sort((a, b) => (a.priority || 5) - (b.priority || 5)).map(action => `
                <div class="action-item">
                    <span class="action-priority priority-${action.priority || 5}" style="font-weight:700; color:var(--vaccent); margin-right:10px;">P${action.priority || '?'}</span>
                    <div class="action-details" style="flex:1;">
                        <p class="action-text">${action.action || ''}</p>
                        <span class="action-party" style="font-size:0.75rem; color:var(--vtext-muted);">${action.responsible_party || ''}</span>
                    </div>
                </div>
                `).join('')
        }
        </div>
    </div>

    <!-- Environmental Context -->
    <div class="result-card env-card">
        <h4>🌿 Environmental Context</h4>
        <div class="env-content">
             ${envCtx.time_sensitivity ? `<p><strong>⏰ Time Sensitivity:</strong> ${envCtx.time_sensitivity}</p>` : ''}
             ${envCtx.weather_sensitivity ? `<p><strong>🌧️ Weather Sensitivity:</strong> ${envCtx.weather_sensitivity}</p>` : ''}
             <p style="margin-top:8px; font-size:0.9rem;"><strong>Lighting:</strong> ${envCtx.lighting || 'Unknown'} • <strong>Weather:</strong> ${envCtx.weather_conditions || 'Unknown'}</p>
        </div>
    </div>

    <!-- Justification -->
    <div class="result-card justification-card">
        <h4>📝 Severity Justification</h4>
        <p class="justification-text" style="font-style:italic; color:var(--vtext-secondary);">${severity.justification || 'No justification provided.'}</p>
    </div>
    `;

    target.innerHTML = html;
}
