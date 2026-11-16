"""Create an original, narrated animal-comedy YouTube Short from licensed Pexels footage."""
from __future__ import annotations

import os
import random
import shutil
import subprocess
import tempfile
import textwrap
from pathlib import Path

import requests
from gtts import gTTS
from PIL import Image, ImageDraw, ImageFont
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

PEXELS_API_KEY = (os.getenv("PEXELS_API_KEY") or "").strip()
YOUTUBE_CLIENT_ID = (os.getenv("YOUTUBE_CLIENT_ID") or "").strip()
YOUTUBE_CLIENT_SECRET = (os.getenv("YOUTUBE_CLIENT_SECRET") or "").strip()
YOUTUBE_REFRESH_TOKEN = (os.getenv("YOUTUBE_REFRESH_TOKEN") or "").strip()
PRIVACY = (os.getenv("YOUTUBE_PRIVACY_STATUS") or "private").strip().lower()
DRY_RUN = (os.getenv("DRY_RUN") or "").strip().lower() in {"1", "true", "yes"}
MAX_BYTES = 100 * 1024 * 1024

# Original short scripts: hook + tiny story + punchline. All narration is newly generated.
STORIES = [
    {"animal": "cat", "query": "funny cat playing", "hook": "HE HAD ONE JOB...", "line": "The cat was hired to guard the snacks. Five minutes later, the evidence was gone.", "punch": "CASE CLOSED. BY THE CAT."},
    {"animal": "dog", "query": "funny dog puppy playing", "hook": "THE GOOD BOY PLAN", "line": "He promised to behave while home alone. Then he saw the sofa looking suspiciously chewable.", "punch": "THE SOFA LOST."},
    {"animal": "parrot", "query": "funny parrot talking", "hook": "WHO TAUGHT HIM THAT?", "line": "The parrot learned one phrase from the family. Now he uses it every time the Wi-Fi stops.", "punch": "IT WAS THE ROUTER."},
    {"animal": "hamster", "query": "hamster running wheel", "hook": "BIG DREAMS. TINY LEGS.", "line": "He trained all night for the big race. The finish line was three inches away. He took a snack break.", "punch": "LEGENDARY DETOUR."},
    {"animal": "goat", "query": "funny baby goat jumping", "hook": "THE NEW BOSS ARRIVED", "line": "Everyone said the farm needed a manager. Then this goat showed up and started headbutting the schedule.", "punch": "PROMOTED TO CEO."},
    {"animal": "duck", "query": "funny duck walking", "hook": "IMPORTANT BUSINESS", "line": "The duck waddled into the meeting, ignored every question, and left with the only sandwich.", "punch": "MEETING ADJOURNED."},
    {"animal": "raccoon", "query": "raccoon funny animal", "hook": "MIDNIGHT SNACK MISSION", "line": "The raccoon had a perfect plan to steal one cookie. The cookie jar had other plans.", "punch": "MISSION: CRUMB POSSIBLE."},
    {"animal": "penguin", "query": "penguin walking funny", "hook": "CONFIDENCE: 100%", "line": "He marched toward the ocean like a champion. One tiny slip later, he invented a new dance move.", "punch": "STICK THE LANDING!"}
]

def require_env() -> None:
    required = [("PEXELS_API_KEY", PEXELS_API_KEY)]
    if not DRY_RUN:
        required.extend([
            ("YOUTUBE_CLIENT_ID", YOUTUBE_CLIENT_ID),
            ("YOUTUBE_CLIENT_SECRET", YOUTUBE_CLIENT_SECRET),
            ("YOUTUBE_REFRESH_TOKEN", YOUTUBE_REFRESH_TOKEN),
        ])
    missing = [key for key, value in required if not value]
    if missing:
        raise RuntimeError("Missing GitHub Actions secrets: " + ", ".join(missing))
    if PRIVACY not in {"private", "unlisted", "public"}:
        raise RuntimeError("YOUTUBE_PRIVACY_STATUS must be private, unlisted or public.")
    for command in ("ffmpeg", "ffprobe"):
        if not __import__("shutil").which(command):
            raise RuntimeError(f"{command} is not installed.")

def search_clip(query: str) -> dict:
    response = requests.get(
        "https://api.pexels.com/videos/search",
        headers={"Authorization": PEXELS_API_KEY},
        params={"query": query, "per_page": 30, "orientation": "portrait"},
        timeout=30,
    )
    response.raise_for_status()
    candidates = []
    for video in response.json().get("videos", []):
        if not video.get("id") or int(video.get("duration") or 0) < 8:
            continue
        files = [f for f in video.get("video_files", [])
                 if f.get("link") and int(f.get("height") or 0) > int(f.get("width") or 0)]
        if not files:
            continue
        preferred = [f for f in files if int(f.get("height") or 0) >= 1280]
        chosen = max(preferred or files, key=lambda f: int(f.get("height") or 0))
        candidates.append({"id": video["id"], "url": chosen["link"], "duration": video.get("duration")})
    if not candidates:
        raise RuntimeError(f"No suitable portrait Pexels clip found for: {query}")
    return random.choice(candidates)

def download(url: str, path: Path) -> None:
    total = 0
    with requests.get(url, stream=True, timeout=(20, 90)) as response:
        response.raise_for_status()
        with path.open("wb") as out:
            for chunk in response.iter_content(1024 * 1024):
                if not chunk:
                    continue
                total += len(chunk)
                if total > MAX_BYTES:
                    raise RuntimeError("Selected clip exceeded the 100 MB safety limit.")
                out.write(chunk)
    if total == 0:
        raise RuntimeError("Pexels returned an empty video.")

def make_overlay(path: Path, hook: str, punch: str) -> None:
    image = Image.new("RGBA", (1080, 1920), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)
    font_path = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
    font = ImageFont.truetype(font_path, 66) if Path(font_path).exists() else ImageFont.load_default()
    small = ImageFont.truetype(font_path, 43) if Path(font_path).exists() else ImageFont.load_default()
    draw.rounded_rectangle((55, 90, 1025, 330), radius=42, fill=(0, 0, 0, 175))
    draw.rounded_rectangle((55, 1510, 1025, 1810), radius=42, fill=(0, 0, 0, 185))
    def centered(text: str, y: int, use_font, max_width: int = 900) -> None:
        lines = textwrap.wrap(text, width=22 if use_font == font else 28)
        line_heights = [draw.textbbox((0, 0), line, font=use_font)[3] for line in lines]
        total_h = sum(line_heights) + max(0, len(lines)-1) * 14
        current_y = y - total_h // 2
        for line, height in zip(lines, line_heights):
            box = draw.textbbox((0, 0), line, font=use_font)
            x = (1080 - (box[2] - box[0])) // 2
            draw.text((x, current_y), line, font=use_font, fill=(255, 255, 255, 255), stroke_width=2, stroke_fill=(0, 0, 0, 255))
            current_y += height + 14
    centered(hook, 210, font)
    centered(punch, 1660, small)
    image.save(path)

def render(clip: Path, audio: Path, overlay: Path, output: Path, duration: int) -> None:
    command = [
        "ffmpeg", "-y", "-stream_loop", "-1", "-i", str(clip), "-i", str(audio),
        "-loop", "1", "-i", str(overlay), "-t", str(duration),
        "-filter_complex",
        "[0:v]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,setsar=1,fps=30,eq=contrast=1.05:saturation=1.08[bg];[bg][2:v]overlay=0:0:format=auto[v]",
        "-map", "[v]", "-map", "1:a", "-af", "apad=pad_dur=2",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "23",
        "-c:a", "aac", "-b:a", "128k", "-ar", "44100",
        "-pix_fmt", "yuv420p", "-shortest", "-movflags", "+faststart", str(output),
    ]
    subprocess.run(command, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    if not output.exists() or output.stat().st_size < 500_000:
        raise RuntimeError("Rendered Short is missing or unexpectedly small.")

def youtube_service():
    creds = Credentials(
        token=None, refresh_token=YOUTUBE_REFRESH_TOKEN,
        token_uri="https://oauth2.googleapis.com/token",
        client_id=YOUTUBE_CLIENT_ID, client_secret=YOUTUBE_CLIENT_SECRET,
        scopes=["https://www.googleapis.com/auth/youtube.upload"],
    )
    creds.refresh(Request())
    return build("youtube", "v3", credentials=creds, cache_discovery=False)

def main() -> None:
    require_env()
    story = random.choice(STORIES)
    clip_info = search_clip(story["query"])
    title = f"{story['hook'].title()} 😂 | Funny {story['animal'].title()} #Shorts"[:100]
    narration = story["line"] + " " + story["punch"]
    duration = max(14, min(24, round(len(narration.split()) / 2.35 + 5)))
    with tempfile.TemporaryDirectory(prefix="funny_animals_") as tmp:
        work = Path(tmp)
        clip, audio, overlay, output = (work / "clip.mp4", work / "voice.mp3", work / "overlay.png", work / "funny_animal_short.mp4")
        download(clip_info["url"], clip)
        gTTS(text=narration, lang="en", slow=False).save(str(audio))
        make_overlay(overlay, story["hook"], story["punch"])
        render(clip, audio, overlay, output, duration)
        print(f"Prepared original narrated animal Short: {title}")
        print(f"Story={story['animal']} PexelsVideoID={clip_info['id']} Duration={duration}s Size={output.stat().st_size}")
        if DRY_RUN:
            preview_dir = Path("preview")
            preview_dir.mkdir(exist_ok=True)
            preview_path = preview_dir / f"animal_short_{story['animal']}.mp4"
            shutil.copy2(output, preview_path)
            print(f"DRY_RUN enabled: video rendered to {preview_path}; no upload attempted.")
            return
        service = youtube_service()
        channels = service.channels().list(part="id,snippet", mine=True).execute().get("items", [])
        if not channels:
            raise RuntimeError("No YouTube channel is linked to the OAuth account.")
        channel = channels[0]
        print(f"Channel verified: {channel.get('snippet', {}).get('title')} ({channel.get('id')})")
        description = (
            f"{narration}\n\n"
            "Original short story and English narration; edited with on-screen captions. "
            f"Footage source: Pexels (video ID {clip_info['id']}).\n"
            "Follow for more funny animal moments!\n\n"
            "#FunnyAnimals #CuteAnimals #AnimalComedy #Shorts"
        )
        request = service.videos().insert(
            part="snippet,status",
            body={
                "snippet": {
                    "title": title, "description": description,
                    "tags": ["funny animals", "animal comedy", "cute animals", "funny cats", "funny dogs", "shorts"],
                    "categoryId": "15", "defaultLanguage": "en",
                },
                "status": {"privacyStatus": PRIVACY, "selfDeclaredMadeForKids": False},
            },
            media_body=MediaFileUpload(str(output), mimetype="video/mp4", resumable=True, chunksize=8 * 1024 * 1024),
        )
        response = None
        while response is None:
            progress, response = request.next_chunk(num_retries=5)
            if progress:
                print(f"Upload progress: {int(progress.progress() * 100)}%")
        video_id = response.get("id")
        if not video_id:
            raise RuntimeError("YouTube API did not return a video ID.")
        check = service.videos().list(part="status,processingDetails", id=video_id).execute().get("items", [])
        if not check:
            raise RuntimeError(f"Upload could not be verified: {video_id}")
        print(f"YOUTUBE_ANIMAL_PUBLISHED id={video_id} url=https://www.youtube.com/shorts/{video_id}")
        print(f"Upload status: {check[0].get('status', {}).get('uploadStatus')}")

if __name__ == "__main__":
    main()
