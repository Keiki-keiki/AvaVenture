"""
Webカメラの映像から表情を解析し、5秒ごとに感情スコアをCSVに追記
出力: 感情ログ/face_{名前}.csv
実行: python RunDeepface.py
停止: q または Ctrl+C
"""

import os
import time
import csv
from collections import Counter
from typing import List

import cv2
from deepface import DeepFace

# 解析間隔（秒）
INTERVAL_SEC = 5
# 感情ラベル
EMOS = ["angry","disgust","fear","happy","sad","surprise","neutral"]
EMOS_JA = {
    "angry":"怒り","disgust":"嫌悪","fear":"恐れ","happy":"喜び",
    "sad":"悲しみ","surprise":"驚き","neutral":"無表情",
}

def init_csv(csv_path: str) -> None:
    os.makedirs(os.path.dirname(csv_path), exist_ok=True)
    header = [
        "start_sec","modality","emotion_en","emotion_ja",
        "value_raw","value_ratio","is_dominant"
    ]
    if not os.path.exists(csv_path):
        with open(csv_path, "w", newline="", encoding="utf-8") as f:
            csv.writer(f).writerow(header)

def save_interval(csv_path: str, start_sec: int, dominant_list: List[str]) -> None:
    counts = Counter(dominant_list)
    total = sum(counts.get(e, 0) for e in EMOS)
    max_val = max([counts.get(e, 0) for e in EMOS] or [0])
    with open(csv_path, "a", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        for e in EMOS:
            raw = counts.get(e, 0)
            ratio = (raw / total) if total > 0 else 0.0
            is_dom = (raw == max_val and max_val > 0)
            w.writerow([start_sec, "face", e, EMOS_JA[e], raw, ratio, is_dom])

def main() -> None:
    name = input("名前を入力してください。(例: Mimura)：").strip() or "User"
    print("感情認識を開始しました。")
    out_dir = "感情ログ"
    os.makedirs(out_dir, exist_ok=True)
    csv_path = os.path.join(out_dir, f"face_{name}.csv")
    init_csv(csv_path)

    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        raise RuntimeError("Webカメラを開けませんでした。")

    start_time = time.time()
    current_start = None
    buffer_emotions: List[str] = []

    try:
        while True:
            ok, frame = cap.read()
            if not ok:
                time.sleep(0.01)
                continue

            elapsed = int(time.time() - start_time)
            interval_start = (elapsed // INTERVAL_SEC) * INTERVAL_SEC
            if current_start is None:
                current_start = interval_start

            # 解析
            try:
                res = DeepFace.analyze(frame, actions=["emotion"], enforce_detection=False)
                if isinstance(res, (list, tuple)):
                    res = res[0]
                emo = res.get("dominant_emotion")
                if emo in EMOS:
                    buffer_emotions.append(emo)
                    cv2.putText(frame, emo, (16, 48), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)
            except Exception:
                pass

            if interval_start != current_start:
                save_interval(csv_path, current_start, buffer_emotions)
                print(f"{current_start}-{current_start + INTERVAL_SEC}秒を記録")
                buffer_emotions.clear()
                current_start = interval_start

            cv2.imshow("Face Emotion (5s)", frame)
            if cv2.waitKey(1) & 0xFF == ord('q'):
                if buffer_emotions:
                    
                    save_interval(csv_path, current_start, buffer_emotions)
                    print(f"{current_start}-{current_start + INTERVAL_SEC}秒を記録")
                    buffer_emotions.clear()
                break

    finally:
        cap.release()
        cv2.destroyAllWindows()
        print(f"完了しました。（CSV: {csv_path}）")

if __name__ == "__main__":
    main()