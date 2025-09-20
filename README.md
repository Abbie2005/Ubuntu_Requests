# Ubuntu_Requests

**Ubuntu-Inspired Image Fetcher**  
Student: Abigail Orevaoghene Asieba

## What it does
A small command-line tool to fetch images from the web and save them into a `Fetched_Images` directory. It follows Ubuntu principles: Community, Respect, Sharing, Practicality.

## Features
- Accept one or more image URLs
- Creates `Fetched_Images/` if missing
- Validates `Content-Type` and `Content-Length`
- Prevents duplicate downloads using SHA-256
- Saves images safely (sanitizes filenames)

## Usage
```bash
pip install requests
python ubuntu_image_fetcher.py
# follow the prompt and paste URLs (comma or newline separated)
