# À lancer UNE fois sur ton PC : python get_token.py  (client_secret.json = client OAuth "Application de bureau")
from google_auth_oauthlib.flow import InstalledAppFlow
f = InstalledAppFlow.from_client_secrets_file("client_secret.json", ["https://www.googleapis.com/auth/youtube.upload"])
c = f.run_local_server(port=0, access_type="offline", prompt="consent")
print("\nYT_CLIENT_ID     =", c.client_id)
print("YT_CLIENT_SECRET =", c.client_secret)
print("YT_REFRESH_TOKEN =", c.refresh_token)
