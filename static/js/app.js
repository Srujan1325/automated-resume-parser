/* =============================================
   ResumeAI — Automated Resume Parser
   Frontend Application JavaScript
   ============================================= */

// ---- Application State ----
let currentView = 'dashboard';
let candidates = [];
let allSkills = [];
let chartInstances = {};
let searchDebounceTimer = null;

// ---- Initialize ----
document.addEventListener('DOMContentLoaded', init);

function init() {
    setupNavigation();
    setupDropzone();
    setupSearch();
    setupModal();
    setupSidebarToggle();
    loadDashboard();
}

// =============================================
// NAVIGATION
// =============================================

function setupNavigation() {
    const navLinks = document.querySelectorAll('.nav-links li');
    navLinks.forEach(link => {
        link.addEventListener('click', () => {
            const view = link.getAttribute('data-view');
            if (view) {
                switchView(view);
            }
        });
    });

    // Handle "View All" links on dashboard
    const viewAllLinks = document.querySelectorAll('.view-all-link');
    viewAllLinks.forEach(link => {
        link.addEventListener('click', (e) => {
            e.preventDefault();
            const view = link.getAttribute('data-view');
            if (view) {
                switchView(view);
            }
        });
    });

    // Global search
    const globalSearch = document.getElementById('global-search');
    if (globalSearch) {
        globalSearch.addEventListener('keydown', (e) => {
            if (e.key === 'Enter') {
                const query = globalSearch.value.trim();
                if (query) {
                    switchView('candidates');
                    const candidateSearch = document.getElementById('candidate-search');
                    if (candidateSearch) {
                        candidateSearch.value = query;
                        loadCandidates(query);
                    }
                }
            }
        });
    }
}

function switchView(view) {
    currentView = view;

    // Update nav links
    const navLinks = document.querySelectorAll('.nav-links li');
    navLinks.forEach(link => {
        link.classList.toggle('active', link.getAttribute('data-view') === view);
    });

    // Update page title
    const pageTitle = document.getElementById('page-title');
    const titles = {
        dashboard: 'Dashboard',
        upload: 'Upload Resume',
        candidates: 'Candidates',
        analytics: 'Analytics'
    };
    if (pageTitle) {
        pageTitle.textContent = titles[view] || 'Dashboard';
    }

    // Switch views
    const views = document.querySelectorAll('.view');
    views.forEach(v => {
        v.classList.remove('active');
        v.style.display = 'none';
    });

    const targetView = document.getElementById(`${view}-view`);
    if (targetView) {
        targetView.style.display = 'block';
        // Trigger reflow for animation
        void targetView.offsetWidth;
        targetView.classList.add('active');
    }

    // Load data for the view
    switch (view) {
        case 'dashboard':
            loadDashboard();
            break;
        case 'candidates':
            loadCandidates();
            break;
        case 'analytics':
            loadAnalytics();
            break;
    }

    // Close mobile sidebar
    const sidebar = document.getElementById('sidebar');
    if (sidebar) {
        sidebar.classList.remove('open');
    }
    const overlay = document.querySelector('.sidebar-overlay');
    if (overlay) {
        overlay.classList.remove('active');
    }
}

// =============================================
// SIDEBAR TOGGLE (Mobile)
// =============================================

function setupSidebarToggle() {
    const toggle = document.getElementById('sidebar-toggle');
    const sidebar = document.getElementById('sidebar');

    if (toggle && sidebar) {
        // Create overlay element
        const overlay = document.createElement('div');
        overlay.className = 'sidebar-overlay';
        document.body.appendChild(overlay);

        toggle.addEventListener('click', () => {
            sidebar.classList.toggle('open');
            overlay.classList.toggle('active');
        });

        overlay.addEventListener('click', () => {
            sidebar.classList.remove('open');
            overlay.classList.remove('active');
        });
    }
}

// =============================================
// DASHBOARD
// =============================================

function loadDashboard() {
    fetch('/api/dashboard')
        .then(res => {
            if (!res.ok) throw new Error('Failed to load dashboard data');
            return res.json();
        })
        .then(data => {
            renderDashboardStats(data);
            renderRecentUploads(data.recent_uploads || []);
        })
        .catch(err => {
            console.error('Dashboard load error:', err);
            showToast('Failed to load dashboard data', 'error');
        });

    // Load top skills chart
    fetch('/api/analytics/skills')
        .then(res => {
            if (!res.ok) throw new Error('Failed to load skills data');
            return res.json();
        })
        .then(data => {
            renderTopSkillsChart(data);
        })
        .catch(err => {
            console.error('Skills chart error:', err);
        });
}

function renderDashboardStats(data) {
    const stats = [
        { id: 'stat-total-candidates', value: data.total_candidates || 0 },
        { id: 'stat-total-skills', value: data.total_unique_skills || 0 },
        { id: 'stat-avg-skills', value: data.avg_skills_per_resume || 0 },
        { id: 'stat-today', value: data.resumes_today || 0 }
    ];

    stats.forEach(stat => {
        const card = document.getElementById(stat.id);
        if (card) {
            const numberEl = card.querySelector('.stat-number');
            if (numberEl) {
                animateCountUp(numberEl, stat.value);
            }
        }
    });
}

function animateCountUp(element, target) {
    const duration = 1200;
    const startTime = performance.now();
    const startValue = 0;
    const isFloat = !Number.isInteger(target);

    function update(currentTime) {
        const elapsed = currentTime - startTime;
        const progress = Math.min(elapsed / duration, 1);
        // Ease out cubic
        const easeOut = 1 - Math.pow(1 - progress, 3);
        const currentValue = startValue + (target - startValue) * easeOut;

        if (isFloat) {
            element.textContent = currentValue.toFixed(1);
        } else {
            element.textContent = Math.floor(currentValue).toLocaleString();
        }

        if (progress < 1) {
            requestAnimationFrame(update);
        }
    }

    requestAnimationFrame(update);
}

function renderRecentUploads(uploads) {
    const list = document.getElementById('recent-uploads-list');
    if (!list) return;

    if (!uploads || uploads.length === 0) {
        list.innerHTML = `
            <li class="empty-state">
                <span class="empty-icon">📭</span>
                <p>No resumes uploaded yet</p>
            </li>
        `;
        return;
    }

    list.innerHTML = uploads.map(upload => {
        const statusClass = upload.status === 'completed' ? 'badge-success' :
                            upload.status === 'failed' ? 'badge-error' : 'badge-pending';
        const statusText = upload.status || 'parsed';
        const icon = upload.filename && upload.filename.endsWith('.pdf') ? '📄' : '📝';
        const ago = timeAgo(upload.parsed_at || upload.created_at);

        return `
            <li class="upload-item" onclick="openCandidateModal(${upload.id})">
                <div class="upload-item-left">
                    <span class="upload-item-icon">${icon}</span>
                    <div class="upload-item-info">
                        <div class="upload-item-name">${escapeHtml(upload.name || upload.filename || 'Unknown')}</div>
                        <div class="upload-item-meta">${ago}</div>
                    </div>
                </div>
                <div class="upload-item-right">
                    <span class="badge ${statusClass}">${escapeHtml(statusText)}</span>
                </div>
            </li>
        `;
    }).join('');
}

function renderTopSkillsChart(data) {
    const canvas = document.getElementById('dashboard-skills-chart');
    if (!canvas) return;

    const topSkills = (data.top_skills || []).slice(0, 10);
    if (topSkills.length === 0) return;

    destroyChart('dashboard-skills-chart');

    const labels = topSkills.map(s => s.skill || s.name || s[0]);
    const values = topSkills.map(s => s.count || s[1]);

    const ctx = canvas.getContext('2d');
    chartInstances['dashboard-skills-chart'] = new Chart(ctx, {
        type: 'bar',
        data: {
            labels: labels,
            datasets: [{
                label: 'Candidates',
                data: values,
                backgroundColor: createGradientArray(ctx, labels.length, '#10b981', '#059669'),
                borderColor: 'rgba(16, 185, 129, 0.3)',
                borderWidth: 1,
                borderRadius: 6,
                barPercentage: 0.7
            }]
        },
        options: {
            indexAxis: 'y',
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: { display: false },
                tooltip: {
                    backgroundColor: 'rgba(17, 24, 39, 0.95)',
                    titleColor: '#f9fafb',
                    bodyColor: '#9ca3af',
                    borderColor: 'rgba(255, 255, 255, 0.1)',
                    borderWidth: 1,
                    padding: 12,
                    cornerRadius: 8,
                    displayColors: false
                }
            },
            scales: {
                x: {
                    grid: {
                        color: 'rgba(255, 255, 255, 0.04)',
                        drawBorder: false
                    },
                    ticks: {
                        color: '#6b7280',
                        font: { size: 11, family: 'Inter' }
                    }
                },
                y: {
                    grid: { display: false },
                    ticks: {
                        color: '#9ca3af',
                        font: { size: 12, family: 'Inter' }
                    }
                }
            }
        }
    });
}

function createGradientArray(ctx, count, colorStart, colorEnd) {
    const colors = [];
    for (let i = 0; i < count; i++) {
        const ratio = i / Math.max(count - 1, 1);
        const r = Math.round(parseInt(colorStart.slice(1, 3), 16) * (1 - ratio) + parseInt(colorEnd.slice(1, 3), 16) * ratio);
        const g = Math.round(parseInt(colorStart.slice(3, 5), 16) * (1 - ratio) + parseInt(colorEnd.slice(3, 5), 16) * ratio);
        const b = Math.round(parseInt(colorStart.slice(5, 7), 16) * (1 - ratio) + parseInt(colorEnd.slice(5, 7), 16) * ratio);
        colors.push(`rgba(${r}, ${g}, ${b}, 0.7)`);
    }
    return colors;
}

// =============================================
// UPLOAD / DROPZONE
// =============================================

function setupDropzone() {
    const dropzone = document.getElementById('dropzone');
    const fileInput = document.getElementById('file-input');

    if (!dropzone || !fileInput) return;

    // Click to browse
    dropzone.addEventListener('click', () => {
        fileInput.click();
    });

    // File input change
    fileInput.addEventListener('change', (e) => {
        if (e.target.files.length > 0) {
            handleFiles(e.target.files);
        }
        // Reset input so same file can be uploaded again
        fileInput.value = '';
    });

    // Drag events
    dropzone.addEventListener('dragenter', (e) => {
        e.preventDefault();
        e.stopPropagation();
        dropzone.classList.add('drag-over');
    });

    dropzone.addEventListener('dragover', (e) => {
        e.preventDefault();
        e.stopPropagation();
        dropzone.classList.add('drag-over');
    });

    dropzone.addEventListener('dragleave', (e) => {
        e.preventDefault();
        e.stopPropagation();
        // Only remove if we actually left the dropzone
        if (!dropzone.contains(e.relatedTarget)) {
            dropzone.classList.remove('drag-over');
        }
    });

    dropzone.addEventListener('drop', (e) => {
        e.preventDefault();
        e.stopPropagation();
        dropzone.classList.remove('drag-over');

        if (e.dataTransfer.files.length > 0) {
            handleFiles(e.dataTransfer.files);
        }
    });
}

function handleFiles(fileList) {
    const validTypes = [
        'application/pdf',
        'application/vnd.openxmlformats-officedocument.wordprocessingml.document'
    ];
    const maxSize = 10 * 1024 * 1024; // 10MB

    const files = Array.from(fileList);

    for (const file of files) {
        // Validate file type
        const ext = file.name.toLowerCase().split('.').pop();
        if (!['pdf', 'docx'].includes(ext) && !validTypes.includes(file.type)) {
            showToast(`Invalid file type: ${file.name}. Only PDF and DOCX are accepted.`, 'error');
            continue;
        }

        // Validate file size
        if (file.size > maxSize) {
            showToast(`File too large: ${file.name}. Maximum size is 10MB.`, 'error');
            continue;
        }

        uploadFile(file);
    }
}

function uploadFile(file) {
    const progressContainer = document.getElementById('upload-progress');
    const progressFill = document.getElementById('progress-fill');
    const progressPercent = document.getElementById('progress-percent');
    const progressFilename = document.getElementById('progress-filename');
    const progressText = document.getElementById('progress-text');
    const parsedResults = document.getElementById('parsed-results');

    if (!progressContainer || !progressFill) return;

    // Reset and show progress
    progressContainer.style.display = 'block';
    if (parsedResults) parsedResults.style.display = 'none';
    progressFill.style.width = '0%';
    if (progressPercent) progressPercent.textContent = '0%';
    if (progressFilename) progressFilename.textContent = file.name;
    if (progressText) progressText.textContent = 'Uploading & Parsing...';

    const formData = new FormData();
    formData.append('file', file);

    const xhr = new XMLHttpRequest();

    xhr.upload.addEventListener('progress', (e) => {
        if (e.lengthComputable) {
            const percent = Math.round((e.loaded / e.total) * 100);
            progressFill.style.width = `${percent}%`;
            if (progressPercent) progressPercent.textContent = `${percent}%`;

            if (percent === 100) {
                if (progressText) progressText.textContent = 'Parsing resume with AI...';
            }
        }
    });

    xhr.addEventListener('load', () => {
        if (xhr.status >= 200 && xhr.status < 300) {
            try {
                const data = JSON.parse(xhr.responseText);
                progressFill.style.width = '100%';
                if (progressPercent) progressPercent.textContent = '100%';
                if (progressText) progressText.textContent = 'Parsing complete!';

                setTimeout(() => {
                    progressContainer.style.display = 'none';
                    showParsedResults(data);
                }, 600);

                showToast('Resume parsed successfully!', 'success');
            } catch (e) {
                showToast('Error parsing server response', 'error');
                progressContainer.style.display = 'none';
            }
        } else {
            let errorMsg = 'Upload failed';
            try {
                const errData = JSON.parse(xhr.responseText);
                errorMsg = errData.error || errData.message || errorMsg;
            } catch (e) {
                // Use default error message
            }
            showToast(errorMsg, 'error');
            progressContainer.style.display = 'none';
        }
    });

    xhr.addEventListener('error', () => {
        showToast('Network error during upload. Please try again.', 'error');
        progressContainer.style.display = 'none';
    });

    xhr.addEventListener('abort', () => {
        showToast('Upload cancelled.', 'info');
        progressContainer.style.display = 'none';
    });

    xhr.open('POST', '/api/upload');
    xhr.send(formData);
}

function showParsedResults(data) {
    const container = document.getElementById('parsed-results');
    if (!container) return;

    const candidate = data.candidate || data;
    const skills = candidate.skills || [];
    const education = candidate.education || [];
    const experience = candidate.experience || [];

    // Build skills HTML
    const skillsHtml = skills.length > 0
        ? `<div class="skills-container">
            ${skills.map(s => {
                const name = typeof s === 'string' ? s : (s.name || s.skill || '');
                const category = typeof s === 'string' ? 'other' : (s.category || 'other');
                return `<span class="skill-chip ${sanitizeClass(category)}">${escapeHtml(name)}</span>`;
            }).join('')}
          </div>`
        : '<p style="color: var(--text-muted);">No skills extracted</p>';

    // Build education HTML
    const educationHtml = education.length > 0
        ? `<div class="timeline">
            ${education.map(edu => `
                <div class="timeline-item">
                    <div class="timeline-title">${escapeHtml(edu.degree || 'Degree')}</div>
                    <div class="timeline-subtitle">${escapeHtml(edu.institution || edu.school || '')}</div>
                    ${edu.year ? `<div class="timeline-date">${escapeHtml(String(edu.year))}</div>` : ''}
                </div>
            `).join('')}
          </div>`
        : '<p style="color: var(--text-muted);">No education data extracted</p>';

    // Build experience HTML
    const experienceHtml = experience.length > 0
        ? `<div class="timeline">
            ${experience.map(exp => `
                <div class="timeline-item">
                    <div class="timeline-title">${escapeHtml(exp.title || exp.position || 'Position')}</div>
                    <div class="timeline-subtitle">${escapeHtml(exp.company || '')}</div>
                    ${exp.duration ? `<div class="timeline-date">${escapeHtml(exp.duration)}</div>` : ''}
                    ${exp.description ? `<div class="timeline-description">${escapeHtml(exp.description)}</div>` : ''}
                </div>
            `).join('')}
          </div>`
        : '<p style="color: var(--text-muted);">No experience data extracted</p>';

    container.innerHTML = `
        <div class="parsed-header">
            <h3>✅ Parsed Results</h3>
            <button class="btn btn-primary btn-sm" onclick="resetUpload()">📤 Upload Another</button>
        </div>
        <div class="parsed-body">
            <div class="parsed-section">
                <div class="parsed-section-title">📋 Contact Information</div>
                <div class="parsed-contact-grid">
                    ${candidate.name ? `<div class="parsed-contact-item"><span>👤</span> ${escapeHtml(candidate.name)}</div>` : ''}
                    ${candidate.email ? `<div class="parsed-contact-item"><span>📧</span> ${escapeHtml(candidate.email)}</div>` : ''}
                    ${candidate.phone ? `<div class="parsed-contact-item"><span>📱</span> ${escapeHtml(candidate.phone)}</div>` : ''}
                    ${candidate.location ? `<div class="parsed-contact-item"><span>📍</span> ${escapeHtml(candidate.location)}</div>` : ''}
                </div>
            </div>

            <div class="parsed-section">
                <div class="parsed-section-title">🛠️ Skills (${skills.length})</div>
                ${skillsHtml}
            </div>

            <div class="parsed-section">
                <div class="parsed-section-title">🎓 Education</div>
                ${educationHtml}
            </div>

            <div class="parsed-section">
                <div class="parsed-section-title">💼 Experience</div>
                ${experienceHtml}
            </div>
        </div>
    `;

    container.style.display = 'block';
}

function resetUpload() {
    const parsedResults = document.getElementById('parsed-results');
    const progressContainer = document.getElementById('upload-progress');
    if (parsedResults) parsedResults.style.display = 'none';
    if (progressContainer) progressContainer.style.display = 'none';
}

// =============================================
// CANDIDATES
// =============================================

function loadCandidates(searchQuery, skillFilter) {
    const search = searchQuery || document.getElementById('candidate-search')?.value || '';
    const skill = skillFilter || document.getElementById('skill-filter')?.value || '';

    let url = '/api/candidates?';
    const params = new URLSearchParams();
    if (search) params.append('search', search);
    if (skill) params.append('skill', skill);
    url += params.toString();

    fetch(url)
        .then(res => {
            if (!res.ok) throw new Error('Failed to load candidates');
            return res.json();
        })
        .then(data => {
            candidates = data.candidates || data || [];
            renderCandidatesTable(candidates);
            populateSkillFilter(data.all_skills || allSkills);
        })
        .catch(err => {
            console.error('Candidates load error:', err);
            showToast('Failed to load candidates', 'error');
        });
}

function renderCandidatesTable(candidateList) {
    const tbody = document.getElementById('candidates-tbody');
    if (!tbody) return;

    if (!candidateList || candidateList.length === 0) {
        tbody.innerHTML = `
            <tr class="empty-row">
                <td colspan="7">
                    <div class="empty-state">
                        <span class="empty-icon">👥</span>
                        <p>No candidates found. Upload some resumes to get started!</p>
                    </div>
                </td>
            </tr>
        `;
        return;
    }

    tbody.innerHTML = candidateList.map(candidate => {
        const skillCount = Array.isArray(candidate.skills) ? candidate.skills.length :
                          (candidate.skill_count || 0);
        const expCount = Array.isArray(candidate.experience) ? candidate.experience.length :
                        (candidate.experience_count || 0);
        const eduText = candidate.education_summary ||
                       (Array.isArray(candidate.education) && candidate.education.length > 0
                           ? candidate.education[0].degree || 'N/A'
                           : 'N/A');
        const parsedDate = formatDate(candidate.parsed_at || candidate.created_at);

        return `
            <tr>
                <td>${escapeHtml(candidate.name || 'Unknown')}</td>
                <td>${escapeHtml(candidate.email || 'N/A')}</td>
                <td><span class="badge badge-count">${skillCount}</span></td>
                <td>${expCount} role${expCount !== 1 ? 's' : ''}</td>
                <td>${escapeHtml(eduText)}</td>
                <td>${parsedDate}</td>
                <td>
                    <div class="table-actions">
                        <button class="btn btn-primary btn-sm" onclick="openCandidateModal(${candidate.id})">👁️ View</button>
                        <button class="btn btn-danger btn-sm" onclick="deleteCandidate(${candidate.id})">🗑️</button>
                    </div>
                </td>
            </tr>
        `;
    }).join('');
}

function populateSkillFilter(skills) {
    const select = document.getElementById('skill-filter');
    if (!select || !skills) return;

    allSkills = skills;
    const currentValue = select.value;

    // Keep the first default option, replace the rest
    select.innerHTML = '<option value="">All Skills</option>';

    skills.forEach(skill => {
        const name = typeof skill === 'string' ? skill : (skill.name || skill.skill || skill[0] || '');
        if (name) {
            const option = document.createElement('option');
            option.value = name;
            option.textContent = name;
            select.appendChild(option);
        }
    });

    // Restore previous selection if it still exists
    if (currentValue) {
        select.value = currentValue;
    }
}

function setupSearch() {
    // Candidate search
    const candidateSearch = document.getElementById('candidate-search');
    if (candidateSearch) {
        candidateSearch.addEventListener('input', debounce(() => {
            loadCandidates(candidateSearch.value);
        }, 350));
    }

    // Skill filter
    const skillFilter = document.getElementById('skill-filter');
    if (skillFilter) {
        skillFilter.addEventListener('change', () => {
            loadCandidates(
                document.getElementById('candidate-search')?.value || '',
                skillFilter.value
            );
        });
    }

    // Export CSV button
    const exportBtn = document.getElementById('export-btn');
    if (exportBtn) {
        exportBtn.addEventListener('click', exportCSV);
    }

    // Refresh button
    const refreshBtn = document.getElementById('refresh-btn');
    if (refreshBtn) {
        refreshBtn.addEventListener('click', () => {
            loadCandidates();
            showToast('Candidates list refreshed', 'info');
        });
    }
}

function exportCSV() {
    window.open('/api/candidates/export', '_blank');
    showToast('CSV export started', 'info');
}

// =============================================
// CANDIDATE MODAL
// =============================================

function setupModal() {
    const modal = document.getElementById('candidate-modal');
    const closeBtn = document.getElementById('modal-close-btn');

    if (closeBtn) {
        closeBtn.addEventListener('click', closeCandidateModal);
    }

    if (modal) {
        modal.addEventListener('click', (e) => {
            if (e.target === modal) {
                closeCandidateModal();
            }
        });
    }

    // ESC key to close
    document.addEventListener('keydown', (e) => {
        if (e.key === 'Escape') {
            closeCandidateModal();
        }
    });
}

function openCandidateModal(id) {
    const modal = document.getElementById('candidate-modal');
    const modalBody = document.getElementById('modal-body');

    if (!modal || !modalBody) return;

    // Show loading state
    modal.style.display = 'flex';
    modalBody.innerHTML = '<div class="loading-spinner"></div>';

    fetch(`/api/candidates/${id}`)
        .then(res => {
            if (!res.ok) throw new Error('Failed to load candidate details');
            return res.json();
        })
        .then(data => {
            const candidate = data.candidate || data;
            renderCandidateModal(candidate);
        })
        .catch(err => {
            console.error('Candidate detail error:', err);
            modalBody.innerHTML = `
                <div class="empty-state">
                    <span class="empty-icon">⚠️</span>
                    <p>Failed to load candidate details</p>
                </div>
            `;
            showToast('Failed to load candidate details', 'error');
        });
}

function renderCandidateModal(candidate) {
    const modalBody = document.getElementById('modal-body');
    if (!modalBody) return;

    const skills = candidate.skills || [];
    const education = candidate.education || [];
    const experience = candidate.experience || [];

    // Contact info section
    const contactItems = [];
    if (candidate.name) contactItems.push({ icon: '👤', label: 'Name', value: candidate.name });
    if (candidate.email) contactItems.push({ icon: '📧', label: 'Email', value: candidate.email, link: `mailto:${candidate.email}` });
    if (candidate.phone) contactItems.push({ icon: '📱', label: 'Phone', value: candidate.phone });
    if (candidate.location) contactItems.push({ icon: '📍', label: 'Location', value: candidate.location });
    if (candidate.linkedin) contactItems.push({ icon: '🔗', label: 'LinkedIn', value: 'View Profile', link: candidate.linkedin });
    if (candidate.github) contactItems.push({ icon: '💻', label: 'GitHub', value: 'View Profile', link: candidate.github });

    const contactHtml = contactItems.length > 0
        ? `<div class="contact-grid">
            ${contactItems.map(item => `
                <div class="contact-item">
                    <span class="contact-icon">${item.icon}</span>
                    ${item.link
                        ? `<a href="${escapeHtml(item.link)}" target="_blank" rel="noopener noreferrer">${escapeHtml(item.value)}</a>`
                        : `<span>${escapeHtml(item.value)}</span>`
                    }
                </div>
            `).join('')}
          </div>`
        : '<p style="color: var(--text-muted);">No contact information available</p>';

    // Skills section
    const skillsHtml = skills.length > 0
        ? `<div class="skills-container">
            ${skills.map(s => {
                const name = typeof s === 'string' ? s : (s.name || s.skill || '');
                const category = typeof s === 'string' ? 'other' : (s.category || 'other');
                return `<span class="skill-chip ${sanitizeClass(category)}">${escapeHtml(name)}</span>`;
            }).join('')}
          </div>`
        : '<p style="color: var(--text-muted);">No skills data</p>';

    // Education timeline
    const educationHtml = education.length > 0
        ? `<div class="timeline">
            ${education.map(edu => `
                <div class="timeline-item">
                    <div class="timeline-title">${escapeHtml(edu.degree || 'Degree')}</div>
                    <div class="timeline-subtitle">${escapeHtml(edu.institution || edu.school || '')}</div>
                    ${edu.year ? `<div class="timeline-date">📅 ${escapeHtml(String(edu.year))}</div>` : ''}
                    ${edu.gpa ? `<div class="timeline-description">GPA: ${escapeHtml(String(edu.gpa))}</div>` : ''}
                </div>
            `).join('')}
          </div>`
        : '<p style="color: var(--text-muted);">No education data</p>';

    // Experience timeline
    const experienceHtml = experience.length > 0
        ? `<div class="timeline">
            ${experience.map(exp => `
                <div class="timeline-item">
                    <div class="timeline-title">${escapeHtml(exp.title || exp.position || 'Position')}</div>
                    <div class="timeline-subtitle">${escapeHtml(exp.company || '')}</div>
                    ${exp.duration ? `<div class="timeline-date">📅 ${escapeHtml(exp.duration)}</div>` : ''}
                    ${exp.description ? `<div class="timeline-description">${escapeHtml(exp.description)}</div>` : ''}
                </div>
            `).join('')}
          </div>`
        : '<p style="color: var(--text-muted);">No experience data</p>';

    modalBody.innerHTML = `
        <div class="modal-section">
            <div class="modal-section-title">📋 Contact Information</div>
            ${contactHtml}
        </div>

        <div class="modal-section">
            <div class="modal-section-title">🛠️ Skills (${skills.length})</div>
            ${skillsHtml}
        </div>

        <div class="modal-section">
            <div class="modal-section-title">🎓 Education</div>
            ${educationHtml}
        </div>

        <div class="modal-section">
            <div class="modal-section-title">💼 Experience</div>
            ${experienceHtml}
        </div>

        <div class="modal-actions">
            ${candidate.id ? `<button class="btn btn-primary" onclick="window.open('/api/candidates/${candidate.id}/download', '_blank')">📥 Download Resume</button>` : ''}
            ${candidate.id ? `<button class="btn btn-danger" onclick="deleteCandidate(${candidate.id}); closeCandidateModal();">🗑️ Delete</button>` : ''}
        </div>
    `;
}

function closeCandidateModal() {
    const modal = document.getElementById('candidate-modal');
    if (modal) {
        modal.style.display = 'none';
    }
}

function deleteCandidate(id) {
    if (!confirm('Are you sure you want to delete this candidate? This action cannot be undone.')) {
        return;
    }

    fetch(`/api/candidates/${id}`, { method: 'DELETE' })
        .then(res => {
            if (!res.ok) throw new Error('Failed to delete candidate');
            return res.json();
        })
        .then(() => {
            showToast('Candidate deleted successfully', 'success');
            loadCandidates();
            closeCandidateModal();
        })
        .catch(err => {
            console.error('Delete error:', err);
            showToast('Failed to delete candidate', 'error');
        });
}

// =============================================
// ANALYTICS
// =============================================

function loadAnalytics() {
    // Skills analytics
    fetch('/api/analytics/skills')
        .then(res => {
            if (!res.ok) throw new Error('Failed to load skills analytics');
            return res.json();
        })
        .then(data => {
            renderSkillDistributionChart(data);
            renderTopSkillsAnalyticsChart(data);
        })
        .catch(err => {
            console.error('Skills analytics error:', err);
        });

    // Education analytics
    fetch('/api/analytics/education')
        .then(res => {
            if (!res.ok) throw new Error('Failed to load education analytics');
            return res.json();
        })
        .then(data => {
            renderEducationChart(data);
        })
        .catch(err => {
            console.error('Education analytics error:', err);
        });

    // Experience / companies analytics
    fetch('/api/analytics/experience')
        .then(res => {
            if (!res.ok) throw new Error('Failed to load experience analytics');
            return res.json();
        })
        .then(data => {
            renderCompaniesChart(data);
        })
        .catch(err => {
            console.error('Experience analytics error:', err);
        });
}

function renderSkillDistributionChart(data) {
    const canvas = document.getElementById('skill-distribution-chart');
    if (!canvas) return;

    const categories = data.skill_categories || data.categories || {};
    const labels = Object.keys(categories);
    const values = Object.values(categories);

    if (labels.length === 0) return;

    destroyChart('skill-distribution-chart');

    const categoryColors = {
        technical: 'rgba(16, 185, 129, 0.8)',
        frameworks: 'rgba(59, 130, 246, 0.8)',
        tools: 'rgba(245, 158, 11, 0.8)',
        databases: 'rgba(168, 85, 247, 0.8)',
        soft_skills: 'rgba(20, 184, 166, 0.8)',
        other: 'rgba(107, 114, 128, 0.8)'
    };

    const categoryBorders = {
        technical: 'rgba(16, 185, 129, 1)',
        frameworks: 'rgba(59, 130, 246, 1)',
        tools: 'rgba(245, 158, 11, 1)',
        databases: 'rgba(168, 85, 247, 1)',
        soft_skills: 'rgba(20, 184, 166, 1)',
        other: 'rgba(107, 114, 128, 1)'
    };

    const bgColors = labels.map(l => categoryColors[l.toLowerCase()] || categoryColors.other);
    const borderColors = labels.map(l => categoryBorders[l.toLowerCase()] || categoryBorders.other);

    const ctx = canvas.getContext('2d');
    chartInstances['skill-distribution-chart'] = new Chart(ctx, {
        type: 'doughnut',
        data: {
            labels: labels.map(l => l.replace(/_/g, ' ').replace(/\b\w/g, c => c.toUpperCase())),
            datasets: [{
                data: values,
                backgroundColor: bgColors,
                borderColor: borderColors,
                borderWidth: 2,
                hoverOffset: 8
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            cutout: '60%',
            plugins: {
                legend: {
                    position: 'bottom',
                    labels: {
                        color: '#9ca3af',
                        font: { size: 12, family: 'Inter' },
                        padding: 16,
                        usePointStyle: true,
                        pointStyleWidth: 10
                    }
                },
                tooltip: {
                    backgroundColor: 'rgba(17, 24, 39, 0.95)',
                    titleColor: '#f9fafb',
                    bodyColor: '#9ca3af',
                    borderColor: 'rgba(255, 255, 255, 0.1)',
                    borderWidth: 1,
                    padding: 12,
                    cornerRadius: 8
                }
            }
        }
    });
}

function renderTopSkillsAnalyticsChart(data) {
    const canvas = document.getElementById('top-skills-analytics-chart');
    if (!canvas) return;

    const topSkills = (data.top_skills || []).slice(0, 15);
    if (topSkills.length === 0) return;

    destroyChart('top-skills-analytics-chart');

    const labels = topSkills.map(s => s.skill || s.name || s[0]);
    const values = topSkills.map(s => s.count || s[1]);

    const ctx = canvas.getContext('2d');
    chartInstances['top-skills-analytics-chart'] = new Chart(ctx, {
        type: 'bar',
        data: {
            labels: labels,
            datasets: [{
                label: 'Occurrences',
                data: values,
                backgroundColor: createGradientArray(ctx, labels.length, '#3b82f6', '#6366f1'),
                borderColor: 'rgba(59, 130, 246, 0.3)',
                borderWidth: 1,
                borderRadius: 6,
                barPercentage: 0.7
            }]
        },
        options: {
            indexAxis: 'y',
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: { display: false },
                tooltip: {
                    backgroundColor: 'rgba(17, 24, 39, 0.95)',
                    titleColor: '#f9fafb',
                    bodyColor: '#9ca3af',
                    borderColor: 'rgba(255, 255, 255, 0.1)',
                    borderWidth: 1,
                    padding: 12,
                    cornerRadius: 8,
                    displayColors: false
                }
            },
            scales: {
                x: {
                    grid: {
                        color: 'rgba(255, 255, 255, 0.04)',
                        drawBorder: false
                    },
                    ticks: {
                        color: '#6b7280',
                        font: { size: 11, family: 'Inter' }
                    }
                },
                y: {
                    grid: { display: false },
                    ticks: {
                        color: '#9ca3af',
                        font: { size: 11, family: 'Inter' }
                    }
                }
            }
        }
    });
}

function renderEducationChart(data) {
    const canvas = document.getElementById('education-chart');
    if (!canvas) return;

    const degrees = data.degrees || data.education_levels || {};
    const labels = Object.keys(degrees);
    const values = Object.values(degrees);

    if (labels.length === 0) return;

    destroyChart('education-chart');

    const colors = [
        'rgba(16, 185, 129, 0.7)',
        'rgba(59, 130, 246, 0.7)',
        'rgba(245, 158, 11, 0.7)',
        'rgba(168, 85, 247, 0.7)',
        'rgba(20, 184, 166, 0.7)',
        'rgba(239, 68, 68, 0.7)',
        'rgba(107, 114, 128, 0.7)'
    ];

    const ctx = canvas.getContext('2d');
    chartInstances['education-chart'] = new Chart(ctx, {
        type: 'bar',
        data: {
            labels: labels,
            datasets: [{
                label: 'Candidates',
                data: values,
                backgroundColor: labels.map((_, i) => colors[i % colors.length]),
                borderColor: labels.map((_, i) => colors[i % colors.length].replace('0.7', '1')),
                borderWidth: 1,
                borderRadius: 8,
                barPercentage: 0.6
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: { display: false },
                tooltip: {
                    backgroundColor: 'rgba(17, 24, 39, 0.95)',
                    titleColor: '#f9fafb',
                    bodyColor: '#9ca3af',
                    borderColor: 'rgba(255, 255, 255, 0.1)',
                    borderWidth: 1,
                    padding: 12,
                    cornerRadius: 8,
                    displayColors: false
                }
            },
            scales: {
                x: {
                    grid: { display: false },
                    ticks: {
                        color: '#9ca3af',
                        font: { size: 11, family: 'Inter' },
                        maxRotation: 45,
                        minRotation: 0
                    }
                },
                y: {
                    grid: {
                        color: 'rgba(255, 255, 255, 0.04)',
                        drawBorder: false
                    },
                    ticks: {
                        color: '#6b7280',
                        font: { size: 11, family: 'Inter' },
                        stepSize: 1
                    },
                    beginAtZero: true
                }
            }
        }
    });
}

function renderCompaniesChart(data) {
    const canvas = document.getElementById('companies-chart');
    if (!canvas) return;

    const companies = data.top_companies || data.companies || [];
    if (companies.length === 0) return;

    destroyChart('companies-chart');

    const topCompanies = companies.slice(0, 10);
    const labels = topCompanies.map(c => c.company || c.name || c[0]);
    const values = topCompanies.map(c => c.count || c[1]);

    const ctx = canvas.getContext('2d');
    chartInstances['companies-chart'] = new Chart(ctx, {
        type: 'bar',
        data: {
            labels: labels,
            datasets: [{
                label: 'Employees',
                data: values,
                backgroundColor: createGradientArray(ctx, labels.length, '#a855f7', '#7c3aed'),
                borderColor: 'rgba(168, 85, 247, 0.3)',
                borderWidth: 1,
                borderRadius: 6,
                barPercentage: 0.7
            }]
        },
        options: {
            indexAxis: 'y',
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: { display: false },
                tooltip: {
                    backgroundColor: 'rgba(17, 24, 39, 0.95)',
                    titleColor: '#f9fafb',
                    bodyColor: '#9ca3af',
                    borderColor: 'rgba(255, 255, 255, 0.1)',
                    borderWidth: 1,
                    padding: 12,
                    cornerRadius: 8,
                    displayColors: false
                }
            },
            scales: {
                x: {
                    grid: {
                        color: 'rgba(255, 255, 255, 0.04)',
                        drawBorder: false
                    },
                    ticks: {
                        color: '#6b7280',
                        font: { size: 11, family: 'Inter' },
                        stepSize: 1
                    },
                    beginAtZero: true
                },
                y: {
                    grid: { display: false },
                    ticks: {
                        color: '#9ca3af',
                        font: { size: 11, family: 'Inter' }
                    }
                }
            }
        }
    });
}

// =============================================
// TOAST NOTIFICATIONS
// =============================================

function showToast(message, type = 'success') {
    const container = document.getElementById('toast-container');
    if (!container) return;

    const icons = {
        success: '✅',
        error: '❌',
        info: 'ℹ️',
        warning: '⚠️'
    };

    const toast = document.createElement('div');
    toast.className = `toast toast-${type}`;
    toast.innerHTML = `
        <span class="toast-icon">${icons[type] || icons.info}</span>
        <span class="toast-message">${escapeHtml(message)}</span>
    `;

    container.appendChild(toast);

    // Auto-dismiss after 4 seconds
    setTimeout(() => {
        toast.classList.add('removing');
        setTimeout(() => {
            if (toast.parentNode) {
                toast.parentNode.removeChild(toast);
            }
        }, 300);
    }, 4000);
}

// =============================================
// UTILITY FUNCTIONS
// =============================================

function formatDate(dateStr) {
    if (!dateStr) return 'N/A';
    try {
        const date = new Date(dateStr);
        if (isNaN(date.getTime())) return dateStr;
        return date.toLocaleDateString('en-US', {
            year: 'numeric',
            month: 'short',
            day: 'numeric'
        });
    } catch (e) {
        return dateStr;
    }
}

function timeAgo(dateStr) {
    if (!dateStr) return '';
    try {
        const date = new Date(dateStr);
        if (isNaN(date.getTime())) return '';

        const now = new Date();
        const diffMs = now - date;
        const diffSeconds = Math.floor(diffMs / 1000);
        const diffMinutes = Math.floor(diffSeconds / 60);
        const diffHours = Math.floor(diffMinutes / 60);
        const diffDays = Math.floor(diffHours / 24);
        const diffWeeks = Math.floor(diffDays / 7);
        const diffMonths = Math.floor(diffDays / 30);

        if (diffSeconds < 60) return 'Just now';
        if (diffMinutes < 60) return `${diffMinutes} minute${diffMinutes !== 1 ? 's' : ''} ago`;
        if (diffHours < 24) return `${diffHours} hour${diffHours !== 1 ? 's' : ''} ago`;
        if (diffDays < 7) return `${diffDays} day${diffDays !== 1 ? 's' : ''} ago`;
        if (diffWeeks < 4) return `${diffWeeks} week${diffWeeks !== 1 ? 's' : ''} ago`;
        return `${diffMonths} month${diffMonths !== 1 ? 's' : ''} ago`;
    } catch (e) {
        return '';
    }
}

function debounce(func, wait) {
    let timeout;
    return function executedFunction(...args) {
        const later = () => {
            clearTimeout(timeout);
            func.apply(this, args);
        };
        clearTimeout(timeout);
        timeout = setTimeout(later, wait);
    };
}

function getSkillColor(category) {
    const colors = {
        technical: '#10b981',
        frameworks: '#3b82f6',
        tools: '#f59e0b',
        databases: '#a855f7',
        soft_skills: '#14b8a6',
        other: '#6b7280'
    };
    return colors[category] || colors.other;
}

function destroyChart(chartId) {
    if (chartInstances[chartId]) {
        chartInstances[chartId].destroy();
        delete chartInstances[chartId];
    }
}

function escapeHtml(text) {
    if (!text) return '';
    const str = String(text);
    const div = document.createElement('div');
    div.appendChild(document.createTextNode(str));
    return div.innerHTML;
}

function sanitizeClass(str) {
    if (!str) return 'other';
    return str.toLowerCase().replace(/[^a-z0-9_-]/g, '-');
}
