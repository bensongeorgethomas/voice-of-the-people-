/**
 * Vision Upload – Municipal Dashboard Integration
 * All API calls point to the main backend at port 8003.
 */

const VISION_API = 'http://127.0.0.1:8003';

// ── DOM Elements ────────────────────────────────────────────────────────────
const dropZone = document.getElementById('dropZone');
const fileInput = document.getElementById('fileInput');
const previewContainer = document.getElementById('previewContainer');
const previewImage = document.getElementById('previewImage');
const previewVideo = document.getElementById('previewVideo');
const previewName = document.getElementById('previewName');
const previewSize = document.getElementById('previewSize');
const previewType = document.getElementById('previewType');
const uploadBtn = document.getElementById('uploadBtn');
const cancelBtn = document.getElementById('cancelBtn');
const uploadSection = document.getElementById('uploadSection');

// Gallery Elements
const gallerySection = document.getElementById('gallerySection');
const galleryGrid = document.getElementById('galleryGrid');

const processingSection = document.getElementById('processingSection');
const processingStatus = document.getElementById('processingStatus');
const processingDetail = document.getElementById('processingDetail');
const progressFill = document.getElementById('progressFill');
const resultsSection = document.getElementById('resultsSection');
const resultThumbnail = document.getElementById('resultThumbnail');
const fileInfo = document.getElementById('fileInfo');
const topLabel = document.getElementById('topLabel');
const labelsList = document.getElementById('labelsList');
const safesearchStatus = document.getElementById('safesearchStatus');
const safesearchDetails = document.getElementById('safesearchDetails');
const newUploadBtn = document.getElementById('newUploadBtn');
const toggleHistory = document.getElementById('toggleHistory');
const historySection = document.getElementById('historySection');
const historyGrid = document.getElementById('historyGrid');
const closeHistory = document.getElementById('closeHistory');

// Civic Intelligence elements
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
const shareGroup = document.getElementById('shareGroup');
const shareHint = document.getElementById('shareHint');
const shareAdminBtn = document.getElementById('shareAdminBtn');
const shareCitizenBtn = document.getElementById('shareCitizenBtn');
const shareWorkerBtn = document.getElementById('shareWorkerBtn');
const workerPickerModal = document.getElementById('workerPickerModal');
const workerPickerList = document.getElementById('workerPickerList');
const workerPickerStatus = document.getElementById('workerPickerStatus');
const workerPickerCloseBtn = document.getElementById('workerPickerCloseBtn');
const workerPickerCancelBtn = document.getElementById('workerPickerCancelBtn');
const workerPickerAssignBtn = document.getElementById('workerPickerAssignBtn');

let selectedFile = null;
let currentReportId = null;
let previewObjectUrl = null;
let pollingIntervalId = null;
let workerPickerReportId = null;
let workerPickerSelectedWorkerId = null;
let workerPickerWorkers = [];
let currentManualReviewRequired = false;
let currentManualReviewReasons = [];
let workerSent = false;   // true after worker successfully assigned for current report
let citizenSent = false;  // true after citizen notified for current report

// ── Initialization ──────────────────────────────────────────────────────────
document.addEventListener('DOMContentLoaded', () => {
    setShareContext(null);
    loadRecentSubmissions();
    initWorkerPicker();

    // Re-query galleryGrid to ensure it's available
    const gallery = document.getElementById('galleryGrid');

    // Event delegation for clickable gallery items
    if (gallery) {
        console.log('Gallery grid found, attaching event listener'); // Debug log
        gallery.addEventListener('click', handleGalleryClick);
        gallery.addEventListener('keydown', handleGalleryKeydown);
    } else {
        console.error('Gallery grid not found!'); // Debug log
    }
});

// Handle click on any gallery item
function handleGalleryClick(event) {
    console.log('Gallery clicked:', event.target); // Debug log

    const target = event.target instanceof Element
        ? event.target
        : event.target?.parentElement;
    if (!target) {
        return;
    }

    const galleryItem = target.closest('.gallery-item');

    if (!galleryItem) {
        console.log('Click was not on a gallery item'); // Debug log
        return;
    }

    console.log('Gallery item selected!', galleryItem); // Debug log

    event.preventDefault();
    event.stopPropagation(); // Prevent any other handlers from firing

    const reportId = galleryItem.dataset.reportId;
    if (!reportId) {
        console.warn('No report ID found on selected gallery item');
        alert('Error: No report ID found');
        return;
    }

    const numericId = Number(reportId);
    if (isNaN(numericId) || numericId <= 0) {
        console.warn('Invalid report ID:', reportId);
        alert('Error: Invalid report ID');
        return;
    }

    console.log('Selected gallery item report ID:', numericId); // Debug log
    analyzeReport(numericId);
}

function handleGalleryKeydown(event) {
    if (event.key !== 'Enter' && event.key !== ' ') {
        return;
    }

    const target = event.target instanceof Element
        ? event.target
        : event.target?.parentElement;
    if (!target) {
        return;
    }

    const galleryItem = target.closest('.gallery-item');
    if (!galleryItem) {
        return;
    }

    event.preventDefault();

    const reportId = Number(galleryItem.dataset.reportId);
    if (!Number.isInteger(reportId) || reportId <= 0) {
        return;
    }

    analyzeReport(reportId);
}

window.addEventListener('beforeunload', () => {
    clearPreviewObjectUrl();
    if (pollingIntervalId) {
        clearInterval(pollingIntervalId);
        pollingIntervalId = null;
    }
});

// ── Sharing Context Logic ───────────────────────────────────────────────────
function setShareContext(reportId) {
    const parsed = Number(reportId);
    const newId = Number.isInteger(parsed) && parsed > 0 ? parsed : null;

    // Reset one-time send flags whenever the active report changes
    if (newId !== currentReportId) {
        workerSent = false;
        citizenSent = false;
    }

    currentReportId = newId;

    if (currentReportId === null) {
        currentManualReviewRequired = false;
        currentManualReviewReasons = [];
    }
    applySharePolicy();
}

function setManualReviewState(required, reasons = []) {
    currentManualReviewRequired = Boolean(required);
    currentManualReviewReasons = Array.isArray(reasons)
        ? reasons.map((reason) => String(reason)).filter((reason) => reason.trim() !== '')
        : [];
    applySharePolicy();
}

function applySharePolicy() {
    if (!shareGroup) return;

    const enabled = currentReportId !== null;

    // Admin button: always toggles normally
    if (shareAdminBtn) {
        shareAdminBtn.disabled = !enabled;
        shareAdminBtn.style.opacity = enabled ? '1' : '0.55';
        shareAdminBtn.style.cursor = enabled ? 'pointer' : 'not-allowed';
    }

    // Citizen button: disabled once sent OR when report not loaded OR manual review required
    if (shareCitizenBtn) {
        const citizenAllowed = enabled && !citizenSent && !currentManualReviewRequired;
        shareCitizenBtn.disabled = !citizenAllowed;
        shareCitizenBtn.style.opacity = citizenAllowed ? '1' : '0.55';
        shareCitizenBtn.style.cursor = citizenAllowed ? 'pointer' : 'not-allowed';
        shareCitizenBtn.title = citizenSent ? 'Already notified citizen for this report' : '';
    }

    // Worker button: disabled once sent OR when report not loaded OR manual review required
    if (shareWorkerBtn) {
        const workerAllowed = enabled && !workerSent && !currentManualReviewRequired;
        shareWorkerBtn.disabled = !workerAllowed;
        shareWorkerBtn.style.opacity = workerAllowed ? '1' : '0.55';
        shareWorkerBtn.style.cursor = workerAllowed ? 'pointer' : 'not-allowed';
        shareWorkerBtn.title = workerSent ? 'Worker already assigned for this report' : '';
    }

    if (shareHint) {
        if (!enabled) {
            shareHint.style.display = 'inline-block';
            shareHint.textContent = 'Sharing is available only for analyzed existing reports.';
        } else if (currentManualReviewRequired) {
            shareHint.style.display = 'inline-block';
            shareHint.textContent = 'Low-confidence result routed to manual review queue. Share to admin only.';
        } else if (citizenSent || workerSent) {
            shareHint.style.display = 'inline-block';
            const parts = [];
            if (citizenSent) parts.push('Citizen notified');
            if (workerSent) parts.push('Worker assigned');
            shareHint.textContent = parts.join(' · ') + ' — already sent for this report.';
        } else {
            shareHint.style.display = 'none';
            shareHint.textContent = '';
        }
    }
}

function clearPreviewObjectUrl() {
    if (!previewObjectUrl) return;
    URL.revokeObjectURL(previewObjectUrl);
    previewObjectUrl = null;
}

function pickDefined(...values) {
    for (const value of values) {
        if (value !== undefined && value !== null) {
            return value;
        }
    }
    return undefined;
}

function toBoolean(value, defaultValue = false) {
    if (typeof value === 'boolean') return value;
    if (typeof value === 'number') return value !== 0;
    if (typeof value === 'string') {
        const lowered = value.trim().toLowerCase();
        if (['1', 'true', 'yes', 'y'].includes(lowered)) return true;
        if (['0', 'false', 'no', 'n'].includes(lowered)) return false;
    }
    return defaultValue;
}

function toNumber(value, defaultValue = 0) {
    const parsed = Number(value);
    return Number.isFinite(parsed) ? parsed : defaultValue;
}

function toStringList(value) {
    if (Array.isArray(value)) {
        return value
            .map((item) => String(item))
            .filter((item) => item.trim() !== '');
    }
    if (typeof value === 'string' && value.trim() !== '') {
        return [value.trim()];
    }
    return [];
}

function resolveGovernanceDecision(data, civic) {
    const sync = data && typeof data.sync === 'object' ? data.sync : {};
    const reviewWorkflow = civic && typeof civic.review_workflow === 'object'
        ? civic.review_workflow
        : {};

    const manualReviewRequired = toBoolean(
        pickDefined(
            sync.manual_review_required,
            data?.manual_review_required,
            reviewWorkflow.manual_review_required
        ),
        false
    );

    const manualReviewReasons = toStringList(
        pickDefined(
            sync.manual_review_reasons,
            data?.manual_review_reasons,
            reviewWorkflow.manual_review_reasons
        )
    );

    const confidenceScore = toNumber(
        pickDefined(
            sync.analysis_confidence_score,
            data?.analysis_confidence_score,
            reviewWorkflow.analysis_confidence_score,
            civic?.analysis_confidence_score
        ),
        0
    );

    const confidenceLevel = String(
        pickDefined(
            sync.analysis_confidence_level,
            data?.analysis_confidence_level,
            reviewWorkflow.analysis_confidence_level,
            civic?.analysis_confidence_level,
            'low'
        )
    ).toLowerCase();

    const confidenceThreshold = toNumber(
        pickDefined(
            sync.confidence_threshold,
            data?.confidence_threshold,
            reviewWorkflow.confidence_threshold
        ),
        0.6
    );

    const reviewQueue = String(
        pickDefined(
            sync.review_queue,
            data?.review_queue,
            reviewWorkflow.queue,
            manualReviewRequired ? 'manual_review' : 'auto_triage'
        )
    );

    const modelMetadataCandidate = pickDefined(
        sync.model_metadata,
        data?.model_metadata,
        civic?.model_metadata
    );
    const modelMetadata = modelMetadataCandidate && typeof modelMetadataCandidate === 'object'
        ? modelMetadataCandidate
        : {};

    return {
        manualReviewRequired,
        manualReviewReasons,
        confidenceScore,
        confidenceLevel,
        confidenceThreshold,
        reviewQueue,
        modelMetadata,
    };
}

function ensureGovernanceCard() {
    if (!resultsSection) return null;

    let card = document.getElementById('governanceCard');
    if (card) return card;

    card = document.createElement('div');
    card.id = 'governanceCard';
    card.className = 'result-card';
    card.innerHTML = `
        <h4>Model Governance</h4>
        <div id="governanceDecision" class="safesearch-status safe">Auto-triage eligible</div>
        <div id="governanceConfidence" style="margin-top:10px;"></div>
        <div id="governanceReasons" style="margin-top:8px;"></div>
        <div id="governanceModelMeta" style="margin-top:8px;"></div>
    `;

    const actionsCard = resultsSection.querySelector('.actions-card');
    if (actionsCard && actionsCard.parentNode) {
        actionsCard.parentNode.insertBefore(card, actionsCard);
    } else {
        resultsSection.appendChild(card);
    }
    return card;
}

function renderGovernanceCard(governance) {
    const card = ensureGovernanceCard();
    if (!card) return;

    card.style.display = '';
    const decision = card.querySelector('#governanceDecision');
    const confidence = card.querySelector('#governanceConfidence');
    const reasons = card.querySelector('#governanceReasons');
    const modelMeta = card.querySelector('#governanceModelMeta');

    if (decision) {
        if (governance.manualReviewRequired) {
            decision.className = 'safesearch-status flagged';
            decision.textContent = 'Manual review required';
        } else {
            decision.className = 'safesearch-status safe';
            decision.textContent = 'Auto-triage eligible';
        }
    }

    if (confidence) {
        const pct = Math.max(0, Math.min(100, Math.round(governance.confidenceScore * 100)));
        confidence.innerHTML = `
            <div><strong>Confidence:</strong> ${pct}% (${escapeHtml(governance.confidenceLevel)})</div>
            <div><strong>Threshold:</strong> ${Math.round(governance.confidenceThreshold * 100)}%</div>
            <div><strong>Queue:</strong> ${escapeHtml(governance.reviewQueue)}</div>
        `;
    }

    if (reasons) {
        if (governance.manualReviewReasons.length > 0) {
            reasons.innerHTML = `
                <strong>Decision reasons:</strong>
                <ul style="margin:6px 0 0 18px;">
                    ${governance.manualReviewReasons.map((reason) => `<li>${escapeHtml(reason)}</li>`).join('')}
                </ul>
            `;
        } else {
            reasons.innerHTML = '<strong>Decision reasons:</strong> No explicit reasons provided.';
        }
    }

    if (modelMeta) {
        const provider = escapeHtml(governance.modelMetadata.provider || 'vertex_ai');
        const modelName = escapeHtml(governance.modelMetadata.model_name || 'unknown');
        const modelVersion = escapeHtml(governance.modelMetadata.model_version || 'unknown');
        const pipelineVersion = escapeHtml(governance.modelMetadata.pipeline_version || 'unknown');
        const promptVersion = escapeHtml(governance.modelMetadata.prompt_version || 'unknown');
        const generatedAt = governance.modelMetadata.generated_at
            ? escapeHtml(governance.modelMetadata.generated_at)
            : 'N/A';

        modelMeta.innerHTML = `
            <strong>Model metadata:</strong>
            <div style="margin-top:6px;">${provider} | ${modelName} | ${modelVersion}</div>
            <div>Pipeline ${pipelineVersion} | Prompt ${promptVersion}</div>
            <div>Generated at: ${generatedAt}</div>
        `;
    }
}

// ── Drag & Drop ─────────────────────────────────────────────────────────────
if (dropZone) {
    dropZone.addEventListener('dragover', (e) => {
        e.preventDefault();
        dropZone.classList.add('drag-over');
    });

    dropZone.addEventListener('dragleave', () => {
        dropZone.classList.remove('drag-over');
    });

    dropZone.addEventListener('drop', (e) => {
        e.preventDefault();
        dropZone.classList.remove('drag-over');
        const file = e.dataTransfer.files[0];
        if (file && (file.type.startsWith('image/') || file.type.startsWith('video/'))) {
            handleFileSelect(file);
        }
    });

    dropZone.addEventListener('click', () => fileInput.click());
}

if (fileInput) {
    fileInput.addEventListener('change', (e) => {
        if (e.target.files[0]) {
            handleFileSelect(e.target.files[0]);
        }
    });
}

// ── File Selection ──────────────────────────────────────────────────────────
function handleFileSelect(file) {
    if (!(file.type.startsWith('image/') || file.type.startsWith('video/'))) {
        alert('Unsupported file type. Please upload an image or video.');
        return;
    }

    const isVideo = file.type.startsWith('video/');
    const maxSizeBytes = isVideo ? 50 * 1024 * 1024 : 10 * 1024 * 1024;
    if (file.size > maxSizeBytes) {
        const maxSizeMb = isVideo ? 50 : 10;
        alert(`File is too large. Maximum allowed size is ${maxSizeMb} MB.`);
        fileInput.value = '';
        return;
    }

    selectedFile = file;

    previewName.textContent = file.name;
    previewSize.textContent = formatBytes(file.size);
    previewType.textContent = isVideo ? '📹 Video' : '🖼️ Image';

    if (isVideo) {
        clearPreviewObjectUrl();
        previewImage.style.display = 'none';
        previewVideo.style.display = 'block';
        previewObjectUrl = URL.createObjectURL(file);
        previewVideo.src = previewObjectUrl;
    } else {
        clearPreviewObjectUrl();
        previewVideo.style.display = 'none';
        previewImage.style.display = 'block';
        const reader = new FileReader();
        reader.onload = (e) => { previewImage.src = e.target.result; };
        reader.readAsDataURL(file);
    }

    dropZone.style.display = 'none';
    previewContainer.style.display = 'block';

    if (gallerySection) gallerySection.style.display = 'none';
}

if (cancelBtn) {
    cancelBtn.addEventListener('click', () => {
        selectedFile = null;
        clearPreviewObjectUrl();
        previewContainer.style.display = 'none';
        dropZone.style.display = 'block';
        fileInput.value = '';
        previewImage.src = '';
        previewVideo.src = '';
        if (gallerySection) gallerySection.style.display = 'block';
    });
}

// ── API Helper Functions ────────────────────────────────────────────────────
// NOTE: getHeaders(), fetchComplaints(), fetchWorkers(), and assignTask()
// are defined in municipal_api.js (loaded before this script). Do not redefine them here.

// ── Gallery Logic ───────────────────────────────────────────────────────────
async function loadRecentSubmissions() {
    if (!galleryGrid) return;

    try {
        const reports = await fetchComplaints();
        // Backend returns all reports. Filter for those with images.
        // The API returns list of ReportOut, which has 'image_url'. 
        // We need to handle potential nulls.
        const reportsWithImages = reports.filter(r => r.image_url && r.image_url.trim() !== '');

        galleryGrid.innerHTML = '';

        if (reportsWithImages.length === 0) {
            galleryGrid.innerHTML = '<div class="gallery-empty">No reports with images found.</div>';
            return;
        }

        reportsWithImages.sort((a, b) => new Date(b.created_at) - new Date(a.created_at));

        reportsWithImages.forEach(report => {
            const item = document.createElement('div');
            item.className = 'gallery-item';
            item.dataset.reportId = String(report.id);
            item.setAttribute('role', 'button');
            item.setAttribute('tabindex', '0');

            const date = new Date(report.created_at);
            const dateStr = date.toLocaleDateString();
            const userEmail = report.user_email || 'Anonymous/Unknown';

            let imgSrc = report.image_url;
            if (!imgSrc.includes('/') && !imgSrc.startsWith('http')) {
                imgSrc = `uploads/${imgSrc}`;
            }

            const fullSrc = imgSrc.startsWith('http') ? imgSrc : `${VISION_API}/${imgSrc}`.replace(/([^:]\/)\/+/g, "$1");

            item.innerHTML = `
                <div class="gallery-left">
                    <div class="gallery-image-wrapper">
                        <img src="${fullSrc}" alt="Report #${report.id}" loading="lazy" onerror="this.onerror=null;this.src='https://placehold.co/60x60?text=Err';">
                    </div>
                    <div class="gallery-user-info">
                        <span class="user-email">${userEmail}</span>
                        <span class="report-select-hint">Click to analyze</span>
                        <span class="report-meta">#${report.id} • ${report.category || 'Uncategorized'} • ${dateStr}</span>
                    </div>
                </div>
            `;

            galleryGrid.appendChild(item);
        });

    } catch (e) {
        console.error("Failed to load gallery:", e);
        galleryGrid.innerHTML = '<div class="gallery-empty">Failed to load recent submissions.</div>';
    }
}

async function analyzeReport(reportId) {
    // Set sharing context immediately
    setManualReviewState(false, []);
    currentReportId = reportId;
    setShareContext(reportId);

    uploadSection.style.display = 'none';
    if (gallerySection) gallerySection.style.display = 'none';
    resultsSection.style.display = 'none';
    historySection.style.display = 'none';

    processingSection.style.display = 'block';
    processingStatus.textContent = 'Retrieving report image...';
    processingDetail.textContent = 'Sending to Analysis Pipeline';
    progressFill.style.width = '10%';

    try {
        const response = await fetch(`${VISION_API}/vision/analyze-report/${reportId}`, {
            method: 'POST',
            headers: getHeaders()
        });

        if (!response.ok) {
            const err = await response.json();
            throw new Error(err.detail || 'Analysis start failed');
        }

        const result = await response.json();
        progressFill.style.width = '30%';
        processingStatus.textContent = 'Re-processing with Vision AI...';

        startPolling(result.filename);

    } catch (error) {
        setShareContext(null);
        processingSection.style.display = 'none';
        uploadSection.style.display = 'block';
        if (gallerySection) gallerySection.style.display = 'block';
        alert('Analysis failed: ' + error.message);
    }
}

// ── Upload ──────────────────────────────────────────────────────────────────
if (uploadBtn) {
    uploadBtn.addEventListener('click', async () => {
        if (!selectedFile) return;

        setShareContext(null);
        uploadSection.style.display = 'none';
        if (gallerySection) gallerySection.style.display = 'none';
        resultsSection.style.display = 'none';
        historySection.style.display = 'none';
        processingSection.style.display = 'block';
        processingStatus.textContent = 'Uploading to Cloud Storage...';
        processingDetail.textContent = 'Preparing for AI analysis';
        progressFill.style.width = '10%';

        const formData = new FormData();
        formData.append('file', selectedFile);

        try {
            const response = await fetch(`${VISION_API}/vision/upload`, {
                method: 'POST',
                body: formData,
            });

            if (!response.ok) {
                const err = await response.json();
                throw new Error(err.detail || 'Upload failed');
            }

            const result = await response.json();
            selectedFile = null;
            fileInput.value = '';
            clearPreviewObjectUrl();
            progressFill.style.width = '30%';
            processingStatus.textContent = 'Running Vision AI label detection...';
            processingDetail.textContent = 'Then Gemini Civic Intelligence analysis';

            startPolling(result.filename);
        } catch (error) {
            processingSection.style.display = 'none';
            uploadSection.style.display = 'block';
            previewContainer.style.display = 'none';
            dropZone.style.display = 'block';
            if (gallerySection) gallerySection.style.display = 'block';
            alert('Upload failed: ' + error.message);
        }
    });
}

// ── Polling ─────────────────────────────────────────────────────────────────
function startPolling(filename) {
    let attempts = 0;
    const maxAttempts = 90;
    const phases = [
        { at: 0, pct: '35%', status: 'Vision AI processing...', detail: 'Label detection & SafeSearch' },
        { at: 5, pct: '50%', status: 'Gemini analysing scene...', detail: 'Contextual understanding in progress' },
        { at: 10, pct: '60%', status: 'Assessing severity & risks...', detail: 'Predictive risk analysis' },
        { at: 15, pct: '70%', status: 'Evaluating public impact...', detail: 'Safety impact estimation' },
        { at: 20, pct: '80%', status: 'Generating recommendations...', detail: 'Compiling final report' },
        { at: 25, pct: '90%', status: 'Almost done...', detail: 'Finalising civic intelligence report' },
    ];

    if (pollingIntervalId) {
        clearInterval(pollingIntervalId);
        pollingIntervalId = null;
    }

    pollingIntervalId = setInterval(async () => {
        attempts++;

        for (const phase of phases) {
            if (attempts === phase.at) {
                progressFill.style.width = phase.pct;
                processingStatus.textContent = phase.status;
                processingDetail.textContent = phase.detail;
            }
        }

        if (attempts >= maxAttempts) {
            clearInterval(pollingIntervalId);
            pollingIntervalId = null;
            setShareContext(null);
            processingSection.style.display = 'none';
            uploadSection.style.display = 'block';
            dropZone.style.display = 'block';
            previewContainer.style.display = 'none';
            if (gallerySection) gallerySection.style.display = 'block';
            alert('Processing timed out.');
            return;
        }

        try {
            const res = await fetch(`${VISION_API}/vision/status/${filename}`);
            const data = await res.json();

            if (data.processed) {
                clearInterval(pollingIntervalId);

                if (currentReportId) {
                    processingStatus.textContent = 'Syncing analysis with database...';
                    try {
                        const syncRes = await fetch(`${VISION_API}/vision/sync-report/${encodeURIComponent(currentReportId)}`, {
                            method: 'POST',
                            headers: getHeaders(),
                            body: JSON.stringify({ filename: filename })
                        });
                        if (!syncRes.ok) {
                            console.warn('Sync report returned error', await syncRes.text());
                        } else {
                            data.sync = await syncRes.json();
                            if (data.sync?.manual_review_required) {
                                processingDetail.textContent = 'Low confidence detected. Routed to manual review queue.';
                            }
                        }
                    } catch (syncErr) {
                        console.error('Database sync failed:', syncErr);
                    }
                }
                pollingIntervalId = null;
                progressFill.style.width = '100%';
                processingStatus.textContent = 'Analysis complete!';
                setTimeout(() => {
                    processingSection.style.display = 'none';
                    showResults(data);
                }, 600);
            }
        } catch (err) {
            console.error('Polling error:', err);
        }
    }, 3000);
}

// ── Results Display ─────────────────────────────────────────────────────────
function showResults(data) {
    resultsSection.style.display = 'block';
    setShareContext(currentReportId);

    resultThumbnail.src = data.thumbnail ? `${VISION_API}${data.thumbnail}` : '';
    fileInfo.textContent = data.filename;

    // -- Image Details Card -----------------------------------------------
    const imageDetailsGrid = document.getElementById('imageDetailsGrid');
    if (imageDetailsGrid) {
        const uploadDate = data.upload_timestamp
            ? new Date(data.upload_timestamp).toLocaleString()
            : 'Unknown';
        const aiStatus = data.ai_generated
            ? '<span style="color:#ef4444;font-weight:700;">&#9888; AI-Generated</span>'
            : '<span style="color:#34d399;font-weight:700;">&#10003; Authentic</span>';
        const seProb = (data.se_raw && data.se_raw.ai_prob != null)
            ? (Math.round(data.se_raw.ai_prob * 100) + '% AI probability')
            : 'Not checked';
        const dims = (data.image_width && data.image_height)
            ? (data.image_width + ' x ' + data.image_height + ' px')
            : '--';
        const items = [
            { label: 'Filename',   value: data.filename || '--' },
            { label: 'File Type',  value: data.file_type || (data.media_type || '').toUpperCase() || '--' },
            { label: 'File Size',  value: data.file_size_human || '--' },
            { label: 'Uploaded',   value: uploadDate },
            { label: 'Top Label',  value: data.top_label || '--' },
            { label: 'Labels',     value: (data.labels || []).join(', ') || '--' },
            { label: 'Dimensions', value: dims },
            { label: 'AI Check',   value: aiStatus, raw: true },
            { label: 'SE Score',   value: seProb },
            { label: 'Media Type', value: data.media_type || '--' },
        ];
        imageDetailsGrid.innerHTML = items.map(function(item) {
            return '<div class="img-detail-row"><span class="img-detail-label">' + escapeHtml(item.label) + '</span><span class="img-detail-value">' + (item.raw ? item.value : escapeHtml(String(item.value))) + '</span></div>';
        }).join('');
    }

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

    // ── AI Authenticity Check ───────────────────────────────────────────
    const authenticityBanner = document.getElementById("authenticityBanner");
    const authenticityIcon = document.getElementById("authenticityIcon");
    const authenticityTitle = document.getElementById("authenticityTitle");
    const authenticityDetail = document.getElementById("authenticityDetail");
    const authenticityIndicators = document.getElementById("authenticityIndicators");

    if (data.ai_generated) {
        authenticityBanner.style.display = "flex";
        authenticityBanner.className = "authenticity-banner ai-fake";
        authenticityIcon.textContent = "🤖";
        authenticityTitle.textContent = `AI-Generated Image Detected (${(data.ai_confidence || "medium").toUpperCase()} confidence)`;
        authenticityDetail.textContent = `Recommendation: ${(data.ai_recommendation || "reject").toUpperCase()} — This image appears to be artificially generated and should not be used for incident reporting.`;

        authenticityIndicators.innerHTML = "";
        if (data.ai_indicators && data.ai_indicators.length > 0) {
            const heading = document.createElement("strong");
            heading.textContent = "Detection Indicators:";
            authenticityIndicators.appendChild(heading);
            const ul = document.createElement("ul");
            data.ai_indicators.forEach(ind => {
                const li = document.createElement("li");
                li.textContent = ind;
                ul.appendChild(li);
            });
            authenticityIndicators.appendChild(ul);
        }
    } else if (data.processed || data.civic_analysis) {
        // Show "Image Verified" for any successfully analysed, non-AI image
        authenticityBanner.style.display = "flex";
        authenticityBanner.className = "authenticity-banner ai-authentic";
        authenticityIcon.textContent = "✅";
        authenticityTitle.textContent = "Image Verified";

        // Build detail line based on how verification was done
        const seRaw = data.se_raw;
        const aiProb = seRaw ? seRaw.ai_prob : null;
        let detailText = "";
        if (aiProb !== null && aiProb !== undefined) {
            const aiPct = Math.round(aiProb * 100);
            detailText = `SightEngine AI detection: ${aiPct}% AI probability — image is authentic. Civic analysis complete.`;
        } else {
            detailText = "Image passed authenticity checks. Civic analysis complete.";
        }
        authenticityDetail.textContent = detailText;

        // Verification source badges
        authenticityIndicators.innerHTML = "";
        const badgeWrap = document.createElement("div");
        badgeWrap.className = "verify-badges";

        const badges = [];
        if (aiProb !== null && aiProb !== undefined) {
            badges.push({ icon: "🔍", text: "SightEngine Checked", cls: "vbadge-ok" });
        }
        if (data.civic_analysis) {
            badges.push({ icon: "🏙️", text: "Civic Analysis Done", cls: "vbadge-ok" });
        }
        if (data.labels && data.labels.length > 0) {
            badges.push({ icon: "🏷️", text: `${data.labels.length} Labels Detected`, cls: "vbadge-info" });
        }

        badges.forEach(b => {
            const span = document.createElement("span");
            span.className = `verify-badge ${b.cls}`;
            span.textContent = `${b.icon} ${b.text}`;
            badgeWrap.appendChild(span);
        });
        authenticityIndicators.appendChild(badgeWrap);
    } else {
        if (authenticityBanner) {
            authenticityBanner.style.display = "none";
        }
    }

    const civic = data.civic_analysis;
    const governance = resolveGovernanceDecision(data, civic);
    setManualReviewState(governance.manualReviewRequired, governance.manualReviewReasons);
    renderGovernanceCard(governance);

    if (!civic) {
        document.querySelectorAll('.scene-card, .cause-card, .risks-card, .impact-card, .actions-card, .env-card, .justification-card, .severity-banner')
            .forEach(el => el.style.display = 'none');
        return;
    }

    document.querySelectorAll('.scene-card, .cause-card, .risks-card, .impact-card, .actions-card, .env-card, .justification-card, .severity-banner')
        .forEach(el => el.style.display = '');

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

    sceneDescription.textContent = civic.scene_description || 'No description available.';
    const incType = civic.incident_type || 'other';
    incidentTypeBadge.textContent = incType.replace(/_/g, ' ');
    incidentTypeBadge.className = `incident-type-badge type-${incType}`;

    const envCtx = civic.environmental_context || {};
    const locType = envCtx.location_type || 'mixed';
    locationTypeBadge.textContent = locType.replace(/_/g, ' ');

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
    `;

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

    // Video Analysis (conditional)
    const videoAnalysis = civic.video_analysis;
    if (videoAnalysis) {
        if(videoCard) videoCard.style.display = "";
        if(videoContent) videoContent.innerHTML = `
            <div class="video-stat">
                <span class="video-label">Trend:</span>
                <span class="video-trend trend-${videoAnalysis.temporal_trend || "stable"}">${(videoAnalysis.temporal_trend || "stable").toUpperCase()}</span>
            </div>
            <div class="video-stat">
                <span class="video-label">Rate of Change:</span>
                <span>${videoAnalysis.rate_of_change || "N/A"}</span>
            </div>
            <div class="video-stat">
                <span class="video-label">Duration Estimate:</span>
                <span>${videoAnalysis.duration_estimate || "N/A"}</span>
            </div>
            ${videoAnalysis.key_moments && videoAnalysis.key_moments.length > 0 ? `
            <div class="video-moments">
                <span class="video-label">Key Moments:</span>
                <ul>${videoAnalysis.key_moments.map(m => `<li>${m}</li>`).join("")}</ul>
            </div>` : ""}
        `;
    } else {
        if(videoCard) videoCard.style.display = "none";
    }

    envContent.innerHTML = `
        ${envCtx.time_sensitivity ? `<p><strong>⏰ Time Sensitivity:</strong> ${envCtx.time_sensitivity}</p>` : ''}
        ${envCtx.weather_sensitivity ? `<p><strong>🌧️ Weather Sensitivity:</strong> ${envCtx.weather_sensitivity}</p>` : ''}
    `;
    justificationText.textContent = severity.justification || 'No justification provided.';
}

// ── Event Listeners ──────────────────────────────────────────────────────────
if (newUploadBtn) {
    newUploadBtn.addEventListener('click', () => {
        clearPreviewObjectUrl();
        setShareContext(null);
        resultsSection.style.display = 'none';
        uploadSection.style.display = 'block';
        previewContainer.style.display = 'none';
        dropZone.style.display = 'block';
        selectedFile = null;
        fileInput.value = '';
        if (gallerySection) gallerySection.style.display = 'block';
        loadRecentSubmissions();
    });
}

if (toggleHistory) {
    toggleHistory.addEventListener('click', async () => {
        const isVisible = historySection.style.display === 'block';
        if (isVisible) {
            setShareContext(null);
            historySection.style.display = 'none';
            uploadSection.style.display = 'block';
            if (gallerySection) gallerySection.style.display = 'block';
            return;
        }

        setShareContext(null);
        uploadSection.style.display = 'none';
        if (gallerySection) gallerySection.style.display = 'none';
        resultsSection.style.display = 'none';
        processingSection.style.display = 'none';
        historySection.style.display = 'block';
        historyGrid.innerHTML = '<div class="history-empty">Loading history...</div>';

        try {
            const res = await fetch(`${VISION_API}/vision/history`);
            const data = await res.json();
            historyGrid.innerHTML = '';
            if (!data.images || data.images.length === 0) {
                historyGrid.innerHTML = '<div class="history-empty">No history found.</div>';
                return;
            }
            data.images.forEach((img) => {
                const item = document.createElement('div');
                item.className = 'history-item';
                item.innerHTML = `
                    <img src="${VISION_API}${img.thumbnail}" alt="${img.name}" loading="lazy">
                    <div class="history-info">
                        <span class="history-name">${img.name}</span>
                        <span class="history-label">${img.top_label}</span>
                    </div>
                `;
                historyGrid.appendChild(item);
            });
        } catch (error) {
            historyGrid.innerHTML = `<div class="history-empty">Failed to load history.</div>`;
        }
    });
}

if (closeHistory) {
    closeHistory.addEventListener('click', () => {
        historySection.style.display = 'none';
        uploadSection.style.display = 'block';
        if (gallerySection) gallerySection.style.display = 'block';
    });
}

function initWorkerPicker() {
    if (!workerPickerModal) return;

    if (workerPickerCloseBtn) {
        workerPickerCloseBtn.addEventListener('click', closeWorkerPicker);
    }
    if (workerPickerCancelBtn) {
        workerPickerCancelBtn.addEventListener('click', closeWorkerPicker);
    }
    if (workerPickerAssignBtn) {
        workerPickerAssignBtn.addEventListener('click', assignSelectedWorker);
    }
    if (workerPickerList) {
        workerPickerList.addEventListener('click', handleWorkerOptionClick);
    }

    workerPickerModal.addEventListener('click', (event) => {
        if (event.target === workerPickerModal) {
            closeWorkerPicker();
        }
    });

    document.addEventListener('keydown', (event) => {
        if (event.key === 'Escape' && workerPickerModal.style.display !== 'none') {
            closeWorkerPicker();
        }
    });
}

function getWorkerId(worker) {
    const parsed = Number(worker?.id);
    return Number.isInteger(parsed) && parsed > 0 ? parsed : null;
}

function getWorkerDisplayName(worker) {
    return worker?.name || worker?.full_name || worker?.username || worker?.email || `Worker #${getWorkerId(worker) ?? '?'}`;
}

function getWorkerMeta(worker) {
    const parts = [worker?.email, worker?.phone, worker?.department]
        .filter((value) => typeof value === 'string' && value.trim() !== '');
    return parts.join(' | ');
}

function escapeHtml(value) {
    return String(value)
        .replace(/&/g, '&amp;')
        .replace(/</g, '&lt;')
        .replace(/>/g, '&gt;')
        .replace(/"/g, '&quot;')
        .replace(/'/g, '&#39;');
}

function openWorkerPicker(reportId, workers) {
    if (!workerPickerModal || !workerPickerList || !workerPickerStatus || !workerPickerAssignBtn) {
        alert('Worker picker UI is not available.');
        return;
    }

    const normalizedWorkers = (Array.isArray(workers) ? workers : [])
        .filter((worker) => getWorkerId(worker) !== null);

    if (normalizedWorkers.length === 0) {
        alert('No field workers available.');
        return;
    }

    workerPickerReportId = reportId;
    workerPickerSelectedWorkerId = null;
    workerPickerWorkers = normalizedWorkers;

    workerPickerList.innerHTML = normalizedWorkers.map((worker) => {
        const id = getWorkerId(worker);
        const name = escapeHtml(getWorkerDisplayName(worker));
        const meta = escapeHtml(getWorkerMeta(worker));
        return `
            <button class="worker-option" type="button" data-worker-id="${id}">
                <span class="worker-option-name">${name}</span>
                ${meta ? `<span class="worker-option-meta">${meta}</span>` : ''}
            </button>
        `;
    }).join('');

    workerPickerAssignBtn.disabled = true;
    workerPickerStatus.classList.remove('worker-picker-status-error');
    workerPickerStatus.textContent = `Select a worker to assign report #${reportId}.`;
    workerPickerModal.style.display = 'flex';
    workerPickerModal.setAttribute('aria-hidden', 'false');
}

function closeWorkerPicker() {
    if (!workerPickerModal) return;

    workerPickerModal.style.display = 'none';
    workerPickerModal.setAttribute('aria-hidden', 'true');

    workerPickerReportId = null;
    workerPickerSelectedWorkerId = null;
    workerPickerWorkers = [];

    if (workerPickerList) {
        workerPickerList.innerHTML = '';
    }
    if (workerPickerStatus) {
        workerPickerStatus.classList.remove('worker-picker-status-error');
        workerPickerStatus.textContent = '';
    }
    if (workerPickerAssignBtn) {
        workerPickerAssignBtn.disabled = true;
        workerPickerAssignBtn.textContent = 'Assign Worker';
    }
}

function handleWorkerOptionClick(event) {
    const target = event.target instanceof Element ? event.target : event.target?.parentElement;
    if (!target || !workerPickerList || !workerPickerAssignBtn || !workerPickerStatus) return;

    const option = target.closest('.worker-option');
    if (!option) return;

    const workerId = Number(option.dataset.workerId);
    if (!Number.isInteger(workerId) || workerId <= 0) return;

    workerPickerSelectedWorkerId = workerId;
    workerPickerList.querySelectorAll('.worker-option').forEach((el) => {
        el.classList.toggle('selected', el === option);
    });

    const selectedWorker = workerPickerWorkers.find((worker) => getWorkerId(worker) === workerId);
    const selectedName = selectedWorker ? getWorkerDisplayName(selectedWorker) : `Worker #${workerId}`;

    workerPickerStatus.classList.remove('worker-picker-status-error');
    workerPickerStatus.textContent = `Selected ${selectedName}. Click Assign Worker to continue.`;
    workerPickerAssignBtn.disabled = false;
}

async function assignSelectedWorker() {
    if (!workerPickerAssignBtn || !workerPickerStatus) return;
    if (!workerPickerReportId || !workerPickerSelectedWorkerId) return;

    const reportId = Number(workerPickerReportId);
    const workerId = Number(workerPickerSelectedWorkerId);
    const selectedWorker = workerPickerWorkers.find((worker) => getWorkerId(worker) === workerId);
    const workerName = selectedWorker ? getWorkerDisplayName(selectedWorker) : `Worker #${workerId}`;

    const originalText = workerPickerAssignBtn.textContent;
    workerPickerAssignBtn.disabled = true;
    workerPickerAssignBtn.textContent = 'Assigning...';
    workerPickerStatus.classList.remove('worker-picker-status-error');
    workerPickerStatus.textContent = `Assigning report #${reportId} to ${workerName}...`;

    try {
        await assignTask(reportId, workerId);
        workerSent = true;       // lock the Workers button for this report
        applySharePolicy();
        closeWorkerPicker();
        alert(`Report #${reportId} assigned to ${workerName}.`);
    } catch (error) {
        workerPickerAssignBtn.disabled = false;
        workerPickerAssignBtn.textContent = originalText || 'Assign Worker';
        workerPickerStatus.classList.add('worker-picker-status-error');
        workerPickerStatus.textContent = 'Worker assignment failed. Please try again.';
    }
}

// ── Share Functionality ─────────────────────────────────────────────────────
async function shareReport(target) {
    if (!currentReportId) {
        alert('Sharing is available only for analyzed existing reports.');
        return;
    }
    if (currentManualReviewRequired && target !== 'admin') {
        alert('This report is in manual review queue. Share to admin only until review completes.');
        return;
    }

    // One-time guard for citizen
    if (target === 'citizen' && citizenSent) {
        alert('Citizen has already been notified for this report.');
        return;
    }
    // One-time guard for worker
    if (target === 'worker' && workerSent) {
        alert('A worker has already been assigned for this report.');
        return;
    }

    const reportId = Number(currentReportId);
    switch (target) {
        case 'admin':
            window.open(`review.html?id=${encodeURIComponent(reportId)}`, '_blank');
            break;
        case 'citizen':
            citizenSent = true;
            applySharePolicy();
            alert(`Report #${reportId} is available to the reporting citizen in their account.`);
            break;
        case 'worker':
            try {
                const workersResponse = await fetchWorkers();
                const workers = Array.isArray(workersResponse)
                    ? workersResponse
                    : Array.isArray(workersResponse?.workers)
                        ? workersResponse.workers
                        : [];

                if (workers.length === 0) {
                    alert('No field workers available.');
                    return;
                }

                openWorkerPicker(reportId, workers);
            } catch (err) {
                alert('Failed to load workers.');
            }
            break;
        default:
            alert('Unknown share target.');
    }
}

// ── Utility Functions ───────────────────────────────────────────────────────
function formatBytes(bytes) {
    if (bytes === 0) return '0 B';
    const k = 1024;
    const sizes = ['B', 'KB', 'MB', 'GB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return parseFloat((bytes / Math.pow(k, i)).toFixed(1)) + ' ' + sizes[i];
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

// Make shareReport available globally
window.shareReport = shareReport;
