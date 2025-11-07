// popup.js - Main popup logic

console.log('Popup loaded');

// Initialize popup
document.addEventListener('DOMContentLoaded', async () => {
    console.log('DOM loaded, initializing...');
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
        const deepScrapeBtn = document.getElementById('deepScrapeBtn');

        if (cookies && cookies.length > 0) {
            statusDot.style.background = '#28a745';
            statusText.textContent = '✅ Authenticated with LinkedIn';
            scrapeBtn.disabled = false;
            scrapeAllBtn.disabled = false;
            deepScrapeBtn.disabled = false;
            console.log('Cookie found, authentication OK');
        } else {
            statusDot.style.background = '#dc3545';
            statusDot.classList.add('error');
            statusText.textContent = '❌ Not authenticated. Please login to LinkedIn.';
            scrapeBtn.disabled = true;
            scrapeAllBtn.disabled = true;
            deepScrapeBtn.disabled = true;
            console.log('No cookie found');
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
    document.getElementById('deepScrapeBtn').addEventListener('click', toggleDeepScrape);
    document.getElementById('exportCsvBtn').addEventListener('click', exportToCSV);
    document.getElementById('clearDataBtn').addEventListener('click', clearData);
}

// Toggle deep scrape settings
function toggleDeepScrape() {
    const settingsDiv = document.getElementById('deepScrapeSettings');
    if (settingsDiv.style.display === 'none') {
        settingsDiv.style.display = 'block';
        // Add a "Start Deep Scrape" button if not exists
        if (!document.getElementById('startDeepScrapeBtn')) {
            const startBtn = document.createElement('button');
            startBtn.id = 'startDeepScrapeBtn';
            startBtn.className = 'btn btn-danger';
            startBtn.textContent = '▶️ Start Deep Scrape';
            startBtn.style.marginTop = '10px';
            startBtn.addEventListener('click', startDeepScrape);
            settingsDiv.appendChild(startBtn);
        }
    } else {
        settingsDiv.style.display = 'none';
    }
}

// Start deep scrape with contact info
async function startDeepScrape() {
    const maxProfiles = parseInt(document.getElementById('maxProfilesToVisit').value);
    const result = await chrome.storage.local.get(['leads']);
    const existingLeads = result.leads || [];

    if (existingLeads.length === 0) {
        alert('No leads to enrich! Scrape some leads first.');
        return;
    }

    const confirmed = confirm(
        `⚠️ IMPORTANT WARNING:\n\n` +
        `This will visit ${Math.min(existingLeads.length, maxProfiles)} profiles individually.\n` +
        `Expected time: ${Math.round(Math.min(existingLeads.length, maxProfiles) * 15 / 60)} minutes\n\n` +
        `Risks:\n` +
        `- LinkedIn may rate-limit or temporarily restrict your account\n` +
        `- You cannot use LinkedIn while this runs\n` +
        `- Your browser tab will navigate automatically\n\n` +
        `Continue?`
    );

    if (!confirmed) return;

    const progressCard = document.getElementById('progress');
    const progressText = document.getElementById('progressText');

    progressCard.style.display = 'block';
    progressText.textContent = `🔍 Deep scraping ${Math.min(existingLeads.length, maxProfiles)} profiles... (Check LinkedIn tab console for progress)`;

    try {
        const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });

        chrome.tabs.sendMessage(tab.id, {
            action: 'enrichWithContactInfo',
            leads: existingLeads,
            maxProfiles: maxProfiles
        }, async (response) => {
            if (chrome.runtime.lastError) {
                console.error('Runtime error:', chrome.runtime.lastError);
                progressText.textContent = '❌ Error: ' + chrome.runtime.lastError.message;
                return;
            }

            if (response && response.leads) {
                await chrome.storage.local.set({ leads: response.leads });
                await loadStats();
                progressText.textContent = `✅ Deep scrape complete! ${response.leads.length} leads enriched.`;

                setTimeout(() => {
                    progressCard.style.display = 'none';
                }, 3000);
            } else if (response && response.error) {
                progressText.textContent = `❌ Error: ${response.error}`;
            }
        });
    } catch (error) {
        console.error('Deep scrape error:', error);
        progressText.textContent = '❌ Error during deep scrape';
    }
}

// Ensure content script is loaded
async function ensureContentScriptLoaded(tabId) {
    try {
        // Try to ping the content script
        return new Promise((resolve) => {
            chrome.tabs.sendMessage(tabId, { action: 'ping' }, (response) => {
                if (chrome.runtime.lastError) {
                    // Content script not loaded, inject it manually
                    console.log('Content script not found, injecting...');
                    chrome.scripting.executeScript({
                        target: { tabId: tabId },
                        files: ['content.js']
                    }).then(() => {
                        console.log('✅ Content script injected');
                        resolve(true);
                    }).catch(err => {
                        console.error('Failed to inject content script:', err);
                        resolve(false);
                    });
                } else {
                    console.log('✅ Content script already loaded');
                    resolve(true);
                }
            });
        });
    } catch (error) {
        console.error('Error checking content script:', error);
        return false;
    }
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
            alert('Please navigate to a LinkedIn People Search page first!\n\nExample: https://www.linkedin.com/search/results/people/?keywords=CEO');
            progressCard.style.display = 'none';
            return;
        }

        // Ensure content script is loaded
        const isReady = await ensureContentScriptLoaded(tab.id);
        if (!isReady) {
            progressText.textContent = '❌ Failed to load scraper. Try refreshing the page!';
            setTimeout(() => {
                progressCard.style.display = 'none';
            }, 3000);
            return;
        }

        const settings = getSettings();
        console.log('Sending scrape message with settings:', settings);

        // Send message to content script
        chrome.tabs.sendMessage(tab.id, {
            action: 'scrapePage',
            settings: settings
        }, async (response) => {
            if (chrome.runtime.lastError) {
                console.error('Runtime error:', chrome.runtime.lastError);
                progressText.textContent = '❌ Error: Please refresh the LinkedIn page and try again!';
                setTimeout(() => {
                    progressCard.style.display = 'none';
                }, 3000);
                return;
            }

            if (response && response.leads) {
                console.log('Received leads:', response.leads);
                await saveLeads(response.leads);
                await loadStats();
                progressText.textContent = `✅ Scraped ${response.leads.length} leads!`;

                setTimeout(() => {
                    progressCard.style.display = 'none';
                }, 2000);
            } else {
                progressText.textContent = '❌ No leads found';
                setTimeout(() => {
                    progressCard.style.display = 'none';
                }, 2000);
            }
        });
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

        if (!tab.url.includes('linkedin.com/search/results/people')) {
            alert('Please navigate to a LinkedIn People Search page first!');
            progressCard.style.display = 'none';
            return;
        }

        // Ensure content script is loaded
        const isReady = await ensureContentScriptLoaded(tab.id);
        if (!isReady) {
            progressText.textContent = '❌ Failed to load scraper. Try refreshing the page!';
            setTimeout(() => {
                progressCard.style.display = 'none';
            }, 3000);
            return;
        }

        const settings = getSettings();
        settings.maxResults = maxResults;

        chrome.tabs.sendMessage(tab.id, {
            action: 'scrapeAll',
            settings: settings
        }, async (response) => {
            if (chrome.runtime.lastError) {
                console.error('Runtime error:', chrome.runtime.lastError);
                progressText.textContent = '❌ Error: Please refresh the LinkedIn page and try again!';
                setTimeout(() => {
                    progressCard.style.display = 'none';
                }, 3000);
                return;
            }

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
        });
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
    console.log('Saved leads:', uniqueLeads.length);
}

// Load and display stats
async function loadStats() {
    const result = await chrome.storage.local.get(['leads']);
    const leads = result.leads || [];

    const stats = {
        total: leads.length,
        first: leads.filter(l => l.connection_degree === '1st').length,
        second: leads.filter(l => l.connection_degree === '2nd').length,
        third: leads.filter(l => l.connection_degree === '3rd+' || l.connection_degree === '3rd').length
    };

    document.getElementById('totalLeads').textContent = stats.total;
    document.getElementById('leads1st').textContent = stats.first;
    document.getElementById('leads2nd').textContent = stats.second;
    document.getElementById('leads3rd').textContent = stats.third;

    const statsCard = document.getElementById('stats');
    if (stats.total > 0) {
        statsCard.style.display = 'block';
        document.getElementById('exportCsvBtn').disabled = false;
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
    const headers = ['Name', 'Title', 'Company', 'Location', 'Email', 'Phone', 'Connection Degree', 'LinkedIn URL', 'Scraped At'];
    const rows = leads.map(lead => [
        lead.name || '',
        lead.title || '',
        lead.company || '',
        lead.location || '',
        lead.email || '',
        lead.phone || '',
        lead.connection_degree || '',
        lead.linkedin_url || '',
        lead.scraped_at || ''
    ]);

    let csv = headers.join(',') + '\n';
    rows.forEach(row => {
        csv += row.map(field => `"${field.replace(/"/g, '""')}"`).join(',') + '\n';
    });

    // Download CSV
    const blob = new Blob([csv], { type: 'text/csv;charset=utf-8;' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `linkedin_leads_${new Date().toISOString().split('T')[0]}.csv`;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    URL.revokeObjectURL(url);

    alert(`Exported ${leads.length} leads to CSV!`);
}

// Clear all data
async function clearData() {
    if (confirm('Are you sure you want to clear all scraped leads?')) {
        await chrome.storage.local.remove(['leads']);
        await loadStats();
        alert('All data cleared!');
    }
}
