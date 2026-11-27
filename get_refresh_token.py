"""Run ONCE on your own computer to get YT_REFRESH_TOKEN.

  pip install google-auth-oauthlib
  python get_refresh_token.py client_secret.json

Then add YT_CLIENT_ID, YT_CLIENT_SECRET, YT_REFRESH_TOKEN as GitHub repo secrets.
"""
import json
import sys

from google_auth_oauthlib.flow import InstalledAppFlow

flow = InstalledAppFlow.from_client_secrets_file(
    sys.argv[1], scopes=["https://www.googleapis.com/auth/youtube.upload"])
creds = flow.run_local_server(port=0, access_type="offline", prompt="consent")
info = json.load(open(sys.argv[1]))["installed"]
print("YT_CLIENT_ID     =", info["client_id"])
print("YT_CLIENT_SECRET =", info["client_secret"])
print("YT_REFRESH_TOKEN =", creds.refresh_token)
