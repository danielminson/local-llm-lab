"""Servidor TTS mínimo com a API da OpenAI (POST /v1/audio/speech), iniciado pelo llama-swap.

Um processo por motor:
  python tts_server.py --engine supertonic --port 10010   # rápido (RTF ~0.24), voz padrão M1
  python tts_server.py --engine omnivoice  --port 10011   # mais natural, lento na CPU (RTF ~7), voz "grave"

Request:  {"model": "...", "input": "texto", "voice": "M1"|"grave", "speed": 1.0, "language": "pt"}
Resposta: audio/wav (24 kHz)

Ver docs/voz-e-embeddings.md.
"""

import argparse
import io
import json
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import soundfile as sf

VOICES_DIR = Path(r"C:\LLM\tts\voices")


class Supertonic:
    default_voice = "M1"

    def __init__(self):
        from supertonic import TTS

        self.tts = TTS(auto_download=True)
        self.styles = {}

    def synth(self, text, voice, speed, lang):
        if voice not in self.styles:
            self.styles[voice] = self.tts.get_voice_style(voice_name=voice)
        wav, _ = self.tts.synthesize(text, voice_style=self.styles[voice], lang=lang, speed=speed)
        return wav.squeeze(), self.tts.sample_rate


class OmniVoiceEngine:
    default_voice = "grave"
    # Vozes por descrição ("voice design"): ~3x mais rápido que clonar um áudio de referência na CPU.
    # A semente fixa faz a mesma voz sair em todos os pedidos.
    PRESETS = {"grave": "male, middle-aged, low pitch"}
    SEED = 1234

    def __init__(self):
        import torch
        from omnivoice import OmniVoice

        self.torch = torch
        self.model = OmniVoice.from_pretrained("k2-fsa/OmniVoice", device_map="cpu", dtype=torch.float32)
        self.prompts = {}

    def synth(self, text, voice, speed, lang):
        self.torch.manual_seed(self.SEED)
        if voice in self.PRESETS:
            audio = self.model.generate(text=text, instruct=self.PRESETS[voice], language_id=lang, speed=speed)
            return audio[0], 24000

        from omnivoice import VoiceClonePrompt

        if voice not in self.prompts:
            # voz clonada (lenta): C:\LLM\tts\voices\<nome>.pt, criada com create_voice_clone_prompt
            self.prompts[voice] = VoiceClonePrompt.load(str(VOICES_DIR / f"{voice}.pt"))
        audio = self.model.generate(text=text, voice_clone_prompt=self.prompts[voice], language_id=lang, speed=speed)
        return audio[0], 24000


ENGINES = {"supertonic": Supertonic, "omnivoice": OmniVoiceEngine}


def make_handler(engine):
    lock = threading.Lock()  # um áudio por vez: os motores não são thread-safe

    class Handler(BaseHTTPRequestHandler):
        def _send(self, code, body, ctype="application/json"):
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            if self.path in ("/health", "/v1/models"):
                self._send(200, b'{"status":"ok"}')
            else:
                self._send(404, b'{"error":"not found"}')

        def do_POST(self):
            if self.path != "/v1/audio/speech":
                return self._send(404, b'{"error":"not found"}')
            try:
                req = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))))
                text = req["input"]
                voice = req.get("voice") or engine.default_voice
                speed = float(req.get("speed", 1.0))
                lang = req.get("language", "pt")
                t0 = time.time()
                with lock:
                    wav, sr = engine.synth(text, voice, speed, lang)
                buf = io.BytesIO()
                sf.write(buf, wav, sr, format="WAV")
                dur = len(wav) / sr
                print(f"{voice}: {dur:.1f}s de áudio em {time.time() - t0:.1f}s", flush=True)
                self._send(200, buf.getvalue(), "audio/wav")
            except Exception as e:  # erro vira JSON para o cliente, não derruba o servidor
                self._send(400, json.dumps({"error": f"{type(e).__name__}: {e}"}).encode())

        def log_message(self, *args):
            pass

    return Handler


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--engine", choices=ENGINES, required=True)
    ap.add_argument("--port", type=int, required=True)
    args = ap.parse_args()
    engine = ENGINES[args.engine]()
    print(f"{args.engine} pronto na porta {args.port}", flush=True)
    ThreadingHTTPServer(("127.0.0.1", args.port), make_handler(engine)).serve_forever()
