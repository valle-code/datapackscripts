import os
import shutil
import time
import json
from pathlib import Path
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler
import re

CONFIG_PATH = "config.json"

if not os.path.exists(CONFIG_PATH):
    raise FileNotFoundError(f"{CONFIG_PATH} not found. Please create the file with the necessary paths.")

with open(CONFIG_PATH, "r", encoding="utf-8") as f:
    config = json.load(f)

SEASON = config["SEASON"]
SETUPS_F3 = config["SETUPS_F3"]
SETUPS_SFL = config["SETUPS_SFL"]
TELEMETRY_DIR = config["TELEMETRY_DIR"]
LAPFILES_DIR = config["LAPFILES_DIR"]
REPLAYS_DIR = config["REPLAYS_DIR"]
DEST_BASE_F3 = config["DEST_BASE_F3"]
DEST_BASE_SFL = config["DEST_BASE_SFL"]

def copy_file(src, dst):
    if os.path.exists(src):
        shutil.copy2(src, dst)
        print(f"Copied: {src} → {dst}")
    else:
        print(f"Not found: {src}")

def most_recent_file(folder, extension):
    files = list(Path(folder).glob(f"*.{extension}"))
    return max(files, key=os.path.getmtime) if files else None

def copy_setups(setup_folder, week, dest_folder):
    week_folder = os.path.join(setup_folder, f"SRS-car-week{week}")
    if os.path.exists(week_folder):
        shutil.copytree(week_folder, os.path.join(dest_folder, f"SRS-car-week{week}"), dirs_exist_ok=True)
        print(f"Copied setups from {week_folder}.")
    else:
        print(f"Setups folder not found: {week_folder}")

def copy_laptimes(track, dest_folder):
    track_folder = os.path.join(LAPFILES_DIR, track)
    if os.path.exists(track_folder):
        for ext in ["blap", "olap"]:
            file = most_recent_file(track_folder, ext)
            if file:
                copy_file(file, dest_folder)
    else:
        print(f"Track folder not found: {track_folder}")

class ReplayHandler(FileSystemEventHandler):
    def on_created(self, event):
        if not event.is_directory and event.src_path.endswith(".rpy"):
            filename = os.path.basename(event.src_path)
            print(f"New replay detected: {filename}")

            match = re.match(r"srs_(f3|sfl)_(\w+)_w(\d+)_", filename)
            if not match:
                print("Filename format not valid for SRS.")
                return

            car, track, week = match.groups()
            week = int(week)

            if car == "f3":
                dest_base = DEST_BASE_F3
                setup_folder = SETUPS_F3
            else:
                dest_base = DEST_BASE_SFL
                setup_folder = SETUPS_SFL

            dest_folder = os.path.join(dest_base, f"SRS-{car.upper()}-{SEASON}", f"SRS-car-week{week}")
            os.makedirs(dest_folder, exist_ok=True)

            copy_setups(setup_folder, week, dest_folder)

            ibt_file = most_recent_file(TELEMETRY_DIR, "ibt")
            if ibt_file:
                copy_file(ibt_file, dest_folder)

            copy_laptimes(track, dest_folder)

            copy_file(event.src_path, dest_folder)

            print("DataPack created successfully.")

if __name__ == "__main__":
    print("Monitoring replays folder...")
    event_handler = ReplayHandler()
    observer = Observer()
    observer.schedule(event_handler, REPLAYS_DIR, recursive=False)
    observer.start()

    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        observer.stop()
    observer.join()
