/**
 * Review Page Logic
 * Fetches and displays AI analysis for a specific report ID.
 */

const VISION_API = 'http://127.0.0.1:8003';

// DOM Elements
const loadingState = document.getElementById('loadingState');
const errorState = document.getElementById('errorState');
const errorMessage = document.getElementById('errorMessage');
const resultsSection = document.getElementById('resultsSection');
const headerReportId = document.getElementById('headerReportId');

// Result Elements
const resultThumbnail = document.getElementById('resultThumbnail');
const fileInfo = document.getElementById('fileInfo');
const topLabel = document.getElementById('topLabel');
const labelsList = document.getElementById('labelsList');
const safesearchStatus = document.getElementById('safesearchStatus');
const safesearchDetails = document.getElementById('safesearchDetails');
const severityFill = document.getElementById('severityFill');
const severityLevel = document.getElementById('severityLevel');
const severityBannerLabel = document.getElementById('severityBannerLabel');
const urgencyBadge = document.getElementById('urgencyBadge');
const sceneDescription = document.getElementById('sceneDescription');
const incidentTypeBadge = document.getElementById('incidentTypeBadge');
const locationTypeBadge = document.getElementById('locationTypeBadge');
const causeContent = document.getElementById('causeContent');
const risksTimeline = document.getElementById('risksTimeline');
const impactContent = document.getElementById('impactContent');
const actionsList = document.getElementById('actionsList');
const videoCard = document.getElementById('videoCard');
const videoContent = document.getElementById('videoContent');
const envContent = document.getElementById('envContent');
const justificationText = document.getElementById('justificationText');

// Initialize
document.addEventListener('DOMContentLoaded', () => {
    const urlParams = new URLSearchParams(window.location.search);
    const reportId = urlParams.get('id');

    if (!reportId) {
        showError('No report ID specified.');
        return;
    }

    headerReportId.textContent = `#${reportId}`;
    fetchReportData(reportId);
});

async function fetchReportData(reportId) {
    try {
        // First try to check status to see if it's already analyzed
        // We might need a direct "get report details" endpoint, but "status" usually returns the full JSON if processed.
        // If not, we might need to fetch plain complaint data and then vision data.

        // Let's assume the status endpoint returns the latest analysis
        // We need the filename first. 
        // Strategy: 
        // 1. Fetch complaint details to get the image URL/filename.
        // 2. Derive filename.
        // 3. Fetch vision status.

        // 1. Fetch Complaint Details
        const reports = await fetchComplaints(); // From municipal_api.js
        const report = reports.find(r => r.id == reportId);

        if (!report) {
            throw new Error(`Report #${reportId} not found.`);
        }

        // 2. Derive filename
        let filename = report.image_url;
        if (!filename) throw new Error('Report has no image.');

        // Clean filename (remove path if present)
        filename = filename.split('/').pop();
        console.log(`Fetching analysis for: ${filename}`);

        // 3. Fetch Vision Status
        const res = await fetch(`${VISION_API}/vision/status/${filename}`);
        if (!res.ok) throw new Error('Failed to fetch analysis data.');

        const data = await res.json();

        if (!data.processed) {
            // It might be unprocessed. If so, maybe trigger analysis? 
            // For a "Review" page, we probably just want to say "Analysis Pending".
            showError('Analysis is still pending or not available for this report.');
            return;
        }

        showResults(data);

    } catch (error) {
        console.error(error);
        showError(error.message);
    }
}

function showError(msg) {
    loadingState.style.display = 'none';
    resultsSection.style.display = 'none';
    errorState.style.display = 'block';
    errorMessage.textContent = msg;
}

// ── Results Display Log (Copied from vision.js and adapted) ──
function showResults(data) {
    loadingState.style.display = 'none';
    resultsSection.style.display = 'block';

    // Thumbnail
    resultThumbnail.src = `${VISION_API}${data.thumbnail}`;
    fileInfo.textContent = data.filename;

    // Vision AI Labels
    if (data.top_label && data.top_label !== 'N/A') {
        topLabel.textContent = data.top_label;
        topLabel.style.display = 'block';
    } else {
        topLabel.style.display = 'none';
    }

    labelsList.innerHTML = '';
    if (data.labels && data.labels.length > 0) {
        data.labels.forEach((label) => {
            const tag = document.createElement('span');
            tag.className = 'label-tag';
            tag.textContent = label;
            labelsList.appendChild(tag);
        });
    }

    // SafeSearch
    if (data.is_flagged) {
        safesearchStatus.className = 'safesearch-status flagged';
        safesearchStatus.textContent = '⚠️ Content Flagged';
    } else {
        safesearchStatus.className = 'safesearch-status safe';
        safesearchStatus.textContent = '✅ Content Safe';
    }

    safesearchDetails.innerHTML = '';
    if (data.safe_search) {
        Object.entries(data.safe_search).forEach(([key, value]) => {
            const row = document.createElement('div');
            row.className = 'safesearch-row';
            row.innerHTML = `<span class="ss-label">${key}</span><span class="ss-value ss-${value.toLowerCase()}">${value}</span>`;
            safesearchDetails.appendChild(row);
        });
    }

    // AI Authenticity Check
    const authenticityBanner = document.getElementById('authenticityBanner');
    const authenticityIcon = document.getElementById('authenticityIcon');
    const authenticityTitle = document.getElementById('authenticityTitle');
    const authenticityDetail = document.getElementById('authenticityDetail');
    const authenticityIndicators = document.getElementById('authenticityIndicators');

    if (data.ai_generated) {
        authenticityBanner.style.display = 'flex';
        authenticityBanner.className = 'authenticity-banner ai-fake';
        authenticityIcon.textContent = '🤖';
        authenticityTitle.textContent = `AI-Generated Image Detected (${(data.ai_confidence || 'medium').toUpperCase()} confidence)`;
        authenticityDetail.textContent = `Recommendation: ${(data.ai_recommendation || 'reject').toUpperCase()}`;

        authenticityIndicators.innerHTML = '';
        if (data.ai_indicators && data.ai_indicators.length > 0) {
            const heading = document.createElement('strong');
            heading.textContent = 'Detection Indicators:';
            authenticityIndicators.appendChild(heading);
            const ul = document.createElement('ul');
            data.ai_indicators.forEach(ind => {
                const li = document.createElement('li');
                li.textContent = ind;
                ul.appendChild(li);
            });
            authenticityIndicators.appendChild(ul);
        }
    } else if (data.ai_generated === false && data.civic_analysis) {
        authenticityBanner.style.display = 'flex';
        authenticityBanner.className = 'authenticity-banner ai-authentic';
        authenticityIcon.textContent = '✅';
        authenticityTitle.textContent = 'Authentic Image Verified';
        authenticityDetail.textContent = 'This image passed AI-generation detection checks.';
        authenticityIndicators.innerHTML = '';
    } else {
        authenticityBanner.style.display = 'none';
    }

    // Civic Intelligence
    const civic = data.civic_analysis;
    if (!civic) {
        // If no civic analysis, hide detailed cards
        document.querySelectorAll('.scene-card, .cause-card, .risks-card, .impact-card, .actions-card, .env-card, .justification-card, .severity-banner')
            .forEach(el => el.style.display = 'none');
        return;
    }

    document.querySelectorAll('.scene-card, .cause-card, .risks-card, .impact-card, .actions-card, .env-card, .justification-card, .severity-banner')
        .forEach(el => el.style.display = '');

    // Severity Banner
    const severity = civic.severity || {};
    const svLevel = severity.level || 0;
    const svLabel = severity.label || 'Unknown';
    const pct = (svLevel / 10) * 100;
    severityFill.style.width = `${pct}%`;
    severityFill.className = `severity-fill severity-${getSeverityClass(svLevel)}`;
    severityLevel.textContent = `${svLevel}/10`;
    severityBannerLabel.textContent = svLabel;

    const urgency = (civic.public_safety_impact || {}).urgency_label || data.urgency || 'routine';
    urgencyBadge.textContent = urgency.toUpperCase();
    urgencyBadge.className = `urgency-badge urgency-${urgency}`;

    // Scene description
    sceneDescription.textContent = civic.scene_description || 'No description available.';
    const incType = civic.incident_type || 'other';
    incidentTypeBadge.textContent = incType.replace(/_/g, ' ');
    incidentTypeBadge.className = `incident-type-badge type-${incType}`;

    const envCtx = civic.environmental_context || {};
    const locType = envCtx.location_type || 'mixed';
    locationTypeBadge.textContent = locType.replace(/_/g, ' ');

    // Root Cause
    const rootCause = civic.root_cause_analysis || {};
    causeContent.innerHTML = `
        <div class="cause-main">
            <strong>Probable Cause:</strong> ${rootCause.probable_cause || 'Unknown'}
        </div>
        ${rootCause.contributing_factors && rootCause.contributing_factors.length > 0 ? `
        <div class="cause-factors">
            <strong>Contributing Factors:</strong>
            <ul>${rootCause.contributing_factors.map(f => `<li>${f}</li>`).join('')}</ul>
        </div>` : ''}
        <div class="cause-confidence">
            <span class="confidence-badge conf-${rootCause.confidence || 'low'}">${(rootCause.confidence || 'low').toUpperCase()} confidence</span>
        </div>
    `;

    // Predictive Risks
    const risks = civic.predictive_risks || [];
    risksTimeline.innerHTML = '';
    if (risks.length === 0) {
        risksTimeline.innerHTML = '<p class="no-data">No significant risks predicted.</p>';
    } else {
        risks.forEach((risk) => {
            const riskEl = document.createElement('div');
            riskEl.className = `risk-item risk-prob-${risk.probability || 'low'}`;
            riskEl.innerHTML = `
                <div class="risk-header">
                    <span class="risk-probability prob-${risk.probability || 'low'}">${(risk.probability || 'low').toUpperCase()}</span>
                    <span class="risk-timeframe">${formatTimeframe(risk.timeframe)}</span>
                </div>
                <p class="risk-desc">${risk.risk || ''}</p>
                <p class="risk-mitigation">💡 ${risk.mitigation || 'No mitigation suggested.'}</p>
            `;
            risksTimeline.appendChild(riskEl);
        });
    }

    // Public Safety Impact
    const impact = civic.public_safety_impact || {};
    impactContent.innerHTML = `
        <div class="impact-stat">
            <div class="impact-icon">👥</div>
            <div>
                <div class="impact-label">Affected Population</div>
                <div class="impact-value">${impact.affected_population_estimate || 'Unknown'}</div>
            </div>
        </div>
        ${impact.affected_services && impact.affected_services.length > 0 ? `
        <div class="impact-services">
            <div class="impact-label">Affected Services</div>
            <div class="service-tags">${impact.affected_services.map(s => `<span class="service-tag">${s}</span>`).join('')}</div>
        </div>` : ''}
        ${impact.accessibility_impact ? `
        <div class="impact-accessibility">
            <div class="impact-icon">♿</div>
            <div>
                <div class="impact-label">Accessibility Impact</div>
                <div class="impact-value">${impact.accessibility_impact}</div>
            </div>
        </div>` : ''}
    `;

    // Recommended Actions
    const actions = civic.recommended_actions || [];
    actionsList.innerHTML = '';
    if (actions.length === 0) {
        actionsList.innerHTML = '<p class="no-data">No specific actions recommended.</p>';
    } else {
        actions.sort((a, b) => (a.priority || 5) - (b.priority || 5));
        actions.forEach((action) => {
            const actEl = document.createElement('div');
            actEl.className = 'action-item';
            actEl.innerHTML = `
                <span class="action-priority priority-${action.priority || 5}">P${action.priority || '?'}</span>
                <div class="action-details">
                    <p class="action-text">${action.action || ''}</p>
                    <span class="action-party">${action.responsible_party || ''}</span>
                </div>
            `;
            actionsList.appendChild(actEl);
        });
    }

    // Video Analysis
    const videoAnalysis = civic.video_analysis;
    if (videoAnalysis) {
        videoCard.style.display = '';
        videoContent.innerHTML = `
            <div class="video-stat"><span class="video-label">Trend:</span><span class="video-trend trend-${videoAnalysis.temporal_trend || 'stable'}">${(videoAnalysis.temporal_trend || 'stable').toUpperCase()}</span></div>
            <div class="video-stat"><span class="video-label">Rate of Change:</span><span>${videoAnalysis.rate_of_change || 'N/A'}</span></div>
            <div class="video-stat"><span class="video-label">Duration Estimate:</span><span>${videoAnalysis.duration_estimate || 'N/A'}</span></div>
        `;
    } else {
        videoCard.style.display = 'none';
    }

    // Environmental Context
    envContent.innerHTML = `
        ${envCtx.time_sensitivity ? `<p><strong>⏰ Time Sensitivity:</strong> ${envCtx.time_sensitivity}</p>` : ''}
        ${envCtx.weather_sensitivity ? `<p><strong>🌧️ Weather Sensitivity:</strong> ${envCtx.weather_sensitivity}</p>` : ''}
    `;

    // Severity Justification
    justificationText.textContent = severity.justification || 'No justification provided.';
}

function getSeverityClass(level) {
    if (level <= 2) return 'minor';
    if (level <= 4) return 'moderate';
    if (level <= 6) return 'significant';
    if (level <= 8) return 'severe';
    return 'critical';
}

function formatTimeframe(tf) {
    const map = {
        within_hours: '⏱️ Within Hours',
        within_days: '📅 Within Days',
        within_weeks: '📆 Within Weeks',
        within_months: '🗓️ Within Months',
    };
    return map[tf] || tf || 'Unknown';
}
