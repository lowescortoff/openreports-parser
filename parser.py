import os
import pandas as pd
from imapclient import IMAPClient
import email
from firebase_admin import credentials, initialize_app, db
from datetime import datetime
from io import BytesIO
import base64
import json

# ===== EMAIL =====
IMAP_SERVER = "imap.yourmail.com"
EMAIL_USER = os.environ["EMAIL_USER"]
EMAIL_PASS = os.environ["EMAIL_PASS"]
MAIL_FOLDER = "INBOX"

# ===== FIREBASE =====
FIREBASE_DB_URL = "https://your-project-id.firebaseio.com/"
FIREBASE_KEY = json.loads(
    base64.b64decode(os.environ["FIREBASE_KEY"])
)

cred = credentials.Certificate(FIREBASE_KEY)
initialize_app(cred, {"databaseURL": FIREBASE_DB_URL})

def main():
    with IMAPClient(IMAP_SERVER) as server:
        server.login(EMAIL_USER, EMAIL_PASS)
        server.select_folder(MAIL_FOLDER)

        messages = server.search(['UNSEEN'])
        if not messages:
            print("No new reports")
            return

        msgid = messages[-1]
        raw = server.fetch(msgid, ['RFC822'])[msgid][b'RFC822']
        msg = email.message_from_bytes(raw)

        for part in msg.walk():
            if part.get_content_disposition() == 'attachment':
                if part.get_filename().endswith('.xlsx'):
                    excel = part.get_payload(decode=True)

                    df = pd.read_excel(BytesIO(excel))
                    df = df.fillna("")

                    payload = {
                        "updated": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                        "rows": df.to_dict(orient="records")
                    }

                    db.reference("reports").set(payload)
                    print("Firebase updated")

if __name__ == "__main__":
    main()
