"""
Secure LinkedIn API Integration
This provides a safe way to connect with LinkedIn using OAuth 2.0
"""

from flask import Flask, request, jsonify, session, redirect, url_for
import requests
import json
import logging
from urllib.parse import urlencode, parse_qs, urlparse
import secrets

logger = logging.getLogger(__name__)

class LinkedInOAuth:
    def __init__(self, client_id, client_secret, redirect_uri):
        self.client_id = client_id
        self.client_secret = client_secret
        self.redirect_uri = redirect_uri
        self.auth_url = "https://www.linkedin.com/oauth/v2/authorization"
        self.token_url = "https://www.linkedin.com/oauth/v2/accessToken"
        self.api_base_url = "https://api.linkedin.com/v2"
    
    def get_auth_url(self):
        """Generate LinkedIn OAuth authorization URL"""
        state = secrets.token_urlsafe(32)
        session['linkedin_state'] = state

        params = {
            'response_type': 'code',
            'client_id': self.client_id,
            'redirect_uri': self.redirect_uri,
            'state': state,
            'scope': 'openid profile email'  # Updated to OpenID Connect scopes
        }

        auth_url = f"{self.auth_url}?{urlencode(params)}"
        return auth_url
    
    def exchange_code_for_token(self, authorization_code, state):
        """Exchange authorization code for access token"""
        if state != session.get('linkedin_state'):
            raise ValueError("Invalid state parameter")
        
        data = {
            'grant_type': 'authorization_code',
            'code': authorization_code,
            'redirect_uri': self.redirect_uri,
            'client_id': self.client_id,
            'client_secret': self.client_secret
        }
        
        headers = {'Content-Type': 'application/x-www-form-urlencoded'}
        
        try:
            response = requests.post(self.token_url, data=data, headers=headers)
            if response.status_code == 200:
                token_data = response.json()
                session['linkedin_access_token'] = token_data.get('access_token')
                return True
            else:
                logger.error(f"Token exchange failed: {response.text}")
                return False
        except Exception as e:
            logger.error(f"Error exchanging code for token: {e}")
            return False
    
    def get_profile_info(self):
        """Get basic profile information"""
        if not session.get('linkedin_access_token'):
            return None

        headers = {
            'Authorization': f'Bearer {session["linkedin_access_token"]}',
            'Content-Type': 'application/json'
        }

        try:
            # Use OpenID Connect userinfo endpoint
            profile_url = f"{self.api_base_url}/userinfo"
            response = requests.get(profile_url, headers=headers)

            if response.status_code == 200:
                return response.json()
            else:
                logger.error(f"Profile request failed: {response.text}")
                return None
        except Exception as e:
            logger.error(f"Error getting profile: {e}")
            return None

def get_linkedin_setup_instructions():
    """Return instructions for setting up LinkedIn API"""
    return """
    🔧 LinkedIn API Setup Instructions:
    
    1. Go to https://www.linkedin.com/developers/
    2. Click "Create App"
    3. Fill in the required information:
       - App name: Lead Extractor
       - LinkedIn Page: Select your company page
       - Privacy Policy URL: http://localhost:5001/privacy
       - App logo: Upload a logo
    4. In the "Products" tab, request access to:
       - Sign In with LinkedIn
       - Share on LinkedIn
    5. In the "Auth" tab, add this redirect URI:
       http://localhost:5001/auth/linkedin/callback
    6. Copy your Client ID and Client Secret
    7. Update the config.py file with your credentials
    
    ⚠️ Important Notes:
    - LinkedIn's People Search API requires special approval
    - You may need to apply for additional permissions
    - Consider using LinkedIn Sales Navigator for lead generation
    - This approach is secure and compliant with LinkedIn's terms
    """
