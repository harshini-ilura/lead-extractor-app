# Lead Extractor App

A web application similar to PhantomBuster that extracts professional contact information (emails and phone numbers) based on job titles and locations. The app searches multiple sources including LinkedIn, Google, and company websites to find relevant leads.

## Features

- **Multi-Source Search**: Searches LinkedIn, Google, and company websites
- **Contact Extraction**: Automatically extracts email addresses and phone numbers
- **Modern UI**: Beautiful, responsive web interface built with Bootstrap
- **Export Functionality**: Export results to CSV format
- **Real-time Statistics**: Shows total leads, emails, and phone numbers found
- **Rate Limiting**: Respectful scraping with delays between requests

## Installation

1. **Clone or download the project**:
   ```bash
   cd lead-extractor-app
   ```

2. **Install Python dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

3. **Run the application**:
   ```bash
   python app.py
   ```

4. **Open your browser** and navigate to:
   ```
   http://localhost:5001
   ```

## Usage

1. **Enter Search Criteria**:
   - Job Title: e.g., "Software Engineer", "Marketing Manager", "Sales Director"
   - Location: e.g., "San Francisco", "New York", "Remote", "London"
   - Max Results: Choose how many leads to find (15, 30, 50, or 100)

2. **Click "Extract Leads"** to start the search process

3. **View Results**:
   - See statistics about found leads
   - Browse individual lead cards with contact information
   - Export results to CSV for further use

## API Endpoints

### POST /api/extract-leads
Extract leads based on job title and location.

**Request Body**:
```json
{
    "job_title": "Software Engineer",
    "location": "San Francisco",
    "max_results": 15
}
```

**Response**:
```json
{
    "success": true,
    "leads": [
        {
            "name": "John Smith",
            "title": "Software Engineer",
            "location": "San Francisco",
            "company": "Tech Corp",
            "email": "john.smith@techcorp.com",
            "phone": "+1-555-0123",
            "linkedin_url": "https://linkedin.com/in/johnsmith",
            "source": "LinkedIn"
        }
    ],
    "total_found": 1,
    "search_params": {
        "job_title": "Software Engineer",
        "location": "San Francisco",
        "max_results": 15
    }
}
```

### POST /api/export-csv
Export leads to CSV format.

**Request Body**:
```json
{
    "leads": [/* array of lead objects */]
}
```

**Response**:
```json
{
    "success": true,
    "csv_content": "name,title,location,company,email,phone,linkedin_url,source\n...",
    "filename": "leads_20231201_143022.csv"
}
```

## Technical Details

### Lead Extraction Sources

1. **LinkedIn Simulation**: Currently uses simulated data. In production, would require LinkedIn API access or proper scraping techniques.

2. **Google Search**: Searches Google for professional profiles and extracts contact information from search results.

3. **Company Websites**: Searches company directories and about pages for contact information.

### Contact Extraction

- **Email Pattern**: Uses regex to find valid email addresses
- **Phone Pattern**: Supports multiple phone number formats including international formats
- **Deduplication**: Removes duplicate contacts based on email addresses

### Security & Rate Limiting

- Respectful delays between requests (1-3 seconds)
- User-Agent rotation for web requests
- Error handling for failed requests
- Input validation and sanitization

## Production Considerations

### For Production Use

1. **LinkedIn API**: Integrate with LinkedIn's official API for better results
2. **Google Search API**: Use Google Custom Search API instead of scraping
3. **Database**: Add database storage for lead management
4. **Authentication**: Implement user authentication and API keys
5. **Rate Limiting**: Add proper rate limiting middleware
6. **Proxy Support**: Add proxy rotation for large-scale scraping
7. **Monitoring**: Add logging and monitoring for production use

### Legal Considerations

- Ensure compliance with website terms of service
- Respect robots.txt files
- Implement proper rate limiting
- Consider data privacy regulations (GDPR, CCPA)
- Obtain proper permissions for data collection

## File Structure

```
lead-extractor-app/
├── app.py                 # Main Flask application
├── requirements.txt       # Python dependencies
├── README.md             # This file
└── templates/
    └── index.html        # Frontend HTML template
```

## Dependencies

- **Flask**: Web framework
- **Flask-CORS**: Cross-origin resource sharing
- **requests**: HTTP library for web scraping
- **beautifulsoup4**: HTML parsing
- **lxml**: XML/HTML parser
- **python-dotenv**: Environment variable management
- **gunicorn**: WSGI server for production

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests if applicable
5. Submit a pull request

## License

This project is for educational purposes. Please ensure compliance with all applicable laws and website terms of service when using for commercial purposes.

## Disclaimer

This tool is for educational and legitimate business purposes only. Users are responsible for ensuring compliance with all applicable laws, regulations, and website terms of service. The developers are not responsible for any misuse of this tool.
