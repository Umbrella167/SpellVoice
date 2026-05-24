import ctypes
import ctypes.wintypes
import json
import uuid
import wave
import base64
import tempfile
import threading
import time

import pyaudio
import pyperclip
import requests
import keyboard

user32 = ctypes.windll.user32

INPUT_KEYBOARD = 1
KEYEVENTF_KEYUP = 0x0002
KEYEVENTF_UNICODE = 0x0004
VK_RETURN = 0x0D
SCAN_RETURN = 0x1C


class MOUSEINPUT(ctypes.Structure):
    _fields_ = [
        ("dx", ctypes.c_long),
        ("dy", ctypes.c_long),
        ("mouseData", ctypes.wintypes.DWORD),
        ("dwFlags", ctypes.wintypes.DWORD),
        ("time", ctypes.wintypes.DWORD),
        ("dwExtraInfo", ctypes.POINTER(ctypes.c_ulong)),
    ]


class KEYBDINPUT(ctypes.Structure):
    _fields_ = [
        ("wVk", ctypes.wintypes.WORD),
        ("wScan", ctypes.wintypes.WORD),
        ("dwFlags", ctypes.wintypes.DWORD),
        ("time", ctypes.wintypes.DWORD),
        ("dwExtraInfo", ctypes.POINTER(ctypes.c_ulong)),
    ]


class HARDWAREINPUT(ctypes.Structure):
    _fields_ = [
        ("uMsg", ctypes.wintypes.DWORD),
        ("wParamL", ctypes.wintypes.WORD),
        ("wParamH", ctypes.wintypes.WORD),
    ]


class INPUT_UNION(ctypes.Union):
    _fields_ = [
        ("mi", MOUSEINPUT),
        ("ki", KEYBDINPUT),
        ("hi", HARDWAREINPUT),
    ]


class INPUT(ctypes.Structure):
    _fields_ = [
        ("type", ctypes.wintypes.DWORD),
        ("union", INPUT_UNION),
    ]


def _send_input(arr):
    return user32.SendInput(len(arr), ctypes.byref(arr), ctypes.sizeof(INPUT))


def _tap_enter():
    down = INPUT()
    down.type = INPUT_KEYBOARD
    down.union.ki.wVk = VK_RETURN
    down.union.ki.wScan = SCAN_RETURN
    up = INPUT()
    up.type = INPUT_KEYBOARD
    up.union.ki.wVk = VK_RETURN
    up.union.ki.wScan = SCAN_RETURN
    up.union.ki.dwFlags = KEYEVENTF_KEYUP
    _send_input((INPUT * 2)(down, up))


def _type_unicode_char(ch):
    encoded = ch.encode("utf-16-le")
    for i in range(0, len(encoded), 2):
        scan = int.from_bytes(encoded[i : i + 2], "little")
        down = INPUT()
        down.type = INPUT_KEYBOARD
        down.union.ki.wVk = 0
        down.union.ki.wScan = scan
        down.union.ki.dwFlags = KEYEVENTF_UNICODE
        up = INPUT()
        up.type = INPUT_KEYBOARD
        up.union.ki.wVk = 0
        up.union.ki.wScan = scan
        up.union.ki.dwFlags = KEYEVENTF_UNICODE | KEYEVENTF_KEYUP
        _send_input((INPUT * 2)(down, up))


CHUNK = 1024
FORMAT = pyaudio.paInt16
CHANNELS = 1
RATE = 16000


class STTEngine:
    def __init__(self, config):
        self.cfg = config
        self.recording = False
        self.typing = False
        self.frames = []
        self.audio = pyaudio.PyPyAudio() if hasattr(pyaudio, "PyPyAudio") else pyaudio.PyAudio()
        self.record_stream = None
        self.record_thread = None
        self._should_exit = threading.Event()

        self.on_status_change = None
        self.on_result = None

        self._update_context()

    def _update_context(self):
        hotwords = self.cfg.get("hotwords", [])
        scene_prompt = self.cfg.get("scene_prompt", "")
        context_data = []
        if scene_prompt:
            context_data.append({"text": scene_prompt})
        self.context = json.dumps(
            {
                "hotwords": [{"word": w} for w in hotwords],
                "context_type": "dialog_ctx",
                "context_data": context_data,
            },
            ensure_ascii=False,
        )

    def reload_config(self, config):
        self.cfg = config
        self._update_context()

    def _set_status(self, status):
        if self.on_status_change:
            self.on_status_change(status)

    def _emit_result(self, text, original=None):
        if self.on_result:
            self.on_result(text, original)

    def _sanitize(self, text):
        profane_map = self.cfg.get("profane_map", {})
        original = text
        for bad, good in profane_map.items():
            if bad.lower() in text.lower():
                text = text.replace(bad, good)
                text = text.replace(bad.lower(), good)
        return text, original if text != original else None

    def _record_loop(self):
        while self.recording:
            try:
                data = self.record_stream.read(CHUNK, exception_on_overflow=False)
                self.frames.append(data)
            except Exception:
                break

    def _save_wav(self, frames_data):
        tmp = tempfile.NamedTemporaryFile(suffix=".wav", delete=False)
        wf = wave.open(tmp.name, "wb")
        wf.setnchannels(CHANNELS)
        wf.setsampwidth(self.audio.get_sample_size(FORMAT))
        wf.setframerate(RATE)
        wf.writeframes(b"".join(frames_data))
        wf.close()
        return tmp.name

    def _type_in_game(self, text):
        self.typing = True
        time.sleep(0.1)
        _tap_enter()
        time.sleep(0.2)
        for ch in text:
            _type_unicode_char(ch)
            time.sleep(0.005)
        time.sleep(0.1)
        _tap_enter()
        time.sleep(0.1)
        self.typing = False

    def _recognize(self, file_path):
        self._set_status("recognizing")
        with open(file_path, "rb") as f:
            base64_data = base64.b64encode(f.read()).decode("utf-8")

        headers = {
            "X-Api-Key": self.cfg.get("api_key", ""),
            "X-Api-Resource-Id": self.cfg.get("resource_id", ""),
            "X-Api-Request-Id": str(uuid.uuid4()),
            "X-Api-Sequence": "-1",
        }

        body = {
            "user": {"uid": "stt_user"},
            "audio": {"data": base64_data},
            "request": {
                "model_name": "bigmodel",
                "enable_itn": True,
                "enable_punc": True,
                "corpus": {"context": self.context},
            },
        }

        try:
            resp = requests.post(
                self.cfg.get("recognize_url", ""), json=body, headers=headers, timeout=120
            )
            code = resp.headers.get("X-Api-Status-Code", "")
            if code == "20000000":
                result = resp.json()
                utterances = result.get("result", {}).get("utterances", [])
                texts = [u["text"] for u in utterances]
                text = "".join(texts)
                if text:
                    text, original = self._sanitize(text)
                    pyperclip.copy(text)
                    self._emit_result(text, original)
                    if self.cfg.get("auto_type_in_game", False):
                        threading.Thread(
                            target=self._type_in_game, args=(text,), daemon=True
                        ).start()
                else:
                    self._set_status("idle")
            elif code == "20000003":
                self._set_status("idle")
            else:
                msg = resp.headers.get("X-Api-Message", "")
                self._set_status("idle")
        except Exception:
            self._set_status("idle")

        if not self.recording:
            self._set_status("idle")

    def start_recording(self):
        if self.recording:
            return
        self.recording = True
        self.frames = []
        self.record_stream = self.audio.open(
            format=FORMAT,
            channels=CHANNELS,
            rate=RATE,
            input=True,
            frames_per_buffer=CHUNK,
        )
        self._set_status("recording")
        self.record_thread = threading.Thread(
            target=self._record_loop, daemon=True
        )
        self.record_thread.start()

    def stop_recording(self):
        if not self.recording:
            return
        self.recording = False
        if self.record_thread:
            self.record_thread.join(timeout=5)
        if self.record_stream:
            try:
                self.record_stream.stop_stream()
                self.record_stream.close()
            except Exception:
                pass
        if len(self.frames) > 0:
            wav_path = self._save_wav(self.frames)
            threading.Thread(
                target=self._recognize, args=(wav_path,), daemon=True
            ).start()
        else:
            self._set_status("idle")

    def on_key_event(self, event):
        if self.typing:
            return True

        record_key = self.cfg.get("record_key", "v")
        exit_key = self.cfg.get("exit_key", "esc")

        if event.name == record_key:
            if event.event_type == keyboard.KEY_DOWN:
                self.start_recording()
            elif event.event_type == keyboard.KEY_UP:
                self.stop_recording()
            return False

        if event.name == exit_key and event.event_type == keyboard.KEY_DOWN:
            self._should_exit.set()
            return False

        return True

    def start_listening(self):
        keyboard.hook(self.on_key_event)

    def stop_listening(self):
        keyboard.unhook_all()
        self._should_exit.set()

    def shutdown(self):
        self.stop_listening()
        self.audio.terminate()

    def wait(self):
        self._should_exit.wait()
