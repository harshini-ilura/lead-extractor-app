# LinkedIn API Setup Guide

## 🔧 **How to Connect Your LinkedIn Account (Secure Method)**

### **Step 1: Create LinkedIn Developer App**

1. Go to [LinkedIn Developers](https://www.linkedin.com/developers/)
2. Click "Create App"
3. Fill in the required information:
   - **App name**: Lead Extractor
   - **LinkedIn Page**: Select your company page
   - **Privacy Policy URL**: `http://localhost:5001/privacy`
   - **App logo**: Upload a logo

### **Step 2: Configure OAuth Settings**

1. In the "Auth" tab, add this redirect URI:
   ```
   http://localhost:5001/auth/linkedin/callback
   ```

2. Copy your **Client ID** and **Client Secret**

### **Step 3: Request API Access**

1. In the "Products" tab, request access to:
   - **Sign In with LinkedIn**
   - **Share on LinkedIn**

2. For People Search API (optional):
   - Apply for additional permissions
   - Provide business justification
   - Wait for LinkedIn approval

### **Step 4: Update Configuration**

1. Open `config.py` in your project
2. Update the LinkedIn OAuth section:
   ```python
   LINKEDIN_OAUTH = {
       "enabled": True,
       "client_id": "YOUR_CLIENT_ID",
       "client_secret": "YOUR_CLIENT_SECRET",
       "redirect_uri": "http://localhost:5001/auth/linkedin/callback",
       "scope": "r_liteprofile r_emailaddress"
   }
   ```

### **Step 5: Test the Integration**

1. Start your app: `python app.py`
2. Go to `http://localhost:5001`
3. Click "Connect LinkedIn Account"
4. Authorize the app
5. Use LinkedIn search functionality

## ⚠️ **Important Notes:**

- **Security**: This method is secure and doesn't store your password
- **Compliance**: Follows LinkedIn's Terms of Service
- **Permissions**: Only accesses data you explicitly authorize
- **Revocable**: You can revoke access anytime from LinkedIn settings

## 🚀 **Alternative Solutions:**

If LinkedIn API setup is complex, consider:

1. **LinkedIn Sales Navigator**: Official LinkedIn tool for lead generation
2. **LinkedIn Premium**: Enhanced search capabilities
3. **Third-party Tools**: Legitimate LinkedIn data providers
4. **Manual Process**: Use the app's built-in search with manual LinkedIn profile URLs

## 📞 **Support:**

If you need help with setup:
1. Check LinkedIn Developer Documentation
2. Contact LinkedIn Developer Support
3. Use the app's built-in search functionality as an alternative
