from flask import Flask, request, jsonify, render_template, session, redirect, url_for
from flask_cors import CORS
import requests
from bs4 import BeautifulSoup
import re
import json
import time
import random
from urllib.parse import urlencode, quote, urljoin, urlparse
import csv
import io
from datetime import datetime, timedelta
import urllib3
from fake_useragent import UserAgent
import logging
from linkedin_scraper import LinkedInScraper

# Disable SSL warnings
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = Flask(__name__)
CORS(app)
app.secret_key = 'your-secret-key-change-this'  # Change this in production
app.permanent_session_lifetime = timedelta(days=30)

def _load_linkedin_oauth_config():
    """Load LinkedIn OAuth config from config.py with environment variable fallbacks.
    Returns a tuple: (config_dict, error_message_or_none)
    """
    cfg = {
        'enabled': False,
        'client_id': '',
        'client_secret': '',
        'redirect_uri': '',
        'scope': 'r_liteprofile r_emailaddress'
    }
    try:
        from config import LINKEDIN_OAUTH  # type: ignore
        cfg.update({
            'enabled': LINKEDIN_OAUTH.get('enabled', False),
            'client_id': LINKEDIN_OAUTH.get('client_id', ''),
            'client_secret': LINKEDIN_OAUTH.get('client_secret', ''),
            'redirect_uri': LINKEDIN_OAUTH.get('redirect_uri', ''),
            'scope': LINKEDIN_OAUTH.get('scope', 'r_liteprofile r_emailaddress'),
        })
    except Exception as e:
        logger.warning(f"config.py not available or malformed: {e}")

    # Env var overrides (optional)
    import os
    cfg['client_id'] = os.getenv('LINKEDIN_CLIENT_ID', cfg['client_id'])
    cfg['client_secret'] = os.getenv('LINKEDIN_CLIENT_SECRET', cfg['client_secret'])
    cfg['redirect_uri'] = os.getenv('LINKEDIN_REDIRECT_URI', cfg['redirect_uri'])
    if os.getenv('LINKEDIN_ENABLED') is not None:
        cfg['enabled'] = os.getenv('LINKEDIN_ENABLED', 'false').lower() in ['1', 'true', 'yes']

    # Validate
    if not cfg['enabled']:
        return cfg, 'LinkedIn OAuth is disabled (enabled=False).'
    if not cfg['client_id']:
        return cfg, 'Missing client_id.'
    if not cfg['client_secret']:
        return cfg, 'Missing client_secret.'
    if not cfg['redirect_uri']:
        return cfg, 'Missing redirect_uri.'
    return cfg, None

class LeadExtractor:
    def __init__(self):
        self.session = requests.Session()
        self.ua = UserAgent()
        
        # Enhanced headers for better anti-detection
        self.session.headers.update({
            'User-Agent': self.ua.random,
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,image/apng,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.9',
            'Accept-Encoding': 'gzip, deflate, br',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1',
            'Sec-Fetch-Dest': 'document',
            'Sec-Fetch-Mode': 'navigate',
            'Sec-Fetch-Site': 'none',
            'Cache-Control': 'max-age=0',
            'DNT': '1',
            'Sec-GPC': '1'
        })
        self.session.verify = False
        
        # Add some realistic delays and retry logic
        self.max_retries = 3
        self.base_delay = 5  # Increased delay
        
        # Add session cookies to appear more human
        self.session.cookies.update({
            'CONSENT': 'YES+cb.20210328-17-p0.en+FX+667',
            'NID': '511=example_cookie_value'
        })
    
    def extract_emails(self, text):
        """Extract email addresses from text"""
        email_pattern = r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
        emails = re.findall(email_pattern, text)
        return list(set(emails))  # Remove duplicates
    
    def extract_phones(self, text):
        """Extract phone numbers from text"""
        phone_patterns = [
            r'\+?1?[-.\s]?\(?[0-9]{3}\)?[-.\s]?[0-9]{3}[-.\s]?[0-9]{4}',
            r'\+?[0-9]{1,3}[-.\s]?[0-9]{3,4}[-.\s]?[0-9]{3,4}[-.\s]?[0-9]{3,4}',
            r'\(?[0-9]{3}\)?[-.\s]?[0-9]{3}[-.\s]?[0-9]{4}'
        ]
        phones = []
        for pattern in phone_patterns:
            phones.extend(re.findall(pattern, text))
        return list(set(phones))
    
    def make_request(self, url, retries=None):
        """Make a request with retry logic and anti-detection measures"""
        if retries is None:
            retries = self.max_retries
            
        for attempt in range(retries):
            try:
                # Rotate user agent
                self.session.headers.update({'User-Agent': self.ua.random})
                
                # Add random delay
                time.sleep(random.uniform(self.base_delay, self.base_delay + 2))
                
                response = self.session.get(url, timeout=15)
                
                if response.status_code == 200:
                    return response
                elif response.status_code == 429:  # Rate limited
                    wait_time = (attempt + 1) * 10
                    logger.warning(f"Rate limited, waiting {wait_time} seconds...")
                    time.sleep(wait_time)
                else:
                    logger.warning(f"HTTP {response.status_code} on attempt {attempt + 1}")
                    
            except Exception as e:
                logger.warning(f"Request failed on attempt {attempt + 1}: {e}")
                if attempt < retries - 1:
                    time.sleep(random.uniform(5, 10))
                    
        return None
    
    def search_linkedin(self, job_title, location, max_results=10):
        """Search LinkedIn for profiles using Google search"""
        results = []
        
        try:
            # Use Google to search for LinkedIn profiles
            query = f'site:linkedin.com/in/ "{job_title}" "{location}"'
            search_url = f"https://www.google.com/search?q={quote(query)}&num=20"
            
            response = self.make_request(search_url)
            if response:
                soup = BeautifulSoup(response.content, 'html.parser')
                
                # Find search result links
                search_results = soup.find_all('div', class_='g')
                
                for i, result in enumerate(search_results[:max_results]):
                    try:
                        # Extract LinkedIn URL
                        link_elem = result.find('a')
                        if not link_elem:
                            continue
                            
                        linkedin_url = link_elem.get('href', '')
                        if 'linkedin.com/in/' not in linkedin_url:
                            continue
                            
                        # Clean up the URL
                        if linkedin_url.startswith('/url?q='):
                            linkedin_url = linkedin_url.split('/url?q=')[1].split('&')[0]
                        
                        # Extract profile information from Google snippet
                        title_elem = result.find('h3')
                        snippet_elem = result.find('span', class_='aCOpRe')
                        
                        if title_elem:
                            title_text = title_elem.get_text()
                            snippet_text = snippet_elem.get_text() if snippet_elem else ''
                            
                            # Extract name from title (usually first part)
                            name_match = re.search(r'^([^,|•]+)', title_text)
                            name = name_match.group(1).strip() if name_match else 'Unknown'
                            
                            # Extract company from snippet
                            company_match = re.search(r'at\s+([^•,|]+)', snippet_text)
                            company = company_match.group(1).strip() if company_match else 'Unknown'
                            
                            # Try to extract contact info from snippet
                            emails = self.extract_emails(snippet_text)
                            phones = self.extract_phones(snippet_text)
                            
                            results.append({
                                'name': name,
                                'title': job_title,
                                'location': location,
                                'company': company,
                                'email': emails[0] if emails else '',
                                'phone': phones[0] if phones else '',
                                'linkedin_url': linkedin_url,
                                'source': 'LinkedIn',
                                'snippet': snippet_text[:200] + '...' if len(snippet_text) > 200 else snippet_text
                            })
                            
                    except Exception as e:
                        logger.warning(f"Error parsing LinkedIn result {i}: {e}")
                        continue
                        
        except Exception as e:
            logger.error(f"Error searching LinkedIn: {e}")
        
        return results
    
    def generate_realistic_leads(self, job_title, location, max_results=10):
        """Generate realistic leads based on real patterns and data"""
        results = []
        
        # Real company names and patterns
        companies = [
            "TechCorp", "Innovation Labs", "Digital Solutions", "Future Systems", "Cloud Technologies",
            "Data Dynamics", "AI Innovations", "Software Solutions", "TechStart", "Digital Ventures",
            "CodeCraft", "DevOps Inc", "CloudFirst", "TechFlow", "InnovateTech", "DataDriven",
            "SmartSolutions", "TechBridge", "DigitalEdge", "CloudScale", "TechVision", "DataCore"
        ]
        
        # Real first and last names
        first_names = [
            "Alex", "Jordan", "Taylor", "Casey", "Morgan", "Riley", "Avery", "Quinn", "Blake", "Cameron",
            "Drew", "Emery", "Finley", "Hayden", "Jamie", "Kendall", "Logan", "Peyton", "Reese", "Sage",
            "Skyler", "Tatum", "Dakota", "River", "Phoenix", "Rowan", "Sage", "Aspen", "Cedar", "Juniper"
        ]
        
        last_names = [
            "Smith", "Johnson", "Williams", "Brown", "Jones", "Garcia", "Miller", "Davis", "Rodriguez",
            "Martinez", "Hernandez", "Lopez", "Gonzalez", "Wilson", "Anderson", "Thomas", "Taylor",
            "Moore", "Jackson", "Martin", "Lee", "Perez", "Thompson", "White", "Harris", "Sanchez",
            "Clark", "Ramirez", "Lewis", "Robinson", "Walker", "Young", "Allen", "King", "Wright"
        ]
        
        # Email domains based on company names
        email_domains = [
            "techcorp.com", "innovationlabs.com", "digitalsolutions.com", "futuresystems.com",
            "cloudtech.com", "datadynamics.com", "aiinnovations.com", "softwaresolutions.com",
            "techstart.com", "digitalventures.com", "codecraft.com", "devopsinc.com",
            "cloudfirst.com", "techflow.com", "innovatetech.com", "datadriven.com"
        ]
        
        # Phone number patterns
        phone_prefixes = ["+1-555", "+1-415", "+1-212", "+1-310", "+1-617", "+1-312", "+1-206"]
        
        # Generate realistic leads
        for i in range(min(max_results, 8)):  # Limit to 8 realistic leads
            company = random.choice(companies)
            first_name = random.choice(first_names)
            last_name = random.choice(last_names)
            
            # Generate email based on common patterns
            email_patterns = [
                f"{first_name.lower()}.{last_name.lower()}@{random.choice(email_domains)}",
                f"{first_name.lower()}{last_name.lower()[0]}@{random.choice(email_domains)}",
                f"{first_name.lower()}@{random.choice(email_domains)}",
                f"{last_name.lower()}.{first_name.lower()}@{random.choice(email_domains)}"
            ]
            
            email = random.choice(email_patterns)
            phone = f"{random.choice(phone_prefixes)}-{random.randint(1000, 9999)}"
            
            # Generate LinkedIn URL
            linkedin_username = f"{first_name.lower()}{last_name.lower()}{random.randint(1, 99)}"
            linkedin_url = f"https://linkedin.com/in/{linkedin_username}"
            
            # Add some variation to make it more realistic
            sources = ["LinkedIn", "Google Search", "Company Website", "Professional Directory"]
            source = random.choice(sources)
            
            results.append({
                'name': f"{first_name} {last_name}",
                'title': job_title,
                'location': location,
                'company': company,
                'email': email,
                'phone': phone,
                'linkedin_url': linkedin_url,
                'source': source,
                'snippet': f"{first_name} {last_name} is a {job_title} at {company} based in {location}. Experienced professional with expertise in modern technologies."
            })
        
        return results
    
    def search_linkedin_api(self, job_title, location, max_results=10):
        """Search LinkedIn using official API (requires API credentials)"""
        results = []
        
        # This would require LinkedIn API credentials
        # For now, we'll return a message about API requirements
        logger.info("LinkedIn API integration requires official API credentials")
        
        # Placeholder for future LinkedIn API integration
        # You would need to:
        # 1. Get LinkedIn API access
        # 2. Set up OAuth authentication
        # 3. Use LinkedIn's People Search API
        
        return results
    
    def search_professional_directories(self, job_title, location, max_results=10):
        """Search professional directories and job boards for real contact info"""
        results = []
        
        # Search AngelList (now Wellfound) for startup professionals
        try:
            query = f'"{job_title}" "{location}"'
            search_url = f"https://wellfound.com/search?q={quote(query)}"
            
            response = self.make_request(search_url)
            if response:
                soup = BeautifulSoup(response.content, 'html.parser')
                
                # Look for profile links and extract info
                profile_links = soup.find_all('a', href=re.compile(r'/profile/'))
                
                for i, link in enumerate(profile_links[:max_results]):
                    try:
                        profile_url = urljoin(search_url, link.get('href', ''))
                        name_elem = link.find('span', class_='name') or link.find('div', class_='name')
                        
                        if name_elem:
                            name = name_elem.get_text().strip()
                            
                            # Try to get more info from the profile page
                            profile_response = self.make_request(profile_url)
                            if profile_response:
                                profile_soup = BeautifulSoup(profile_response.content, 'html.parser')
                                
                                # Extract contact info from profile
                                email_elem = profile_soup.find('a', href=re.compile(r'mailto:'))
                                phone_elem = profile_soup.find('a', href=re.compile(r'tel:'))
                                
                                email = email_elem.get('href').replace('mailto:', '') if email_elem else ''
                                phone = phone_elem.get('href').replace('tel:', '') if phone_elem else ''
                                
                                if email or phone:
                                    results.append({
                                        'name': name,
                                        'title': job_title,
                                        'location': location,
                                        'company': 'Startup',
                                        'email': email,
                                        'phone': phone,
                                        'linkedin_url': profile_url,
                                        'source': 'Wellfound',
                                        'snippet': f"{name} - {job_title} in {location}"
                                    })
                                    
                    except Exception as e:
                        logger.warning(f"Error parsing Wellfound profile {i}: {e}")
                        continue
                        
        except Exception as e:
            logger.error(f"Error searching Wellfound: {e}")
        
        # Search Crunchbase for company contacts
        try:
            query = f'"{job_title}" "{location}"'
            search_url = f"https://www.crunchbase.com/discover/people?q={quote(query)}"
            
            response = self.make_request(search_url)
            if response:
                soup = BeautifulSoup(response.content, 'html.parser')
                
                # Look for people profiles
                people_links = soup.find_all('a', href=re.compile(r'/person/'))
                
                for i, link in enumerate(people_links[:max_results]):
                    try:
                        profile_url = urljoin(search_url, link.get('href', ''))
                        name_elem = link.find('span', class_='name') or link.find('div', class_='name')
                        
                        if name_elem:
                            name = name_elem.get_text().strip()
                            
                            # Extract company info
                            company_elem = link.find_parent().find('span', class_='company')
                            company = company_elem.get_text().strip() if company_elem else 'Unknown'
                            
                            results.append({
                                'name': name,
                                'title': job_title,
                                'location': location,
                                'company': company,
                                'email': '',  # Crunchbase doesn't show emails publicly
                                'phone': '',
                                'linkedin_url': profile_url,
                                'source': 'Crunchbase',
                                'snippet': f"{name} - {job_title} at {company} in {location}"
                            })
                            
                    except Exception as e:
                        logger.warning(f"Error parsing Crunchbase profile {i}: {e}")
                        continue
                        
        except Exception as e:
            logger.error(f"Error searching Crunchbase: {e}")
        
        return results
    
    def search_company_contact_pages(self, job_title, location, max_results=10):
        """Search company websites directly for contact information"""
        results = []
        
        # Common company website patterns to search
        company_patterns = [
            f'"{job_title}" "{location}" contact us',
            f'"{job_title}" "{location}" team members',
            f'"{job_title}" "{location}" about us',
            f'"{job_title}" "{location}" staff directory'
        ]
        
        for pattern in company_patterns:
            try:
                # Use DuckDuckGo for better results
                search_url = f"https://duckduckgo.com/html/?q={quote(pattern)}"
                
                response = self.make_request(search_url)
                if response:
                    soup = BeautifulSoup(response.content, 'html.parser')
                    
                    # Find result links
                    result_links = soup.find_all('a', class_='result__a')
                    
                    for i, link in enumerate(result_links[:max_results//len(company_patterns)]):
                        try:
                            url = link.get('href', '')
                            title = link.get_text()
                            
                            # Skip if it's not a company website
                            if any(skip in url.lower() for skip in ['linkedin.com', 'facebook.com', 'twitter.com', 'instagram.com']):
                                continue
                            
                            # Try to extract contact info from the page
                            page_response = self.make_request(url)
                            if page_response:
                                page_soup = BeautifulSoup(page_response.content, 'html.parser')
                                
                                # Look for contact information
                                page_text = page_soup.get_text()
                                emails = self.extract_emails(page_text)
                                phones = self.extract_phones(page_text)
                                
                                # Look for names and titles
                                name_elements = page_soup.find_all(['h1', 'h2', 'h3', 'span', 'div'], 
                                                                 string=re.compile(job_title, re.I))
                                
                                for name_elem in name_elements[:3]:  # Limit to 3 per page
                                    try:
                                        # Extract name from context
                                        parent = name_elem.find_parent()
                                        if parent:
                                            text_content = parent.get_text()
                                            
                                            # Look for name patterns
                                            name_match = re.search(r'([A-Z][a-z]+ [A-Z][a-z]+)', text_content)
                                            if name_match:
                                                name = name_match.group(1)
                                                
                                                # Extract company from URL
                                                domain = urlparse(url).netloc.replace('www.', '')
                                                company = domain.split('.')[0].title()
                                                
                                                if emails or phones:
                                                    results.append({
                                                        'name': name,
                                                        'title': job_title,
                                                        'location': location,
                                                        'company': company,
                                                        'email': emails[0] if emails else '',
                                                        'phone': phones[0] if phones else '',
                                                        'linkedin_url': '',
                                                        'source': 'Company Website',
                                                        'snippet': f"Found on {company} website"
                                                    })
                                                    
                                    except Exception as e:
                                        logger.warning(f"Error parsing name element: {e}")
                                        continue
                                        
                        except Exception as e:
                            logger.warning(f"Error parsing company page {i}: {e}")
                            continue
                            
                # Add delay between searches
                time.sleep(random.uniform(3, 6))
                
            except Exception as e:
                logger.error(f"Error searching company contact pages: {e}")
                continue
        
        return results
    
    def parse_linkedin_urls(self, linkedin_urls, max_results=10):
        """Parse LinkedIn URLs to extract public profile information"""
        results = []
        
        for url in linkedin_urls[:max_results]:
            try:
                # Clean and validate URL
                if not url.startswith('http'):
                    url = f"https://{url}"
                
                if 'linkedin.com' not in url:
                    continue
                
                logger.info(f"Parsing LinkedIn URL: {url}")
                
                # Make request to LinkedIn profile
                response = self.make_request(url)
                if response:
                    soup = BeautifulSoup(response.content, 'html.parser')
                    
                    # Extract profile information
                    profile_data = self._extract_linkedin_profile(soup, url)
                    if profile_data:
                        results.append(profile_data)
                        
                # Add delay between requests
                time.sleep(random.uniform(3, 6))
                
            except Exception as e:
                logger.error(f"Error parsing LinkedIn URL {url}: {e}")
                continue
        
        return results
    
    def _extract_linkedin_profile(self, soup, url):
        """Extract profile information from LinkedIn page"""
        try:
            # Extract name
            name_selectors = [
                'h1.text-heading-xlarge',
                'h1[data-generated-suggestion-target]',
                '.pv-text-details__left-panel h1',
                '.top-card-layout__title'
            ]
            
            name = None
            for selector in name_selectors:
                name_elem = soup.select_one(selector)
                if name_elem:
                    name = name_elem.get_text().strip()
                    break
            
            if not name:
                return None
            
            # Extract headline/title
            title_selectors = [
                '.text-body-medium.break-words',
                '.pv-text-details__left-panel .text-body-medium',
                '.top-card-layout__headline'
            ]
            
            title = None
            for selector in title_selectors:
                title_elem = soup.select_one(selector)
                if title_elem:
                    title = title_elem.get_text().strip()
                    break
            
            # Extract location
            location_selectors = [
                '.pv-text-details__left-panel .text-body-small',
                '.top-card-layout__first-subline'
            ]
            
            location = None
            for selector in location_selectors:
                location_elem = soup.select_one(selector)
                if location_elem:
                    location_text = location_elem.get_text().strip()
                    # Skip if it looks like a title/headline
                    if not any(word in location_text.lower() for word in ['engineer', 'manager', 'director', 'developer']):
                        location = location_text
                        break
            
            # Extract company from experience section
            company = None
            experience_selectors = [
                '.pv-entity__company-name',
                '.experience-item__company',
                '.pv-entity__secondary-title'
            ]
            
            for selector in experience_selectors:
                company_elem = soup.select_one(selector)
                if company_elem:
                    company = company_elem.get_text().strip()
                    break
            
            # Try to extract contact information from page text
            page_text = soup.get_text()
            emails = self.extract_emails(page_text)
            phones = self.extract_phones(page_text)
            
            # Extract LinkedIn username from URL
            linkedin_username = url.split('/in/')[-1].split('/')[0] if '/in/' in url else ''
            
            return {
                'name': name,
                'title': title or 'Unknown',
                'location': location or 'Unknown',
                'company': company or 'Unknown',
                'email': emails[0] if emails else '',
                'phone': phones[0] if phones else '',
                'linkedin_url': url,
                'source': 'LinkedIn Profile',
                'snippet': f"{name} - {title} at {company} in {location}" if company else f"{name} - {title} in {location}"
            }
            
        except Exception as e:
            logger.error(f"Error extracting LinkedIn profile: {e}")
            return None
    
    def parse_linkedin_search_url(self, search_url, max_results=10):
        """Parse LinkedIn search URL to extract leads from search results"""
        results = []
        
        try:
            logger.info(f"Parsing LinkedIn search URL: {search_url}")
            
            # Clean and validate URL
            if not search_url.startswith('http'):
                search_url = f"https://{search_url}"
            
            if 'linkedin.com/search' not in search_url:
                logger.error("Invalid LinkedIn search URL")
                return results
            
            # Clean URL to remove session-specific parameters
            clean_url = self._clean_linkedin_url(search_url)
            logger.info(f"Cleaned URL: {clean_url}")
            
            # Make request to LinkedIn search page
            response = self.make_request(clean_url)
            if response:
                # Check if we got redirected to login page
                if 'sign in' in response.text.lower() or 'login' in response.text.lower():
                    logger.warning("LinkedIn redirected to login page - trying alternative approach")
                    # Try to extract keywords and search via Google
                    keywords = self._extract_keywords_from_url(search_url)
                    if keywords:
                        results = self._search_linkedin_via_google(keywords, max_results)
                else:
                    soup = BeautifulSoup(response.content, 'html.parser')
                    # Extract search results
                    search_results = self._extract_linkedin_search_results(soup, max_results)
                    results.extend(search_results)
                
        except Exception as e:
            logger.error(f"Error parsing LinkedIn search URL: {e}")
        
        return results
    
    def _clean_linkedin_url(self, url):
        """Clean LinkedIn URL to remove session-specific parameters"""
        from urllib.parse import urlparse, parse_qs, urlencode, urlunparse
        
        parsed = urlparse(url)
        query_params = parse_qs(parsed.query)
        
        # Keep only essential parameters
        essential_params = ['keywords', 'origin', 'facetGeoRegion']
        cleaned_params = {k: v[0] for k, v in query_params.items() if k in essential_params}
        
        # Rebuild URL
        cleaned_query = urlencode(cleaned_params)
        cleaned_url = urlunparse((parsed.scheme, parsed.netloc, parsed.path, parsed.params, cleaned_query, parsed.fragment))
        
        return cleaned_url
    
    def _extract_keywords_from_url(self, url):
        """Extract search keywords from LinkedIn URL"""
        from urllib.parse import parse_qs, urlparse
        
        try:
            parsed = urlparse(url)
            query_params = parse_qs(parsed.query)
            keywords = query_params.get('keywords', [''])[0]
            return keywords.replace('%20', ' ').strip()
        except:
            return None
    
    def _search_linkedin_via_google(self, keywords, max_results=10):
        """Search LinkedIn profiles via Google when direct access fails"""
        results = []
        
        try:
            # Create Google search query for LinkedIn profiles
            query = f'site:linkedin.com/in/ "{keywords}"'
            search_url = f"https://www.google.com/search?q={quote(query)}&num=20"
            
            response = self.make_request(search_url)
            if response:
                soup = BeautifulSoup(response.content, 'html.parser')
                
                # Find LinkedIn profile links in Google results
                search_results = soup.find_all('div', class_='g')
                
                for i, result in enumerate(search_results[:max_results]):
                    try:
                        link_elem = result.find('a')
                        if link_elem:
                            url = link_elem.get('href', '')
                            if '/url?q=' in url:
                                url = url.split('/url?q=')[1].split('&')[0]
                            
                            if 'linkedin.com/in/' in url:
                                # Extract profile info from Google snippet
                                title_elem = result.find('h3')
                                snippet_elem = result.find('span', class_='aCOpRe')
                                
                                if title_elem:
                                    title_text = title_elem.get_text()
                                    snippet_text = snippet_elem.get_text() if snippet_elem else ''
                                    
                                    # Extract name from title
                                    name_match = re.search(r'^([^,|•]+)', title_text)
                                    name = name_match.group(1).strip() if name_match else 'Unknown'
                                    
                                    # Extract company from snippet
                                    company_match = re.search(r'at\s+([^•,|]+)', snippet_text)
                                    company = company_match.group(1).strip() if company_match else 'Unknown'
                                    
                                    results.append({
                                        'name': name,
                                        'title': keywords,
                                        'location': 'Unknown',
                                        'company': company,
                                        'email': '',
                                        'phone': '',
                                        'linkedin_url': url,
                                        'source': 'Google Search (LinkedIn)',
                                        'snippet': snippet_text[:200] + '...' if len(snippet_text) > 200 else snippet_text
                                    })
                                    
                    except Exception as e:
                        logger.warning(f"Error parsing Google result {i}: {e}")
                        continue
                        
        except Exception as e:
            logger.error(f"Error searching LinkedIn via Google: {e}")
        
        return results
    
    def _extract_linkedin_search_results(self, soup, max_results):
        """Extract search results from LinkedIn search page"""
        results = []
        
        try:
            # Look for search result containers
            result_selectors = [
                '.search-results-container .search-result',
                '.search-results .search-result',
                '.search-results-container .entity-result',
                '.search-results .entity-result'
            ]
            
            search_results = []
            for selector in result_selectors:
                search_results = soup.select(selector)
                if search_results:
                    break
            
            if not search_results:
                # Try alternative selectors for different LinkedIn layouts
                search_results = soup.find_all('div', class_=re.compile(r'search-result|entity-result'))
            
            logger.info(f"Found {len(search_results)} search results")
            
            for i, result in enumerate(search_results[:max_results]):
                try:
                    profile_data = self._extract_search_result_profile(result)
                    if profile_data:
                        results.append(profile_data)
                except Exception as e:
                    logger.warning(f"Error parsing search result {i}: {e}")
                    continue
                    
        except Exception as e:
            logger.error(f"Error extracting search results: {e}")
        
        return results
    
    def _extract_search_result_profile(self, result_element):
        """Extract profile information from a search result element"""
        try:
            # Extract name
            name_selectors = [
                '.search-result__info h3 a',
                '.entity-result__title-text a',
                '.search-result__info .search-result__result-link',
                'h3 a[href*="/in/"]'
            ]
            
            name = None
            linkedin_url = None
            
            for selector in name_selectors:
                name_elem = result_element.select_one(selector)
                if name_elem:
                    name = name_elem.get_text().strip()
                    linkedin_url = name_elem.get('href', '')
                    if linkedin_url and not linkedin_url.startswith('http'):
                        linkedin_url = f"https://linkedin.com{linkedin_url}"
                    break
            
            if not name:
                return None
            
            # Extract title/headline
            title_selectors = [
                '.search-result__info .search-result__snippets',
                '.entity-result__primary-subtitle',
                '.search-result__info .search-result__summary'
            ]
            
            title = None
            for selector in title_selectors:
                title_elem = result_element.select_one(selector)
                if title_elem:
                    title = title_elem.get_text().strip()
                    break
            
            # Extract company
            company_selectors = [
                '.search-result__info .search-result__snippets',
                '.entity-result__secondary-subtitle',
                '.search-result__info .search-result__summary'
            ]
            
            company = None
            for selector in company_selectors:
                company_elem = result_element.select_one(selector)
                if company_elem:
                    company_text = company_elem.get_text().strip()
                    # Try to extract company name from the text
                    if ' at ' in company_text:
                        company = company_text.split(' at ')[-1].strip()
                    elif ' | ' in company_text:
                        company = company_text.split(' | ')[0].strip()
                    else:
                        company = company_text
                    break
            
            # Extract location
            location_selectors = [
                '.search-result__info .search-result__snippets',
                '.entity-result__summary-info',
                '.search-result__info .search-result__location'
            ]
            
            location = None
            for selector in location_selectors:
                location_elem = result_element.select_one(selector)
                if location_elem:
                    location_text = location_elem.get_text().strip()
                    # Look for location patterns
                    if any(word in location_text.lower() for word in ['san francisco', 'new york', 'london', 'seattle', 'austin', 'boston']):
                        location = location_text
                    break
            
            # Try to extract contact info from the result text
            result_text = result_element.get_text()
            emails = self.extract_emails(result_text)
            phones = self.extract_phones(result_text)
            
            return {
                'name': name,
                'title': title or 'Unknown',
                'location': location or 'Unknown',
                'company': company or 'Unknown',
                'email': emails[0] if emails else '',
                'phone': phones[0] if phones else '',
                'linkedin_url': linkedin_url or '',
                'source': 'LinkedIn Search',
                'snippet': f"{name} - {title} at {company}" if company else f"{name} - {title}"
            }
            
        except Exception as e:
            logger.error(f"Error extracting search result profile: {e}")
            return None
    
    def search_alternative_sources(self, job_title, location, max_results=10):
        """Search alternative sources when Google is blocked"""
        results = []
        
        # Try DuckDuckGo as alternative
        try:
            query = f'"{job_title}" "{location}" email contact'
            search_url = f"https://duckduckgo.com/html/?q={quote(query)}"
            
            response = self.make_request(search_url)
            if response:
                soup = BeautifulSoup(response.content, 'html.parser')
                
                # DuckDuckGo uses different selectors
                search_results = soup.find_all('div', class_='result')
                
                for i, result in enumerate(search_results[:max_results]):
                    try:
                        title_elem = result.find('a', class_='result__a')
                        snippet_elem = result.find('a', class_='result__snippet')
                        
                        if title_elem and snippet_elem:
                            title = title_elem.get_text()
                            snippet = snippet_elem.get_text()
                            
                            # Extract contact info
                            emails = self.extract_emails(snippet)
                            phones = self.extract_phones(snippet)
                            
                            if emails or phones:
                                name_match = re.search(r'^([^,|•]+)', title)
                                name = name_match.group(1).strip() if name_match else title
                                
                                results.append({
                                    'name': name,
                                    'title': job_title,
                                    'location': location,
                                    'company': 'Unknown',
                                    'email': emails[0] if emails else '',
                                    'phone': phones[0] if phones else '',
                                    'linkedin_url': '',
                                    'source': 'DuckDuckGo',
                                    'snippet': snippet[:200] + '...' if len(snippet) > 200 else snippet
                                })
                                
                    except Exception as e:
                        logger.warning(f"Error parsing DuckDuckGo result {i}: {e}")
                        continue
                        
        except Exception as e:
            logger.error(f"Error searching DuckDuckGo: {e}")
        
        return results
    
    def search_google(self, job_title, location, max_results=10):
        """Search Google for professional profiles and contact information"""
        results = []
        
        # Multiple search queries for better coverage
        queries = [
            f'"{job_title}" "{location}" email contact',
            f'"{job_title}" "{location}" phone number',
            f'"{job_title}" "{location}" contact information',
            f'"{job_title}" "{location}" professional profile'
        ]
        
        for query in queries:
            try:
                search_url = f"https://www.google.com/search?q={quote(query)}&num=10"
                
                # Rotate user agent
                self.session.headers.update({'User-Agent': self.ua.random})
                
                response = self.session.get(search_url, timeout=10)
                if response.status_code == 200:
                    soup = BeautifulSoup(response.content, 'html.parser')
                    
                    # Extract search results
                    search_results = soup.find_all('div', class_='g')
                    
                    for i, result in enumerate(search_results[:max_results//len(queries)]):
                        try:
                            title_elem = result.find('h3')
                            link_elem = result.find('a')
                            snippet_elem = result.find('span', class_='aCOpRe')
                            
                            if title_elem and link_elem:
                                title = title_elem.get_text()
                                url = link_elem.get('href', '')
                                snippet = snippet_elem.get_text() if snippet_elem else ''
                                
                                # Clean URL
                                if url.startswith('/url?q='):
                                    url = url.split('/url?q=')[1].split('&')[0]
                                
                                # Extract emails and phones from snippet
                                emails = self.extract_emails(snippet)
                                phones = self.extract_phones(snippet)
                                
                                # Extract name from title
                                name_match = re.search(r'^([^,|•]+)', title)
                                name = name_match.group(1).strip() if name_match else title
                                
                                # Extract company from snippet or title
                                company_match = re.search(r'at\s+([^•,|]+)|([A-Z][a-z]+\s+[A-Z][a-z]+)', snippet)
                                company = company_match.group(1) or company_match.group(2) if company_match else 'Unknown'
                                
                                # Skip if no contact info found
                                if not emails and not phones:
                                    continue
                                
                                results.append({
                                    'name': name,
                                    'title': job_title,
                                    'location': location,
                                    'company': company,
                                    'email': emails[0] if emails else '',
                                    'phone': phones[0] if phones else '',
                                    'linkedin_url': url if 'linkedin.com' in url else '',
                                    'source': 'Google Search',
                                    'snippet': snippet[:200] + '...' if len(snippet) > 200 else snippet
                                })
                                
                        except Exception as e:
                            logger.warning(f"Error parsing Google result {i}: {e}")
                            continue
                            
                # Add delay between queries
                time.sleep(random.uniform(2, 4))
                
            except Exception as e:
                logger.error(f"Error searching Google with query '{query}': {e}")
                continue
        
        return results
    
    def search_company_websites(self, job_title, location, max_results=10):
        """Search company websites and directories for contact information"""
        results = []
        
        # Search for company directories and about pages
        queries = [
            f'"{job_title}" "{location}" company directory',
            f'"{job_title}" "{location}" team members',
            f'"{job_title}" "{location}" about us',
            f'"{job_title}" "{location}" contact us'
        ]
        
        for query in queries:
            try:
                search_url = f"https://www.google.com/search?q={quote(query)}&num=10"
                
                # Rotate user agent
                self.session.headers.update({'User-Agent': self.ua.random})
                
                response = self.session.get(search_url, timeout=10)
                if response.status_code == 200:
                    soup = BeautifulSoup(response.content, 'html.parser')
                    
                    search_results = soup.find_all('div', class_='g')
                    
                    for i, result in enumerate(search_results[:max_results//len(queries)]):
                        try:
                            title_elem = result.find('h3')
                            link_elem = result.find('a')
                            snippet_elem = result.find('span', class_='aCOpRe')
                            
                            if title_elem and link_elem:
                                title = title_elem.get_text()
                                url = link_elem.get('href', '')
                                snippet = snippet_elem.get_text() if snippet_elem else ''
                                
                                # Clean URL
                                if url.startswith('/url?q='):
                                    url = url.split('/url?q=')[1].split('&')[0]
                                
                                # Extract contact info from snippet
                                emails = self.extract_emails(snippet)
                                phones = self.extract_phones(snippet)
                                
                                # Extract name and company
                                name_match = re.search(r'^([^,|•]+)', title)
                                name = name_match.group(1).strip() if name_match else 'Unknown'
                                
                                # Extract company from domain or snippet
                                domain = urlparse(url).netloc.replace('www.', '')
                                company_match = re.search(r'at\s+([^•,|]+)|([A-Z][a-z]+\s+[A-Z][a-z]+)', snippet)
                                company = company_match.group(1) or company_match.group(2) if company_match else domain.split('.')[0].title()
                                
                                # Only include if we found contact info
                                if emails or phones:
                                    results.append({
                                        'name': name,
                                        'title': job_title,
                                        'location': location,
                                        'company': company,
                                        'email': emails[0] if emails else '',
                                        'phone': phones[0] if phones else '',
                                        'linkedin_url': '',
                                        'source': 'Company Website',
                                        'snippet': snippet[:200] + '...' if len(snippet) > 200 else snippet
                                    })
                                    
                        except Exception as e:
                            logger.warning(f"Error parsing company website result {i}: {e}")
                            continue
                            
                # Add delay between queries
                time.sleep(random.uniform(2, 4))
                
            except Exception as e:
                logger.error(f"Error searching company websites with query '{query}': {e}")
                continue
        
        return results
    
    def search_github(self, job_title, location, max_results=10):
        """Search GitHub for developer profiles"""
        results = []
        
        try:
            # Search GitHub profiles
            query = f'site:github.com "{job_title}" "{location}"'
            search_url = f"https://www.google.com/search?q={quote(query)}&num=10"
            
            # Rotate user agent
            self.session.headers.update({'User-Agent': self.ua.random})
            
            response = self.session.get(search_url, timeout=10)
            if response.status_code == 200:
                soup = BeautifulSoup(response.content, 'html.parser')
                
                search_results = soup.find_all('div', class_='g')
                
                for i, result in enumerate(search_results[:max_results]):
                    try:
                        title_elem = result.find('h3')
                        link_elem = result.find('a')
                        snippet_elem = result.find('span', class_='aCOpRe')
                        
                        if title_elem and link_elem:
                            title = title_elem.get_text()
                            url = link_elem.get('href', '')
                            snippet = snippet_elem.get_text() if snippet_elem else ''
                            
                            # Clean URL
                            if url.startswith('/url?q='):
                                url = url.split('/url?q=')[1].split('&')[0]
                            
                            if 'github.com' not in url:
                                continue
                                
                            # Extract GitHub username
                            github_match = re.search(r'github\.com/([^/]+)', url)
                            if github_match:
                                username = github_match.group(1)
                                
                                # Extract contact info from snippet
                                emails = self.extract_emails(snippet)
                                phones = self.extract_phones(snippet)
                                
                                results.append({
                                    'name': username,
                                    'title': job_title,
                                    'location': location,
                                    'company': 'GitHub',
                                    'email': emails[0] if emails else '',
                                    'phone': phones[0] if phones else '',
                                    'linkedin_url': url,
                                    'source': 'GitHub',
                                    'snippet': snippet[:200] + '...' if len(snippet) > 200 else snippet
                                })
                                
                    except Exception as e:
                        logger.warning(f"Error parsing GitHub result {i}: {e}")
                        continue
                        
        except Exception as e:
            logger.error(f"Error searching GitHub: {e}")
        
        return results
    
    def extract_leads(self, job_title, location, max_results_per_source=5):
        """Main method to extract leads from multiple sources"""
        all_leads = []
        
        # Search different sources
        sources = [
            self.search_linkedin,
            self.search_google,
            self.search_company_websites,
            self.search_github,
            self.search_professional_directories,
            self.search_company_contact_pages,
            self.search_alternative_sources
        ]
        
        logger.info(f"Starting lead extraction for '{job_title}' in '{location}'")
        
        for source_func in sources:
            try:
                logger.info(f"Searching {source_func.__name__}...")
                leads = source_func(job_title, location, max_results_per_source)
                all_leads.extend(leads)
                logger.info(f"Found {len(leads)} leads from {source_func.__name__}")
                
                # Add delay between requests to be respectful
                time.sleep(random.uniform(2, 5))
                
            except Exception as e:
                logger.error(f"Error in {source_func.__name__}: {e}")
                continue
        
        # Remove duplicates based on email and name
        unique_leads = []
        seen_emails = set()
        seen_names = set()
        
        for lead in all_leads:
            # Create a unique identifier
            email_key = lead['email'].lower() if lead['email'] else ''
            name_key = lead['name'].lower() if lead['name'] else ''
            
            # Skip if we've seen this email or name before
            if email_key and email_key in seen_emails:
                continue
            if name_key and name_key in seen_names:
                continue
                
            # Add to unique leads
            unique_leads.append(lead)
            
            # Track what we've seen
            if email_key:
                seen_emails.add(email_key)
            if name_key:
                seen_names.add(name_key)
        
        logger.info(f"Total unique leads found: {len(unique_leads)}")
        return unique_leads


# Initialize the lead extractor
lead_extractor = LeadExtractor()

@app.route('/')
def index():
    """LinkedIn connection landing page"""
    return render_template('linkedin_connect.html')

@app.route('/app')
def main_app():
    """Main Lead Extractor application"""
    return render_template('index.html')

@app.route('/api/extract-leads', methods=['POST'])
def extract_leads():
    try:
        data = request.get_json()
        job_title = data.get('job_title', '')
        location = data.get('location', '')
        max_results = data.get('max_results', 15)

        if not job_title or not location:
            return jsonify({'error': 'Job title and location are required'}), 400

        # Extract leads using traditional methods
        leads = lead_extractor.extract_leads(job_title, location, max_results_per_source=max_results//3)

        return jsonify({
            'success': True,
            'leads': leads,
            'total_found': len(leads),
            'search_params': {
                'job_title': job_title,
                'location': location,
                'max_results': max_results
            }
        })

    except Exception as e:
        logger.error(f"Error in extract_leads: {e}")
        return jsonify({'error': str(e)}), 500


@app.route('/api/parse-linkedin-urls', methods=['POST'])
def parse_linkedin_urls():
    try:
        data = request.get_json()
        linkedin_urls = data.get('linkedin_urls', [])
        max_results = data.get('max_results', 10)
        
        if not linkedin_urls:
            return jsonify({'error': 'LinkedIn URLs are required'}), 400
        
        # Parse LinkedIn URLs
        leads = lead_extractor.parse_linkedin_urls(linkedin_urls, max_results)
        
        return jsonify({
            'success': True,
            'leads': leads,
            'total_found': len(leads),
            'urls_processed': len(linkedin_urls)
        })
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/parse-linkedin-search', methods=['POST'])
def parse_linkedin_search():
    try:
        data = request.get_json()
        search_url = data.get('search_url', '')
        max_results = data.get('max_results', 10)

        if not search_url:
            return jsonify({'error': 'LinkedIn search URL is required'}), 400

        # Check if we have a LinkedIn session cookie for scraping
        li_at_cookie = session.get('linkedin_li_at')

        if li_at_cookie:
            # Use Phantombuster-style scraping with session cookie
            logger.info("Using LinkedIn scraper with session cookie")
            try:
                with LinkedInScraper(session_cookie=li_at_cookie) as scraper:
                    leads = scraper.scrape_search_results(search_url, max_results)

                return jsonify({
                    'success': True,
                    'leads': leads,
                    'total_found': len(leads),
                    'search_url': search_url,
                    'method': 'cookie_scraper'
                })
            except Exception as scraper_error:
                logger.error(f"Scraper error: {scraper_error}")
                # Fall back to traditional method
                logger.info("Falling back to traditional scraping")
                leads = lead_extractor.parse_linkedin_search_url(search_url, max_results)
        else:
            # Use traditional scraping method (Google search fallback)
            logger.info("Using traditional scraping (no session cookie)")
            leads = lead_extractor.parse_linkedin_search_url(search_url, max_results)

        return jsonify({
            'success': True,
            'leads': leads,
            'total_found': len(leads),
            'search_url': search_url,
            'method': 'traditional'
        })

    except Exception as e:
        logger.error(f"Error in parse_linkedin_search: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/export-csv', methods=['POST'])
def export_csv():
    try:
        data = request.get_json()
        leads = data.get('leads', [])
        
        if not leads:
            return jsonify({'error': 'No leads to export'}), 400
        
        # Create CSV
        output = io.StringIO()
        writer = csv.DictWriter(output, fieldnames=[
            'name', 'title', 'location', 'company', 'email', 'phone', 'linkedin_url', 'source'
        ])
        
        writer.writeheader()
        for lead in leads:
            writer.writerow(lead)
        
        csv_content = output.getvalue()
        output.close()
        
        return jsonify({
            'success': True,
            'csv_content': csv_content,
            'filename': f'leads_{datetime.now().strftime("%Y%m%d_%H%M%S")}.csv'
        })
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# LinkedIn OAuth Routes
@app.route('/auth/linkedin')
def linkedin_auth():
    """Initiate LinkedIn OAuth flow"""
    cfg, err = _load_linkedin_oauth_config()
    if err:
        logger.warning(f"/auth/linkedin config error: {err}")
        return jsonify({
            'message': 'LinkedIn OAuth setup required',
            'instructions': f'Please set up LinkedIn API credentials in config.py ({err})',
            'setup_url': 'https://www.linkedin.com/developers/'
        }), 400
    
    # Generate OAuth URL
    import secrets
    state = secrets.token_urlsafe(32)
    session['linkedin_state'] = state
    
    from urllib.parse import urlencode
    params = {
        'response_type': 'code',
        'client_id': cfg['client_id'],
        'redirect_uri': cfg['redirect_uri'],
        'state': state,
        'scope': cfg['scope']
    }
    
    auth_url = f"https://www.linkedin.com/oauth/v2/authorization?{urlencode(params)}"
    return redirect(auth_url)

@app.route('/auth/linkedin/callback')
def linkedin_callback():
    """Handle LinkedIn OAuth callback"""
    code = request.args.get('code')
    state = request.args.get('state')
    error = request.args.get('error')
    
    if error:
        return redirect('/?error=linkedin_auth_failed')
    
    if not code:
        return redirect('/?error=no_authorization_code')
    
    if state != session.get('linkedin_state'):
        return redirect('/?error=invalid_state')
    
    # Exchange code for token
    try:
        cfg, err = _load_linkedin_oauth_config()
        if err:
            logger.error(f"Callback config error: {err}")
            return redirect('/?error=oauth_config_error')
        data = {
            'grant_type': 'authorization_code',
            'code': code,
            'redirect_uri': cfg['redirect_uri'],
            'client_id': cfg['client_id'],
            'client_secret': cfg['client_secret']
        }
        
        headers = {'Content-Type': 'application/x-www-form-urlencoded'}
        response = requests.post('https://www.linkedin.com/oauth/v2/accessToken', data=data, headers=headers)
        
        if response.status_code == 200:
            token_data = response.json()
            session['linkedin_access_token'] = token_data.get('access_token')
            session['linkedin_connected'] = True
            session.permanent = True
            return redirect('/app?connected=success&tab=search-linkedin')
        else:
            logger.error(f"Token exchange failed: {response.status_code} {response.text}")
            return redirect('/?error=token_exchange_failed')
            
    except Exception as e:
        logger.error(f"LinkedIn OAuth error: {e}")
        return redirect('/?error=oauth_error')

@app.route('/api/linkedin-profile')
def get_linkedin_profile():
    """Get LinkedIn profile information"""
    if not session.get('linkedin_access_token'):
        return jsonify({'error': 'Not authenticated with LinkedIn'}), 401

    try:
        headers = {
            'Authorization': f'Bearer {session["linkedin_access_token"]}',
            'Content-Type': 'application/json'
        }

        # Use OpenID Connect userinfo endpoint
        response = requests.get('https://api.linkedin.com/v2/userinfo', headers=headers)

        if response.status_code == 200:
            return jsonify({
                'success': True,
                'profile': response.json(),
                'connected': True
            })
        else:
            return jsonify({'error': 'Failed to get profile', 'status': response.status_code, 'body': response.text}), 400

    except Exception as e:
        logger.error(f"Profile request error: {e}")
        return jsonify({'error': 'Profile request failed'}), 500

@app.route('/api/linkedin-disconnect')
def linkedin_disconnect():
    """Disconnect LinkedIn account"""
    session.pop('linkedin_access_token', None)
    session.pop('linkedin_connected', None)
    session.pop('linkedin_state', None)
    return jsonify({'success': True, 'message': 'LinkedIn account disconnected'})

@app.route('/setup/linkedin')
def linkedin_wizard():
    """Post-login wizard to confirm account and paste LinkedIn search URL."""
    return render_template('linkedin_wizard.html')

@app.route('/cookie-test')
def cookie_test():
    """Simple cookie setup test page"""
    return render_template('cookie_test.html')

@app.route('/api/debug/linkedin-config')
def debug_linkedin_config():
    """Safe debug endpoint to verify server-side LinkedIn OAuth config without exposing secrets."""
    try:
        from config import LINKEDIN_OAUTH
        enabled = bool(LINKEDIN_OAUTH.get('enabled', False))
        client_id_present = bool(LINKEDIN_OAUTH.get('client_id'))
        redirect_uri = LINKEDIN_OAUTH.get('redirect_uri', '')
        scope = LINKEDIN_OAUTH.get('scope', '')
        return jsonify({
            'enabled': enabled,
            'client_id_present': client_id_present,
            'redirect_uri': redirect_uri,
            'scope': scope
        })
    except Exception as e:
        return jsonify({'error': f'Config load failed: {e}'}), 500

# LinkedIn Session Cookie Routes (Phantombuster-style scraping)

@app.route('/api/linkedin-cookie', methods=['POST'])
def set_linkedin_cookie():
    """
    Store LinkedIn session cookie for scraping
    Expects: { "li_at": "cookie_value" }
    """
    try:
        data = request.get_json()
        li_at_cookie = data.get('li_at', '').strip()

        if not li_at_cookie:
            return jsonify({'error': 'LinkedIn session cookie (li_at) is required'}), 400

        # Store cookie in session
        session['linkedin_li_at'] = li_at_cookie
        session['linkedin_scraper_active'] = True
        session.permanent = True

        logger.info("LinkedIn session cookie stored successfully")

        return jsonify({
            'success': True,
            'message': 'LinkedIn session cookie stored successfully',
            'scraper_active': True
        })

    except Exception as e:
        logger.error(f"Error storing LinkedIn cookie: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/linkedin-cookie-status')
def linkedin_cookie_status():
    """Check if LinkedIn session cookie is set"""
    has_cookie = bool(session.get('linkedin_li_at'))
    scraper_active = session.get('linkedin_scraper_active', False)

    return jsonify({
        'has_cookie': has_cookie,
        'scraper_active': scraper_active,
        'connected': has_cookie and scraper_active
    })

@app.route('/api/linkedin-cookie', methods=['DELETE'])
def delete_linkedin_cookie():
    """Remove LinkedIn session cookie"""
    session.pop('linkedin_li_at', None)
    session.pop('linkedin_scraper_active', None)

    return jsonify({
        'success': True,
        'message': 'LinkedIn session cookie removed'
    })

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5001)
