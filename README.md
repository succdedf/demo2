# Seedance Image To Video

This project turns one or more product images plus a text prompt into one 480p, 15 second video by using the Seedance 2.0 Mini API.

## Install

Install Python 3.10 or newer, then run:

```bat
pip install -r requirements.txt
```

## Set API Key

In Windows PowerShell:

```powershell
$env:ARK_API_KEY="your_api_key_here"
```

In Windows CMD:

```bat
set ARK_API_KEY=your_api_key_here
```

Do not write the API key into the code.

## Command Line

Use one image:

```bat
seedance_video.bat "product copy goes here" "C:\Users\YourName\Desktop\1.jpg"
```

Use multiple images:

```bat
seedance_video.bat "product copy goes here" "C:\Users\YourName\Desktop\1.jpg,C:\Users\YourName\Desktop\2.jpg"
```

When multiple images are uploaded, the first image is sent as the first frame and the last image is sent as the last frame to produce one final video.

## Frontend API

Start the backend:

```bat
run_api.bat
```

Open the test page:

```text
http://localhost:8000
```

The frontend should send a `multipart/form-data` request:

```text
POST http://localhost:8000/generate-video
```

Fields:

```text
text: product copy
images: one or more image files
api_key: optional, for local testing only
```

Example JavaScript:

```javascript
const formData = new FormData();
formData.append("text", textValue);
for (const file of imageInput.files) {
  formData.append("images", file);
}

const response = await fetch("http://localhost:8000/generate-video", {
  method: "POST",
  body: formData,
});
const result = await response.json();
console.log(result.latest_url);
```

Response:

```json
{
  "latest": "absolute path to final.mp4",
  "latest_url": "/videos/final.mp4",
  "videos": ["absolute path to seedance-1.mp4"],
  "video_urls": ["/videos/seedance-1.mp4"],
  "resolution": "480p",
  "duration": 15,
  "image_count": 2
}
```

## Output

Videos are saved here:

```text
storage\seedance_outputs\
```

The latest video is always copied to:

```text
storage\seedance_outputs\final.mp4
```
