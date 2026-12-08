"""Voice candidates for the campfire podcast. Writes one mp3 per candidate and voices.html to listen."""
from pathlib import Path

import lameenc
import numpy as np
from kokoro_onnx import Kokoro

HERE = Path(__file__).resolve().parent
K = Path("C:/Users/nepet/tools/kokoro")

LINES = {
    "Maya": "Censored means we only know part of their time. The people who left early are the most important people in the study.",
    "Ellie (9)": "Maya? Why does your drawing go down like stairs? Are you a witch? You always know what time it is!",
    "Theo (19)": "Easy. She never learned while we watched, so keep her in the count. Wait, there's a counter now?",
    "Dana (47)": "Okay, I'm writing it down. Do I need to write it down? Will it be on the exam? I'm already nervous.",
    "Arthur (82)": "You know, that's the old life table. We did exactly that at the company, year by year. I might take it up with them.",
}
# (voice, lang, pitch); the first one per character is the current choice
CANDIDATES = {
    "Maya": [("af_nicole", "en-us", 1.0), ("af_heart", "en-us", 1.0), ("af_bella", "en-us", 1.0), ("bf_emma", "en-gb", 1.0)],
    "Ellie (9)": [("af_sky", "en-us", 1.16), ("af_sky", "en-us", 1.08), ("af_bella", "en-us", 1.12), ("af_heart", "en-us", 1.12),
                  ("af_nova", "en-us", 1.12), ("bf_lily", "en-gb", 1.10), ("af_kore", "en-us", 1.12)],
    "Theo (19)": [("am_puck", "en-us", 1.0), ("am_liam", "en-us", 1.0), ("am_echo", "en-us", 1.0), ("am_michael", "en-us", 1.05),
                  ("bm_lewis", "en-gb", 1.05), ("am_fenrir", "en-us", 1.0)],
    "Dana (47)": [("bf_alice", "en-gb", 1.0), ("bf_emma", "en-gb", 1.0), ("af_sarah", "en-us", 1.0), ("af_jessica", "en-us", 1.0),
                  ("af_river", "en-us", 1.0), ("bf_isabella", "en-gb", 0.96)],
    "Arthur (82)": [("bm_fable", "en-gb", 0.88), ("bm_george", "en-gb", 0.90), ("bm_daniel", "en-gb", 0.88), ("am_onyx", "en-us", 0.92),
                    ("am_santa", "en-us", 0.95), ("bm_lewis", "en-gb", 0.85)],
}


def speak(kokoro, text, voice, lang, pitch):
    factor = 1 / pitch
    audio, sr = kokoro.create(text, voice=voice, speed=factor, lang=lang)
    if factor != 1.0:
        n = int(len(audio) * factor)
        audio = np.interp(np.linspace(0, len(audio) - 1, n), np.arange(len(audio)), audio).astype(np.float32)
    return audio, sr


def to_mp3(audio, sr, path):
    enc = lameenc.Encoder()
    enc.set_bit_rate(96); enc.set_in_sample_rate(sr); enc.set_channels(1); enc.set_quality(2)
    path.write_bytes(enc.encode((np.clip(audio, -1, 1) * 32767).astype(np.int16).tobytes()) + enc.flush())


def main():
    kokoro = Kokoro(str(K / "kokoro-v1.0.int8.onnx"), str(K / "voices-v1.0.bin"))
    html = ["<!doctype html><meta charset='utf-8'><title>Voice samples</title>",
            "<style>body{font-family:system-ui;max-width:760px;margin:2rem auto;padding:0 1rem}"
            "h2{margin-top:2rem}.row{display:flex;align-items:center;gap:1rem;margin:.4rem 0}"
            ".lab{width:15rem}audio{flex:1}</style><h1>Campfire podcast: voice samples</h1>"
            "<p>The first option for each character is the voice used in episode 1. Higher pitch = higher number.</p>"]
    for who, cands in CANDIDATES.items():
        html.append(f"<h2>{who}</h2><p><i>“{LINES[who]}”</i></p>")
        for i, (voice, lang, pitch) in enumerate(cands, 1):
            name = f"{who.split()[0].lower()}_{i}_{voice}_{pitch:g}.mp3"
            audio, sr = speak(kokoro, LINES[who], voice, lang, pitch)
            to_mp3(audio, sr, HERE / name)
            tag = " (current)" if i == 1 and who != "Maya" else (" (current, from STA520)" if i == 1 else "")
            html.append(f"<div class='row'><span class='lab'><b>{who.split()[0]} {i}</b> · {voice}, pitch {pitch:g}{tag}</span>"
                        f"<audio controls preload='none' src='{name}'></audio></div>")
            print(name, flush=True)
    (HERE / "voices.html").write_text("\n".join(html), encoding="utf8")


if __name__ == "__main__":
    main()
