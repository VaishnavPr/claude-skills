#!/usr/bin/env python3
"""
Google Drive Upload Utility for Claude Code (rclone backend).

Usage:
    # Upload a file to Drive root
    python3 gdrive_upload.py /path/to/file.docx

    # Upload to a specific folder
    python3 gdrive_upload.py /path/to/file.docx --folder "EAA Analysis"

    # Upload and get shareable link
    python3 gdrive_upload.py /path/to/file.docx --share

    # Upload with custom name
    python3 gdrive_upload.py /path/to/file.docx --name "Custom Name.docx"

    # List recent files
    python3 gdrive_upload.py --list

Prerequisites:
    rclone installed and configured with a 'gdrive' remote:
        brew install rclone
        rclone config create gdrive drive scope drive.file
"""

import argparse
import json
import subprocess
import sys
from pathlib import Path

REMOTE = "gdrive"


def run_rclone(args, capture=True):
    """Run an rclone command and return output."""
    cmd = ["rclone"] + args
    result = subprocess.run(cmd, capture_output=capture, text=True)
    if result.returncode != 0:
        stderr = result.stderr.strip() if capture else ""
        if "didn't find section in config" in stderr or "not found" in stderr:
            print("ERROR: rclone 'gdrive' remote not configured.")
            print("Run: rclone config create gdrive drive scope drive.file")
            sys.exit(1)
        if stderr:
            print(f"ERROR: {stderr}")
        sys.exit(1)
    return result.stdout.strip() if capture else ""


def upload_file(file_path, folder_name=None, share=False, custom_name=None):
    """Upload a file to Google Drive via rclone."""
    file_path = Path(file_path).resolve()
    if not file_path.exists():
        print(f"ERROR: File not found: {file_path}")
        sys.exit(1)

    # Determine destination
    dest_name = custom_name or file_path.name
    if folder_name:
        dest = f"{REMOTE}:{folder_name}/{dest_name}"
        # Ensure folder exists
        run_rclone(["mkdir", f"{REMOTE}:{folder_name}"])
    else:
        dest = f"{REMOTE}:{dest_name}"

    # Upload
    print(f"Uploading: {file_path.name} -> {dest}")
    run_rclone(["copyto", str(file_path), dest], capture=False)
    print(f"Uploaded successfully!")

    # Get file info (ID and link)
    list_path = f"{REMOTE}:{folder_name}" if folder_name else f"{REMOTE}:"
    lsjson_out = run_rclone(["lsjson", list_path, "--no-modtime", "--no-mimetype"])

    try:
        files = json.loads(lsjson_out)
        uploaded = next((f for f in files if f["Name"] == dest_name), None)
        if uploaded:
            file_id = uploaded.get("ID", "")
            print(f"  Name: {dest_name}")
            print(f"  ID:   {file_id}")
            if file_id:
                print(f"  Link: https://drive.google.com/file/d/{file_id}/view")
    except (json.JSONDecodeError, StopIteration):
        pass

    # Share if requested
    if share:
        # Get the file ID for sharing
        about_path = f"{REMOTE}:{folder_name}/{dest_name}" if folder_name else f"{REMOTE}:{dest_name}"
        lsjson_out = run_rclone(["lsjson", about_path, "--no-modtime", "--no-mimetype"])
        try:
            files = json.loads(lsjson_out)
            if files:
                file_id = files[0].get("ID", "")
                if file_id:
                    # Use rclone backend command to set sharing
                    result = subprocess.run(
                        ["rclone", "backend", "set", f"{REMOTE}:", "-o",
                         f"id={file_id}", "-o", "role=reader", "-o", "type=anyone"],
                        capture_output=True, text=True
                    )
                    if result.returncode == 0:
                        share_link = f"https://drive.google.com/file/d/{file_id}/view?usp=sharing"
                        print(f"  Shareable link: {share_link}")
                    else:
                        # Fallback: just show the link
                        print(f"  Link (share manually): https://drive.google.com/file/d/{file_id}/view")
        except (json.JSONDecodeError, IndexError):
            print("  Could not retrieve shareable link")


def list_recent(count=10):
    """List files in Drive root."""
    lsjson_out = run_rclone(["lsjson", f"{REMOTE}:", "--no-modtime"])

    try:
        files = json.loads(lsjson_out)
        if not files:
            print("No files found.")
            return

        print(f"Files in Drive ({len(files)}):")
        for f in files[:count]:
            name = f.get("Name", "?")
            fid = f.get("ID", "")
            ftype = "folder" if f.get("IsDir") else f.get("MimeType", "file")
            print(f"  {name}")
            if fid:
                if f.get("IsDir"):
                    print(f"    https://drive.google.com/drive/folders/{fid}")
                else:
                    print(f"    https://drive.google.com/file/d/{fid}/view")
            print()
    except json.JSONDecodeError:
        print("Could not parse file listing")


def main():
    parser = argparse.ArgumentParser(
        description="Upload files to Google Drive via rclone",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )

    parser.add_argument("file", nargs="?", help="File to upload")
    parser.add_argument("--folder", help="Upload to this Drive folder (created if needed)")
    parser.add_argument("--share", action="store_true", help="Make file shareable via link")
    parser.add_argument("--name", help="Custom file name in Drive")
    parser.add_argument("--list", action="store_true", help="List files in Drive")

    args = parser.parse_args()

    if args.list:
        list_recent()
    elif args.file:
        upload_file(args.file, folder_name=args.folder, share=args.share, custom_name=args.name)
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
