"""
マイクの音声を5秒ごとに解析し、感情スコアをCSVに追記
出力：感情ログ/voice_{名前}.csv
実行：python RunEmpath.py
停止：Ctrl+C
"""

import os
import io
import time
import queue
import threading
from dataclasses import dataclass
from typing import Dict, List

import numpy as np
import sounddevice as sd
import soundfile as sf
import requests
import pandas as pd

# 設定
EMPATH_API_KEY = "zz0ZgPuydxhAgMHke_fXCSAX7QEuLawZirjBKS9GuBY"
EMPATH_API_URL = "https://api.webempath.net/v2/analyzeWav"
MODALITY = "voice"
EMOTION_MAP = [
    ("anger", "怒り"),
    ("joy", "喜び"),
    ("sorrow", "悲しみ"),
    ("energy", "活発"),
    ("calm", "落ち着き"),
]
SAMPLE_RATE = 11025
CHANNELS = 1
CHUNK_SEC = 5

@dataclass
class SegmentResult:
    start_sec: int
    wav_bytes: bytes

def stereo_to_mono(x: np.ndarray) -> np.ndarray:
    if x.ndim == 2 and x.shape[1] > 1:
        return x.mean(axis=1, keepdims=True)
    return x

def rec_chunk(seconds: int, samplerate: int, channels: int, device=None) -> np.ndarray:
    rec = sd.rec(int(seconds * samplerate), samplerate=samplerate,
                 channels=channels, dtype="float32", device=device)
    sd.wait()
    x = np.clip(rec, -1.0, 1.0)
    x = stereo_to_mono(x)
    return x

def wav_bytes_from_numpy(x: np.ndarray, samplerate: int) -> bytes:
    buf = io.BytesIO()
    with sf.SoundFile(buf, mode="w", samplerate=samplerate, channels=x.shape[1],
                      format="WAV", subtype="PCM_16") as f:
        f.write(x)
    return buf.getvalue()

def analyze_empath_bytes(wav_bytes: bytes) -> Dict[str, float]:
    files = {"wav": ("chunk.wav", wav_bytes, "audio/wav")}
    data = {"apikey": EMPATH_API_KEY}
    r = requests.post(EMPATH_API_URL, data=data, files=files, timeout=20)
    r.raise_for_status()
    res = r.json()
    return {k: float(res.get(k, 0.0)) for k, _ in EMOTION_MAP}

def to_rows_common(start_sec: int, scores: Dict[str, float]) -> List[Dict]:
    total = float(sum(max(0.0, v) for v in scores.values()))
    ratios = {k: (max(0.0, scores.get(k, 0.0)) / total if total > 0 else 0.0) for k, _ in EMOTION_MAP}
    dominant = max(ratios.items(), key=lambda kv: kv[1])[0] if ratios else None
    rows: List[Dict] = []
    for emo_en, emo_ja in EMOTION_MAP:
        rows.append({
            "start_sec": int(start_sec),
            "modality": MODALITY,
            "emotion_en": emo_en,
            "emotion_ja": emo_ja,
            "value_raw": float(scores.get(emo_en, 0.0)),
            "value_ratio": float(ratios.get(emo_en, 0.0)),
            "is_dominant": (emo_en == dominant),
        })
    return rows

def ensure_csv(csv_path: str) -> None:
    cols = ["start_sec", "modality", "emotion_en", "emotion_ja",
            "value_raw", "value_ratio", "is_dominant"]
    if not os.path.exists(csv_path):
        os.makedirs(os.path.dirname(csv_path), exist_ok=True)
        pd.DataFrame([], columns=cols).to_csv(csv_path, index=False, encoding="utf-8")

def writer_thread(csv_path: str, q: "queue.Queue[SegmentResult]"):
    ensure_csv(csv_path)
    while True:
        seg = q.get()
        if seg is None:
            break
        try:
            scores = analyze_empath_bytes(seg.wav_bytes)
        except Exception:
            scores = {k: 0.0 for k, _ in EMOTION_MAP}
        df = pd.DataFrame(to_rows_common(seg.start_sec, scores))
        df.to_csv(csv_path, mode="a", header=False, index=False, encoding="utf-8")

def main():
    name = input("名前を入力してください。(例: Mimura)：").strip() or "User"
    print("感情認識を開始しました。")
    out_dir = "感情ログ"
    os.makedirs(out_dir, exist_ok=True)
    csv_path = os.path.join(out_dir, f"voice_{name}.csv")

    qseg: "queue.Queue[SegmentResult]" = queue.Queue(maxsize=64)
    th = threading.Thread(target=writer_thread, args=(csv_path, qseg), daemon=True)
    th.start()

    session_start = time.time()
    try:
        while True:
            start_sec = time.time() - session_start
            bin_start = (int(start_sec) // CHUNK_SEC) * CHUNK_SEC
            x = rec_chunk(CHUNK_SEC, SAMPLE_RATE, CHANNELS)
            wav_bytes = wav_bytes_from_numpy(x, SAMPLE_RATE)
            qseg.put(SegmentResult(start_sec=bin_start, wav_bytes=wav_bytes))
            # ログ
            t0 = bin_start
            t1 = t0 + CHUNK_SEC
            print(f"{t0}-{t1}秒を記録")
    except KeyboardInterrupt:
        pass
    finally:
        qseg.put(None)
        th.join()
        print(f"完了しました。（CSV：{csv_path}）")

if __name__ == "__main__":
    main()