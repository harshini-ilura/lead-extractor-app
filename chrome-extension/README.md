# LinkedIn Lead Scraper Chrome Extension

## Quick Start Guide

### Installation (5 minutes)

1. **Open Chrome Extensions**
   - Go to `chrome://extensions/`
   - Enable "Developer mode" (toggle in top-right)

2. **Load Extension**
   - Click "Load unpacked"
   - Select this folder (`chrome-extension`)
   - Extension will appear in your toolbar

3. **Test It**
   - Go to LinkedIn and login
   - Search for people: https://www.linkedin.com/search/results/people/?keywords=CEO
   - Click the extension icon
   - Click "Scrape Current Page"

### Features

✅ **Cookie-Based Auth** - Uses your existing LinkedIn session
✅ **3rd Degree Connections** - Scrapes all connection degrees
✅ **Auto-Scroll** - Automatically loads and scrapes multiple pages
✅ **CSV Export** - Download leads as CSV file
✅ **Filter by Degree** - Choose which connection degrees to include
✅ **Deduplication** - Automatically removes duplicate profiles

### Usage

1. **Navigate to LinkedIn People Search**
   ```
   https://www.linkedin.com/search/results/people/?keywords=YOUR_SEARCH
   ```

2. **Click Extension Icon**
   - Check authentication status
   - Configure settings (max results, connection degrees)
   - Click "Scrape Current Page" or "Scrape All Pages"

3. **Export Data**
   - Click "Export to CSV"
   - File downloads automatically
   - Open in Excel or Google Sheets

### What Gets Scraped

For each lead:
- Name
- Job Title
- Company
- Location
- Connection Degree (1st, 2nd, 3rd+)
- LinkedIn Profile URL
- Timestamp

### Settings

- **Max Results**: 10-1000 leads per session
- **1st Degree**: Your direct connections
- **2nd Degree**: Friends of friends
- **3rd Degree**: Extended network

### Troubleshooting

**"Not authenticated" error**
→ Login to LinkedIn in Chrome first

**No results found**
→ Make sure you're on a search results page

**Extension not loading**
→ Check console (F12) for errors

**Slow scraping**
→ Normal! Adds 2-3 second delays to avoid detection

### Best Practices

⚠️ **Rate Limiting**: Don't scrape 1000s of leads in one session
⚠️ **Delays**: Extension adds random delays (2-3 seconds)
⚠️ **LinkedIn TOS**: For internal use only, don't abuse
⚠️ **Data Privacy**: Handle scraped data responsibly

### File Structure

```
chrome-extension/
├── manifest.json       # Extension configuration
├── popup.html          # UI interface
├── popup.js            # UI logic
├── content.js          # LinkedIn page scraper
├── background.js       # Background worker
├── styles.css          # Styling
└── README.md           # This file
```

### Version

**v1.0.0** - Initial Release

### Support

For issues or questions, check the console logs:
1. Right-click extension icon → Inspect popup
2. Check Console tab for errors

---

**For internal company use only** • Built with ❤️
