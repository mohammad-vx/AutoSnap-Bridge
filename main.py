# ================================
# إعداد الترميز لدعم الإيموجي على ويندوز
# ================================
import sys
import io
if sys.stdout.encoding != 'utf-8':
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8')

print("🚀 [main.py] بدأ التشغيل! لا تغلق هذه النافذة.")
print("Starting automated snap checker...")
# ================================
import requests
import re
import json
import os
from urllib.parse import urlparse
from datetime import datetime
import subprocess
import shutil
import time
import schedule

# Function to load last snaps from file
def load_last_snaps():
    if os.path.exists("last_snap.json"):
        with open("last_snap.json", "r") as f:
            return json.load(f)
    return {}

# Function to save last snaps to file
def save_last_snaps(last_snaps):
    with open("last_snap.json", "w") as f:
        json.dump(last_snaps, f)

# Function to check available snaps without downloading
def check_available_snaps(url):
    HEADERS_PAGE = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/115.0.0.0 Safari/537.36",
        "Accept": "text/html"
    }

    res = requests.get(url, headers=HEADERS_PAGE, allow_redirects=True)
    html = res.text

    matches = re.findall(r'<script id="__NEXT_DATA__" type="application/json">(.+?)</script>', html)
    if not matches:
        print(f"❌ No JSON data found for {url}.")
        return None

    data = json.loads(matches[0])
    pageProps = data.get("props", {}).get("pageProps", {})

    snapList = get_snap_list(pageProps)
    if not snapList:
        print(f"❌ No snapList found in the data for {url}.")
        return None

    total_snaps = len(snapList)
    print(f"✅ Total available snaps for {url}: {total_snaps}")

    last_snaps = load_last_snaps()
    last_timestamp = last_snaps.get(url, 0)

    downloaded_snaps_list = [snap for snap in snapList if int(snap.get("timestampInSec", {}).get("value", 0)) <= last_timestamp]
    downloaded_count = len(downloaded_snaps_list)
    print(f"✅ Downloaded snaps from available: {downloaded_count}")

    new_snaps_list = [snap for snap in snapList if int(snap.get("timestampInSec", {}).get("value", 0)) > last_timestamp]
    new_count = len(new_snaps_list)
    print(f"✅ New snaps not downloaded yet: {new_count}")

    jpg_count = len([snap for snap in new_snaps_list if snap.get("snapMediaType", 2) == 2])
    mp4_count = len([snap for snap in new_snaps_list if snap.get("snapMediaType", 2) == 1])
    print(f"✅ From new snaps: JPG: {jpg_count}, MP4: {mp4_count}")

    return {
        "url": url,
        "total": total_snaps,
        "downloaded": downloaded_count,
        "new": new_count,
        "jpg": jpg_count,
        "mp4": mp4_count
    }

# Function to download snaps from a given URL
def download_snaps(url, folder_name):
    HEADERS_PAGE = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/115.0.0.0 Safari/537.36",
        "Accept": "text/html"
    }

    HEADERS_FILE = {
        "User-Agent": HEADERS_PAGE["User-Agent"],
        "Referer": url,
        "Accept": "*/*",
        "Range": "bytes=0-"
    }

    res = requests.get(url, headers=HEADERS_PAGE, allow_redirects=True)
    html = res.text

    matches = re.findall(r'<script id="__NEXT_DATA__" type="application/json">(.+?)</script>', html)
    if not matches:
        print("❌ No JSON data found.")
        return []

    data = json.loads(matches[0])
    pageProps = data.get("props", {}).get("pageProps", {})

    snapList = get_snap_list(pageProps)
    if not snapList:
        print("❌ No snapList found in the data.")
        return []

    last_snaps = load_last_snaps()
    last_timestamp = last_snaps.get(url, 0)

    filtered_snapList = [snap for snap in snapList if int(snap.get("timestampInSec", {}).get("value", 0)) > last_timestamp]

    if not filtered_snapList:
        print("❌ No new snaps found after filtering.")
        return []

    print(f"✅ Found {len(filtered_snapList)} new snaps.")

    os.makedirs(folder_name, exist_ok=True)
    downloaded_files = []
    new_last_timestamp = last_timestamp

    for i, snap in enumerate(filtered_snapList):
        try:
            snap_url = snap["snapUrls"]["mediaUrl"]
            media_type = snap.get("snapMediaType", 2)
            ext = "mp4" if media_type == 1 else "jpg"

            timestamp_sec = snap.get("timestampInSec", {}).get("value")
            if timestamp_sec:
                try:
                    timestamp_sec = int(timestamp_sec)
                    readable_time = datetime.utcfromtimestamp(timestamp_sec).strftime('%Y-%m-%d_%H-%M-%S')
                    if timestamp_sec > new_last_timestamp:
                        new_last_timestamp = timestamp_sec
                except:
                    readable_time = "unknown_time"
            else:
                readable_time = "no_time"

            file_name = f"STORY_{i+1}_{readable_time}.{ext}"
            file_path = os.path.join(folder_name, file_name)

            readable_time_print = readable_time.replace("_", ":")
            print(f"⬇️ Downloading: {snap_url}")
            print(f"🕒 Snap publish time: {readable_time_print} UTC")

            r = requests.get(snap_url, headers=HEADERS_FILE)
            if r.status_code in (200, 206):
                with open(file_path, "wb") as f:
                    f.write(r.content)
                print(f"✅ Saved: {file_path}")
                downloaded_files.append(file_path)
            else:
                print(f"⚠️ Download failed, status code: {r.status_code}")
        except Exception as e:
            print(f"⚠️ Error in snap {i+1}: {e}")

    if downloaded_files and new_last_timestamp > last_timestamp:
        last_snaps[url] = new_last_timestamp
        save_last_snaps(last_snaps)

    return downloaded_files

def get_snap_list(page_props):
    if "highlight" in page_props and "snapList" in page_props["highlight"]:
        return page_props["highlight"]["snapList"]
    if "story" in page_props:
        story = page_props["story"]
        if isinstance(story, dict) and "snapList" in story:
            return story["snapList"]
    for key in ["snapList"]:
        if key in page_props and isinstance(page_props[key], list):
            return page_props[key]
    return None

# Function to get video info
def get_video_info(file_path):
    cmd = [
        "ffprobe",
        "-v", "quiet",
        "-print_format", "json",
        "-show_format",
        "-show_streams",
        file_path
    ]
    result = subprocess.run(cmd, capture_output=True, text=True)
    return json.loads(result.stdout)

# Function to check if video is valid
def is_valid_video(file_path):
    cmd = [
        "ffmpeg",
        "-v", "error",
        "-i", file_path,
        "-f", "null",
        "-"
    ]
    result = subprocess.run(cmd, capture_output=True, text=True)
    return result.returncode == 0

# Function to reencode video
def reencode_video(input_file, output_file):
    cmd = [
        "ffmpeg",
        "-i", input_file,
        "-vf", "fps=30,format=yuv420p",
        "-c:v", "libx264",
        "-crf", "18",
        "-preset", "veryfast",
        "-c:a", "aac",
        "-ac", "2",
        "-b:a", "192k",
        "-y",
        output_file
    ]
    result = subprocess.run(cmd, capture_output=True, text=True)
    return result.returncode == 0

# Function to merge videos
def merge_videos(folder_name, output_folder, username):
    files = [os.path.join(folder_name, f) for f in os.listdir(folder_name) if f.lower().endswith('.mp4')]
    files.sort(key=lambda x: os.path.getctime(x))

    valid_files = []
    temp_dir = os.path.join(folder_name, "temp_videos")
    os.makedirs(temp_dir, exist_ok=True)

    for f in files:
        print(f"Checking file: {f}")
        temp_output = os.path.join(temp_dir, f"processed_{os.path.basename(f)}")

        if is_valid_video(f):
            info = get_video_info(f)
            has_audio = any(stream["codec_type"] == "audio" for stream in info.get("streams", []))
            if not has_audio:
                print(f"⚠️ Skipping file with no audio: {f}")
                continue

            if reencode_video(f, temp_output):
                valid_files.append(temp_output)
            else:
                print(f"⚠️ Failed to re-encode file: {f}")
        else:
            print(f"⚠️ Skipping corrupted file: {f}")

    if not valid_files:
        print("No valid video files found to merge.")
        all_files = [os.path.join(folder_name, f) for f in os.listdir(folder_name) if f.lower().endswith(('.mp4', '.jpg'))]
        for f in all_files:
            os.remove(f)
        shutil.rmtree(temp_dir, ignore_errors=True)
        return None

    list_path = os.path.join(folder_name, "list.txt")
    with open(list_path, "w", encoding="utf-8") as list_file:
        for vf in valid_files:
            abs_path = os.path.abspath(vf).replace("\\", "/")
            list_file.write(f"file '{abs_path}'\n")

    output_video = os.path.join(output_folder, f"output_{os.path.basename(folder_name)}.mp4")
    ffmpeg_cmd = [
        "ffmpeg",
        "-f", "concat",
        "-safe", "0",
        "-i", os.path.abspath(list_path).replace("\\", "/"),
        "-c:v", "libx264",
        "-crf", "18",
        "-preset", "veryfast",
        "-c:a", "aac",
        "-ac", "2",
        "-b:a", "192k",
        "-shortest",
        "-y",
        output_video
    ]

    print(f"Merging files into {output_video} ...")
    result = subprocess.run(ffmpeg_cmd, capture_output=True, text=True)
    if result.returncode == 0:
        print(f"✅ Done! Output file: {output_video}")
        info = get_video_info(output_video)
        duration = float(info.get("format", {}).get("duration", 0))
        save_download_result(username, output_video, duration)
        return output_video
    else:
        print(f"⚠️ Failed to merge videos: {result.stderr}")
        return None

# Function to save download results to JSON
def save_download_result(username, output_video, duration):
    result = {
        "username": username,
        "output_file": output_video,
        "duration_seconds": duration,
        "download_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    }
    results = []
    if os.path.exists("download_results.json"):
        with open("download_results.json", "r") as f:
            results = json.load(f)
    results.append(result)
    with open("download_results.json", "w") as f:
        json.dump(results, f, indent=4)
    print(f"✅ Saved download result for {username}")

# Function to save check results to JSON
def save_check_results(check_results):
    with open("snap_check_results.json", "w") as f:
        json.dump(check_results, f, indent=4)
    print("✅ Saved check results to snap_check_results.json")

# Function to load saved URLs from file
def load_saved_urls():
    if os.path.exists("saved_urls.json"):
        with open("saved_urls.json", "r") as f:
            return json.load(f)
    return []

# Function to extract username from URL
def extract_username(url):
    parsed = urlparse(url)
    path_parts = parsed.path.strip("/").split("/")
    return path_parts[-1] if path_parts else "unknown"

# Function to process a single URL
def process_url(url, output_folder):
    username = extract_username(url)
    now_folder = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    folder_name = f"snaps_{username}_{now_folder}"
    print(f"📂 Processing link: {url} in folder {folder_name}")

    downloaded_files = download_snaps(url, folder_name)
    if downloaded_files:
        output_video = merge_videos(folder_name, output_folder, username)
        if output_video:
            print(f"✅ Successfully processed {url}")
        else:
            print(f"⚠️ Failed to merge videos for {url}")
        # Clean up
        if os.path.exists(folder_name):
            shutil.rmtree(folder_name, ignore_errors=True)
    else:
        print(f"⚠️ No files downloaded for link {url}")
        if os.path.exists(folder_name) and not os.listdir(folder_name):
            os.rmdir(folder_name)

# Function to check and process URLs
def check_and_process_urls():
    print("Starting check for saved URLs...")
    saved_urls = load_saved_urls()
    if not saved_urls:
        print("❌ No saved links found.")
        return

    check_results = []
    urls_to_process = []
    for url in saved_urls:
        print(f"Checking {url}...")
        result = check_available_snaps(url)
        if result:
            check_results.append(result)
            if result["mp4"] > 52:
                urls_to_process.append(url)

    if check_results:
        save_check_results(check_results)

    output_folder = "output"
    os.makedirs(output_folder, exist_ok=True)
    for url in urls_to_process:
        process_url(url, output_folder)

# Function to check for trigger file
def check_trigger_file():
    trigger_file = "trigger.txt"
    check_all_trigger_file = "check_all_trigger.txt"
    if os.path.exists(check_all_trigger_file):
        print("✅ Check all trigger file detected.")
        check_and_process_urls()
        os.remove(check_all_trigger_file)
        return True
    elif os.path.exists(trigger_file):
        print("✅ Trigger file detected.")
        check_and_process_urls()
        os.remove(trigger_file)
        return True
    return False

# Main function for automated execution
def main():
    print("Starting automated snap checker...")
    schedule.every(2).hours.do(check_and_process_urls)
    check_and_process_urls()
    while True:
        schedule.run_pending()
        if check_trigger_file():
            print("Trigger processed, continuing to next check...")
        time.sleep(60)  # Check for trigger file every minute

if __name__ == "__main__":
    main()