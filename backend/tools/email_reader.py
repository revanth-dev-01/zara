"""Gmail priority email tool — graceful stub if not configured."""
from pathlib import Path

TOKEN_PATH = Path.home() / "zara" / "google_token.json"


def get_priority_emails(count: int = 5) -> str:
    if not TOKEN_PATH.exists():
        return "Gmail not configured. Add your Google OAuth token to ~/zara/google_token.json to enable this feature."

    try:
        from google.oauth2.credentials import Credentials
        from googleapiclient.discovery import build
        import base64

        creds = Credentials.from_authorized_user_file(str(TOKEN_PATH))
        service = build("gmail", "v1", credentials=creds)

        results = (
            service.users()
            .messages()
            .list(userId="me", q="is:unread is:important", maxResults=count)
            .execute()
        )
        messages = results.get("messages", [])
        if not messages:
            return "No priority unread emails."

        summaries = []
        for msg in messages:
            detail = service.users().messages().get(userId="me", id=msg["id"], format="metadata",
                metadataHeaders=["Subject", "From"]).execute()
            headers = {h["name"]: h["value"] for h in detail["payload"]["headers"]}
            summaries.append(f"From: {headers.get('From', '?')} | {headers.get('Subject', '(no subject)')}")

        return "\n".join(summaries)

    except Exception as e:
        return f"Gmail error: {e}"
