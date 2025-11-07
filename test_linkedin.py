#!/usr/bin/env python3
"""
Test script for LinkedIn URL parsing functionality
"""

import requests
import json

def test_linkedin_url_parsing():
    """Test the LinkedIn URL parsing API"""
    url = "http://localhost:5001/api/parse-linkedin-urls"
    
    # Test with sample LinkedIn URLs
    test_urls = [
        "https://linkedin.com/in/williamhgates",
        "https://linkedin.com/in/jeffweiner08",
        "https://linkedin.com/in/satyanadella"
    ]
    
    print("🧪 Testing LinkedIn URL Parsing")
    print("=" * 50)
    
    try:
        response = requests.post(url, json={
            "linkedin_urls": test_urls,
            "max_results": 3
        }, timeout=60)
        
        if response.status_code == 200:
            data = response.json()
            
            if data['success']:
                leads = data['leads']
                print(f"✅ Successfully parsed {len(leads)} LinkedIn profiles")
                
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

if __name__ == "__main__":
    print("Make sure the Flask app is running on port 5001")
    test_linkedin_url_parsing()
