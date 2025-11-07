#!/usr/bin/env python3
"""
Test script for the Lead Extractor application
"""

import requests
import json
import time

def test_lead_extraction():
    """Test the lead extraction API"""
    url = "http://localhost:5001/api/extract-leads"
    
    test_cases = [
        {
            "job_title": "Software Engineer",
            "location": "San Francisco",
            "max_results": 5
        },
        {
            "job_title": "Marketing Manager", 
            "location": "New York",
            "max_results": 3
        }
    ]
    
    for i, test_case in enumerate(test_cases, 1):
        print(f"\n=== Test Case {i} ===")
        print(f"Searching for: {test_case['job_title']} in {test_case['location']}")
        
        try:
            response = requests.post(url, json=test_case, timeout=60)
            
            if response.status_code == 200:
                data = response.json()
                
                if data['success']:
                    leads = data['leads']
                    print(f"✅ Found {len(leads)} leads")
                    
                    for j, lead in enumerate(leads[:3], 1):  # Show first 3
                        print(f"  {j}. {lead['name']} - {lead['company']}")
                        if lead['email']:
                            print(f"     Email: {lead['email']}")
                        if lead['phone']:
                            print(f"     Phone: {lead['phone']}")
                        print(f"     Source: {lead['source']}")
                        print()
                else:
                    print(f"❌ Error: {data.get('error', 'Unknown error')}")
            else:
                print(f"❌ HTTP {response.status_code}: {response.text}")
                
        except requests.exceptions.Timeout:
            print("⏰ Request timed out - this is normal for real scraping")
        except Exception as e:
            print(f"❌ Error: {e}")
        
        time.sleep(2)  # Wait between tests

if __name__ == "__main__":
    print("🧪 Testing Lead Extractor Application")
    print("Make sure the Flask app is running on port 5001")
    print("=" * 50)
    
    test_lead_extraction()
    
    print("\n" + "=" * 50)
    print("✅ Test completed!")
