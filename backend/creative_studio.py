"""Creative Studio: Cloud AI Motion Video (Veo / Kling / Runway) + Offline FFmpeg MP4/SVG + YouTube Upload."""

from datetime import datetime, timezone
import os
from pathlib import Path
import shutil
import subprocess
from typing import Any, Dict
import uuid
import httpx

from backend.config import settings
from backend.youtube_uploader import upload_video_resumable


class CreativeStudio:
    def __init__(self):
        self.jobs: Dict[str, Dict[str, Any]] = {}
        self.out_dir = settings.EXPORTS_DIR / "studio"
        self.out_dir.mkdir(parents=True, exist_ok=True)

    async def create_motion_video(self, prompt: str, duration_sec: int = 5) -> Dict[str, Any]:
        job_id = f"vid_{uuid.uuid4().hex[:8]}"
        provider = settings.AI_VIDEO_PROVIDER.lower()
        api_key = settings.AI_VIDEO_API_KEY

        if api_key:
            try:
                async with httpx.AsyncClient(timeout=45.0) as client:
                    if provider == "veo":
                        url = f"https://generativelanguage.googleapis.com/v1beta/models/veo-2.0-generate-001:predictLongRunning?key={api_key}"
                        r = await client.post(url, json={"instances": [{"prompt": prompt}], "parameters": {"aspectRatio": "16:9", "durationSeconds": duration_sec}})
                        r.raise_for_status()
                        op = r.json().get("name", job_id)
                        return {"job_id": op, "type": "ai_motion_video", "provider": "veo", "status": "submitted_live", "note": f"Veo motion video job submitted ({op})."}
                    if provider == "runway":
                        r = await client.post("https://api.dev.runwayml.com/v1/text_to_video", headers={"Authorization": f"Bearer {api_key}", "X-Runway-Version": "2024-11-06"}, json={"promptText": prompt, "duration": duration_sec, "ratio": "1280:720"})
                        r.raise_for_status()
                        return {"job_id": r.json().get("id", job_id), "type": "ai_motion_video", "provider": "runway", "status": "submitted_live", "note": "Runway motion video job submitted."}
                    if provider == "kling":
                        r = await client.post("https://api.klingai.com/v1/videos/text2video", headers={"Authorization": f"Bearer {api_key}"}, json={"prompt": prompt, "duration": str(duration_sec)})
                        r.raise_for_status()
                        return {"job_id": r.json().get("data", {}).get("task_id", job_id), "type": "ai_motion_video", "provider": "kling", "status": "submitted_live", "note": "Kling motion video job submitted."}
            except Exception as exc:
                note_prefix = f"Cloud provider ({provider}) unreachable ({exc}); fell back offline. "
        else:
            note_prefix = ""

        # Offline local FFmpeg preview MP4 fallback
        out_file = f"{job_id}_offline.mp4"
        out_path = self.out_dir / out_file
        if shutil.which("ffmpeg"):
            subprocess.run(
                [
                    "ffmpeg", "-y", "-f", "lavfi", "-i", f"color=c=#050912:s=1280x720:d={duration_sec}",
                    "-vf", f"drawtext=text='VESPER STUDIO\: {prompt[:40]}':fontcolor=00e5ff:fontsize=36:x=(w-text_w)/2:y=(h-text_h)/2",
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", str(out_path),
                ],
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=30,
            )
            return {"job_id": job_id, "type": "ai_motion_video", "provider": "offline_ffmpeg", "file": out_file, "status": "rendered_offline_mp4", "note": f"{note_prefix}Rendered offline MP4 ({out_file})."}

        return {"job_id": job_id, "type": "ai_motion_video", "provider": provider, "status": "staged", "note": f"{note_prefix}Install FFmpeg for offline MP4 or set AI_VIDEO_API_KEY in .env."}

    async def create_image(self, prompt: str) -> Dict[str, Any]:
        job_id = f"img_{uuid.uuid4().hex[:8]}"
        svg_file = f"{job_id}.svg"
        (self.out_dir / svg_file).write_text(
            f'<svg xmlns="http://www.w3.org/2000/svg" width="800" height="450" viewBox="0 0 800 450">'
            f'<rect width="800" height="450" fill="#050912"/><circle cx="400" cy="200" r="110" fill="none" stroke="#00e5ff" stroke-width="3"/>'
            f'<text x="400" y="365" fill="#e6f4ff" font-family="sans-serif" font-size="22" text-anchor="middle">{prompt[:55]}</text></svg>',
            encoding="utf-8",
        )
        return {"job_id": job_id, "type": "ai_image", "file": svg_file, "status": "rendered_offline_svg", "note": f"Generated offline visual '{svg_file}'."}

    async def publish_youtube(self, instruction: str, video_file: str | None = None) -> Dict[str, Any]:
        secret = Path(os.getenv("YOUTUBE_CLIENT_SECRET_FILE", "./client_secret.json"))
        target_vid = (self.out_dir / video_file) if video_file else next(self.out_dir.glob("*.mp4"), Path("missing.mp4"))
        res = upload_video_resumable(secret, target_vid, title=instruction[:90])
        return {"status": res["status"], "note": res.get("message") or res.get("url", "Uploaded")}
