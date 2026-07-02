#!/usr/bin/env python3
"""
Demo Automation Example - Full Playwright Demo Script

This script demonstrates how to create an automated, narrated product demo
using Playwright for browser control, Edge TTS for narration, and FFmpeg
for video production.

Usage:
    python3 playwright_demo.py

Requirements:
    pip install playwright edge-tts requests
    playwright install chromium
    brew install ffmpeg  # macOS
"""

import asyncio
import subprocess
import time
import os
import requests
import edge_tts
from playwright.async_api import async_playwright

# Configuration
API = "http://localhost:3000"
NARRATOR_VOICE = "en-US-GuyNeural"      # Deep male narrator
AI_VOICE = "en-GB-SoniaNeural"          # British female AI voice
AUDIO_DIR = "/tmp/demo_audio"
VIDEO_DIR = "/tmp/demo_video"
OUTPUT_FILE = os.path.expanduser("~/Desktop/Demo.mp4")

# Demo Script - Each segment is narrated and recorded
DEMO_SEGMENTS = [
    {
        "title": "Introduction",
        "narration": "Welcome to our product demo. Let me show you what we've built.",
        "voice": "narrator",
        "highlight": None,
        "action": None,
        "pause_before": 1.0,
        "pause_after": 2.0,
    },
    {
        "title": "Dashboard Overview",
        "narration": "This is the main dashboard where you can see all your data at a glance.",
        "voice": "narrator",
        "highlight": "#dashboard",
        "action": "scroll",
        "scroll_target": "#dashboard",
        "pause_before": 0.5,
        "pause_after": 2.5,
    },
    {
        "title": "Key Metrics",
        "narration": "Notice the key metrics displayed prominently. These update in real-time.",
        "voice": "ai",
        "highlight": "#metricsPanel",
        "action": "scroll",
        "scroll_target": "#metricsPanel",
        "pause_before": 0.3,
        "pause_after": 2.0,
    },
    {
        "title": "Action Button",
        "narration": "Click this button to trigger the main action.",
        "voice": "narrator",
        "highlight": "#actionButton",
        "action": "click",
        "click_target": "#actionButton",
        "pause_before": 0.5,
        "pause_after": 3.0,
    },
    {
        "title": "Results",
        "narration": "And here are the results. Fast, accurate, and actionable.",
        "voice": "ai",
        "highlight": "#resultsPanel",
        "action": "scroll",
        "scroll_target": "#resultsPanel",
        "pause_before": 0.5,
        "pause_after": 2.5,
    },
    {
        "title": "Conclusion",
        "narration": "That's our product in action. Thank you for watching.",
        "voice": "narrator",
        "highlight": None,
        "action": None,
        "pause_before": 1.0,
        "pause_after": 2.0,
    },
]


def enable_demo_mode():
    """Enable demo mode on the server for instant mock responses"""
    try:
        resp = requests.get(f"{API}/api/demo-set?text=Demo", timeout=5)
        if resp.status_code == 200:
            print("Demo mode enabled")
            return True
    except Exception as e:
        print(f"Failed to enable demo mode: {e}")
    return False


def set_demo_state(highlight=None, effect=None):
    """Update demo state for frontend to poll"""
    params = []
    if highlight:
        params.append(f"highlight={highlight}")
    if effect:
        params.append(f"effect={effect}")
    query = "&".join(params) if params else "text=Demo"
    try:
        requests.get(f"{API}/api/demo-set?{query}", timeout=1)
    except:
        pass


async def generate_audio():
    """Pre-generate all narration audio files"""
    os.makedirs(AUDIO_DIR, exist_ok=True)

    print("\nGenerating audio segments...")
    for i, segment in enumerate(DEMO_SEGMENTS):
        if not segment.get("narration"):
            continue

        voice = AI_VOICE if segment["voice"] == "ai" else NARRATOR_VOICE
        output_file = f"{AUDIO_DIR}/segment_{i}.mp3"

        print(f"  Generating audio {i+1}/{len(DEMO_SEGMENTS)}: {segment['title']}")
        communicate = edge_tts.Communicate(segment["narration"], voice)
        await communicate.save(output_file)

    print("Audio generation complete!")


def play_audio_sync(segment_index: int):
    """Play audio file synchronously"""
    audio_file = f"{AUDIO_DIR}/segment_{segment_index}.mp3"
    if os.path.exists(audio_file):
        subprocess.run(
            ["afplay", audio_file],  # macOS
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL
        )


async def execute_action(page, segment):
    """Execute the browser action for a segment"""
    action = segment.get("action")
    if not action:
        return

    if action == "scroll":
        target = segment.get("scroll_target")
        if target:
            try:
                element = await page.query_selector(target)
                if element:
                    await element.scroll_into_view_if_needed()
            except:
                pass
        await asyncio.sleep(0.5)

    elif action == "click":
        target = segment.get("click_target")
        if target:
            try:
                btn = await page.query_selector(target)
                if btn:
                    await btn.click()
            except Exception as e:
                print(f"  Click failed: {e}")
        await asyncio.sleep(0.5)


def combine_audio():
    """Combine all audio segments into one file"""
    print("Combining audio segments...")

    # Create concat file
    concat_file = f"{AUDIO_DIR}/concat.txt"
    with open(concat_file, "w") as f:
        for i, segment in enumerate(DEMO_SEGMENTS):
            audio_file = f"{AUDIO_DIR}/segment_{i}.mp3"
            if os.path.exists(audio_file):
                f.write(f"file '{audio_file}'\n")

    # Concatenate
    subprocess.run([
        "ffmpeg", "-f", "concat", "-safe", "0",
        "-i", concat_file,
        "-c", "copy",
        "-y", f"{AUDIO_DIR}/combined.mp3"
    ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def create_final_video(video_file: str):
    """Combine video and audio into final output"""
    print("Creating final video...")

    combine_audio()

    subprocess.run([
        "ffmpeg",
        "-i", video_file,
        "-i", f"{AUDIO_DIR}/combined.mp3",
        "-c:v", "libx264",
        "-c:a", "aac",
        "-shortest",
        "-y", OUTPUT_FILE
    ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    size_mb = os.path.getsize(OUTPUT_FILE) / (1024 * 1024)
    print(f"\nDemo complete! Video saved to: {OUTPUT_FILE} ({size_mb:.1f} MB)")


async def run_demo():
    """Main demo execution"""
    print("=" * 60)
    print("  Automated Demo Recording")
    print("=" * 60)

    # Generate audio first
    await generate_audio()

    # Enable demo mode
    enable_demo_mode()

    # Setup video directory
    os.makedirs(VIDEO_DIR, exist_ok=True)
    for f in os.listdir(VIDEO_DIR):
        os.remove(os.path.join(VIDEO_DIR, f))

    print("\nStarting browser recording...")

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=False)
        context = await browser.new_context(
            viewport={"width": 1920, "height": 1080},
            record_video_dir=VIDEO_DIR,
            record_video_size={"width": 1920, "height": 1080}
        )
        page = await context.new_page()

        # Load the page
        print("Loading page...")
        await page.goto(API, timeout=30000)
        await page.wait_for_load_state("domcontentloaded")
        await asyncio.sleep(2)

        # Execute each segment
        for i, segment in enumerate(DEMO_SEGMENTS):
            title = segment.get("title", "")
            highlight = segment.get("highlight")
            pause_before = segment.get("pause_before", 0)
            pause_after = segment.get("pause_after", 1)

            print(f"Segment {i+1}/{len(DEMO_SEGMENTS)}: {title}")

            # Pause before
            if pause_before > 0:
                await asyncio.sleep(pause_before)

            # Set highlight
            if highlight:
                set_demo_state(highlight=highlight)
                await asyncio.sleep(0.4)

            # Execute action
            await execute_action(page, segment)

            # Play narration
            if segment.get("narration"):
                play_audio_sync(i)

            # Pause after
            await asyncio.sleep(pause_after)

            # Clear highlight for next segment
            if highlight:
                set_demo_state()

        # Save video
        print("Saving video...")
        await context.close()
        await browser.close()

    # Find recorded video
    video_files = [f for f in os.listdir(VIDEO_DIR) if f.endswith('.webm')]
    if video_files:
        video_path = os.path.join(VIDEO_DIR, video_files[0])
        create_final_video(video_path)


if __name__ == "__main__":
    asyncio.run(run_demo())
