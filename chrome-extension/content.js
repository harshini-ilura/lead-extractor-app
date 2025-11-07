// content.js - Injected into LinkedIn pages

console.log('🎯 LinkedIn Lead Scraper - Content Script Loaded');

// Listen for messages from popup
chrome.runtime.onMessage.addListener((request, sender, sendResponse) => {
    console.log('Received message:', request.action);

    if (request.action === 'ping') {
        sendResponse({ status: 'ready' });
        return true;
    }

    if (request.action === 'scrapePage') {
        const leads = scrapeSinglePage(request.settings);
        sendResponse({ leads: leads });
        return true;
    }

    if (request.action === 'scrapeAll') {
        scrapeAllPages(request.settings).then(leads => {
            sendResponse({ leads: leads });
        });
        return true; // Keep channel open for async response
    }

    if (request.action === 'enrichWithContactInfo') {
        enrichLeadsWithContactInfo(request.leads, request.maxProfiles).then(enrichedLeads => {
            sendResponse({ leads: enrichedLeads });
        }).catch(error => {
            console.error('Error enriching leads:', error);
            sendResponse({ error: error.message });
        });
        return true; // Keep channel open for async response
    }
});

// Scrape current page
function scrapeSinglePage(settings) {
    console.log('📊 Scraping single page with settings:', settings);

    const leads = [];

    // Try multiple selectors for different LinkedIn layouts
    const selectors = [
        'li.reusable-search__result-container',
        '.entity-result__item',
        'div.entity-result',
        'li[class*="search-result"]',
        'ul.reusable-search__entity-result-list > li',
        '.scaffold-layout__list-container li'
    ];

    let resultContainers = null;
    let usedSelector = '';

    // Try each selector until we find results
    for (const selector of selectors) {
        const elements = document.querySelectorAll(selector);
        console.log(`Trying selector "${selector}": found ${elements.length} elements`);
        if (elements.length > 0) {
            resultContainers = elements;
            usedSelector = selector;
            break;
        }
    }

    if (!resultContainers || resultContainers.length === 0) {
        console.error('❌ No result containers found with any selector!');
        console.log('🔍 Page URL:', window.location.href);
        console.log('🔍 Trying to find any <li> elements in the page...');
        const allLis = document.querySelectorAll('li');
        console.log(`Found ${allLis.length} total <li> elements on page`);

        // Look for <li> elements that might contain profile data
        const possibleContainers = Array.from(allLis).filter(li => {
            const text = li.textContent.toLowerCase();
            return li.querySelector('a[href*="/in/"]') && text.length > 50;
        });
        console.log(`Found ${possibleContainers.length} <li> elements with LinkedIn profile links`);

        if (possibleContainers.length > 0) {
            resultContainers = possibleContainers;
            usedSelector = 'fallback (li with /in/ links)';
            console.log('✅ Using fallback selector');
        } else {
            return leads;
        }
    }

    console.log(`✅ Found ${resultContainers.length} result containers using: ${usedSelector}`);

    resultContainers.forEach((container, index) => {
        try {
            const lead = extractLeadFromElement(container);

            if (lead && shouldIncludeLead(lead, settings)) {
                leads.push(lead);
                console.log(`✓ Lead ${index + 1}:`, lead.name, '-', lead.connection_degree);
            } else if (!lead) {
                console.log(`⚠️ Lead ${index + 1}: Could not extract data from container`);
            }
        } catch (error) {
            console.error(`Error extracting lead ${index + 1}:`, error);
        }
    });

    console.log(`✅ Total leads extracted: ${leads.length}`);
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
        const href = linkElement.href;
        lead.linkedin_url = href.split('?')[0]; // Remove query parameters
    }

    // Extract name - try multiple selectors
    const nameSelectors = [
        'span[aria-hidden="true"]', // The structure you showed: <span aria-hidden="true">Usman Qureshi</span>
        '.entity-result__title-text span[aria-hidden="true"]',
        'span.entity-result__title-text',
        '.app-aware-link span[aria-hidden="true"]',
        'a.app-aware-link',
        'span[dir="ltr"] span[aria-hidden="true"]', // Specific to your HTML structure
        'a[href*="/in/"] span[aria-hidden="true"]'
    ];

    for (const selector of nameSelectors) {
        const nameElement = element.querySelector(selector);
        if (nameElement) {
            let nameText = nameElement.textContent.trim();
            // Remove "View profile" text and other noise
            nameText = nameText
                .replace(/View\s+.*?profile/gi, '')
                .replace(/<!---->/g, '')
                .trim();
            if (nameText && nameText.length > 2 && !nameText.includes('•')) {
                lead.name = nameText;
                console.log(`   Found name: "${nameText}" using selector: ${selector}`);
                break;
            }
        }
    }

    if (!lead.name) {
        console.log('   ⚠️ Could not find name in this container');
    }

    // Extract title/headline - try multiple selectors
    const titleSelectors = [
        '.entity-result__primary-subtitle',
        '.entity-result__summary',
        'div[class*="primary-subtitle"]',
        'div[class*="headline"]',
        '.artdeco-entity-lockup__subtitle'
    ];

    for (const selector of titleSelectors) {
        const titleElement = element.querySelector(selector);
        if (titleElement) {
            const titleText = titleElement.textContent.trim();
            if (titleText && titleText.length > 2) {
                lead.title = titleText;
                console.log(`   Found title: "${titleText}"`);
                break;
            }
        }
    }

    if (!lead.title) {
        console.log('   ⚠️ Could not find title/headline');
    }

    // Extract location and company - try multiple selectors
    const secondarySelectors = [
        '.entity-result__secondary-subtitle',
        'div[class*="secondary-subtitle"]',
        '.artdeco-entity-lockup__caption',
        'div[class*="metadata"]'
    ];

    for (const selector of secondarySelectors) {
        const secondaryElement = element.querySelector(selector);
        if (secondaryElement) {
            const text = secondaryElement.textContent.trim();
            if (text && text.length > 2) {
                // LinkedIn separates with · or • or line breaks
                const parts = text.split(/[·•\n]/).map(p => p.trim()).filter(p => p.length > 0);

                console.log(`   Found ${parts.length} parts in secondary text:`, parts);

                if (parts.length >= 2) {
                    // Usually: Company · Location or Location · Something
                    // Try to detect which is which
                    for (let i = 0; i < parts.length; i++) {
                        const part = parts[i];
                        // Location typically has country names, cities, states
                        if (part.match(/\b(United|States|UAE|Dubai|India|UK|Canada|Australia|City|Area)\b/i)) {
                            lead.location = part;
                        } else if (!lead.company && part.length > 2) {
                            lead.company = part;
                        }
                    }

                    // Fallback: first is company, second is location
                    if (!lead.company && parts[0]) lead.company = parts[0];
                    if (!lead.location && parts[1]) lead.location = parts[1];
                } else if (parts.length === 1) {
                    // Only one part - could be company or location
                    if (parts[0].match(/\b(United|States|UAE|Dubai|India|UK|Canada|Australia|City|Area)\b/i)) {
                        lead.location = parts[0];
                    } else {
                        lead.company = parts[0];
                    }
                }

                break;
            }
        }
    }

    if (!lead.company) {
        console.log('   ⚠️ Could not find company');
    }
    if (!lead.location) {
        console.log('   ⚠️ Could not find location');
    }

    // Detect connection degree
    const elementText = element.textContent.toLowerCase();
    if (elementText.includes('1st degree') || elementText.includes('1st ')) {
        lead.connection_degree = '1st';
    } else if (elementText.includes('2nd degree') || elementText.includes('2nd ')) {
        lead.connection_degree = '2nd';
    } else if (elementText.includes('3rd degree') || elementText.includes('3rd+') || elementText.includes('3rd ')) {
        lead.connection_degree = '3rd+';
    }

    // Only return if we have at least name or URL
    return (lead.name || lead.linkedin_url) ? lead : null;
}

// Check if lead should be included based on settings
function shouldIncludeLead(lead, settings) {
    if (lead.connection_degree === '1st' && !settings.include1stDegree) return false;
    if (lead.connection_degree === '2nd' && !settings.include2ndDegree) return false;
    if ((lead.connection_degree === '3rd+' || lead.connection_degree === '3rd') && !settings.include3rdDegree) return false;
    return true;
}

// Scrape all pages with auto-scroll
async function scrapeAllPages(settings) {
    console.log('🚀 Starting multi-page scraping...');

    let allLeads = [];
    let previousCount = 0;
    let noNewResultsCount = 0;
    const maxRetries = 3;
    const maxResults = settings.maxResults || 50;

    while (allLeads.length < maxResults && noNewResultsCount < maxRetries) {
        // Scrape current view
        const currentLeads = scrapeSinglePage(settings);

        // Merge new leads (deduplicate by URL)
        currentLeads.forEach(lead => {
            if (!allLeads.some(existing => existing.linkedin_url === lead.linkedin_url)) {
                allLeads.push(lead);
            }
        });

        // Check if we got new results
        if (allLeads.length === previousCount) {
            noNewResultsCount++;
            console.log(`⚠️ No new results (attempt ${noNewResultsCount}/${maxRetries})`);
        } else {
            noNewResultsCount = 0;
        }

        previousCount = allLeads.length;
        console.log(`📈 Progress: ${allLeads.length} leads scraped`);

        // Scroll to load more
        window.scrollTo(0, document.body.scrollHeight);
        await sleep(2000 + Math.random() * 1000); // Random delay 2-3 seconds

        // Check if we've reached the end
        if (hasReachedEnd()) {
            console.log('🏁 Reached end of results');
            break;
        }
    }

    console.log(`✅ Multi-page scraping complete: ${allLeads.length} total leads`);
    return allLeads.slice(0, maxResults); // Return only up to maxResults
}

// Check if reached end of results
function hasReachedEnd() {
    const endMessages = [
        'You\'ve viewed all results',
        'No more results',
        'That\'s all the results',
        'End of results'
    ];

    const bodyText = document.body.textContent;
    return endMessages.some(msg => bodyText.includes(msg));
}

// Sleep utility
function sleep(ms) {
    return new Promise(resolve => setTimeout(resolve, ms));
}

// Enrich leads with contact info by visiting each profile
async function enrichLeadsWithContactInfo(leads, maxProfiles = 10) {
    console.log(`🔍 Starting deep scrape for ${Math.min(leads.length, maxProfiles)} profiles...`);
    console.log('⚠️ This will take 10-20 seconds per profile!');

    const enrichedLeads = [];
    const leadsToProcess = leads.slice(0, maxProfiles);
    const originalUrl = window.location.href;

    for (let i = 0; i < leadsToProcess.length; i++) {
        const lead = { ...leadsToProcess[i] };
        console.log(`\n[${ i + 1}/${leadsToProcess.length}] Processing: ${lead.name}`);

        try {
            // Navigate to profile
            console.log(`   → Opening profile: ${lead.linkedin_url}`);
            window.location.href = lead.linkedin_url;

            // Wait for page to load
            await sleep(3000 + Math.random() * 2000); // 3-5 seconds

            // Find and click "Contact info" button
            const contactButtons = [
                'a[href="#"]',
                'button[aria-label*="contact"]',
                'a[data-control-name="contact_see_more"]',
                'section.pv-contact-info'
            ];

            let clicked = false;
            for (const selector of contactButtons) {
                const buttons = document.querySelectorAll(selector);
                for (const button of buttons) {
                    const text = button.textContent.toLowerCase();
                    if (text.includes('contact') || text.includes('info')) {
                        console.log('   → Clicking "Contact info" button...');
                        button.click();
                        clicked = true;
                        await sleep(2000); // Wait for modal
                        break;
                    }
                }
                if (clicked) break;
            }

            // Extract contact info from modal or page
            const contactInfo = extractContactInfo();
            if (contactInfo.email) {
                lead.email = contactInfo.email;
                console.log(`   ✅ Found email: ${contactInfo.email}`);
            }
            if (contactInfo.phone) {
                lead.phone = contactInfo.phone;
                console.log(`   ✅ Found phone: ${contactInfo.phone}`);
            }
            if (!contactInfo.email && !contactInfo.phone) {
                console.log('   ⚠️ No contact info visible on this profile');
            }

        } catch (error) {
            console.error(`   ❌ Error processing ${lead.name}:`, error);
        }

        enrichedLeads.push(lead);

        // Add delay between profiles to avoid detection
        if (i < leadsToProcess.length - 1) {
            const delay = 5000 + Math.random() * 5000; // 5-10 seconds
            console.log(`   ⏳ Waiting ${Math.round(delay/1000)}s before next profile...`);
            await sleep(delay);
        }
    }

    // Return to original page
    console.log(`\n✅ Deep scrape complete! Returning to search results...`);
    window.location.href = originalUrl;
    await sleep(2000);

    return enrichedLeads;
}

// Extract contact info from current page
function extractContactInfo() {
    const info = {
        email: null,
        phone: null
    };

    // Look for email addresses
    const emailSelectors = [
        'a[href^="mailto:"]',
        'section.pv-contact-info a[href^="mailto:"]',
        '.pv-contact-info__contact-type.ci-email a'
    ];

    for (const selector of emailSelectors) {
        const elements = document.querySelectorAll(selector);
        for (const el of elements) {
            const href = el.getAttribute('href');
            if (href && href.startsWith('mailto:')) {
                info.email = href.replace('mailto:', '').trim();
                break;
            }
        }
        if (info.email) break;
    }

    // If no mailto link, look for email patterns in text
    if (!info.email) {
        const bodyText = document.body.innerText;
        const emailRegex = /\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b/g;
        const matches = bodyText.match(emailRegex);
        if (matches && matches.length > 0) {
            // Filter out common false positives
            const validEmails = matches.filter(email =>
                !email.includes('linkedin.com') &&
                !email.includes('example.com') &&
                !email.includes('test.com')
            );
            if (validEmails.length > 0) {
                info.email = validEmails[0];
            }
        }
    }

    // Look for phone numbers
    const phoneSelectors = [
        'section.pv-contact-info span.t-black--light',
        '.pv-contact-info__contact-type.ci-phone span',
        'a[href^="tel:"]'
    ];

    for (const selector of phoneSelectors) {
        const elements = document.querySelectorAll(selector);
        for (const el of elements) {
            const text = el.textContent.trim();
            // Match phone number patterns
            if (text.match(/[\d\s\-\+\(\)]{10,}/)) {
                info.phone = text;
                break;
            }
        }
        if (info.phone) break;
    }

    return info;
}

console.log('✅ Content script ready');
