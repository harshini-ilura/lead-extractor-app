// background.js - Service worker

console.log('🚀 LinkedIn Lead Scraper - Background Service Worker Started');

// Listen for extension installation
chrome.runtime.onInstalled.addListener(() => {
    console.log('✅ LinkedIn Lead Scraper installed!');

    // Initialize storage
    chrome.storage.local.get(['leads'], (result) => {
        if (!result.leads) {
            chrome.storage.local.set({ leads: [] });
            console.log('📦 Storage initialized');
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
    console.log(`💾 Saved ${uniqueLeads.length} unique leads`);
}

console.log('✅ Background worker ready');
