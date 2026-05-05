#!/usr/bin/env python3
"""CLI for voice cloning TTS using CosyVoice2 zero-shot inference."""

import sys
import os
import argparse
import time

COSYVOICE_DIR = os.path.join(os.path.dirname(__file__), "CosyVoice")
sys.path.insert(0, COSYVOICE_DIR)
sys.path.insert(0, os.path.join(COSYVOICE_DIR, "third_party", "Matcha-TTS"))

MODEL_DIR = os.path.join(COSYVOICE_DIR, "pretrained_models", "CosyVoice2-0.5B")


def main():
    parser = argparse.ArgumentParser(description="CosyVoice2 voice clone CLI")
    parser.add_argument("text", nargs="?", help="Text to synthesize")
    parser.add_argument("-o", "--output", default="output.wav", help="Output WAV file (default: output.wav)")
    parser.add_argument("--play", action="store_true", help="Play audio after generation (macOS afplay)")
    parser.add_argument("--interactive", "-i", action="store_true", help="Interactive mode: keep model loaded")
    parser.add_argument("--ref-audio", required=True, help="Reference audio WAV for voice cloning")
    parser.add_argument("--ref-text", required=True, help="Transcript of reference audio")
    args = parser.parse_args()

    print("Loading CosyVoice2 model...")
    load_start = time.time()
    from cosyvoice.cli.cosyvoice import CosyVoice2
    import torch
    import torchaudio

    model = CosyVoice2(model_dir=MODEL_DIR)
    print(f"Model loaded in {time.time() - load_start:.1f}s (device: {model.model.device})")

    def synthesize(text, output_path):
        start = time.time()
        results = list(model.inference_zero_shot(
            text, args.ref_text, args.ref_audio, stream=False
        ))
        audio = torch.cat([r["tts_speech"] for r in results], dim=-1)
        torchaudio.save(output_path, audio, model.sample_rate)
        dur = audio.shape[-1] / model.sample_rate
        elapsed = time.time() - start
        print(f"  -> {output_path} ({dur:.1f}s, generated in {elapsed:.1f}s)")
        return output_path

    def play_audio(path):
        os.system(f"afplay {path}")

    if args.interactive:
        print("\nInteractive mode. Type text to synthesize (Ctrl+C to exit):")
        count = 0
        while True:
            try:
                text = input("\n> ").strip()
                if not text:
                    continue
                count += 1
                out = f"output_{count:03d}.wav"
                synthesize(text, out)
                if args.play:
                    play_audio(out)
            except (KeyboardInterrupt, EOFError):
                print("\nBye!")
                break
    elif args.text:
        synthesize(args.text, args.output)
        if args.play:
            play_audio(args.output)
    else:
        text = sys.stdin.read().strip()
        if text:
            synthesize(text, args.output)
            if args.play:
                play_audio(args.output)
        else:
            parser.print_help()


if __name__ == "__main__":
    main()
