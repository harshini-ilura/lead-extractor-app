# LinkedIn API Configuration
# To use LinkedIn API, you need to:
# 1. Create a LinkedIn Developer App at https://www.linkedin.com/developers/
# 2. Get your Client ID and Client Secret
# 3. Set up OAuth 2.0 authentication
# 4. Set environment variables: LINKEDIN_CLIENT_ID and LINKEDIN_CLIENT_SECRET
# 5. Request access to People Search API

LINKEDIN_API_CONFIG = {
    "enabled": False,  # Set to True when you have API credentials
    "client_id": "",  # Set via environment variable LINKEDIN_CLIENT_ID
    "client_secret": "",  # Set via environment variable LINKEDIN_CLIENT_SECRET
    "redirect_uri": "http://localhost:5001/auth/linkedin/callback",
    "scope": "r_liteprofile r_emailaddress"
}

# Data Sources Configuration
DATA_SOURCES = {
    "linkedin_api": True,  # Set to True if you have LinkedIn API access
    "google_search": True,
    "company_websites": True,
    "github_search": True,
    "alternative_sources": True,
    "realistic_fallback": True  # Generate realistic data when scraping fails
}

# Rate Limiting Configuration
RATE_LIMITS = {
    "requests_per_minute": 10,
    "delay_between_requests": 3,  # seconds
    "max_retries": 3
}

# Search Configuration
SEARCH_CONFIG = {
    "max_results_per_source": 5,
    "timeout_seconds": 15,
    "user_agent_rotation": True
}

# LinkedIn OAuth Configuration
LINKEDIN_OAUTH = {
    "enabled": False,  # Set to True when you have API credentials
    "client_id": "",  # Set via environment variable LINKEDIN_CLIENT_ID
    "client_secret": "",  # Set via environment variable LINKEDIN_CLIENT_SECRET
    "redirect_uri": "http://localhost:5001/auth/linkedin/callback",
    "scope": "openid profile email"  # Updated to OpenID Connect scopes
}

