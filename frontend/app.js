(function() {
  const user = localStorage.getItem("user");
  const onLogin = window.location.pathname.endsWith("login.html");
  if (!user && !onLogin) window.location.href = "login.html";
  if (user && onLogin)  window.location.href = "index.html";
})();

// Global State
const state = {
    currentSection: "dashboard",
    currentUser: null,
    papers: [],
    topPapers: [],
    communities: [],
    recommendations: []
};

const API = "http://localhost:8000";

// --- API Helper ---
async function apiFetch(endpoint, method = "GET", body = null) {
    try {
        const options = {
            method,
            headers: { 'Content-Type': 'application/json' }
        };
        if (body) {
            options.body = JSON.stringify(body);
        }
        
        const response = await fetch(`${API}${endpoint}`, options);
        if (!response.ok) {
            const errorText = await response.text();
            throw new Error(`API Error (${response.status}): ${errorText}`);
        }
        return await response.json();
    } catch (error) {
        console.error("API Call Failed:", error);
        showToast(error.message, "error");
        return null;
    }
}

// --- Initialization ---
document.addEventListener('DOMContentLoaded', () => {
    loadUser();
    
    // Setup Navigation
    document.querySelectorAll('.nav-link').forEach(link => {
        link.addEventListener('click', (e) => {
            e.preventDefault();
            const section = e.target.getAttribute('data-section');
            if(section) showSection(section);
        });
    });

    // Load initial section if not on login page
    if (!window.location.pathname.endsWith("login.html")) {
        if (!state.currentUser) {
            showSection('profile');
        } else {
            showSection('dashboard');
        }
    }
});

// --- User Management ---
function saveUser(user_id, name, email, interests) {
    const user = { user_id, name, email, interests };
    localStorage.setItem('user', JSON.stringify(user));
    state.currentUser = user;
    updateAuthUI();
}

function loadUser() {
    const saved = localStorage.getItem('user');
    if (saved) {
        try {
            state.currentUser = JSON.parse(saved);
        } catch (e) {
            console.error("Failed to parse user from local storage");
            localStorage.removeItem('user');
        }
    }
    updateAuthUI();
}

function logoutUser() {
    localStorage.removeItem('user');
    state.currentUser = null;
    updateAuthUI();
    showToast("Logged out successfully", "success");
    window.location.href = "login.html";
}

function updateAuthUI() {
    const userDisplay = document.getElementById('topbar-user');
    const dashUser = document.getElementById('dash-active-user');
    
    if (state.currentUser) {
        if(userDisplay) userDisplay.textContent = state.currentUser.name;
        if(dashUser) dashUser.textContent = state.currentUser.name;
    } else {
        if(userDisplay) userDisplay.textContent = "Guest";
        if(dashUser) dashUser.textContent = "Guest";
    }
}

function requireAuth() {
    if (!state.currentUser) {
        showToast("Please register or login first", "error");
        showSection('profile');
        return false;
    }
    return true;
}

// --- Navigation ---
function showSection(sectionName) {
    // Hide all sections
    document.querySelectorAll('.section').forEach(sec => sec.classList.remove('active'));
    // Update nav links
    document.querySelectorAll('.nav-link').forEach(link => {
        link.classList.remove('active');
        if (link.getAttribute('data-section') === sectionName) {
            link.classList.add('active');
            const topbarTitle = document.getElementById('topbar-title');
            if (topbarTitle) topbarTitle.textContent = link.textContent.substring(3); // Remove icon
        }
    });

    // Show target section
    const target = document.getElementById(`section-${sectionName}`);
    if (target) {
        target.classList.add('active');
        state.currentSection = sectionName;
        
        // Load data for section
        switch(sectionName) {
            case 'dashboard': loadDashboard(); break;
            case 'top-papers': loadTopPapers(); break;
            case 'communities': loadCommunities(); break;
            case 'profile': loadProfile(); break;
            case 'analytics': loadAnalytics(); break;
            case 'recommend': 
                if(state.currentUser) {
                   document.getElementById('rec-auth-required').style.display = 'none';
                   document.getElementById('rec-auth-content').style.display = 'block';
                } else {
                   document.getElementById('rec-auth-required').style.display = 'block';
                   document.getElementById('rec-auth-content').style.display = 'none';
                }
                break;
        }
    }
}

// --- UI Utilities ---
function showToast(message, type = "info") {
    const container = document.getElementById('toast-container');
    const toast = document.createElement('div');
    toast.className = `toast ${type}`;
    toast.textContent = message;
    
    container.appendChild(toast);
    
    setTimeout(() => {
        toast.style.animation = 'slideIn 0.3s reverse forwards';
        setTimeout(() => toast.remove(), 300);
    }, 3000);
}

function closeModal(id) {
    document.getElementById(id).style.display = 'none';
}

function openPaperModal(paper) {
    const modal = document.getElementById('paper-modal-overlay');
    
    document.getElementById('modal-title').textContent = paper.title;
    document.getElementById('modal-authors').textContent = (paper.authors || []).join(', ');
    
    const catContainer = document.getElementById('modal-categories');
    catContainer.innerHTML = '';
    (paper.categories || []).forEach(cat => {
        catContainer.innerHTML += `<span class="badge">${cat}</span>`;
    });
    
    document.getElementById('modal-citations').textContent = paper.citation_count || 0;
    document.getElementById('modal-date').textContent = `Published: ${paper.published || 'Unknown'}`;
    document.getElementById('modal-abstract-text').textContent = paper.abstract || "No abstract available.";
    document.getElementById('modal-link').href = paper.url || `https://arxiv.org/abs/${paper.arxiv_id}`;
    
    renderStars('modal-stars', paper.arxiv_id, 0); // Reset stars
    
    modal.style.display = 'flex';

    // Log view
    if (state.currentUser) {
        apiFetch(`/users/${state.currentUser.user_id}/view/${paper.arxiv_id}`, "POST");
    }
}

// --- Dashboard ---
async function loadDashboard() {
    // Top Papers count & Most cited
    const topPapers = await apiFetch('/papers/top?limit=5');
    if (topPapers && topPapers.length > 0) {
        document.getElementById('dash-top-paper').textContent = topPapers[0].title.substring(0, 40) + "...";
        document.getElementById('dash-total-papers').textContent = "50+"; // Since we only loaded a small dataset
        
        const list = document.getElementById('dash-top-list');
        list.innerHTML = '';
        topPapers.forEach(p => {
            const div = document.createElement('div');
            div.className = 'dash-item';
            div.innerHTML = `<span>${p.title.substring(0, 40)}...</span> <span class="badge">${p.citation_count} cites</span>`;
            div.onclick = () => fetchAndOpenPaper(p.arxiv_id);
            list.appendChild(div);
        });
    }

    // Communities stats
    const commStats = await apiFetch('/communities/stats');
    if (commStats) {
        document.getElementById('dash-total-comm').textContent = commStats.total_communities || 0;
        
        const list = document.getElementById('dash-comm-list');
        list.innerHTML = '';
        if(commStats.top_5) {
             commStats.top_5.forEach(c => {
                const div = document.createElement('div');
                div.className = 'dash-item';
                div.innerHTML = `<span>Community ${c.community_id}</span> <span class="badge">${c.size} members</span>`;
                list.appendChild(div);
            });
        }
    }
}

async function fetchAndOpenPaper(arxiv_id) {
    const paper = await apiFetch(`/papers/${arxiv_id}`);
    if (paper) openPaperModal(paper);
}

// --- Search ---
async function handleSearch() {
    const query = document.getElementById('search-input').value.trim();
    if (!query) return;

    document.getElementById('search-loading').style.display = 'flex';
    document.getElementById('search-results').innerHTML = '';

    const results = await apiFetch(`/papers/search?query=${encodeURIComponent(query)}&limit=20`);
    
    document.getElementById('search-loading').style.display = 'none';
    
    if (results) {
        renderPaperGrid('search-results', results);
    }
}

function renderPaperGrid(containerId, papers) {
    const container = document.getElementById(containerId);
    container.innerHTML = '';
    
    if (papers.length === 0) {
        container.innerHTML = '<p class="text-secondary">No papers found.</p>';
        return;
    }

    papers.forEach(p => {
        const authors = p.authors || [];
        const authorStr = authors.length > 3 ? `${authors.slice(0,3).join(', ')} et al.` : authors.join(', ');
        const cats = (p.categories || []).slice(0,3).map(c => `<span class="badge">${c}</span>`).join('');
        
        const card = document.createElement('div');
        card.className = 'paper-card';
        card.innerHTML = `
            <h3>${p.title}</h3>
            <p class="paper-authors">${authorStr}</p>
            <div class="categories-container">${cats}</div>
            <div class="card-meta">
                <span>📑 ${p.citation_count || 0} citations</span>
                <span>📅 ${p.published || 'Unknown'}</span>
            </div>
            <div class="card-actions">
                <button class="btn-primary" onclick='fetchAndOpenPaper("${p.arxiv_id}")'>View Details</button>
                <button class="btn-secondary" onclick='jumpToRecommend("${p.arxiv_id}")'>Recommend</button>
                <button class="btn-secondary" onclick='handleBookmark("${p.arxiv_id}", this)'>Bookmark</button>
            </div>
        `;
        container.appendChild(card);
    });
}

async function handleBookmark(arxiv_id, btnElement) {
    if (!requireAuth()) return;
    
    const res = await apiFetch(`/users/${state.currentUser.user_id}/bookmark/${arxiv_id}`, "POST");
    if (res && res.success) {
        showToast("Paper bookmarked!", "success");
        if(btnElement) {
            btnElement.textContent = "Bookmarked ✓";
            btnElement.classList.replace("btn-secondary", "btn-primary");
        }
    }
}

// --- Top Papers ---
async function loadTopPapers() {
    document.getElementById('top-papers-loading').style.display = 'flex';
    document.getElementById('top-papers-list').innerHTML = '';

    const results = await apiFetch('/papers/top?limit=20');
    
    document.getElementById('top-papers-loading').style.display = 'none';
    
    if (results) {
        const container = document.getElementById('top-papers-list');
        const maxCites = Math.max(...results.map(r => r.citation_count || 1));
        
        results.forEach((p, index) => {
            const width = Math.max(10, ((p.citation_count || 0) / maxCites) * 100);
            
            const item = document.createElement('div');
            item.className = 'ranked-item';
            item.innerHTML = `
                <div class="rank-circle">#${index + 1}</div>
                <div style="flex: 1; min-width: 0;">
                    <h3 style="white-space: nowrap; overflow: hidden; text-overflow: ellipsis; margin-bottom: 5px;">${p.title}</h3>
                    <p class="text-secondary" style="font-size: 0.9rem; margin-bottom: 10px;">${(p.authors || []).slice(0,3).join(', ')}</p>
                    <div style="display: flex; align-items: center; gap: 10px;">
                        <div class="progress-track">
                            <div class="progress-fill" style="width: ${width}%; background-color: var(--accent-purple);"></div>
                        </div>
                        <span style="font-size: 0.85rem; font-weight: bold; width: 40px;">${p.citation_count || 0}</span>
                    </div>
                </div>
                <button class="btn-primary" onclick='fetchAndOpenPaper("${p.arxiv_id}")'>View</button>
            `;
            container.appendChild(item);
        });
    }
}

// --- Recommendations ---
function switchRecTab(tabId) {
    document.querySelectorAll('#section-recommend .tab-btn').forEach(b => b.classList.remove('active'));
    document.querySelectorAll('#section-recommend .tab-content').forEach(c => c.style.display = 'none');
    
    event.target.classList.add('active');
    document.getElementById(`rec-tab-${tabId}`).style.display = 'block';
}

function jumpToRecommend(arxiv_id) {
    showSection('recommend');
    switchRecTab('by-paper');
    document.querySelector('#section-recommend .tab-btn:first-child').classList.add('active');
    document.getElementById('rec-arxiv-id').value = arxiv_id;
    handleGetRecommendations();
}

async function handleGetRecommendations() {
    const arxiv_id = document.getElementById('rec-arxiv-id').value.trim();
    const method = document.getElementById('rec-method').value;
    const count = document.getElementById('rec-count').value;
    
    if (!arxiv_id) {
        showToast("Please enter an arXiv ID", "error");
        return;
    }

    document.getElementById('rec-loading').style.display = 'flex';
    document.getElementById('rec-results').innerHTML = '';

    const results = await apiFetch(`/recommend/${arxiv_id}?method=${method}&top_n=${count}`);
    
    document.getElementById('rec-loading').style.display = 'none';
    
    if (results) {
        renderRecommendations('rec-results', results, method);
    }
}

async function handleGetMyRecommendations() {
    if (!requireAuth()) return;
    
    document.getElementById('my-rec-loading').style.display = 'flex';
    document.getElementById('my-rec-results').innerHTML = '';
    
    // Also load history
    const history = await apiFetch(`/users/${state.currentUser.user_id}/history`);
    if (history && history.views) {
        const histContainer = document.getElementById('my-rec-history');
        histContainer.innerHTML = '';
        history.views.slice(0, 3).forEach(v => {
             const div = document.createElement('div');
             div.className = 'dash-item';
             div.innerHTML = `<span>Paper ID: ${v.arxiv_id}</span> <button class="btn-secondary" onclick="fetchAndOpenPaper('${v.arxiv_id}')">View</button>`;
             histContainer.appendChild(div);
        });
    }

    const results = await apiFetch(`/recommend/user/${state.currentUser.user_id}?top_n=5`);
    
    document.getElementById('my-rec-loading').style.display = 'none';
    
    if (results) {
        renderRecommendations('my-rec-results', results, "hybrid");
    }
}

function renderRecommendations(containerId, results, method) {
    const container = document.getElementById(containerId);
    container.innerHTML = '';
    
    if (results.length === 0) {
        container.innerHTML = '<p class="text-secondary">No recommendations found.</p>';
        return;
    }

    results.forEach(r => {
        const card = document.createElement('div');
        card.className = 'paper-card';
        
        let scoreHtml = '';
        if (method === 'hybrid' || r.final_score !== undefined) {
            scoreHtml = `
                <div class="score-bars">
                    <div class="score-row"><span>Graph</span> <div class="progress-track"><div class="progress-fill" style="width: ${(r.graph_score||0)*100}%; background-color: var(--accent-teal);"></div></div> <span>${r.graph_score||0}</span></div>
                    <div class="score-row"><span>Text</span>  <div class="progress-track"><div class="progress-fill" style="width: ${(r.tfidf_score||0)*100}%; background-color: var(--accent-teal);"></div></div> <span>${r.tfidf_score||0}</span></div>
                    <div class="score-row"><strong>Final</strong> <div class="progress-track"><div class="progress-fill" style="width: ${(r.final_score||0)*100}%; background-color: var(--accent-purple);"></div></div> <strong>${r.final_score||0}</strong></div>
                </div>
            `;
        } else if (method === 'graph') {
            scoreHtml = `<div class="score-row"><strong>Graph Score:</strong> ${r.score || r.shared_categories || r.shared_authors || r.connection_strength || 0}</div>`;
        } else {
             scoreHtml = `<div class="score-row"><strong>Similarity:</strong> ${r.similarity || 0}</div>`;
        }

        card.innerHTML = `
            <h3>${r.title || "Unknown Title"}</h3>
            <p class="text-secondary" style="margin-bottom: 15px;">ID: ${r.arxiv_id}</p>
            ${scoreHtml}
            <div class="card-actions" style="margin-top: 15px;">
                <button class="btn-primary" onclick='fetchAndOpenPaper("${r.arxiv_id}")'>View Details</button>
            </div>
        `;
        container.appendChild(card);
    });
}

// --- Communities ---
async function loadCommunities() {
    document.getElementById('comm-loading').style.display = 'flex';
    
    const stats = await apiFetch('/communities/stats');
    if(stats) {
        document.getElementById('comm-total').textContent = stats.total_communities || 0;
        document.getElementById('comm-largest').textContent = stats.largest || 0;
        document.getElementById('comm-avg').textContent = stats.average_size || 0;
    }

    const comms = await apiFetch('/communities');
    document.getElementById('comm-loading').style.display = 'none';
    
    if (comms) {
        const container = document.getElementById('communities-grid');
        container.innerHTML = '';
        
        const colors = ["#e63946", "#2a9d8f", "#e9c46a", "#f4a261", "#264653", "#a8dadc", "#457b9d", "#f77f00", "#d62828", "#023e8a"];
        
        comms.forEach(c => {
            const color = colors[c.community_id % colors.length];
            const members = c.members || [];
            const preview = members.slice(0, 5).map(m => `<div style="font-size: 0.9rem; margin-bottom: 4px;">• ${m}</div>`).join('');
            const more = members.length > 5 ? `<div class="text-secondary" style="font-size: 0.8rem; margin-top: 5px;">and ${members.length - 5} more...</div>` : '';
            
            const card = document.createElement('div');
            card.className = 'card-panel';
            card.style.borderLeft = `4px solid ${color}`;
            card.innerHTML = `
                <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 15px;">
                    <h3 style="display: flex; align-items: center; gap: 10px;">
                        <span style="display:inline-block; width:24px; height:24px; border-radius:50%; background-color:${color}; color:white; text-align:center; line-height:24px; font-size:0.8rem;">${c.community_id}</span>
                        Community ${c.community_id}
                    </h3>
                    <span class="badge" style="background-color: ${color}22; color: ${color};">${c.size} members</span>
                </div>
                <div style="margin-bottom: 20px;">
                    ${preview}
                    ${more}
                </div>
                <button class="btn-secondary" style="width: 100%; border-color: ${color}; color: ${color};" onclick="openCommunityModal(${c.community_id})">View All Members</button>
            `;
            container.appendChild(card);
        });
    }
}

async function openCommunityModal(cid) {
    const details = await apiFetch(`/communities/${cid}`);
    if (!details) return;
    
    document.getElementById('comm-modal-title').textContent = details.name;
    document.getElementById('comm-modal-count').textContent = `${details.member_count} members`;
    
    const container = document.getElementById('comm-modal-members');
    container.innerHTML = '';
    
    details.members.forEach(m => {
        const tag = document.createElement('span');
        tag.className = 'badge';
        tag.style.cursor = 'pointer';
        tag.style.margin = '4px';
        tag.style.display = 'inline-block';
        tag.textContent = m.author;
        tag.onclick = () => {
            closeModal('community-modal-overlay');
            showSection('search');
            document.getElementById('search-input').value = m.author;
            handleSearch();
        };
        container.appendChild(tag);
    });
    
    document.getElementById('community-modal-overlay').style.display = 'flex';
}

// --- Profile ---
function loadProfile() {
    if (state.currentUser) {
        document.getElementById('prof-name').textContent = state.currentUser.name;
        document.getElementById('prof-email').textContent = state.currentUser.email || '';
        
        const intContainer = document.getElementById('prof-interests');
        intContainer.innerHTML = '';
        (state.currentUser.interests || []).forEach(int => {
             intContainer.innerHTML += `<span class="badge">${int}</span>`;
        });
        
        // Load history by default
        loadUserHistory();
    }
}

function toggleAuthForms(mode) {
    const regForm = document.getElementById('register-form');
    const loginForm = document.getElementById('login-form');
    const tabs = document.querySelectorAll('.login-card .tab-btn');
    if (tabs.length === 2) {
        tabs[0].classList.toggle('active', mode === 'register');
        tabs[1].classList.toggle('active', mode === 'login');
    }
    
    if (mode === 'register') {
        regForm.style.display = 'block';
        loginForm.style.display = 'none';
    } else {
        regForm.style.display = 'none';
        loginForm.style.display = 'block';
    }
}

async function handleRegister() {
    const name = document.getElementById('reg-name').value;
    const email = document.getElementById('reg-email').value;
    const password = document.getElementById('reg-password').value;
    const ints = document.getElementById('reg-interests').value.split(',').map(s => s.trim()).filter(s => s);
    
    if (!name || !email || !password) {
        showToast("Name, email and password are required", "error");
        return;
    }
    
    const res = await apiFetch('/users/register', "POST", { name, email, password, interests: ints });
    if (res && res.user_id) {
        saveUser(res.user_id, res.user.name, res.user.email, res.user.interests);
        showToast("Registration successful!", "success");
        window.location.href = "index.html";
    }
}

async function handleLogin() {
    const email = document.getElementById('login-email').value.trim();
    const password = document.getElementById('login-password').value;
    
    if (!email || !password) {
        showToast("Email and password are required", "error");
        return;
    }
    
    const res = await apiFetch(`/users/login`, "POST", { email, password });
    if (res && res.user_id) {
        saveUser(res.user_id, res.user.name, res.user.email, res.user.interests);
        showToast("Login successful!", "success");
        window.location.href = "index.html";
    }
}

function switchProfileTab(tabName) {
    document.querySelectorAll('#profile-auth-state .tab-btn').forEach(b => b.classList.remove('active'));
    document.querySelectorAll('#profile-auth-state .tab-content').forEach(c => c.style.display = 'none');
    
    event.target.classList.add('active');
    document.getElementById(`prof-tab-${tabName}`).style.display = 'block';
}

async function loadUserHistory() {
    if(!state.currentUser) return;
    
    const history = await apiFetch(`/users/${state.currentUser.user_id}/history`);
    if (!history) return;
    
    // Views
    const vList = document.getElementById('prof-history-list');
    vList.innerHTML = history.views.length ? '' : '<p class="text-secondary">No viewing history.</p>';
    history.views.forEach(v => {
        vList.innerHTML += `<div class="dash-item"><span>Paper ID: ${v.arxiv_id}</span> <button class="btn-secondary" onclick="fetchAndOpenPaper('${v.arxiv_id}')">View</button></div>`;
    });
    
    // Ratings
    const rList = document.getElementById('prof-ratings-list');
    rList.innerHTML = history.ratings.length ? '' : '<p class="text-secondary">No ratings yet.</p>';
    history.ratings.forEach(r => {
        const stars = '★'.repeat(r.score) + '☆'.repeat(5 - r.score);
        rList.innerHTML += `<div class="dash-item"><span>Paper ID: ${r.arxiv_id}</span> <span style="color:#fbbf24">${stars}</span></div>`;
    });
    
    // Bookmarks
    const bList = document.getElementById('prof-bookmarks-list');
    bList.innerHTML = history.bookmarks.length ? '' : '<p class="text-secondary">No bookmarks yet.</p>';
    history.bookmarks.forEach(b => {
        bList.innerHTML += `<div class="dash-item">
            <span>Paper ID: ${b.arxiv_id}</span> 
            <div>
                <button class="btn-primary" onclick="fetchAndOpenPaper('${b.arxiv_id}')">View</button>
                <button class="btn-danger" onclick="this.parentElement.parentElement.remove(); showToast('Bookmark removed')">Remove</button>
            </div>
        </div>`;
    });
}

// --- Ratings (Stars Widget) ---
function renderStars(containerId, arxiv_id, currentRating) {
    const container = document.getElementById(containerId);
    container.innerHTML = '';
    
    for (let i = 1; i <= 5; i++) {
        const star = document.createElement('span');
        star.className = 'star';
        star.innerHTML = '★';
        if (i <= currentRating) star.classList.add('filled');
        
        star.onclick = async () => {
            if (!requireAuth()) {
                closeModal('paper-modal-overlay');
                return;
            }
            const res = await apiFetch(`/users/${state.currentUser.user_id}/rate/${arxiv_id}`, "POST", { score: i });
            if (res && res.success) {
                showToast(`Rated ${i} stars!`, "success");
                renderStars(containerId, arxiv_id, i);
            }
        };
        container.appendChild(star);
    }
}

// --- Analytics ---
async function loadAnalytics() {
    // 1. Top 10 CSS Chart
    const topPapers = await apiFetch('/papers/top?limit=10');
    const chart1 = document.getElementById('analytics-top-papers');
    if (topPapers) {
        chart1.innerHTML = '';
        const maxCites = Math.max(...topPapers.map(p => p.citation_count || 1));
        
        topPapers.forEach(p => {
            const width = Math.max(5, ((p.citation_count || 0) / maxCites) * 100);
            chart1.innerHTML += `
                <div class="chart-bar-row">
                    <div class="chart-label" title="${p.title}">${p.title}</div>
                    <div class="chart-bar-wrapper">
                        <div class="chart-bar-fill" style="width: ${width}%;">${p.citation_count || 0}</div>
                    </div>
                </div>
            `;
        });
    }

    // 2. Communities SVG Chart
    const comms = await apiFetch('/communities');
    const chart2 = document.getElementById('analytics-communities');
    if (comms && comms.length > 0) {
        const maxMembers = Math.max(...comms.map(c => c.size));
        const svgWidth = 1000;
        const svgHeight = 250;
        const barWidth = Math.min(40, (svgWidth / comms.length) - 10);
        const gap = (svgWidth - (comms.length * barWidth)) / (comms.length + 1);
        
        const colors = ["#e63946", "#2a9d8f", "#e9c46a", "#f4a261", "#264653"];
        
        let rects = '';
        let labels = '';
        
        comms.forEach((c, i) => {
            const h = Math.max(10, (c.size / maxMembers) * (svgHeight - 40));
            const x = gap + i * (barWidth + gap);
            const y = svgHeight - h - 20;
            const color = colors[i % colors.length];
            
            rects += `<rect x="${x}" y="${y}" width="${barWidth}" height="${h}" fill="${color}" rx="4" />`;
            labels += `<text x="${x + barWidth/2}" y="${y - 5}" fill="var(--text-secondary)" font-size="12" text-anchor="middle">${c.size}</text>`;
            labels += `<text x="${x + barWidth/2}" y="${svgHeight}" fill="var(--text-primary)" font-size="12" text-anchor="middle">C${c.community_id}</text>`;
        });
        
        chart2.innerHTML = `<svg width="100%" height="100%" viewBox="0 0 ${svgWidth} ${svgHeight}">${rects}${labels}</svg>`;
    }
}

async function testAPI() {
    const container = document.getElementById('api-test-results');
    container.innerHTML = '<div class="loading-spinner"></div><p>Running tests...</p>';
    
    const endpoints = [
        { name: "Papers Top", url: "/papers/top?limit=1" },
        { name: "Papers Search", url: "/papers/search?query=graph&limit=1" },
        { name: "Communities", url: "/communities/stats" }
    ];
    
    let html = '';
    for (const ep of endpoints) {
        try {
            const res = await fetch(`${API}${ep.url}`);
            if (res.ok) {
                html += `<div style="color: var(--success);">✓ ${ep.name} OK</div>`;
            } else {
                html += `<div style="color: var(--danger);">✗ ${ep.name} Failed (${res.status})</div>`;
            }
        } catch (e) {
            html += `<div style="color: var(--danger);">✗ ${ep.name} Error: Network</div>`;
        }
    }
    
    container.innerHTML = html;
}

// Expose functions to the global window scope for inline HTML handlers
window.closeModal = closeModal;
window.handleSearch = handleSearch;
window.loadTopPapers = loadTopPapers;
window.switchRecTab = switchRecTab;
window.handleGetRecommendations = handleGetRecommendations;
window.showSection = showSection;
window.handleGetMyRecommendations = handleGetMyRecommendations;
window.openCommunityModal = openCommunityModal;
window.logoutUser = logoutUser;
window.switchProfileTab = switchProfileTab;
window.testAPI = testAPI;
window.toggleAuthForms = toggleAuthForms;
window.handleRegister = handleRegister;
window.handleLogin = handleLogin;
window.fetchAndOpenPaper = fetchAndOpenPaper;
window.jumpToRecommend = jumpToRecommend;
window.handleBookmark = handleBookmark;

