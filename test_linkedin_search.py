#!/usr/bin/env python3
"""
Test script for LinkedIn Search URL parsing functionality
"""

import requests
import json

def test_linkedin_search_parsing():
    """Test the LinkedIn search URL parsing API"""
    url = "http://localhost:5001/api/parse-linkedin-search"
    
    # Test with a sample LinkedIn search URL
    test_search_url = "https://linkedin.com/search/results/people/?keywords=software%20engineer%20san%20francisco"
    
    print("🧪 Testing LinkedIn Search URL Parsing")
    print("=" * 50)
    print(f"Search URL: {test_search_url}")
    print()
    
    try:
        response = requests.post(url, json={
            "search_url": test_search_url,
            "max_results": 5
        }, timeout=60)
        
        if response.status_code == 200:
            data = response.json()
            
            if data['success']:
                leads = data['leads']
                print(f"✅ Successfully parsed {len(leads)} leads from LinkedIn search")
                
                for i, lead in enumerate(leads, 1):
                    print(f"\n{i}. {lead['name']}")
                    print(f"   Title: {lead['title']}")
                    print(f"   Company: {lead['company']}")
                    print(f"   Location: {lead['location']}")
                    if lead['email']:
                        print(f"   Email: {lead['email']}")
                    if lead['phone']:
                        print(f"   Phone: {lead['phone']}")
                    print(f"   LinkedIn: {lead['linkedin_url']}")
                    print(f"   Source: {lead['source']}")
            else:
                print(f"❌ Error: {data.get('error', 'Unknown error')}")
        else:
            print(f"❌ HTTP {response.status_code}: {response.text}")
            
    except requests.exceptions.Timeout:
        print("⏰ Request timed out - LinkedIn may be blocking requests")
    except Exception as e:
        print(f"❌ Error: {e}")

def show_instructions():
    """Show instructions for getting LinkedIn search URLs"""
    print("\n" + "=" * 50)
    print("📋 How to get LinkedIn Search URLs:")
    print("=" * 50)
    print("1. Go to LinkedIn.com and log in to your account")
    print("2. Click on the search bar at the top")
    print("3. Select 'People' from the dropdown")
    print("4. Enter your search criteria (e.g., 'software engineer san francisco')")
    print("5. Click search")
    print("6. Copy the URL from your browser's address bar")
    print("7. Paste it into the LinkedIn Search tab in the app")
    print("\nExample search URL:")
    print("https://linkedin.com/search/results/people/?keywords=software%20engineer%20san%20francisco")

if __name__ == "__main__":
    print("Make sure the Flask app is running on port 5001")
    test_linkedin_search_parsing()
    show_instructions()
