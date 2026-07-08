# Seedance Image To Video

This project turns one or more product images plus a text prompt into 480p, 15 second videos by using the Seedance 2.0 Mini API.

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

## Run

Use one image:

```bat
seedance_video.bat "元气森林外星人青柠味电解质水，0糖0卡，600ml大瓶装，补水更健康。" "C:\Users\YourName\Desktop\1.jpg"
```

Use multiple images:

```bat
seedance_video.bat "简爱超级桶草莓樱花风味发酵乳，含13种乳酸菌，美味无需解释" "C:\Users\YourName\Desktop\1.jpg,C:\Users\YourName\Desktop\2.jpg"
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

If multiple images are provided, each image creates one video, for example `seedance-1.mp4`, `seedance-2.mp4`.
