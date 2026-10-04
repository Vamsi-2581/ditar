---
name: adr-0006-falar-tts-kokoro-fora-da-release
description: ADR-0006 — comando `falar` (texto → voz) com Kokoro-82M em CPU; voz clonada em ambiente separado; fora do build da release até revisar a licença GPL do espeak-ng.
alwaysApply: false
adr: 6
titulo: 'Comando falar: Kokoro em CPU, voz clonada em ambiente separado, fora da release'
status: aceito
data: 2026-10-04
impacto: 'O ditar ganha o caminho inverso (ler texto em voz alta) sem tocar no build publicado; o motor de voz clonada fica para um ambiente próprio'
---

# ADR-0006: Comando falar — Kokoro em CPU, voz clonada em ambiente separado, fora da release

- **Status:** aceito
- **Data:** 2026-10-04
- **Decisores:** Eliezer Carsoni (dono do produto / GP), Claude Code

## Contexto

O ditar faz voz → texto. O Eliezer quer o caminho inverso: ouvir relatórios e explicações
gerados por LLM e, depois, narrar vídeos com a própria voz. Pesquisa completa em
`C:\fabrica\opa\base-conhecimento\escada-de-formatos-karpathy.md`.

Fatos que pesam:

- O venv fixa `numpy==2.4.4` e cuDNN 9.10.2.21 (contrato do CTranslate2 4.7.1).
- O Chatterbox (voz clonada pt-BR, MIT) exige `torch==2.6` e `numpy<2`. Não cabe no mesmo venv.
- O Kokoro-82M (`kokoro-onnx`, pesos Apache-2.0) usa o `onnxruntime` 1.26 que já está no venv.
  A instalação não alterou nenhum pino existente.
- Medido na máquina (16 núcleos, CPU): modelo fp32 gera ~4,5× mais rápido que o tempo real
  (8,2 s de áudio em 1,8 s); o int8 ficou em ~1,2× e foi descartado. 40 s de áudio em 10 s,
  com carga do modelo. A transcrição de volta pelo Whisper reproduziu o texto palavra por palavra.
- O Kokoro usa o espeak-ng (via `espeakng-loader` e `phonemizer`) para fonemas. O espeak-ng é
  GPL-3. O ditar é MIT e distribui instalador.

## Decisão

1. **Motor padrão: Kokoro-82M fp32 em CPU**, vozes `pf_dora` (padrão), `pm_alex`, `pm_santa`.
   Pesos em `%USERPROFILE%\.cache\ditar\kokoro`, baixados no 1º uso.
2. **Normalização pt-BR separada do motor** (`falar_norm.py` + `falar_pronuncia.json`):
   markdown, números, moeda, unidades elétricas, datas, siglas. Vale para qualquer motor futuro.
3. **Entrada dupla:** CLI `falar` (arquivo, stdin, `--clip`, `-o saida.wav`) e atalho no
   daemon `ctrl+alt+l` (lê a seleção; o mesmo atalho interrompe), com estado "Lendo…" no HUD.
   Toca num `OutputStream` próprio para o bip do ditado não cortar a leitura.
4. **Fora do build da release** até revisar a licença: `build/ditar.spec` exclui `falar` e as
   dependências; `ditar.py` funciona sem o módulo. Dependências em `requirements-falar.txt`.
5. **Voz clonada (Chatterbox pt-BR) em ambiente separado**, chamado como outro processo pelo
   `--motor clone` (`falar_clone.py`). Implementado em 2026-10-04:
   - Ambiente, código e pesos em `%USERPROFILE%\.cache\ditar\estudio\` (venv Python 3.12,
     torch 2.8 cu128, numpy 1.26, `setuptools<81` porque o `resemble-perth` usa
     `pkg_resources`). Código: cópia do Space oficial `ResembleAI/Chatterbox-Multilingual-TTS-pt-br`
     (o `chatterbox-tts` 0.1.7 do PyPI não carrega o checkpoint pt-BR). Pesos: `t3_pt_br.safetensors`
     + `s3gen_v3.pt` (repo pt-br) e `ve.pt`, `conds.pt`, tokenizer (repo base), ~3,2 GB.
   - Vozes de referência em `%USERPROFILE%\.cache\ditar\vozes\<nome>.wav`. **Nunca no repo**:
     voz de pessoa é dado pessoal.
   - **Não usar `%LOCALAPPDATA%`** para esses arquivos: processo dentro de app empacotado (MSIX,
     ex. Claude Desktop) tem o `%LOCALAPPDATA%` redirecionado para uma pasta privada do app,
     invisível ao shell normal.
   - Protocolo: JSON dos trechos já normalizados no stdin; uma linha `WAV\t<caminho>` por trecho
     no stdout (biblioteca que dá `print` vai para o stderr). O `falar` toca enquanto gera e,
     ao parar no meio, mata o processo e a VRAM volta (medido).
   - Medido na RTX 3050 6 GB: carga do modelo + voz 11–25 s; geração ~0,9× tempo real (55 s de
     áudio em 66 s); pico de VRAM 3,95 GB. O Whisper reconstruiu o texto com 2 deslizes em 55 s
     (sigla soletrada colada na palavra seguinte).
   - **Avaliação de ouvido (Eliezer, 2026-10-04): reprovada** — a voz saiu sussurrada. Causa
     provável: referência gravada baixa (−34 dB médio) e em tom contido; o modelo copia o modo de
     falar. A voz `eliezer` fica **só para teste** até regravar; padrão segue `pf_dora`, segunda
     voz `pm_alex`.
   - O modelo usa os 6 s iniciais da referência (prompt) e os 10 s iniciais (decodificador); o
     timbre usa a gravação inteira. A gravação de referência deve começar já na voz desejada.

Descartados: XTTS-v2, F5-TTS pt-br, Fish S2, Voxtral, OmniVoice (licença não comercial);
edge-tts (online e sem uso comercial); Kokoro int8 (lento em CPU).

## Consequências

- **+** O caminho inverso funciona sem GPU e sem disputar VRAM com o Whisper.
- **+** O executável publicado não muda.
- **+** A normalização pronta serve ao motor de voz clonada e ao pipeline de vídeo.
- **−** O usuário do instalador público ainda não tem o `falar`. Entra na release depois da
  revisão GPL (componente separado com licença inclusa, ou outro fonemizador).
- **−** Prosódia do Kokoro em pt-BR é plana; serve para ouvir, não para narração de vídeo.
