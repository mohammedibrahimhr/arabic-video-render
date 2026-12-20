"""
Azure TTS -> per-scene MP3 + word-level timings (for Remotion captions).

Setup:
  pip install azure-cognitiveservices-speech
  export AZURE_SPEECH_KEY=...        # use an S0 (paid) resource for monetized content
  export AZURE_SPEECH_REGION=uaenorth

Run:
  python tts_azure.py scenes.json out/
Output:
  out/scene_01.mp3 ...
  out/timeline.json   (scene start/duration + words, all in ms and frames)
"""
import json
import os
import sys
from xml.sax.saxutils import escape

import azure.cognitiveservices.speech as speechsdk

VOICE = os.getenv("AZURE_VOICE", "ar-EG-SalmaNeural")  # or ar-EG-ShakirNeural
RATE = os.getenv("AZURE_RATE", "-5%")                  # slightly slower = clearer Arabic
FPS = 30
TICKS_PER_MS = 10_000                                  # SDK offsets are 100ns ticks
GAP_MS = 250                                           # pause between scenes


def build_ssml(text: str) -> str:
    return (
        '<speak version="1.0" xmlns="http://www.w3.org/2001/10/synthesis" '
        f'xml:lang="ar-EG"><voice name="{VOICE}">'
        f'<prosody rate="{RATE}">{escape(text)}</prosody></voice></speak>'
    )


def to_ms(value) -> float:
    """audio_offset is ticks (int); duration may be timedelta or ticks."""
    if hasattr(value, "total_seconds"):
        return value.total_seconds() * 1000
    return value / TICKS_PER_MS


def synth_scene(synth, text, mp3_path, boundaries):
    def on_boundary(evt):
        if evt.boundary_type != speechsdk.SpeechSynthesisBoundaryType.Word:
            return
        boundaries.append(
            {"text": evt.text, "start": to_ms(evt.audio_offset), "dur": to_ms(evt.duration)}
        )

    synth.synthesis_word_boundary.connect(on_boundary)
    result = synth.speak_ssml_async(build_ssml(text)).get()
    synth.synthesis_word_boundary.disconnect_all()

    if result.reason != speechsdk.ResultReason.SynthesizingAudioCompleted:
        detail = result.cancellation_details
        raise RuntimeError(f"TTS failed: {detail.reason} {detail.error_details}")
    return to_ms(result.audio_duration)


def dedupe(words):
    """Azure sometimes emits duplicate boundary events (known issue)."""
    seen, out = set(), []
    for w in sorted(words, key=lambda x: x["start"]):
        key = (w["text"], round(w["start"]))
        if key in seen:
            continue
        seen.add(key)
        out.append(w)
    return out


def main(scenes_path, out_dir):
    os.makedirs(out_dir, exist_ok=True)
    scenes = json.load(open(scenes_path, encoding="utf-8"))

    cfg = speechsdk.SpeechConfig(
        subscription=os.environ["AZURE_SPEECH_KEY"],
        region=os.environ["AZURE_SPEECH_REGION"],
    )
    cfg.set_speech_synthesis_output_format(
        speechsdk.SpeechSynthesisOutputFormat.Audio24Khz96KBitRateMonoMp3
    )
    cfg.set_property(speechsdk.PropertyId.SpeechServiceResponse_RequestWordBoundary, "true")

    timeline, cursor = [], 0.0
    for i, scene in enumerate(scenes, 1):
        mp3 = os.path.join(out_dir, f"scene_{i:02d}.mp3")
        audio_cfg = speechsdk.audio.AudioOutputConfig(filename=mp3)
        synth = speechsdk.SpeechSynthesizer(speech_config=cfg, audio_config=audio_cfg)

        raw = []
        dur = synth_scene(synth, scene["text"], mp3, raw)
        words = dedupe(raw)
        if words and all(w["dur"] == 0 for w in words):
            raise RuntimeError("All word durations are 0 - update the Speech SDK.")

        timeline.append(
            {
                "id": scene.get("id", i),
                "audio": os.path.basename(mp3),
                "visual": scene.get("visual", ""),
                "onscreen": scene.get("onscreen", ""),
                "keywords": scene.get("keywords", []),
                "startMs": round(cursor),
                "durationMs": round(dur),
                "startFrame": round(cursor / 1000 * FPS),
                "durationFrames": round(dur / 1000 * FPS),
                "words": [
                    {"text": w["text"], "startMs": round(w["start"]), "endMs": round(w["start"] + w["dur"])}
                    for w in words
                ],
            }
        )
        cursor += dur + GAP_MS
        print(f"scene {i}: {dur/1000:.1f}s, {len(words)} words")

    out = {"fps": FPS, "totalMs": round(cursor), "scenes": timeline}
    with open(os.path.join(out_dir, "timeline.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    print("done ->", os.path.join(out_dir, "timeline.json"))


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit("usage: python tts_azure.py scenes.json out/")
    main(sys.argv[1], sys.argv[2])
