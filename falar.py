"""
Le texto em voz alta (TTS local) — o caminho inverso do `ditar`.

Uso:
    falar arquivo.md                     # le em voz alta
    falar arquivo.md -o saida.wav        # grava em WAV (nao toca)
    falar --clip                         # le a area de transferencia
    falar --texto "Ola, tudo bem?"
    type nota.md | falar -
    falar arquivo.md --mostrar           # so mostra o texto normalizado (o que vai ser falado)

Opcoes: --voz pf_dora|pm_alex|pm_santa  --vel 1.0  --motor kokoro|clone
    falar roteiro.md --motor clone -o narracao.wav   # voz clonada (eliezer), GPU, ADR-0006

Motor padrao: Kokoro-82M (onnx, CPU, Apache-2.0), pesos em %USERPROFILE%\\.cache\\ditar\\kokoro
(baixados no 1o uso, ~350 MB). A normalizacao pt-BR (numeros, unidades, siglas) fica em
falar_norm.py e vale para qualquer motor.
"""

from __future__ import annotations

import argparse
import os
import queue
import sys
import threading
import time
import urllib.request
import wave
from pathlib import Path

import numpy as np

import config
from falar_norm import Trecho, preparar

KOKORO_DIR = Path.home() / ".cache" / "ditar" / "kokoro"
KOKORO_URL = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/"
KOKORO_ARQUIVOS = ("kokoro-v1.0.onnx", "voices-v1.0.bin")  # fp32: ~4x mais rapido que o int8 em CPU
VOZES_PT = ("pf_dora", "pm_alex", "pm_santa")  # pf_dora = padrao; pm_alex = segunda voz
# Voz clonada: ambiente separado (torch/numpy incompativeis com o venv do ditar) e vozes de
# referencia, ambos fora do repo — a voz de uma pessoa e dado pessoal e nunca vai para o git.
# Em ~/.cache, NAO em %LOCALAPPDATA%: app empacotado (MSIX, ex. Claude Desktop) tem o
# %LOCALAPPDATA% redirecionado para uma pasta privada, invisivel para o shell normal.
ESTUDIO = Path.home() / ".cache" / "ditar" / "estudio"
VOZES_DIR = Path.home() / ".cache" / "ditar" / "vozes"


def _log(msg: str) -> None:
    print(f"[falar] {msg}", file=sys.stderr, flush=True)


def _baixar(nome: str) -> None:
    destino = KOKORO_DIR / nome
    tmp = destino.with_suffix(destino.suffix + ".part")
    KOKORO_DIR.mkdir(parents=True, exist_ok=True)
    _log(f"baixando {nome} (uma vez so)...")

    def progresso(blocos: int, tam: int, total: int) -> None:
        if total > 0:
            pct = min(100, blocos * tam * 100 // total)
            print(f"\r[falar]   {pct:3d}%", end="", file=sys.stderr, flush=True)

    urllib.request.urlretrieve(KOKORO_URL + nome, tmp, progresso)
    print(file=sys.stderr)
    tmp.replace(destino)


class MotorKokoro:
    nome = "kokoro"

    def __init__(self, voz: str, vel: float) -> None:
        for arq in KOKORO_ARQUIVOS:
            if not (KOKORO_DIR / arq).exists():
                _baixar(arq)
        from kokoro_onnx import Kokoro

        self.k = Kokoro(str(KOKORO_DIR / KOKORO_ARQUIVOS[0]), str(KOKORO_DIR / KOKORO_ARQUIVOS[1]))
        if voz not in self.k.get_voices():
            raise SystemExit(f"[falar] voz '{voz}' nao existe. Vozes pt-BR: {', '.join(VOZES_PT)}")
        self.voz, self.vel = voz, vel

    def gerar(self, texto: str) -> tuple[np.ndarray, int]:
        audio, sr = self.k.create(texto, voice=self.voz, speed=self.vel, lang="pt-br")
        return audio.astype(np.float32), sr

    def lote(self, trechos: list[Trecho]):
        """Rende (audio com a pausa ja incluida, sr) trecho a trecho."""
        for t in trechos:
            audio, sr = self.gerar(t.texto)
            yield np.concatenate([audio, _silencio(t.pausa, sr)]), sr


class MotorClone:
    """Voz clonada (Chatterbox pt-BR) em processo separado, no ambiente do estudio (ADR-0006).
    A voz e um WAV de referencia em ~/.cache/ditar/vozes/<nome>.wav (nunca no repo)."""

    nome = "clone"

    def __init__(self, voz: str, vel: float) -> None:
        self.python = ESTUDIO / "venv" / "Scripts" / "python.exe"
        if not self.python.exists():
            raise SystemExit(f"[falar] estudio de voz clonada nao instalado em {ESTUDIO}")
        ref = Path(voz)
        self.ref = ref if ref.suffix.lower() == ".wav" else VOZES_DIR / f"{voz}.wav"
        if not self.ref.exists():
            raise SystemExit(f"[falar] voz de referencia nao encontrada: {self.ref}")
        # 2026-10-04: referencia provisoria saiu sussurrada; voz clonada so para teste ate regravar
        _log("voz clonada EM TESTE (referencia provisoria) — para uso normal: pf_dora ou pm_alex")
        if vel != 1.0:
            _log("aviso: --vel nao se aplica a voz clonada (ignorado)")
        self.voz, self.vel = voz, vel

    def lote(self, trechos: list[Trecho]):
        import json
        import shutil
        import subprocess
        import tempfile

        pasta = Path(tempfile.mkdtemp(prefix="falar-clone-"))
        pedido = {"trechos": [{"texto": t.texto, "pausa": t.pausa} for t in trechos],
                  "voz": str(self.ref), "pasta": str(pasta)}
        proc = subprocess.Popen([str(self.python), str(Path(__file__).with_name("falar_clone.py"))],
                                stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                env={**os.environ, "PYTHONUTF8": "1", "TQDM_DISABLE": "1",
                                     "PYTHONWARNINGS": "ignore"})  # deprecacoes de lib do estudio
        try:
            proc.stdin.write(json.dumps(pedido, ensure_ascii=False).encode("utf-8"))
            proc.stdin.close()
            for linha in proc.stdout:
                linha = linha.decode("utf-8", errors="replace").rstrip("\r\n")
                if not linha.startswith("WAV\t"):
                    continue  # ruido de biblioteca que escapou para o stdout
                with wave.open(linha[4:], "rb") as f:
                    sr = f.getframerate()
                    pcm = np.frombuffer(f.readframes(f.getnframes()), dtype="<i2")
                yield pcm.astype(np.float32) / 32767, sr
            if proc.wait() != 0:
                raise RuntimeError(f"motor clone terminou com codigo {proc.returncode}")
        finally:
            if proc.poll() is None:
                proc.kill()  # "parar" no meio: derruba o processo e libera a GPU
            shutil.rmtree(pasta, ignore_errors=True)


def criar_motor(nome: str, voz: str, vel: float):
    if nome == "kokoro":
        return MotorKokoro(voz, vel)
    if nome == "clone":
        return MotorClone(voz, vel)
    raise SystemExit(f"[falar] motor '{nome}' desconhecido (disponiveis: kokoro, clone)")


def ler_entrada(a: argparse.Namespace) -> str:
    if a.texto:
        return a.texto
    if a.clip:
        import pyperclip

        return pyperclip.paste() or ""
    partes = []
    for e in a.entradas:
        if e == "-":
            partes.append(sys.stdin.buffer.read().decode("utf-8", errors="replace"))
        else:
            partes.append(Path(e).read_text(encoding="utf-8", errors="replace"))
    return "\n\n".join(partes)


def _silencio(seg: float, sr: int) -> np.ndarray:
    return np.zeros(int(seg * sr), dtype=np.float32)


def gravar_wav(motor, trechos: list[Trecho], saida: Path) -> float:
    pedacos, sr = [], 24000
    for i, (audio, sr) in enumerate(motor.lote(trechos), 1):
        pedacos.append(audio)
        print(f"\r[falar] {i}/{len(trechos)} trechos", end="", file=sys.stderr, flush=True)
    print(file=sys.stderr)
    tudo = np.concatenate(pedacos) if pedacos else np.zeros(0, np.float32)
    pico = float(np.max(np.abs(tudo))) if tudo.size else 0.0
    if pico > 0:
        tudo = tudo * (0.9 / pico)  # normaliza o volume de pico
    saida.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(saida), "wb") as f:
        f.setnchannels(1)
        f.setsampwidth(2)
        f.setframerate(sr)
        f.writeframes((np.clip(tudo, -1, 1) * 32767).astype("<i2").tobytes())
    return tudo.size / sr


def tocar(motor, trechos: list[Trecho], parar: threading.Event | None = None) -> None:
    """Gera o proximo trecho enquanto o atual toca (fila curta), para comecar a falar em < 1 s."""
    import sounddevice as sd

    parar = parar or threading.Event()
    fila: queue.Queue = queue.Queue(maxsize=3)

    def produtor() -> None:
        gerador = motor.lote(trechos)
        try:
            for item in gerador:
                while not parar.is_set():  # put com espera curta: nao trava se pararam a leitura
                    try:
                        fila.put(item, timeout=0.1)
                        break
                    except queue.Full:
                        continue
                if parar.is_set():
                    break
        finally:
            gerador.close()  # motor clone: derruba o processo se parou no meio
            fila.put(None)

    threading.Thread(target=produtor, daemon=True).start()
    # Stream proprio (nao sd.play, que e global): o bip do ditado nao corta a leitura.
    stream = None
    try:
        while not parar.is_set():
            try:
                item = fila.get(timeout=0.1)  # sem bloquear: o "parar" vale ate durante a geracao
            except queue.Empty:
                continue
            if item is None:
                break
            audio, sr = item
            if stream is None:
                stream = sd.OutputStream(samplerate=sr, channels=1, dtype="float32")
                stream.start()
            bloco = sr // 10  # escreve em blocos de 100 ms para o "parar" responder rapido
            for i in range(0, len(audio), bloco):
                if parar.is_set():
                    break
                stream.write(audio[i:i + bloco].reshape(-1, 1))
    finally:
        parar.set()
        if stream is not None:
            stream.stop()
            stream.close()


def copiar_selecao(timeout: float = 0.6) -> str:
    """Copia o texto selecionado no app em foco (Ctrl+C) e restaura o clipboard anterior.
    Sem selecao, devolve o que ja estava no clipboard."""
    import keyboard
    import pyperclip

    try:
        antes = pyperclip.paste() or ""
    except Exception:
        antes = ""
    marca = f"⁣falar-{time.time()}"  # marcador invisivel: detecta se o Ctrl+C trouxe algo
    try:
        pyperclip.copy(marca)
        keyboard.send("ctrl+c")
        fim = time.time() + timeout
        novo = marca
        while time.time() < fim:
            time.sleep(0.05)
            novo = pyperclip.paste() or ""
            if novo != marca:
                break
    finally:
        try:
            pyperclip.copy(antes)
        except Exception:
            pass
    return antes if novo == marca or not novo.strip() else novo


class Leitor:
    """Le em voz alta a partir do daemon do ditar. Mesmo atalho inicia e interrompe.
    O motor carrega no 1o uso (~1 s) e fica residente; roda em CPU, nao disputa a GPU."""

    def __init__(self, on_state=None) -> None:
        self._motor = None
        self._parar: threading.Event | None = None
        self._lock = threading.Lock()
        self._on_state = on_state or (lambda _s: None)

    def lendo(self) -> bool:
        return self._parar is not None and not self._parar.is_set()

    def alternar(self, da_selecao: bool = True) -> None:
        with self._lock:
            if self.lendo():
                self._parar.set()
                return
            self._parar = threading.Event()
        threading.Thread(target=self._ler, args=(da_selecao, self._parar), daemon=True).start()

    def _ler(self, da_selecao: bool, parar: threading.Event) -> None:
        try:
            if da_selecao:
                texto = copiar_selecao()
            else:
                import pyperclip

                texto = pyperclip.paste() or ""
            trechos = preparar(texto)
            if not trechos:
                return
            self._on_state("speaking")
            cfg = config.load()
            voz, vel = cfg.get("tts_voice", "pf_dora"), float(cfg.get("tts_speed", 1.0))
            if self._motor is None or (self._motor.voz, self._motor.vel) != (voz, vel):
                self._motor = criar_motor("kokoro", voz, vel)
            tocar(self._motor, trechos, parar)
        except (Exception, SystemExit) as e:  # SystemExit: voz/motor invalido no config
            _log(f"erro ao ler: {e}")
        finally:
            parar.set()
            self._on_state("idle")


def main(argv: list[str] | None = None) -> int:
    for fluxo in (sys.stdout, sys.stderr):
        try:
            fluxo.reconfigure(encoding="utf-8")
        except AttributeError:
            pass
    cfg = config.load()
    ap = argparse.ArgumentParser(prog="falar", description="Le texto em voz alta (TTS local, pt-BR).")
    ap.add_argument("entradas", nargs="*", help="arquivos .md/.txt, ou - para stdin")
    ap.add_argument("--clip", action="store_true", help="le a area de transferencia")
    ap.add_argument("--texto", help="texto direto")
    ap.add_argument("-o", "--saida", help="grava em .wav em vez de tocar")
    ap.add_argument("--voz", help="kokoro: pf_dora (padrao) | pm_alex (segunda) | pm_santa; "
                    "clone (em teste): nome em "
                    "~/.cache/ditar/vozes (ex.: eliezer) ou caminho de um .wav")
    ap.add_argument("--vel", type=float, default=cfg.get("tts_speed", 1.0), help="velocidade (1.0 = normal)")
    ap.add_argument("--motor", default="kokoro")
    ap.add_argument("--mostrar", action="store_true", help="so imprime o texto normalizado")
    a = ap.parse_args(argv)

    if not (a.entradas or a.clip or a.texto):
        ap.print_help()
        return 2
    trechos = preparar(ler_entrada(a))
    if not trechos:
        _log("nada para falar.")
        return 1
    if a.mostrar:
        for t in trechos:
            print(t.texto)
        return 0

    t0 = time.time()
    voz = a.voz or (cfg.get("tts_clone_voice", "eliezer") if a.motor == "clone"
                    else cfg.get("tts_voice", "pf_dora"))
    motor = criar_motor(a.motor, voz, a.vel)
    if a.saida:
        dur = gravar_wav(motor, trechos, Path(a.saida))
        _log(f"{a.saida}: {dur:.1f} s de audio em {time.time() - t0:.1f} s")
        return 0
    try:
        tocar(motor, trechos)
    except KeyboardInterrupt:
        _log("interrompido.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
