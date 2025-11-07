# Technical Implementation Guide: LinkedIn Lead Scraper Chrome Extension

## Purpose
Build a Chrome Extension for internal company use that scrapes LinkedIn leads (including 3rd degree connections) using session cookies for authentication.

---

## 1. Environment Setup

### Prerequisites
- ✅ Google Chrome installed
- ✅ Text editor (VS Code recommended)
- ✅ Basic knowledge of HTML, JavaScript, and DOM manipulation
- ✅ LinkedIn account with valid session cookie
- ✅ (Optional) Git for version control

### Folder Structure
```
lagentry-linkedin-extension/
├── manifest.json
├── background.js
├── content.js
├── popup.html
├── popup.js
├── styles.css
├── scraper.js
├── storage.js
├── export.js
├── icons/
│   ├── icon16.png
│   ├── icon48.png
│   └── icon128.png
└── README.md
```

---

## 2. Create the Manifest File

### `manifest.json`
```json
{
  "manifest_version": 3,
  "name": "Lagentry LinkedIn Lead Scraper",
  "version": "1.0.0",
  "description": "Internal LinkedIn lead scraping and outreach assistant with cookie authentication",
  "permissions": [
    "tabs",
    "activeTab",
    "storage",
    "scripting",
    "cookies"
  ],
  "host_permissions": [
    "https://www.linkedin.com/*",
    "https://*.linkedin.com/*"
  ],
  "background": {
    "service_worker": "background.js"
  },
  "action": {
    "default_popup": "popup.html",
    "default_icon": {
      "16": "icons/icon16.png",
      "48": "icons/icon48.png",
      "128": "icons/icon128.png"
    }
  },
  "content_scripts": [
    {
      "matches": ["https://www.linkedin.com/*"],
      "js": ["content.js", "scraper.js"],
      "run_at": "document_idle"
    }
  ],
  "web_accessible_resources": [
    {
      "resources": ["scraper.js", "storage.js"],
      "matches": ["https://www.linkedin.com/*"]
    }
  ]
}
```

---

## 3. Create the Popup Interface

### `popup.html`
```html
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>LinkedIn Lead Scraper</title>
    <link rel="stylesheet" href="styles.css">
</head>
<body>
    <div class="container">
        <div class="header">
            <h2>🎯 LinkedIn Lead Scraper</h2>
            <p class="subtitle">Extract leads with cookie authentication</p>
        </div>

        <!-- Cookie Status -->
        <div id="cookieStatus" class="status-card">
            <div class="status-indicator">
                <span class="dot" id="statusDot"></span>
                <span id="statusText">Checking authentication...</span>
            </div>
        </div>

        <!-- Quick Actions -->
        <div class="actions">
            <button id="checkCookieBtn" class="btn btn-secondary">
                🔍 Check Cookie
            </button>
            <button id="scrapeBtn" class="btn btn-primary" disabled>
                📊 Scrape Current Page
            </button>
            <button id="scrapeAllBtn" class="btn btn-primary" disabled>
                🚀 Scrape All Pages
            </button>
        </div>

        <!-- Settings -->
        <div class="settings">
            <label for="maxResults">Max Results:</label>
            <input type="number" id="maxResults" value="50" min="10" max="1000">

            <label>
                <input type="checkbox" id="include1stDegree" checked>
                Include 1st Degree Connections
            </label>

            <label>
                <input type="checkbox" id="include2ndDegree" checked>
                Include 2nd Degree Connections
            </label>

            <label>
                <input type="checkbox" id="include3rdDegree" checked>
                Include 3rd Degree Connections
            </label>
        </div>

        <!-- Progress -->
        <div id="progress" class="progress-card" style="display: none;">
            <div class="progress-bar">
                <div id="progressFill" class="progress-fill"></div>
            </div>
            <p id="progressText">Scraping...</p>
        </div>

        <!-- Stats -->
        <div id="stats" class="stats-card" style="display: none;">
            <h3>Scraped Leads</h3>
            <div class="stat-item">
                <span>Total:</span>
                <strong id="totalLeads">0</strong>
            </div>
            <div class="stat-item">
                <span>1st Degree:</span>
                <strong id="leads1st">0</strong>
            </div>
            <div class="stat-item">
                <span>2nd Degree:</span>
                <strong id="leads2nd">0</strong>
            </div>
            <div class="stat-item">
                <span>3rd Degree:</span>
                <strong id="leads3rd">0</strong>
            </div>
        </div>

        <!-- Export -->
        <div class="export-actions">
            <button id="exportCsvBtn" class="btn btn-export" disabled>
                💾 Export to CSV
            </button>
            <button id="viewDataBtn" class="btn btn-export" disabled>
                👁️ View Data
            </button>
            <button id="clearDataBtn" class="btn btn-danger" disabled>
                🗑️ Clear All
            </button>
        </div>

        <!-- Footer -->
        <div class="footer">
            <p>For internal use only • v1.0.0</p>
        </div>
    </div>

    <script src="popup.js"></script>
</body>
</html>
```

### `styles.css`
```css
* {
    margin: 0;
    padding: 0;
    box-sizing: border-box;
}

body {
    width: 400px;
    font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif;
    background: #f5f5f5;
}

.container {
    background: white;
}

.header {
    background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
    color: white;
    padding: 20px;
    text-align: center;
}

.header h2 {
    margin-bottom: 5px;
    font-size: 20px;
}

.subtitle {
    font-size: 12px;
    opacity: 0.9;
}

.status-card {
    padding: 15px;
    margin: 10px;
    background: #f8f9fa;
    border-radius: 8px;
    border-left: 4px solid #28a745;
}

.status-indicator {
    display: flex;
    align-items: center;
    gap: 10px;
}

.dot {
    width: 10px;
    height: 10px;
    border-radius: 50%;
    background: #28a745;
    animation: pulse 2s infinite;
}

.dot.error {
    background: #dc3545;
}

@keyframes pulse {
    0%, 100% { opacity: 1; }
    50% { opacity: 0.5; }
}

.actions {
    padding: 10px;
    display: flex;
    flex-direction: column;
    gap: 8px;
}

.btn {
    padding: 12px;
    border: none;
    border-radius: 6px;
    cursor: pointer;
    font-size: 14px;
    font-weight: 600;
    transition: all 0.3s;
}

.btn:disabled {
    opacity: 0.5;
    cursor: not-allowed;
}

.btn-primary {
    background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
    color: white;
}

.btn-primary:hover:not(:disabled) {
    transform: translateY(-2px);
    box-shadow: 0 4px 12px rgba(102, 126, 234, 0.4);
}

.btn-secondary {
    background: #6c757d;
    color: white;
}

.btn-export {
    background: #28a745;
    color: white;
}

.btn-danger {
    background: #dc3545;
    color: white;
}

.settings {
    padding: 15px;
    background: #f8f9fa;
    margin: 10px;
    border-radius: 8px;
}

.settings label {
    display: block;
    margin: 8px 0;
    font-size: 13px;
}

.settings input[type="number"] {
    width: 100%;
    padding: 8px;
    border: 1px solid #ddd;
    border-radius: 4px;
    margin-top: 5px;
}

.settings input[type="checkbox"] {
    margin-right: 8px;
}

.progress-card {
    padding: 15px;
    margin: 10px;
    background: #f8f9fa;
    border-radius: 8px;
}

.progress-bar {
    width: 100%;
    height: 8px;
    background: #e0e0e0;
    border-radius: 4px;
    overflow: hidden;
    margin-bottom: 10px;
}

.progress-fill {
    height: 100%;
    background: linear-gradient(90deg, #667eea 0%, #764ba2 100%);
    width: 0%;
    transition: width 0.3s;
}

.stats-card {
    padding: 15px;
    margin: 10px;
    background: #f8f9fa;
    border-radius: 8px;
}

.stats-card h3 {
    margin-bottom: 10px;
    font-size: 16px;
}

.stat-item {
    display: flex;
    justify-content: space-between;
    padding: 5px 0;
    border-bottom: 1px solid #e0e0e0;
}

.stat-item:last-child {
    border-bottom: none;
}

.export-actions {
    padding: 10px;
    display: flex;
    flex-direction: column;
    gap: 8px;
}

.footer {
    padding: 15px;
    text-align: center;
    font-size: 11px;
    color: #6c757d;
    border-top: 1px solid #e0e0e0;
}
```

---

## 4. Popup Logic

### `popup.js`
```javascript
// popup.js - Main popup logic

let scrapedLeads = [];

// Initialize popup
document.addEventListener('DOMContentLoaded', async () => {
    await checkCookieStatus();
    await loadStats();
    setupEventListeners();
});

// Check if LinkedIn cookie exists
async function checkCookieStatus() {
    try {
        const cookies = await chrome.cookies.getAll({
            domain: '.linkedin.com',
            name: 'li_at'
        });

        const statusDot = document.getElementById('statusDot');
        const statusText = document.getElementById('statusText');
        const scrapeBtn = document.getElementById('scrapeBtn');
        const scrapeAllBtn = document.getElementById('scrapeAllBtn');

        if (cookies && cookies.length > 0) {
            statusDot.style.background = '#28a745';
            statusText.textContent = '✅ Authenticated with LinkedIn';
            scrapeBtn.disabled = false;
            scrapeAllBtn.disabled = false;
        } else {
            statusDot.style.background = '#dc3545';
            statusDot.classList.add('error');
            statusText.textContent = '❌ Not authenticated. Please login to LinkedIn.';
            scrapeBtn.disabled = true;
            scrapeAllBtn.disabled = true;
        }
    } catch (error) {
        console.error('Error checking cookie:', error);
    }
}

// Setup event listeners
function setupEventListeners() {
    document.getElementById('checkCookieBtn').addEventListener('click', checkCookieStatus);
    document.getElementById('scrapeBtn').addEventListener('click', scrapeSinglePage);
    document.getElementById('scrapeAllBtn').addEventListener('click', scrapeAllPages);
    document.getElementById('exportCsvBtn').addEventListener('click', exportToCSV);
    document.getElementById('viewDataBtn').addEventListener('click', viewData);
    document.getElementById('clearDataBtn').addEventListener('click', clearData);
}

// Scrape current page
async function scrapeSinglePage() {
    const progressCard = document.getElementById('progress');
    const progressText = document.getElementById('progressText');

    progressCard.style.display = 'block';
    progressText.textContent = 'Scraping current page...';

    try {
        const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });

        if (!tab.url.includes('linkedin.com/search/results/people')) {
            alert('Please navigate to a LinkedIn People Search page first!');
            progressCard.style.display = 'none';
            return;
        }

        const settings = getSettings();

        // Send message to content script
        const response = await chrome.tabs.sendMessage(tab.id, {
            action: 'scrapePage',
            settings: settings
        });

        if (response && response.leads) {
            await saveLeads(response.leads);
            await loadStats();
            progressText.textContent = `✅ Scraped ${response.leads.length} leads!`;

            setTimeout(() => {
                progressCard.style.display = 'none';
            }, 2000);
        }
    } catch (error) {
        console.error('Scraping error:', error);
        progressText.textContent = '❌ Error scraping page';
        setTimeout(() => {
            progressCard.style.display = 'none';
        }, 2000);
    }
}

// Scrape all pages with auto-scroll
async function scrapeAllPages() {
    const maxResults = parseInt(document.getElementById('maxResults').value);
    const progressCard = document.getElementById('progress');
    const progressFill = document.getElementById('progressFill');
    const progressText = document.getElementById('progressText');

    progressCard.style.display = 'block';
    progressText.textContent = 'Scraping multiple pages...';

    try {
        const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });
        const settings = getSettings();
        settings.maxResults = maxResults;

        let totalScraped = 0;

        // Send message to start auto-scraping
        const response = await chrome.tabs.sendMessage(tab.id, {
            action: 'scrapeAll',
            settings: settings,
            onProgress: (progress) => {
                totalScraped = progress.total;
                const percentage = (progress.current / progress.total) * 100;
                progressFill.style.width = `${percentage}%`;
                progressText.textContent = `Scraped ${progress.current} / ${progress.total} leads`;
            }
        });

        if (response && response.leads) {
            await saveLeads(response.leads);
            await loadStats();
            progressFill.style.width = '100%';
            progressText.textContent = `✅ Scraped ${response.leads.length} leads total!`;

            setTimeout(() => {
                progressCard.style.display = 'none';
                progressFill.style.width = '0%';
            }, 3000);
        }
    } catch (error) {
        console.error('Scraping error:', error);
        progressText.textContent = '❌ Error scraping pages';
    }
}

// Get scraping settings
function getSettings() {
    return {
        include1stDegree: document.getElementById('include1stDegree').checked,
        include2ndDegree: document.getElementById('include2ndDegree').checked,
        include3rdDegree: document.getElementById('include3rdDegree').checked,
        maxResults: parseInt(document.getElementById('maxResults').value)
    };
}

// Save leads to storage
async function saveLeads(newLeads) {
    const result = await chrome.storage.local.get(['leads']);
    const existingLeads = result.leads || [];

    // Merge and deduplicate by LinkedIn URL
    const allLeads = [...existingLeads, ...newLeads];
    const uniqueLeads = Array.from(
        new Map(allLeads.map(lead => [lead.linkedin_url, lead])).values()
    );

    await chrome.storage.local.set({ leads: uniqueLeads });
}

// Load and display stats
async function loadStats() {
    const result = await chrome.storage.local.get(['leads']);
    const leads = result.leads || [];

    const stats = {
        total: leads.length,
        first: leads.filter(l => l.connection_degree === '1st').length,
        second: leads.filter(l => l.connection_degree === '2nd').length,
        third: leads.filter(l => l.connection_degree === '3rd+').length
    };

    document.getElementById('totalLeads').textContent = stats.total;
    document.getElementById('leads1st').textContent = stats.first;
    document.getElementById('leads2nd').textContent = stats.second;
    document.getElementById('leads3rd').textContent = stats.third;

    const statsCard = document.getElementById('stats');
    if (stats.total > 0) {
        statsCard.style.display = 'block';
        document.getElementById('exportCsvBtn').disabled = false;
        document.getElementById('viewDataBtn').disabled = false;
        document.getElementById('clearDataBtn').disabled = false;
    }
}

// Export to CSV
async function exportToCSV() {
    const result = await chrome.storage.local.get(['leads']);
    const leads = result.leads || [];

    if (leads.length === 0) {
        alert('No leads to export!');
        return;
    }

    // Create CSV content
    const headers = ['Name', 'Title', 'Company', 'Location', 'Connection Degree', 'LinkedIn URL'];
    const rows = leads.map(lead => [
        lead.name,
        lead.title,
        lead.company,
        lead.location,
        lead.connection_degree,
        lead.linkedin_url
    ]);

    let csv = headers.join(',') + '\n';
    rows.forEach(row => {
        csv += row.map(field => `"${field || ''}"`).join(',') + '\n';
    });

    // Download CSV
    const blob = new Blob([csv], { type: 'text/csv' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `linkedin_leads_${new Date().toISOString().split('T')[0]}.csv`;
    a.click();
    URL.revokeObjectURL(url);
}

// View data in new tab
async function viewData() {
    const result = await chrome.storage.local.get(['leads']);
    const leads = result.leads || [];

    // Open a new tab with data viewer
    chrome.tabs.create({
        url: chrome.runtime.getURL('data-viewer.html')
    });
}

// Clear all data
async function clearData() {
    if (confirm('Are you sure you want to clear all scraped leads?')) {
        await chrome.storage.local.remove(['leads']);
        await loadStats();
        alert('All data cleared!');
    }
}
```

---

## 5. Content Script - LinkedIn Scraper

### `content.js`
```javascript
// content.js - Injected into LinkedIn pages

console.log('LinkedIn Lead Scraper - Content Script Loaded');

// Listen for messages from popup
chrome.runtime.onMessage.addListener((request, sender, sendResponse) => {
    if (request.action === 'scrapePage') {
        const leads = scrapeSinglePage(request.settings);
        sendResponse({ leads: leads });
        return true;
    }

    if (request.action === 'scrapeAll') {
        scrapeAllPages(request.settings).then(leads => {
            sendResponse({ leads: leads });
        });
        return true;
    }
});

// Scrape current page
function scrapeSinglePage(settings) {
    console.log('Scraping single page with settings:', settings);

    const leads = [];
    const resultContainers = document.querySelectorAll('.reusable-search__result-container, .entity-result');

    console.log(`Found ${resultContainers.length} result containers`);

    resultContainers.forEach((container, index) => {
        try {
            const lead = extractLeadFromElement(container);

            if (lead && shouldIncludeLead(lead, settings)) {
                leads.push(lead);
                console.log(`✓ Extracted lead ${index + 1}:`, lead.name, '-', lead.connection_degree);
            }
        } catch (error) {
            console.error(`Error extracting lead ${index + 1}:`, error);
        }
    });

    console.log(`Total leads extracted: ${leads.length}`);
    return leads;
}

// Extract lead data from DOM element
function extractLeadFromElement(element) {
    const lead = {
        name: '',
        title: '',
        company: '',
        location: '',
        connection_degree: 'Unknown',
        linkedin_url: '',
        scraped_at: new Date().toISOString()
    };

    // Extract LinkedIn URL
    const linkElement = element.querySelector('a[href*="/in/"]');
    if (linkElement) {
        lead.linkedin_url = linkElement.href.split('?')[0];
    }

    // Extract name
    const nameElement = element.querySelector('.entity-result__title-text span[aria-hidden="true"]');
    if (nameElement) {
        lead.name = nameElement.textContent.trim();
    }

    // Extract title
    const titleElement = element.querySelector('.entity-result__primary-subtitle');
    if (titleElement) {
        lead.title = titleElement.textContent.trim();
    }

    // Extract location and company
    const secondaryElement = element.querySelector('.entity-result__secondary-subtitle');
    if (secondaryElement) {
        const text = secondaryElement.textContent.trim();
        const parts = text.split('·').map(p => p.trim());
        if (parts.length >= 2) {
            lead.company = parts[0];
            lead.location = parts[1];
        } else {
            lead.location = text;
        }
    }

    // Detect connection degree
    const elementText = element.textContent.toLowerCase();
    if (elementText.includes('1st')) {
        lead.connection_degree = '1st';
    } else if (elementText.includes('2nd')) {
        lead.connection_degree = '2nd';
    } else if (elementText.includes('3rd') || elementText.includes('3rd+')) {
        lead.connection_degree = '3rd+';
    }

    return lead.name || lead.linkedin_url ? lead : null;
}

// Check if lead should be included based on settings
function shouldIncludeLead(lead, settings) {
    if (lead.connection_degree === '1st' && !settings.include1stDegree) return false;
    if (lead.connection_degree === '2nd' && !settings.include2ndDegree) return false;
    if (lead.connection_degree === '3rd+' && !settings.include3rdDegree) return false;
    return true;
}

// Scrape all pages with auto-scroll
async function scrapeAllPages(settings) {
    console.log('Starting multi-page scraping...');

    let allLeads = [];
    let previousCount = 0;
    let noNewResultsCount = 0;
    const maxRetries = 3;

    while (allLeads.length < settings.maxResults && noNewResultsCount < maxRetries) {
        // Scrape current view
        const currentLeads = scrapeSinglePage(settings);

        // Merge new leads
        currentLeads.forEach(lead => {
            if (!allLeads.some(existing => existing.linkedin_url === lead.linkedin_url)) {
                allLeads.push(lead);
            }
        });

        // Check if we got new results
        if (allLeads.length === previousCount) {
            noNewResultsCount++;
        } else {
            noNewResultsCount = 0;
        }

        previousCount = allLeads.length;

        console.log(`Progress: ${allLeads.length} leads scraped`);

        // Scroll to load more
        window.scrollTo(0, document.body.scrollHeight);
        await sleep(2000 + Math.random() * 1000); // Random delay 2-3 seconds

        // Check if we've reached the end
        if (hasReachedEnd()) {
            console.log('Reached end of results');
            break;
        }
    }

    console.log(`Multi-page scraping complete: ${allLeads.length} total leads`);
    return allLeads;
}

// Check if reached end of results
function hasReachedEnd() {
    const endMessages = [
        'You\'ve viewed all results',
        'No more results',
        'That\'s all the results'
    ];

    const bodyText = document.body.textContent;
    return endMessages.some(msg => bodyText.includes(msg));
}

// Sleep utility
function sleep(ms) {
    return new Promise(resolve => setTimeout(resolve, ms));
}
```

### `scraper.js`
```javascript
// scraper.js - Advanced scraping utilities

class LinkedInScraper {
    constructor() {
        this.results = [];
        this.isScrap

ing = false;
    }

    // Extract detailed profile information
    extractDetailedProfile(element) {
        const profile = {
            name: this.extractName(element),
            title: this.extractTitle(element),
            company: this.extractCompany(element),
            location: this.extractLocation(element),
            connection_degree: this.extractConnectionDegree(element),
            linkedin_url: this.extractProfileUrl(element),
            avatar_url: this.extractAvatarUrl(element),
            mutual_connections: this.extractMutualConnections(element),
            scraped_at: new Date().toISOString()
        };

        return profile;
    }

    extractName(element) {
        const selectors = [
            '.entity-result__title-text span[aria-hidden="true"]',
            '.entity-result__title-line a span[aria-hidden="true"]',
            'span.entity-result__title-text'
        ];

        for (const selector of selectors) {
            const elem = element.querySelector(selector);
            if (elem) {
                return elem.textContent.trim();
            }
        }

        return '';
    }

    extractTitle(element) {
        const titleElem = element.querySelector('.entity-result__primary-subtitle');
        return titleElem ? titleElem.textContent.trim() : '';
    }

    extractCompany(element) {
        const secondaryElem = element.querySelector('.entity-result__secondary-subtitle');
        if (secondaryElem) {
            const text = secondaryElem.textContent.trim();
            const parts = text.split('·');
            return parts[0] ? parts[0].trim() : '';
        }
        return '';
    }

    extractLocation(element) {
        const secondaryElem = element.querySelector('.entity-result__secondary-subtitle');
        if (secondaryElem) {
            const text = secondaryElem.textContent.trim();
            const parts = text.split('·');
            return parts[1] ? parts[1].trim() : text;
        }
        return '';
    }

    extractConnectionDegree(element) {
        const text = element.textContent.toLowerCase();
        if (text.includes('1st degree') || text.includes('1st ')) return '1st';
        if (text.includes('2nd degree') || text.includes('2nd ')) return '2nd';
        if (text.includes('3rd degree') || text.includes('3rd+') || text.includes('3rd ')) return '3rd+';
        return 'Unknown';
    }

    extractProfileUrl(element) {
        const link = element.querySelector('a[href*="/in/"]');
        return link ? link.href.split('?')[0] : '';
    }

    extractAvatarUrl(element) {
        const img = element.querySelector('img.entity-result__image');
        return img ? img.src : '';
    }

    extractMutualConnections(element) {
        const mutualElem = element.querySelector('.entity-result__insights');
        if (mutualElem) {
            const match = mutualElem.textContent.match(/(\d+)\s+mutual/);
            return match ? parseInt(match[1]) : 0;
        }
        return 0;
    }
}

// Export for use in content.js
window.LinkedInScraper = LinkedInScraper;
```

---

## 6. Background Service Worker

### `background.js`
```javascript
// background.js - Service worker

console.log('LinkedIn Lead Scraper - Background Service Worker Started');

// Listen for extension installation
chrome.runtime.onInstalled.addListener(() => {
    console.log('Lagentry LinkedIn Lead Scraper installed!');

    // Initialize storage
    chrome.storage.local.get(['leads'], (result) => {
        if (!result.leads) {
            chrome.storage.local.set({ leads: [] });
        }
    });
});

// Listen for messages from content scripts
chrome.runtime.onMessage.addListener((request, sender, sendResponse) => {
    if (request.action === 'saveLeads') {
        saveLeadsToStorage(request.leads).then(() => {
            sendResponse({ success: true });
        });
        return true;
    }

    if (request.action === 'getLeads') {
        chrome.storage.local.get(['leads'], (result) => {
            sendResponse({ leads: result.leads || [] });
        });
        return true;
    }
});

// Save leads to storage
async function saveLeadsToStorage(newLeads) {
    const result = await chrome.storage.local.get(['leads']);
    const existingLeads = result.leads || [];

    // Merge and deduplicate
    const allLeads = [...existingLeads, ...newLeads];
    const uniqueLeads = Array.from(
        new Map(allLeads.map(lead => [lead.linkedin_url, lead])).values()
    );

    await chrome.storage.local.set({ leads: uniqueLeads });
    console.log(`Saved ${uniqueLeads.length} unique leads`);
}

// Periodic cleanup of old data (optional)
chrome.alarms.create('cleanupOldLeads', { periodInMinutes: 1440 }); // Daily

chrome.alarms.onAlarm.addListener((alarm) => {
    if (alarm.name === 'cleanupOldLeads') {
        cleanupOldLeads();
    }
});

async function cleanupOldLeads() {
    const result = await chrome.storage.local.get(['leads']);
    const leads = result.leads || [];

    // Remove leads older than 30 days
    const thirtyDaysAgo = new Date();
    thirtyDaysAgo.setDate(thirtyDaysAgo.getDate() - 30);

    const recentLeads = leads.filter(lead => {
        const scrapedDate = new Date(lead.scraped_at);
        return scrapedDate > thirtyDaysAgo;
    });

    await chrome.storage.local.set({ leads: recentLeads });
    console.log(`Cleanup complete: ${recentLeads.length} leads retained`);
}
```

---

## 7. Load and Test the Extension

### Step-by-Step Installation

1. **Open Chrome Extensions Page**
   - Navigate to `chrome://extensions/`
   - Or click: Menu → More Tools → Extensions

2. **Enable Developer Mode**
   - Toggle the "Developer mode" switch in the top-right corner

3. **Load Unpacked Extension**
   - Click "Load unpacked" button
   - Select your `lagentry-linkedin-extension` folder
   - Extension will appear in the list

4. **Pin the Extension**
   - Click the puzzle icon in Chrome toolbar
   - Find "Lagentry LinkedIn Lead Scraper"
   - Click the pin icon to keep it visible

5. **Test on LinkedIn**
   - Go to https://www.linkedin.com and login
   - Navigate to a People Search: https://www.linkedin.com/search/results/people/?keywords=CEO
   - Click the extension icon
   - Click "Scrape Current Page"

---

## 8. How Cookie Authentication Works

### Cookie Extraction
```javascript
// The extension automatically uses your LinkedIn session cookie (li_at)
// This happens through Chrome's cookie API

chrome.cookies.getAll({
    domain: '.linkedin.com',
    name: 'li_at'
}, (cookies) => {
    if (cookies.length > 0) {
        console.log('Authenticated!');
        // Cookie is automatically included in requests
    }
});
```

### Why This Works
1. **Session Persistence**: Chrome automatically includes cookies in requests to LinkedIn
2. **No Re-authentication**: Uses your existing logged-in session
3. **3rd Degree Access**: Your account's connection access applies to the extension

---

## 9. Data Export Features

### CSV Export Structure
```
Name,Title,Company,Location,Connection Degree,LinkedIn URL,Scraped At
John Doe,CEO,TechCorp,San Francisco,2nd,https://linkedin.com/in/johndoe,2025-11-03T10:30:00Z
Jane Smith,CTO,StartupX,New York,3rd+,https://linkedin.com/in/janesmith,2025-11-03T10:31:00Z
```

### Google Sheets Integration (Optional Enhancement)
Add this to `export.js`:

```javascript
async function exportToGoogleSheets() {
    // Use Google Sheets API
    const sheetsApiUrl = 'YOUR_GOOGLE_APPS_SCRIPT_URL';
    const leads = await getLeadsFromStorage();

    await fetch(sheetsApiUrl, {
        method: 'POST',
        body: JSON.stringify({ leads: leads })
    });
}
```

---

## 10. Advanced Features

### Auto-Pagination
The extension automatically scrolls and loads more results:
```javascript
// In content.js
async function scrapeAllPages(maxResults) {
    while (leads.length < maxResults) {
        scrollToBottom();
        await wait(2000);
        scrapeVisibleResults();
    }
}
```

### Rate Limiting (Avoid Detection)
```javascript
// Add random delays
function humanDelay() {
    return 2000 + Math.random() * 1000; // 2-3 seconds
}

await sleep(humanDelay());
```

### Data Validation
```javascript
function validateLead(lead) {
    return lead.name && lead.name.length > 2 &&
           lead.linkedin_url && lead.linkedin_url.includes('linkedin.com/in/');
}
```

---

## 11. Troubleshooting

### Common Issues

| Issue | Solution |
|-------|----------|
| "Not authenticated" error | Login to LinkedIn in Chrome first |
| No results scraped | Check if you're on a search results page |
| Extension not loading | Check console for errors (F12) |
| Slow scraping | Reduce max results or add more delay |

### Debugging
```javascript
// Enable debug mode in background.js
const DEBUG = true;

if (DEBUG) {
    console.log('Debug info:', data);
}
```

---

## 12. Best Practices

### Security
- ✅ Never share your `li_at` cookie publicly
- ✅ Only install on trusted computers
- ✅ Clear data periodically
- ✅ Don't scrape at high volume (risk of account suspension)

### Performance
- ✅ Limit to 50-100 leads per session
- ✅ Add 2-3 second delays between pages
- ✅ Don't run multiple scraping sessions simultaneously

### Compliance
- ⚠️ This is for **internal company use only**
- ⚠️ Respect LinkedIn's Terms of Service
- ⚠️ Don't sell or redistribute scraped data
- ⚠️ Use responsibly and ethically

---

## 13. Version Control

### Git Setup
```bash
cd lagentry-linkedin-extension
git init
git add .
git commit -m "Initial commit: LinkedIn lead scraper v1.0.0"

# Push to private repo
git remote add origin <YOUR_PRIVATE_REPO_URL>
git push -u origin main
```

### `.gitignore`
```
node_modules/
.DS_Store
*.log
test-data/
```

---

## 14. Future Enhancements

1. **Email Enrichment**: Integrate with Hunter.io API
2. **Phone Number Lookup**: Use Clearbit or similar services
3. **CRM Integration**: Direct upload to Salesforce/HubSpot
4. **AI-Powered Filtering**: Filter leads by criteria
5. **Scheduled Scraping**: Run scraping jobs at intervals
6. **Chrome Sync**: Sync data across devices

---

## 15. Support & Maintenance

### Updating the Extension
1. Make code changes
2. Increment version in `manifest.json`
3. Go to `chrome://extensions/`
4. Click the refresh icon on your extension

### Monitoring
- Check `chrome://extensions/` → Details → Inspect views → background page
- Monitor console logs for errors
- Track usage statistics in Chrome storage

---

## License
For internal company use only. Not for public distribution.

---

**Built for Lagentry** • Version 1.0.0 • Last Updated: November 2025
