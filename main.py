import sys
import os
import io
import wave


COSYVOICE_DIR = os.path.join(os.path.dirname(__file__), "CosyVoice")
sys.path.insert(0, COSYVOICE_DIR)
sys.path.insert(0, os.path.join(COSYVOICE_DIR, "third_party", "Matcha-TTS"))

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response
from pydantic import BaseModel
import numpy as np

app = FastAPI(title="Voice Clone API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

cosyvoice_model = None
REFERENCE_AUDIO = os.environ["REFERENCE_AUDIO"]
REFERENCE_TRANSCRIPT = os.environ["REFERENCE_TRANSCRIPT"]
MODEL_DIR = os.path.join(COSYVOICE_DIR, "pretrained_models", "CosyVoice2-0.5B")


def get_model():
    global cosyvoice_model
    if cosyvoice_model is None:
        from cosyvoice.cli.cosyvoice import CosyVoice2
        import torch
        print("Loading CosyVoice2 model...")
        cosyvoice_model = CosyVoice2(model_dir=MODEL_DIR)
        print(f"CosyVoice2 model loaded (device: {cosyvoice_model.model.device}).")
    return cosyvoice_model


class SpeakRequest(BaseModel):
    text: str


@app.on_event("startup")
async def startup():
    try:
        get_model()
    except Exception as e:
        print(f"Warning: Could not pre-load model: {e}")
        print("Model will be loaded on first request.")


@app.post("/api/speak")
async def speak(req: SpeakRequest):
    if not req.text.strip():
        raise HTTPException(status_code=400, detail="Text is required")

    try:
        model = get_model()
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Model load error: {e}")

    try:
        import torch
        results = list(model.inference_zero_shot(
            req.text,
            REFERENCE_TRANSCRIPT,
            REFERENCE_AUDIO,
            stream=False,
        ))

        if not results:
            raise HTTPException(status_code=500, detail="No audio generated")

        audio_chunks = [r["tts_speech"] for r in results]
        audio_tensor = torch.cat(audio_chunks, dim=-1)

        audio_np = audio_tensor.squeeze().cpu().numpy()
        audio_int16 = (audio_np * 32767).astype(np.int16)

        wav_buffer = io.BytesIO()
        with wave.open(wav_buffer, "wb") as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)
            wf.setframerate(model.sample_rate)
            wf.writeframes(audio_int16.tobytes())

        return Response(
            content=wav_buffer.getvalue(),
            media_type="audio/wav",
            headers={"Content-Disposition": "inline; filename=speech.wav"},
        )

    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"TTS error: {e}")
