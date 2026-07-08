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
    return normalize_image_paths(raw.split(","))


def normalize_image_paths(image_paths):
    result = []
    for item in image_paths:
        clean_item = str(item).strip().strip('"')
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


def create_task(api_key: str, model: str, text: str, image_paths: list[Path]) -> str:
    prompt = (
        "Generate one clear and stable product video based on the uploaded image or images. "
        f'Add this product introduction into the video: "{text.strip()}". '
        "If the uploaded image is a collage, treat every product picture in the collage as a visual reference. "
        "Keep the product consistent with the image, make the product the main subject, "
        "and use natural commercial video motion. "
        f"The output must be {RESOLUTION} and {DURATION} seconds."
    )

    image_role_candidates = [os.getenv("SEEDANCE_IMAGE_ROLE", "reference_image"), "reference"]
    image_role_candidates = list(dict.fromkeys(role for role in image_role_candidates if role))
    role_attempts = [None] if len(image_paths) == 1 else image_role_candidates
    last_error = None

    for image_role in role_attempts:
        content = build_content(prompt, image_paths, image_role)
        payload = {
            "model": model,
            "content": content,
            "resolution": RESOLUTION,
            "duration": DURATION,
        }
        response = requests.post(
            f"{API_BASE}/contents/generations/tasks",
            headers=request_headers(api_key),
            json=payload,
            timeout=60,
        )
        if response.ok:
            break

        try:
            error_detail = response.json()
        except Exception:
            error_detail = response.text
        last_error = RuntimeError(f"Ark API error {response.status_code}: {error_detail}")
        if not is_retryable_image_role_error(error_detail):
            raise last_error
    else:
        raise RuntimeError(
            "Ark rejected all multi-image roles. "
            "Set SEEDANCE_IMAGE_ROLE to the official image role and try again. "
            f"Last error: {last_error}"
        )

    data = response.json()
    task_id = data.get("id") or data.get("task_id")
    if not task_id:
        raise RuntimeError(f"Task was created without an id: {data}")
    return task_id


def build_content(prompt: str, image_paths: list[Path], image_role: str | None):
    content = [{"type": "text", "text": prompt}]
    for image_path in image_paths:
        image_content = {"type": "image_url", "image_url": {"url": image_data_url(image_path)}}
        if image_role:
            image_content["role"] = image_role
        content.append(image_content)
    return content


def is_retryable_image_role_error(error_detail) -> bool:
    text = json.dumps(error_detail, ensure_ascii=False).lower()
    return "role" in text and "image" in text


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


def generate_videos(text, image_paths, api_key=None, model=None, output_dir=OUTPUT_DIR):
    api_key = api_key or os.getenv("ARK_API_KEY", "")
    model = model or os.getenv("SEEDANCE_MODEL_ID", MODEL)
    if not api_key:
        raise ValueError("Please set ARK_API_KEY before generating videos.")

    output_dir = Path(output_dir).resolve()
    output_dir.mkdir(parents=True, exist_ok=True)
    image_paths = normalize_image_paths(image_paths)

    for index, image_path in enumerate(image_paths, start=1):
        print(f"Using image {index}: {image_path}")

    task_id = create_task(api_key, model, text, image_paths)
    print(f"Task ID: {task_id}")
    video_url = wait_video_url(api_key, task_id)

    output_path = output_dir / "seedance-1.mp4"
    latest_path = output_dir / "final.mp4"
    download_video(video_url, output_path)
    shutil.copyfile(output_path, latest_path)
    print(f"Saved: {output_path}")
    print(f"Latest output: {latest_path}")

    return {
        "videos": [str(output_path)],
        "latest": str(latest_path),
        "resolution": RESOLUTION,
        "duration": DURATION,
        "model": model,
        "image_count": len(image_paths),
    }


def main():
    args = parse_args()
    result = generate_videos(
        text=args.text,
        image_paths=resolve_images(args.images),
        api_key=args.api_key,
        model=args.model,
        output_dir=args.output_dir,
    )
    print(json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    main()
