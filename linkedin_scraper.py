"""
LinkedIn Scraper using Session Cookies (Phantombuster-style)
Mimics human behavior to scrape LinkedIn data while authenticated
"""

import time
import random
import logging
from typing import List, Dict, Optional
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from selenium.common.exceptions import TimeoutException, NoSuchElementException
from webdriver_manager.chrome import ChromeDriverManager
from bs4 import BeautifulSoup
import re

logger = logging.getLogger(__name__)


class LinkedInScraper:
    """
    Scrapes LinkedIn using session cookies to authenticate
    Implements human-like behavior to avoid detection
    """

    def __init__(self, session_cookie: str = None):
        """
        Initialize scraper with LinkedIn session cookie

        Args:
            session_cookie: LinkedIn 'li_at' cookie value
        """
        self.session_cookie = session_cookie
        self.driver = None

        # Rate limiting settings
        self.min_delay = 2
        self.max_delay = 5
        self.scroll_delay = 1

        # Anti-detection settings
        self.page_load_timeout = 30
        self.element_timeout = 10

    def _create_driver(self) -> webdriver.Chrome:
        """
        Create Chrome driver with realistic settings

        Returns:
            Configured Chrome driver
        """
        try:
            # Configure Chrome options
            options = Options()

            # Make browser look realistic
            options.add_argument('--disable-blink-features=AutomationControlled')
            options.add_argument('--disable-dev-shm-usage')
            options.add_argument('--no-sandbox')
            options.add_argument('--disable-gpu')
            options.add_argument('--window-size=1920,1080')

            # Disable automation flags
            options.add_experimental_option("excludeSwitches", ["enable-automation"])
            options.add_experimental_option('useAutomationExtension', False)

            # Set user agent
            options.add_argument('--user-agent=Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36')

            # Use webdriver-manager to automatically download correct version
            service = Service(ChromeDriverManager().install())

            # Create driver
            driver = webdriver.Chrome(service=service, options=options)

            # Set page load timeout
            driver.set_page_load_timeout(self.page_load_timeout)

            # Additional anti-detection
            driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
            driver.execute_cdp_cmd('Network.setUserAgentOverride', {
                "userAgent": 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36'
            })

            logger.info("Chrome driver created successfully")
            return driver

        except Exception as e:
            logger.error(f"Error creating Chrome driver: {e}")
            raise

    def _set_session_cookie(self):
        """Set LinkedIn session cookie to authenticate"""
        if not self.session_cookie:
            raise ValueError("LinkedIn session cookie (li_at) is required")

        try:
            # First navigate to LinkedIn to set domain
            self.driver.get("https://www.linkedin.com")
            self._random_delay(1, 2)

            # Add the session cookie
            self.driver.add_cookie({
                'name': 'li_at',
                'value': self.session_cookie,
                'domain': '.linkedin.com',
                'path': '/',
                'secure': True,
                'httpOnly': True
            })

            logger.info("Session cookie set successfully")

            # Refresh to apply cookie
            self.driver.refresh()
            self._random_delay(2, 3)

        except Exception as e:
            logger.error(f"Error setting session cookie: {e}")
            raise

    def _random_delay(self, min_seconds: float = None, max_seconds: float = None):
        """
        Add random delay to mimic human behavior

        Args:
            min_seconds: Minimum delay in seconds
            max_seconds: Maximum delay in seconds
        """
        min_s = min_seconds or self.min_delay
        max_s = max_seconds or self.max_delay
        delay = random.uniform(min_s, max_s)
        time.sleep(delay)

    def _human_like_scroll(self, scroll_amount: int = None):
        """
        Scroll page in human-like manner

        Args:
            scroll_amount: Pixels to scroll (random if not specified)
        """
        if scroll_amount is None:
            scroll_amount = random.randint(300, 700)

        # Scroll in small increments
        total_scrolled = 0
        while total_scrolled < scroll_amount:
            increment = random.randint(50, 150)
            self.driver.execute_script(f"window.scrollBy(0, {increment});")
            total_scrolled += increment
            time.sleep(random.uniform(0.1, 0.3))

    def _wait_for_element(self, by: By, value: str, timeout: int = None) -> bool:
        """
        Wait for element to be present

        Args:
            by: Locator strategy (By.ID, By.CLASS_NAME, etc.)
            value: Locator value
            timeout: Wait timeout in seconds

        Returns:
            True if element found, False otherwise
        """
        try:
            wait_time = timeout or self.element_timeout
            WebDriverWait(self.driver, wait_time).until(
                EC.presence_of_element_located((by, value))
            )
            return True
        except TimeoutException:
            logger.warning(f"Element not found: {by}={value}")
            return False

    def scrape_search_results(self, search_url: str, max_results: int = 10) -> List[Dict]:
        """
        Scrape LinkedIn search results from a search URL

        Args:
            search_url: LinkedIn search results URL
            max_results: Maximum number of results to extract

        Returns:
            List of lead dictionaries
        """
        leads = []

        try:
            # Create driver if not exists
            if not self.driver:
                self.driver = self._create_driver()
                self._set_session_cookie()

            logger.info(f"Navigating to search URL: {search_url}")
            self.driver.get(search_url)
            self._random_delay(3, 5)

            # Check what page we actually landed on
            current_url = self.driver.current_url
            logger.info(f"Current URL after navigation: {current_url}")

            # Check if we're logged in
            if "authwall" in current_url or "login" in current_url:
                logger.error("Not authenticated - session cookie may be invalid")
                return leads

            # Check if we're on a search results page
            if "/search/results/people/" not in current_url:
                logger.warning(f"Not on search results page! Current URL: {current_url}")
                logger.warning("LinkedIn may have redirected. Trying to navigate again...")
                # Try again
                self.driver.get(search_url)
                self._random_delay(3, 5)
                current_url = self.driver.current_url
                logger.info(f"Second attempt - Current URL: {current_url}")

            # Wait for search results to load
            logger.info("Waiting for search results to render...")
            self._random_delay(5, 7)

            # Scroll to load more results (LinkedIn uses infinite scroll)
            scroll_iterations = min(3, (max_results // 10) + 1)
            for i in range(scroll_iterations):
                logger.info(f"Scrolling iteration {i+1}/{scroll_iterations}")
                self._human_like_scroll(800)
                self._random_delay(2, 4)

            # Wait for content to be fully rendered
            self._random_delay(3, 5)

            # Extract using Selenium elements directly (not page_source)
            leads = self._extract_leads_from_selenium(max_results)

            logger.info(f"Extracted {len(leads)} leads from search results")

        except Exception as e:
            logger.error(f"Error scraping search results: {e}")

        return leads

    def _extract_leads_from_selenium(self, max_results: int) -> List[Dict]:
        """
        Extract leads directly from Selenium WebElements (after JavaScript rendering)

        Args:
            max_results: Maximum number of leads to extract

        Returns:
            List of lead dictionaries
        """
        leads = []

        try:
            # Find all search result containers using XPath
            result_selectors = [
                "//li[contains(@class, 'reusable-search__result-container')]",
                "//div[contains(@class, 'entity-result')]",
                "//li[contains(@class, 'search-result')]"
            ]

            result_elements = []
            for selector in result_selectors:
                try:
                    elements = self.driver.find_elements(By.XPATH, selector)
                    if elements:
                        result_elements = elements
                        logger.info(f"Found {len(elements)} result elements using XPath: {selector}")
                        break
                except Exception as e:
                    continue

            if not result_elements:
                logger.warning("No result elements found with any selector")
                return leads

            # Extract data from each result
            for idx, element in enumerate(result_elements[:max_results]):
                try:
                    # Get full text for debugging
                    element_text = element.text
                    logger.info(f"\n{'='*60}")
                    logger.info(f"Processing element {idx+1}/{len(result_elements[:max_results])}")
                    logger.info(f"Element text preview: {element_text[:200]}...")
                    logger.info(f"{'='*60}")

                    # Check if it's a connection
                    is_connection = "is a mutual connection" in element_text.lower()
                    is_suggestion = "people also viewed" in element_text.lower()

                    if is_connection:
                        logger.info(f"⚠️  Element {idx+1} is a 1st-degree connection")
                    if is_suggestion:
                        logger.info(f"⚠️  Element {idx+1} is a suggested profile")

                    # Extract lead data regardless (we'll mark the connection status)
                    lead = self._extract_lead_from_selenium_element(element)
                    if lead:
                        # Add connection status to lead data
                        lead['is_connection'] = is_connection
                        lead['connection_degree'] = '1st' if is_connection else 'Unknown'

                        leads.append(lead)
                        conn_badge = " [1st Connection]" if is_connection else ""
                        logger.info(f"✓ Extracted lead {idx+1}: {lead['name']} - {lead['title']} @ {lead['company']} in {lead['location']}{conn_badge}")
                        logger.info(f"   LinkedIn URL: {lead['linkedin_url']}")
                    else:
                        logger.warning(f"❌ Failed to extract lead data from element {idx+1}")

                except Exception as e:
                    logger.error(f"❌ Error extracting lead {idx+1}: {e}")
                    import traceback
                    logger.error(traceback.format_exc())
                    continue

        except Exception as e:
            logger.error(f"Error in _extract_leads_from_selenium: {e}")

        return leads

    def _extract_lead_from_selenium_element(self, element) -> Optional[Dict]:
        """
        Extract lead data from a Selenium WebElement

        Args:
            element: Selenium WebElement containing lead info

        Returns:
            Lead dictionary or None
        """
        try:
            lead = {
                'name': '',
                'title': '',
                'company': '',
                'location': '',
                'linkedin_url': '',
                'email': '',
                'phone': '',
                'source': 'LinkedIn Search'
            }

            # Extract LinkedIn URL first
            try:
                link = element.find_element(By.XPATH, ".//a[contains(@href, '/in/')]")
                if link:
                    href = link.get_attribute('href')
                    lead['linkedin_url'] = href.split('?')[0] if href else ''
            except:
                pass

            # Extract name - try multiple approaches
            name_selectors = [
                ".//span[contains(@class, 'entity-result__title-text')]",
                ".//span[@aria-hidden='true']//span[1]",
                ".//a[contains(@class, 'app-aware-link')]//span[@aria-hidden='true']",
                ".//h3",
                ".//a[contains(@href, '/in/')]"
            ]

            for selector in name_selectors:
                try:
                    name_elem = element.find_element(By.XPATH, selector)
                    if name_elem:
                        name_text = name_elem.text.strip()
                        # Clean up - remove "View profile", "Connect", etc.
                        name_text = re.sub(r'(View.*profile|Connect|Message|Follow)', '', name_text, flags=re.IGNORECASE).strip()
                        name_text = ' '.join(name_text.split())  # Remove extra whitespace

                        if name_text and len(name_text) > 2 and not name_text.startswith('Aco'):  # Avoid encrypted text
                            lead['name'] = name_text
                            break
                except:
                    continue

            # Extract title/headline
            title_selectors = [
                ".//div[contains(@class, 'entity-result__primary-subtitle')]",
                ".//div[contains(@class, 'primary-subtitle')]"
            ]

            for selector in title_selectors:
                try:
                    title_elem = element.find_element(By.XPATH, selector)
                    if title_elem:
                        lead['title'] = title_elem.text.strip()
                        break
                except:
                    continue

            # Extract location/company
            location_selectors = [
                ".//div[contains(@class, 'entity-result__secondary-subtitle')]",
                ".//div[contains(@class, 'secondary-subtitle')]"
            ]

            for selector in location_selectors:
                try:
                    location_elem = element.find_element(By.XPATH, selector)
                    if location_elem:
                        text = location_elem.text.strip()
                        # Try to split into company and location
                        if '·' in text or '•' in text:
                            parts = re.split(r'[·•]', text)
                            if len(parts) >= 2:
                                lead['company'] = parts[0].strip()
                                lead['location'] = parts[1].strip()
                            else:
                                lead['location'] = parts[0].strip()
                        else:
                            lead['location'] = text
                        break
                except:
                    continue

            # If no name found but we have URL, extract from URL
            if not lead['name'] and lead['linkedin_url']:
                url_parts = lead['linkedin_url'].split('/in/')
                if len(url_parts) > 1:
                    url_name = url_parts[-1].replace('-', ' ').title().strip('/')
                    lead['name'] = url_name

            # Only return if we have at least name or URL
            if lead['name'] or lead['linkedin_url']:
                return lead

            return None

        except Exception as e:
            logger.debug(f"Error in _extract_lead_from_selenium_element: {e}")
            return None

    def _extract_leads_from_html(self, soup: BeautifulSoup, max_results: int) -> List[Dict]:
        """
        Extract lead information from LinkedIn search results HTML

        Args:
            soup: BeautifulSoup object of page HTML
            max_results: Maximum number of leads to extract

        Returns:
            List of lead dictionaries
        """
        leads = []

        try:
            # Try multiple selectors for LinkedIn search results
            # LinkedIn frequently changes their class names
            selectors = [
                ('li', 'reusable-search__result-container'),
                ('li', 'search-result'),
                ('div', 'entity-result'),
                ('li', lambda x: x and 'result' in x and 'container' in x),
                ('div', lambda x: x and 'entity' in x and 'result' in x)
            ]

            result_containers = []
            for tag, class_pattern in selectors:
                if callable(class_pattern):
                    containers = soup.find_all(tag, class_=class_pattern)
                else:
                    containers = soup.find_all(tag, class_=re.compile(class_pattern, re.IGNORECASE))

                if containers:
                    result_containers = containers
                    logger.info(f"Found {len(containers)} containers with selector: {tag}.{class_pattern}")
                    break

            if not result_containers:
                # Try finding any list items that might be results
                all_lis = soup.find_all('li')
                logger.info(f"No specific containers found. Found {len(all_lis)} total <li> elements")

                # Filter for likely result items (contain links and text)
                result_containers = [li for li in all_lis if li.find('a') and len(li.get_text(strip=True)) > 50]
                logger.info(f"Filtered to {len(result_containers)} potential result items")

            for idx, container in enumerate(result_containers[:max_results]):
                try:
                    lead = self._extract_lead_from_container(container)
                    if lead:
                        leads.append(lead)
                        logger.info(f"Extracted lead {idx+1}: {lead.get('name', 'Unknown')}")
                except Exception as e:
                    logger.warning(f"Error extracting lead {idx+1}: {e}")
                    continue

        except Exception as e:
            logger.error(f"Error extracting leads from HTML: {e}")

        return leads

    def _extract_lead_from_container(self, container) -> Optional[Dict]:
        """
        Extract lead information from a single result container

        Args:
            container: BeautifulSoup element containing lead info

        Returns:
            Lead dictionary or None
        """
        try:
            lead = {
                'name': '',
                'title': '',
                'company': '',
                'location': '',
                'linkedin_url': '',
                'email': '',
                'phone': '',
                'source': 'LinkedIn Search'
            }

            # Extract name - try multiple approaches
            name_elem = None
            name_selectors = [
                ('span', re.compile(r'entity-result__title-text|actor-name')),
                ('span', re.compile(r'name')),
                ('h3', None),
                ('a', re.compile(r'app-aware-link'))
            ]

            for tag, pattern in name_selectors:
                if pattern:
                    name_elem = container.find(tag, class_=pattern)
                else:
                    name_elem = container.find(tag)

                if name_elem:
                    name_text = name_elem.get_text(strip=True)
                    # Clean up name - remove "View profile" etc
                    name_text = re.sub(r'(View.*profile|Connect|Message|Follow)', '', name_text, flags=re.IGNORECASE).strip()
                    # Remove extra spaces and newlines
                    name_text = ' '.join(name_text.split())
                    if name_text and len(name_text) > 2:
                        lead['name'] = name_text
                        break

            # Extract LinkedIn URL - look for profile links
            link_elems = container.find_all('a', href=True)
            for link in link_elems:
                href = link.get('href', '')
                if '/in/' in href:
                    # Clean URL - remove query parameters
                    if href.startswith('http'):
                        base_url = href.split('?')[0]
                        lead['linkedin_url'] = base_url
                    else:
                        # Relative URL
                        base_url = 'https://www.linkedin.com' + href.split('?')[0]
                        lead['linkedin_url'] = base_url
                    break

            # Extract all text content and parse it
            all_text = container.get_text(separator='\n', strip=True)
            lines = [line.strip() for line in all_text.split('\n') if line.strip()]

            # Try to extract title (usually appears after name)
            title_patterns = [
                re.compile(r'entity-result__primary-subtitle|headline'),
                re.compile(r'subtitle')
            ]

            for pattern in title_patterns:
                title_elem = container.find('div', class_=pattern)
                if title_elem:
                    lead['title'] = title_elem.get_text(strip=True)
                    break

            # If no title found, try to extract from text lines
            if not lead['title'] and len(lines) > 1:
                # Title is usually the second or third line
                for line in lines[1:4]:
                    if line and line != lead['name'] and len(line) < 200:
                        # Check if it looks like a title (not a URL, not too long)
                        if 'http' not in line.lower() and '•' not in line:
                            lead['title'] = line
                            break

            # Extract location and company
            secondary_elem = container.find('div', class_=re.compile(r'entity-result__secondary-subtitle|location'))
            if secondary_elem:
                secondary_text = secondary_elem.get_text(strip=True)
                # Try to split location and company
                if '·' in secondary_text or '•' in secondary_text:
                    parts = re.split(r'[·•]', secondary_text)
                    if len(parts) >= 2:
                        lead['company'] = parts[0].strip()
                        lead['location'] = parts[1].strip()
                    else:
                        lead['location'] = parts[0].strip()
                else:
                    lead['location'] = secondary_text

            # Try to extract company from various sources
            if not lead['company']:
                # Look in text for "at Company" or "Company •"
                for line in lines:
                    company_match = re.search(r'(?:at|@)\s+([^•·\n]{3,50})', line)
                    if company_match:
                        lead['company'] = company_match.group(1).strip()
                        break

            # Debug: log what we extracted
            if lead['name'] or lead['linkedin_url']:
                logger.debug(f"Extracted: {lead['name']} - {lead['title']} @ {lead['company']}")

            # Only return if we have at least name or URL
            if lead['name'] or lead['linkedin_url']:
                # If we have URL but no name, extract name from URL
                if not lead['name'] and lead['linkedin_url']:
                    url_name = lead['linkedin_url'].split('/in/')[-1].replace('-', ' ').title()
                    lead['name'] = url_name

                return lead

            return None

        except Exception as e:
            logger.warning(f"Error extracting lead from container: {e}")
            return None

    def scrape_profile_urls(self, profile_urls: List[str], max_results: int = 10) -> List[Dict]:
        """
        Scrape multiple LinkedIn profile URLs

        Args:
            profile_urls: List of LinkedIn profile URLs
            max_results: Maximum number of profiles to scrape

        Returns:
            List of lead dictionaries
        """
        leads = []

        try:
            # Create driver if not exists
            if not self.driver:
                self.driver = self._create_driver()
                self._set_session_cookie()

            for idx, url in enumerate(profile_urls[:max_results]):
                try:
                    logger.info(f"Scraping profile {idx+1}/{len(profile_urls[:max_results])}: {url}")
                    lead = self._scrape_single_profile(url)
                    if lead:
                        leads.append(lead)

                    # Random delay between profiles
                    self._random_delay(3, 6)

                except Exception as e:
                    logger.warning(f"Error scraping profile {url}: {e}")
                    continue

        except Exception as e:
            logger.error(f"Error scraping profile URLs: {e}")

        return leads

    def _scrape_single_profile(self, profile_url: str) -> Optional[Dict]:
        """
        Scrape a single LinkedIn profile

        Args:
            profile_url: LinkedIn profile URL

        Returns:
            Lead dictionary or None
        """
        try:
            self.driver.get(profile_url)
            self._random_delay(2, 4)

            # Check if we're logged in
            if "authwall" in self.driver.current_url or "login" in self.driver.current_url:
                logger.error("Not authenticated - session cookie may be invalid")
                return None

            # Scroll to load full profile
            self._human_like_scroll(400)
            self._random_delay(1, 2)

            # Get page source
            page_source = self.driver.page_source
            soup = BeautifulSoup(page_source, 'html.parser')

            # Extract profile information
            lead = {
                'name': '',
                'title': '',
                'company': '',
                'location': '',
                'linkedin_url': profile_url,
                'email': '',
                'phone': '',
                'source': 'LinkedIn Profile'
            }

            # Extract name
            name_elem = soup.find('h1', class_=re.compile(r'text-heading'))
            if name_elem:
                lead['name'] = name_elem.get_text(strip=True)

            # Extract title
            title_elem = soup.find('div', class_=re.compile(r'text-body-medium'))
            if title_elem:
                lead['title'] = title_elem.get_text(strip=True)

            # Extract location
            location_elem = soup.find('span', class_=re.compile(r'text-body-small inline'))
            if location_elem:
                lead['location'] = location_elem.get_text(strip=True)

            return lead if lead['name'] else None

        except Exception as e:
            logger.error(f"Error scraping profile {profile_url}: {e}")
            return None

    def close(self):
        """Close the browser driver"""
        if self.driver:
            try:
                self.driver.quit()
                logger.info("Browser closed")
            except Exception as e:
                logger.warning(f"Error closing browser: {e}")
            finally:
                self.driver = None

    def __enter__(self):
        """Context manager entry"""
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit"""
        self.close()
