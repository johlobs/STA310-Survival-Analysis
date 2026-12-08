"""Round 2: Arthur (am_santa) slower/lower; child voices with natural pitch."""
from pathlib import Path
import numpy as np
from kokoro_onnx import Kokoro
from make_samples import to_mp3, LINES, K

HERE = Path(__file__).resolve().parent

def speak(kokoro, text, voice, lang, pitch, speed):
    factor = 1 / pitch
    audio, sr = kokoro.create(text, voice=voice, speed=speed * factor, lang=lang)
    if factor != 1.0:
        n = int(len(audio) * factor)
        audio = np.interp(np.linspace(0, len(audio) - 1, n), np.arange(len(audio)), audio).astype(np.float32)
    return audio, sr

CHILD_LINE = LINES["Ellie (9)"]
CANDS = {
    "Arthur (82)": (LINES["Arthur (82)"], [
        ("am_santa", "en-us", 0.95, 1.0, "your pick, for comparison"),
        ("am_santa", "en-us", 0.95, 0.88, "same pitch, slower"),
        ("am_santa", "en-us", 0.90, 1.0, "lower pitch"),
        ("am_santa", "en-us", 0.90, 0.88, "lower and slower"),
        ("am_santa", "en-us", 0.86, 0.90, "lowest, slower"),
    ]),
    "Child (natural pitch)": (CHILD_LINE, [
        ("af_sky", "en-us", 1.0, 1.05, "girl, light voice"),
        ("af_nova", "en-us", 1.0, 1.05, "girl, bright"),
        ("bf_lily", "en-gb", 1.0, 1.05, "girl, British"),
        ("af_aoede", "en-us", 1.0, 1.05, "girl, soft"),
        ("af_kore", "en-us", 1.0, 1.05, "girl, clear"),
        ("am_puck", "en-us", 1.0, 1.08, "boy, playful"),
        ("am_echo", "en-us", 1.0, 1.05, "boy, light"),
        ("af_sky", "en-us", 1.04, 1.05, "girl, only a touch higher"),
    ]),
}

def main():
    kokoro = Kokoro(str(K / "kokoro-v1.0.int8.onnx"), str(K / "voices-v1.0.bin"))
    html = ["<!doctype html><meta charset='utf-8'><title>Voice samples 2</title>",
            "<style>body{font-family:system-ui;max-width:760px;margin:2rem auto;padding:0 1rem}"
            "h2{margin-top:2rem}.row{display:flex;align-items:center;gap:1rem;margin:.4rem 0}"
            ".lab{width:17rem}audio{flex:1}</style><h1>Voice samples, round 2</h1>"
            "<p>Dana is set to <b>af_river</b>. Pitch below 1 = deeper, speed below 1 = slower.</p>"]
    for who, (line, cands) in CANDS.items():
        html.append(f"<h2>{who}</h2><p><i>“{line}”</i></p>")
        key = who.split()[0].lower()
        for i, (v, lang, pitch, speed, note) in enumerate(cands, 1):
            name = f"r2_{key}_{i}_{v}_p{pitch:g}_s{speed:g}.mp3"
            a, sr = speak(kokoro, line, v, lang, pitch, speed)
            to_mp3(a, sr, HERE / name)
            html.append(f"<div class='row'><span class='lab'><b>{who.split()[0]} {i}</b> · {v}, pitch {pitch:g}, speed {speed:g}<br><small>{note}</small></span>"
                        f"<audio controls preload='none' src='{name}'></audio></div>")
            print(name, flush=True)
    (HERE / "voices2.html").write_text("\n".join(html), encoding="utf8")

if __name__ == "__main__":
    main()
