import json
import sys
import os
import uuid
import wave
import base64
import tempfile
import threading
import time

import pyaudio
import requests
import keyboard

CHUNK = 1024
FORMAT = pyaudio.paInt16
CHANNELS = 1
RATE = 16000


def load_config():
    config_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "config.json")
    if not os.path.exists(config_path):
        print(f"[ERROR] config.json not found at {config_path}")
        print("Please copy config.json and fill in your API credentials.")
        sys.exit(1)
    with open(config_path, encoding="utf-8") as f:
        return json.load(f)


def save_wav(audio, frames_data):
    tmp = tempfile.NamedTemporaryFile(suffix=".wav", delete=False)
    wf = wave.open(tmp.name, "wb")
    wf.setnchannels(CHANNELS)
    wf.setsampwidth(audio.get_sample_size(FORMAT))
    wf.setframerate(RATE)
    wf.writeframes(b"".join(frames_data))
    wf.close()
    return tmp.name


def recognize(cfg, wav_path):
    with open(wav_path, "rb") as f:
        base64_data = base64.b64encode(f.read()).decode("utf-8")

    headers = {
        "X-Api-Key": cfg.get("api_key", ""),
        "X-Api-Resource-Id": cfg.get("resource_id", ""),
        "X-Api-Request-Id": str(uuid.uuid4()),
        "X-Api-Sequence": "-1",
    }

    body = {
        "user": {"uid": "demo_user"},
        "audio": {"data": base64_data},
        "request": {
            "model_name": "bigmodel",
            "enable_itn": True,
            "enable_punc": True,
        },
    }

    try:
        resp = requests.post(
            cfg.get("recognize_url", ""), json=body, headers=headers, timeout=120
        )
        code = resp.headers.get("X-Api-Status-Code", "")
        if code == "20000000":
            result = resp.json()
            utterances = result.get("result", {}).get("utterances", [])
            text = "".join(u["text"] for u in utterances)
            if text:
                print(f"\n[RESULT] {text}")
            else:
                print("\n[INFO] No speech detected.")
        elif code == "20000003":
            print("\n[INFO] No speech detected.")
        else:
            msg = resp.headers.get("X-Api-Message", "Unknown error")
            print(f"\n[ERROR] API error ({code}): {msg}")
    except requests.RequestException as e:
        print(f"\n[ERROR] Request failed: {e}")


def main():
    cfg = load_config()

    if not cfg.get("api_key") or cfg["api_key"] == "YOUR_API_KEY_HERE":
        print("[ERROR] Please fill in api_key in config.json")
        sys.exit(1)

    record_key = cfg.get("record_key", "v")
    exit_key = cfg.get("exit_key", "esc")

    audio = pyaudio.PyPyAudio() if hasattr(pyaudio, "PyPyAudio") else pyaudio.PyAudio()

    frames = []
    recording = False
    stream = None
    exit_flag = threading.Event()

    def record_loop():
        nonlocal frames, stream, recording
        while recording:
            try:
                data = stream.read(CHUNK, exception_on_overflow=False)
                frames.append(data)
            except Exception:
                break

    def on_key(event):
        nonlocal frames, stream, recording

        if event.name == record_key:
            if event.event_type == keyboard.KEY_DOWN and not recording:
                recording = True
                frames = []
                stream = audio.open(
                    format=FORMAT, channels=CHANNELS, rate=RATE,
                    input=True, frames_per_buffer=CHUNK,
                )
                threading.Thread(target=record_loop, daemon=True).start()
                print(f"\r[REC] Recording... (release '{record_key}' to stop)", end="", flush=True)
            elif event.event_type == keyboard.KEY_UP and recording:
                recording = False
                time.sleep(0.1)
                if stream:
                    try:
                        stream.stop_stream()
                        stream.close()
                    except Exception:
                        pass
                if frames:
                    print(f"\r[INFO] Recognizing...                    ", end="", flush=True)
                    wav_path = save_wav(audio, frames)
                    threading.Thread(target=recognize, args=(cfg, wav_path), daemon=True).start()
            return False

        if event.name == exit_key and event.event_type == keyboard.KEY_DOWN:
            exit_flag.set()
            return False

        return True

    keyboard.hook(on_key)

    print("=" * 40)
    print("  SpellVoice - Push-to-Talk STT Demo")
    print("=" * 40)
    print(f"  Record key : hold '{record_key}' to record")
    print(f"  Exit key   : {exit_key}")
    print("=" * 40)
    print("Listening for key events...")

    try:
        exit_flag.wait()
    except KeyboardInterrupt:
        pass

    keyboard.unhook_all()
    audio.terminate()
    print("\nBye!")


if __name__ == "__main__":
    main()
