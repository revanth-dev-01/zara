"""Google Calendar tool — graceful stub if not configured."""
from pathlib import Path

TOKEN_PATH = Path.home() / "zara" / "google_token.json"


def get_calendar_events(date: str = "today") -> str:
    if not TOKEN_PATH.exists():
        return "Google Calendar not configured. Add your Google OAuth token to ~/zara/google_token.json to enable this feature."

    try:
        from google.oauth2.credentials import Credentials
        from googleapiclient.discovery import build
        from datetime import datetime, timezone

        creds = Credentials.from_authorized_user_file(str(TOKEN_PATH))
        service = build("calendar", "v3", credentials=creds)

        now = datetime.now(timezone.utc).isoformat()
        events_result = (
            service.events()
            .list(
                calendarId="primary",
                timeMin=now,
                maxResults=10,
                singleEvents=True,
                orderBy="startTime",
            )
            .execute()
        )
        events = events_result.get("items", [])
        if not events:
            return "No upcoming events."

        lines = []
        for e in events:
            start = e["start"].get("dateTime", e["start"].get("date", ""))
            lines.append(f"- {start}: {e.get('summary', '(no title)')}")
        return "\n".join(lines)

    except Exception as e:
        return f"Calendar error: {e}"
