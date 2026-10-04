"""
Ponte do motor de voz clonada (Chatterbox Multilingual pt-BR) para o comando `falar`.

Roda no ambiente do ESTUDIO, nao no venv do ditar (ADR-0006): o Chatterbox exige
torch/numpy incompativeis com o CTranslate2 do Whisper. O `falar` chama este script como
outro processo:

    stdin : JSON {"trechos": [{"texto": ..., "pausa": ...}], "voz": "<ref.wav>",
                  "pasta": "<dir de saida>", "exageracao": 0.5, "cfg": 0.5,
                  "temperatura": 0.8, "semente": 0, "dispositivo": "cuda"}
    stdout: uma linha "WAV\t<caminho>" por trecho, na ordem, assim que cada um fica pronto
            (o `falar` toca enquanto os proximos sao gerados)
    stderr: progresso

O texto chega JA normalizado (falar_norm.py). Instalacao do estudio:
%USERPROFILE%\\.cache\\ditar\\estudio\\ (venv, codigo do Space oficial da Resemble AI, pesos).
Todo audio sai com a marca d'agua inaudivel PerTh do Chatterbox (mantida de proposito).
"""

from __future__ import annotations

import json
import re
import sys
import time
import wave
from pathlib import Path

ESTUDIO = Path.home() / ".cache" / "ditar" / "estudio"  # fora do %LOCALAPPDATA%: ver falar.py
sys.path.insert(0, str(ESTUDIO / "space" / "chatterbox" / "src"))

MAX_CHARS = 280  # o Space oficial corta em 300


def _log(msg: str) -> None:
    print(f"[falar-clone] {msg}", file=sys.stderr, flush=True)


def _partir(texto: str) -> list[str]:
    if len(texto) <= MAX_CHARS:
        return [texto]
    partes, atual = [], ""
    for p in re.split(r"(?<=[.!?,;:])\s+", texto):
        if atual and len(atual) + len(p) + 1 > MAX_CHARS:
            partes.append(atual)
            atual = p
        else:
            atual = f"{atual} {p}".strip()
    return partes + ([atual] if atual else [])


def _gravar(caminho: Path, audio, sr: int, pausa: float) -> None:
    import numpy as np

    a = np.concatenate([audio.astype(np.float32), np.zeros(int(pausa * sr), np.float32)])
    with wave.open(str(caminho), "wb") as f:
        f.setnchannels(1)
        f.setsampwidth(2)
        f.setframerate(sr)
        f.writeframes((np.clip(a, -1, 1) * 32767).astype("<i2").tobytes())


def main() -> int:
    for fluxo in (sys.stdout, sys.stderr):
        try:
            fluxo.reconfigure(encoding="utf-8")
        except AttributeError:
            pass
    # stdout e o canal do protocolo: biblioteca que da print (o perth imprime "loaded PerthNet")
    # vai para o stderr, e cada WAV pronto sai marcado com "WAV\t".
    protocolo, sys.stdout = sys.stdout, sys.stderr
    pedido = json.loads(sys.stdin.buffer.read().decode("utf-8"))
    pasta = Path(pedido["pasta"])
    pasta.mkdir(parents=True, exist_ok=True)

    import torch
    from chatterbox.tts import ChatterboxTTS, S3GEN_FILENAME, T3_FILENAME

    disp = pedido.get("dispositivo") or ("cuda" if torch.cuda.is_available() else "cpu")
    t0 = time.time()
    modelo = ChatterboxTTS.from_local(ESTUDIO / "pesos", disp,
                                      t3_filename=T3_FILENAME, s3gen_filename=S3GEN_FILENAME)
    exag = float(pedido.get("exageracao", 0.5))
    modelo.prepare_conditionals(pedido["voz"], exaggeration=exag)
    _log(f"modelo + voz prontos em {time.time() - t0:.1f} s ({disp})")

    semente = int(pedido.get("semente", 0))
    if semente:
        torch.manual_seed(semente)
        if disp == "cuda":
            torch.cuda.manual_seed_all(semente)

    trechos = pedido["trechos"]
    n = 0
    for i, t in enumerate(trechos, 1):
        pedacos = _partir(t["texto"])
        for j, texto in enumerate(pedacos):
            ts = time.time()
            wav = modelo.generate(
                texto,
                language_id="pt",
                exaggeration=exag,
                cfg_weight=float(pedido.get("cfg", 0.5)),
                temperature=float(pedido.get("temperatura", 0.8)),
            )
            audio = wav.squeeze(0).cpu().numpy()
            pausa = float(t["pausa"]) if j == len(pedacos) - 1 else 0.12
            n += 1
            saida = pasta / f"{n:04d}.wav"
            _gravar(saida, audio, modelo.sr, pausa)
            dur = len(audio) / modelo.sr
            _log(f"{i}/{len(trechos)}: {dur:.1f} s de audio em {time.time() - ts:.1f} s")
            print(f"WAV\t{saida}", file=protocolo, flush=True)
    if disp == "cuda":
        _log(f"pico de VRAM: {torch.cuda.max_memory_allocated() / 2**30:.2f} GB")
    return 0


if __name__ == "__main__":
    sys.exit(main())
