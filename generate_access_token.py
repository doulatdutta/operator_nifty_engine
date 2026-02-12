
import requests
import urllib.parse

print("--- Upstox Access Token Generator ---")


try:
    import config.upstox_config as cfg
    API_KEY = getattr(cfg, 'API_KEY', '')
    API_SECRET = getattr(cfg, 'API_SECRET', '')
    REDIRECT_URI = getattr(cfg, 'REDIRECT_URI', '')
    ACCESS_TOKEN = getattr(cfg, 'ACCESS_TOKEN', '')
    print("Attempted to load credentials from config/upstox_config.py")
except ImportError:
    print("Could not load config/upstox_config.py")
    API_KEY = ''
    API_SECRET = ''
    REDIRECT_URI = ''

if not API_KEY:
    API_KEY = input("Enter API Key (Client ID): ").strip()
if not API_SECRET:
    API_SECRET = input("Enter API Secret: ").strip()
if not REDIRECT_URI:
    default_uri = 'https://localhost:8080'
    ri = input(f"Enter Redirect URI (default: {default_uri}): ").strip()
    REDIRECT_URI = ri if ri else default_uri

# 1. Generate Auth URL
auth_url = f"https://api.upstox.com/v2/login/authorization/dialog?response_type=code&client_id={API_KEY}&redirect_uri={REDIRECT_URI}"

print(f"\n1. Open this URL in your browser:\n{auth_url}\n")
print("2. Login to Upstox.")
print("3. You will be redirected to a page (likely error page if localhost). check the URL bar.")
print("4. Copy the 'code' parameter from the URL (e.g., ...?code=XXXXX&...)")

code = input("\nEnter the code here: ").strip()

# 2. Exchange Code for Token
url = 'https://api.upstox.com/v2/login/authorization/token'
headers = {
    'accept': 'application/json',
    'Content-Type': 'application/x-www-form-urlencoded',
}

data = {
    'code': code,
    'client_id': API_KEY,
    'client_secret': API_SECRET,
    'redirect_uri': REDIRECT_URI,
    'grant_type': 'authorization_code',
}

try:
    response = requests.post(url, headers=headers, data=data)
    response.raise_for_status()
    json_response = response.json()
    
    access_token = json_response.get('access_token')
    
    if access_token:
        print("\n--- SUCCESS! ---")
        print("\nNew Access Token:")
        print(access_token)
        print("\nPlease update config/upstox_config.py with this new token.")
    else:
        print("\nError: No access token found in response.")
        print(json_response)
        
except Exception as e:
    print(f"\nError exchanging token: {e}")
    if 'response' in locals():
        print(response.text)
