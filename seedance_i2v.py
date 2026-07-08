import argparse
import base64
import json
import mimetypes
import os
import shutil
import time
from pathlib import Path

import requests

API_BASE = "https://ark.cn-beijing.volces.com/api/v3"
MODEL = "doubao-seedance-2-0-mini-260615"
RESOLUTION = "480p"
DURATION = 15
OUTPUT_DIR = Path("storage/seedance_outputs")


def parse_args():
    parser = argparse.ArgumentParser(description="Seedance image-to-video")
    parser.add_argument("text", help="Video prompt or product copy")
    parser.add_argument("images", help="Image paths separated by commas")
    parser.add_argument("--api-key", default=os.getenv("ARK_API_KEY", ""))
    parser.add_argument("--model", default=os.getenv("SEEDANCE_MODEL_ID", MODEL))
    parser.add_argument("--output-dir", default=str(OUTPUT_DIR))
    return parser.parse_args()


def request_headers(api_key: str):
    return {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }


def check_response(response: requests.Response):
    if response.ok:
        return
    try:
        detail = response.json()
    except Exception:
        detail = response.text
    raise RuntimeError(f"Ark API error {response.status_code}: {detail}")


def image_data_url(image_path: Path) -> str:
    mime_type = mimetypes.guess_type(str(image_path))[0] or "image/jpeg"
    encoded = base64.b64encode(image_path.read_bytes()).decode("ascii")
    return f"data:{mime_type};base64,{encoded}"


def resolve_images(raw: str):
    result = []
    for item in raw.split(","):
        clean_item = item.strip().strip('"')
        if not clean_item:
            continue
        image_path = Path(clean_item)
        if not image_path.is_absolute():
            image_path = Path.cwd() / image_path
        image_path = image_path.resolve()
        if not image_path.is_file():
            raise FileNotFoundError(f"Image not found: {image_path}")
        result.append(image_path)
    if not result:
        raise ValueError("At least one image is required.")
    return result


def create_task(api_key: str, model: str, text: str, image_path: Path) -> str:
    prompt = (
        f"{text.strip()}\n"
        f"Generate a clear and stable product image-to-video clip. "
        f"The output must be {RESOLUTION} and {DURATION} seconds."
    )
    payload = {
        "model": model,
        "content": [
            {"type": "text", "text": prompt},
            {"type": "image_url", "image_url": {"url": image_data_url(image_path)}},
        ],
        "resolution": RESOLUTION,
        "duration": DURATION,
    }
    response = requests.post(
        f"{API_BASE}/contents/generations/tasks",
        headers=request_headers(api_key),
        json=payload,
        timeout=60,
    )
    check_response(response)
    data = response.json()
    task_id = data.get("id") or data.get("task_id")
    if not task_id:
        raise RuntimeError(f"Task was created without an id: {data}")
    return task_id


def find_video_url(data):
    if isinstance(data, dict):
        for key in ("video_url", "url", "download_url", "file_url"):
            value = data.get(key)
            if isinstance(value, str) and value.startswith(("http://", "https://")):
                return value
        for value in data.values():
            found = find_video_url(value)
            if found:
                return found
    if isinstance(data, list):
        for value in data:
            found = find_video_url(value)
            if found:
                return found
    return ""


def wait_video_url(api_key: str, task_id: str) -> str:
    url = f"{API_BASE}/contents/generations/tasks/{task_id}"
    deadline = time.time() + 900
    while time.time() < deadline:
        response = requests.get(url, headers=request_headers(api_key), timeout=60)
        check_response(response)
        data = response.json()
        status = str(data.get("status") or data.get("task_status") or "").lower()
        if status in {"succeeded", "success", "completed", "done"}:
            video_url = find_video_url(data)
            if not video_url:
                raise RuntimeError(f"Task succeeded but no video url was found: {data}")
            return video_url
        if status in {"failed", "fail", "cancelled", "canceled", "error"}:
            raise RuntimeError(f"Task failed: {data}")
        print(f"Task {task_id} status: {status or 'running'}; waiting...")
        time.sleep(5)
    raise TimeoutError(f"Task timed out: {task_id}")


def download_video(video_url: str, output_path: Path):
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with requests.get(video_url, stream=True, timeout=300) as response:
        check_response(response)
        with output_path.open("wb") as file:
            for chunk in response.iter_content(chunk_size=1024 * 1024):
                if chunk:
                    file.write(chunk)


def main():
    args = parse_args()
    if not args.api_key:
        raise SystemExit("Please set ARK_API_KEY before running this script.")

    output_dir = Path(args.output_dir).resolve()
    output_dir.mkdir(parents=True, exist_ok=True)
    videos = []

    for index, image_path in enumerate(resolve_images(args.images), start=1):
        print(f"Submitting image {index}: {image_path}")
        task_id = create_task(args.api_key, args.model, args.text, image_path)
        print(f"Task ID: {task_id}")
        video_url = wait_video_url(args.api_key, task_id)

        output_path = output_dir / f"seedance-{index}.mp4"
        download_video(video_url, output_path)
        latest_path = output_dir / "final.mp4"
        shutil.copyfile(output_path, latest_path)
        videos.append(str(output_path))
        print(f"Saved: {output_path}")
        print(f"Latest output: {latest_path}")

    print(json.dumps({"videos": videos, "latest": str(output_dir / "final.mp4")}, ensure_ascii=False))


if __name__ == "__main__":
    main()
