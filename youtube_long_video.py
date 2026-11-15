"""Build and publish a 5-minute landscape nature compilation to YouTube."""
from __future__ import annotations

import os
import random
import subprocess
import tempfile
from pathlib import Path

import requests

PEXELS_API_KEY = (os.getenv("PEXELS_API_KEY") or "").strip()
YOUTUBE_CLIENT_ID = (os.getenv("YOUTUBE_CLIENT_ID") or "").strip()
YOUTUBE_CLIENT_SECRET = (os.getenv("YOUTUBE_CLIENT_SECRET") or "").strip()
YOUTUBE_REFRESH_TOKEN = (os.getenv("YOUTUBE_REFRESH_TOKEN") or "").strip()
YOUTUBE_SCOPE = "https://www.googleapis.com/auth/youtube.upload"
SEARCH_TERMS = [
    "forest landscape", "ocean landscape", "waterfall nature",
    "mountain landscape", "wildlife nature", "rainforest",
    "lake landscape", "sunset nature",
]
TARGET_SECONDS = int(os.getenv("LONG_VIDEO_SECONDS", "300"))
MAX_SOURCE_BYTES = 80 * 1024 * 1024
MAX_TOTAL_BYTES = 600 * 1024 * 1024


def require_secrets() -> None:
    missing = [name for name, value in (
        ("PEXELS_API_KEY", PEXELS_API_KEY),
        ("YOUTUBE_CLIENT_ID", YOUTUBE_CLIENT_ID),
        ("YOUTUBE_CLIENT_SECRET", YOUTUBE_CLIENT_SECRET),
        ("YOUTUBE_REFRESH_TOKEN", YOUTUBE_REFRESH_TOKEN),
    ) if not value]
    if missing:
        raise RuntimeError("Eksik GitHub Actions secrets: " + ", ".join(missing))


def search_landscape_videos(query: str, seen_ids: set[int]) -> list[dict]:
    response = requests.get(
        "https://api.pexels.com/videos/search",
        headers={"Authorization": PEXELS_API_KEY},
        params={"query": query, "per_page": 30, "orientation": "landscape"},
        timeout=30,
    )
    response.raise_for_status()
    results = []
    for video in response.json().get("videos", []):
        video_id = video.get("id")
        duration = int(video.get("duration") or 0)
        if not video_id or video_id in seen_ids or duration < 8:
            continue
        files = [
            item for item in video.get("video_files", [])
            if item.get("link")
            and int(item.get("width") or 0) > int(item.get("height") or 0)
        ]
        if not files:
            continue
        preferred = [
            item for item in files
            if 1280 <= int(item.get("width") or 0) <= 1920
        ]
        chosen = min(
            preferred or files,
            key=lambda item: abs(int(item.get("width") or 0) - 1280),
        )
        seen_ids.add(video_id)
        results.append({
            "id": video_id,
            "duration": duration,
            "url": chosen["link"],
            "width": int(chosen.get("width") or 0),
            "height": int(chosen.get("height") or 0),
        })
    return results


def download_clip(video: dict, destination: Path) -> int:
    response = requests.get(video["url"], stream=True, timeout=60)
    response.raise_for_status()
    total = 0
    with destination.open("wb") as output:
        for chunk in response.iter_content(chunk_size=1024 * 1024):
            if not chunk:
                continue
            total += len(chunk)
            if total > MAX_SOURCE_BYTES:
                raise RuntimeError(f"Pexels video {video['id']} 80 MB sınırını aştı.")
            output.write(chunk)
    if total == 0:
        raise RuntimeError(f"Pexels video {video['id']} boş dosya döndürdü.")
    return total


def make_compilation(workdir: Path) -> tuple[Path, list[int]]:
    if TARGET_SECONDS < 181 or TARGET_SECONDS > 900:
        raise RuntimeError("LONG_VIDEO_SECONDS 181-900 saniye arasında olmalı.")
    if not shutil_which("ffmpeg"):
        raise RuntimeError("FFmpeg bulunamadı. Workflow içinde ffmpeg kurulumu gerekli.")

    candidates = []
    seen_ids: set[int] = set()
    terms = SEARCH_TERMS[:]
    random.shuffle(terms)
    for term in terms:
        candidates.extend(search_landscape_videos(term, seen_ids))
        if sum(item["duration"] for item in candidates) >= TARGET_SECONDS:
            break
    random.shuffle(candidates)

    selected = []
    total_duration = 0
    for video in candidates:
        if total_duration >= TARGET_SECONDS:
            break
        selected.append(video)
        total_duration += video["duration"]
    if total_duration < TARGET_SECONDS:
        raise RuntimeError(
            f"Pexels yeterli benzersiz yatay görüntü döndürmedi: "
            f"{total_duration}/{TARGET_SECONDS} saniye. Daha sonra tekrar deneyin."
        )

    segments = []
    source_total = 0
    remaining = TARGET_SECONDS
    for index, video in enumerate(selected, start=1):
        source = workdir / f"source_{index:02d}.mp4"
        size = download_clip(video, source)
        source_total += size
        if source_total > MAX_TOTAL_BYTES:
            raise RuntimeError("Kaynak videolar toplam 600 MB sınırını aştı.")
        segment_seconds = min(video["duration"], remaining)
        segment = workdir / f"segment_{index:02d}.mp4"
        command = [
            "ffmpeg", "-y", "-i", str(source), "-t", str(segment_seconds),
            "-vf", "scale=1280:720:force_original_aspect_ratio=decrease,"
                   "pad=1280:720:(ow-iw)/2:(oh-ih)/2,setsar=1,fps=30,format=yuv420p",
            "-an", "-c:v", "libx264", "-preset", "veryfast", "-crf", "23",
            "-movflags", "+faststart", str(segment),
        ]
        subprocess.run(command, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
        source.unlink(missing_ok=True)
        segments.append(segment)
        remaining -= segment_seconds

    concat_file = workdir / "concat.txt"
    concat_file.write_text(
        "".join(f"file '{segment.as_posix()}'\n" for segment in segments),
        encoding="utf-8",
    )
    output = workdir / "nature_long_video.mp4"
    subprocess.run(
        ["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(concat_file),
         "-c", "copy", "-movflags", "+faststart", str(output)],
        check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE,
    )
    if not output.exists() or output.stat().st_size < 1_000_000:
        raise RuntimeError("Uzun video çıktısı oluşturulamadı veya dosya çok küçük.")
    return output, [item["id"] for item in selected]


def shutil_which(command: str) -> str | None:
    import shutil
    return shutil.which(command)


def build_youtube_service():
    try:
        from google.auth.transport.requests import Request
        from google.oauth2.credentials import Credentials
        from googleapiclient.discovery import build
    except ImportError as exc:
        raise RuntimeError("YouTube API bağımlılıkları kurulu değil.") from exc
    credentials = Credentials(
        token=None,
        refresh_token=YOUTUBE_REFRESH_TOKEN,
        token_uri="https://oauth2.googleapis.com/token",
        client_id=YOUTUBE_CLIENT_ID,
        client_secret=YOUTUBE_CLIENT_SECRET,
        scopes=[YOUTUBE_SCOPE],
    )
    credentials.refresh(Request())
    return build("youtube", "v3", credentials=credentials, cache_discovery=False)


def upload_video(path: Path, pexels_ids: list[int], dry_run: bool) -> str | None:
    from googleapiclient.http import MediaFileUpload

    service = build_youtube_service()
    channels = service.channels().list(part="id,snippet", mine=True).execute().get("items", [])
    if not channels:
        raise RuntimeError("OAuth hesabına bağlı YouTube kanalı bulunamadı.")
    channel = channels[0]
    channel_title = channel.get("snippet", {}).get("title", "YouTube kanalı")
    print(f"YouTube kanalı doğrulandı: {channel_title} ({channel.get('id')})")
    title = "5 Minutes of Peaceful Nature | Wildlife, Forests & Landscapes"
    description = (
        "Take a relaxing journey through forests, oceans, waterfalls and beautiful "
        "landscapes in this nature compilation.\n\n"
        "Footage sources: Pexels. Video IDs: "
        + ", ".join(str(item) for item in pexels_ids)
        + "\n\nSubscribe for more nature and wildlife videos.\n"
        "#Nature #Wildlife #RelaxingNature #Landscape"
    )
    privacy = (os.getenv("YOUTUBE_PRIVACY_STATUS") or "public").strip().lower()
    if privacy not in ("public", "unlisted", "private"):
        raise RuntimeError("YOUTUBE_PRIVACY_STATUS public, unlisted veya private olmalı.")
    if dry_run:
        print(f"DRY RUN: {TARGET_SECONDS} saniyelik yatay video hazırlandı; yayınlanmadı.")
        return None

    upload_request = service.videos().insert(
        part="snippet,status",
        body={
            "snippet": {
                "title": title,
                "description": description,
                "tags": ["Nature", "Wildlife", "Landscape", "Relaxing Nature", "4K Nature"],
                "categoryId": "15",
                "defaultLanguage": "en",
            },
            "status": {
                "privacyStatus": privacy,
                "selfDeclaredMadeForKids": False,
            },
        },
        media_body=MediaFileUpload(
            str(path), mimetype="video/mp4", resumable=True, chunksize=8 * 1024 * 1024
        ),
    )
    response = None
    while response is None:
        progress, response = upload_request.next_chunk(num_retries=5)
        if progress:
            print(f"YouTube uzun video yükleme: %{int(progress.progress() * 100)}")
    result = response
    video_id = result.get("id")
    if not video_id:
        raise RuntimeError("YouTube API video ID döndürmedi; yayın doğrulanamadı.")
    check = service.videos().list(part="status,processingDetails", id=video_id).execute()
    uploaded = check.get("items", [])
    if not uploaded:
        raise RuntimeError(f"YouTube yükleme sonrası uzun video doğrulanamadı: {video_id}")
    upload_status = uploaded[0].get("status", {}).get("uploadStatus", "unknown")
    processing = uploaded[0].get("processingDetails", {}).get("processingStatus", "unknown")
    print(f"YouTube uzun video doğrulandı: uploadStatus={upload_status}, processing={processing}")
    print(f"YOUTUBE_LONG_PUBLISHED id={video_id} url=https://www.youtube.com/watch?v={video_id}")
    return video_id


def main() -> None:
    require_secrets()
    dry_run = (os.getenv("DRY_RUN") or "").strip().lower() in ("1", "true", "yes")
    with tempfile.TemporaryDirectory(prefix="youtube_long_") as temp:
        workdir = Path(temp)
        video, pexels_ids = make_compilation(workdir)
        print(
            f"Uzun video hazır: {video.stat().st_size / (1024 * 1024):.1f} MB, "
            f"{TARGET_SECONDS} saniye, {len(pexels_ids)} benzersiz Pexels klibi."
        )
        upload_video(video, pexels_ids, dry_run=dry_run)


if __name__ == "__main__":
    main()
