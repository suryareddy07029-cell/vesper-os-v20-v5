"""YouTube Data API v3 Resumable Video Uploader (Safety-Gated)."""

from pathlib import Path
from typing import Any, Dict


def upload_video_resumable(
    client_secret_file: Path,
    video_file: Path,
    title: str,
    description: str = "Uploaded via VESPER OS",
    privacy: str = "private",
) -> Dict[str, Any]:
    if not client_secret_file.exists():
        return {"status": "needs_oauth", "message": f"Place Google OAuth '{client_secret_file.name}' in project root to upload to YouTube."}
    if not video_file.exists():
        return {"status": "missing_video", "message": f"Video file not found: {video_file}"}
    try:
        from google_auth_oauthlib.flow import InstalledAppFlow  # type: ignore
        from googleapiclient.discovery import build  # type: ignore
        from googleapiclient.http import MediaFileUpload  # type: ignore

        scopes = ["https://www.googleapis.com/auth/youtube.upload"]
        flow = InstalledAppFlow.from_client_secrets_file(str(client_secret_file), scopes)
        creds = flow.run_local_server(port=0)
        yt = build("youtube", "v3", credentials=creds)
        req = yt.videos().insert(
            part="snippet,status",
            body={"snippet": {"title": title, "description": description, "categoryId": "28"}, "status": {"privacyStatus": privacy}},
            media_body=MediaFileUpload(str(video_file), chunksize=-1, resumable=True),
        )
        response = None
        while response is None:
            _, response = req.next_chunk()
        return {"status": "uploaded", "video_id": response.get("id"), "url": f"https://youtu.be/{response.get('id')}"}
    except ImportError:
        return {"status": "needs_sdk", "message": "Install `google-api-python-client` and `google-auth-oauthlib` to execute live YouTube uploads."}
