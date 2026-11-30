---
name: kit-lancamento
description: Kit da fase 2 do plano de tração — regras de cada canal (verificadas em 30/11/2026), textos prontos por canal, ordem da onda e checklist do dia. Quem publica é o Eliezer, com a própria conta.
---

# Kit de lançamento — Ditar (fase 2)

**Preparado em:** 30/11/2026 · **Janela:** jan/2027 · **Plano:** [plano-tracao.md](../plano-tracao.md)

Tudo aqui é rascunho para o Eliezer publicar com a própria conta. Trechos entre `[colchetes]`
são para ajustar com a voz e os fatos dele antes de postar.

## 1. Pré-requisitos (bloqueiam o dia D)

- [ ] **GIF de 10 s** no topo do README — é o que converte no Show HN e no Reddit.
- [x] **#5 corrigida** (30/11/2026) (onboarding diz "segurar", padrão é toggle) — primeira impressão de quem instala.
- [ ] Release mais recente baixa e instala limpo numa máquina sem o Ditar (teste com conta nova do Windows).
- [x] Seção no README: **"Windows SmartScreen warning"** (30/11/2026) — explica que o instalador ainda não é
      assinado, como seguir ("More info → Run anyway") e que a assinatura vem pela SignPath (ADR-0007).
      Sem isso, metade dos comentários do HN vira "is this malware?".
- [ ] **Bloco de 6 h livres no dia D** para responder comentários. A regra do Show HN exige que
      o autor esteja por perto para discutir.

## 2. Concorrência — o que muda o ângulo

Levantamento de 30/11/2026 (lista [awesome-voice-typing](https://github.com/primaprashant/awesome-voice-typing)):

| Projeto | Estrelas | Plataformas | Observação |
|---|---|---|---|
| Handy | 40,8 mil | Linux, macOS, Windows | MIT, o padrão de fato do nicho |
| OpenWhispr | ~12 mil | multiplataforma | |
| Chirp | — | Windows | só CPU, Parakeet |
| WinWhisper, Whisper Typing | — | Windows | |

**Consequência:** o ângulo "alternativa offline ao Wispr Flow para Windows" do plano original já
tem dono (Handy). O Ditar entra pelo que é **diferente de fato**:

1. **Ditado + transcrição em lote no mesmo pacote** — `Transcrever` gera `.srt` e `.md`
   legível de pastas inteiras (reunião, aula, podcast). Handy não faz lote.
2. **Português com acento** — afinado e testado em pt-BR; colagem via clipboard robusta para
   acentos, com fallback SendInput quando outro app segura o clipboard.
3. **Atualização delta** — poucos MB por versão, não o pacote de 1 GB.
4. **Número de desempenho verificável** — ~16× tempo real numa RTX 3050 6 GB, `int8_float16`
   determinístico.

A resposta pronta para "why not Handy?" está na seção 4.

## 3. Ordem da onda

| Dia | Canal | Por quê nessa ordem |
|---|---|---|
| D-14 | AlternativeTo (cadastro) | Aprovação manual leva dias; precisa estar no ar no dia D |
| D-7 | awesome **Whisper-Apps** (danielrosehill) | Sem mínimo de estrelas; lista pequena, sobe link sem custo |
| **D** (ter–qui, 8–10 h ET = 10–12 h BRT) | **Show HN** | Maior pico; o resto da onda se apoia nele |
| D | TabNews | Público diferente, sem canibalizar |
| D+1 | r/LocalLLaMA | |
| D+2 | r/brdev | |
| D+3 | r/opensource | |
| D+4 | r/speechtech | |
| ≥ 50 ★ | awesome-voice-typing | Critério: ~50 estrelas + 3 meses de repo (repo é de 20/06/2026 ✅) |
| ≥ 100 ★ | sindresorhus/awesome-whisper | Mínimo rígido de 100 estrelas |

Um subreddit por dia: postar o mesmo link em 4 subs no mesmo dia aciona o filtro de spam.

## 4. Show HN

**Regras verificadas** ([showhn.html](https://news.ycombinator.com/showhn.html), 30/11/2026):
título começa com `Show HN`; precisa ser algo que se roda (✅); sem cadastro para testar (✅);
autor presente para discutir; **proibido pedir upvote ou comentário a amigos** (detecção de
voting ring derruba o post). Explicar *como* e *por que* foi feito.

**Título** (≤ 80 caracteres):

```
Show HN: Ditar – Local Whisper dictation and batch transcription for Windows
```

**URL:** `https://github.com/eliezercarsoni/ditar`

**Primeiro comentário** (postar logo após submeter):

```
Hi HN, I'm Eliezer, an electrical engineer in Brazil. [Ajuste: 1–2 frases sobre por que você
fez — ex.: "I dictate notes and reports in Portuguese most of the day and didn't want my voice
going to a cloud service."]

Ditar does two things, both fully offline on top of faster-whisper:

- System-wide dictation: press a hotkey, speak, press again, and the text is typed into
  whatever app has focus. It pastes through the clipboard (accents survive) and restores what
  you had there; if another app is holding the clipboard it falls back to SendInput.
- Batch transcription: point the CLI at a folder and get .srt subtitles plus a readable .md
  transcript split on pauses, for every audio file ffmpeg can read.

On an RTX 3050 6 GB it runs about 16x real time with large-v3-turbo (int8_float16, which also
made the output deterministic between runs). Without an NVIDIA GPU it falls back to CPU.

Some things I learned building it: [ajuste/escolha 1–2: the delta updater (only changed files
are downloaded, a few MB instead of the 1 GB package); fighting the Windows clipboard; making
the CTranslate2 CUDA wheels work inside PyInstaller].

Honest caveats: Windows only for now, the installer is ~1 GB because it bundles CUDA, it isn't
code-signed yet (SmartScreen will warn), and the UI is in Portuguese. Linux/macOS ports and an
English UI are open issues, and I'd love help with them.

MIT licensed. Happy to answer anything.
```

**Respostas preparadas:**

- *Why not Handy?* — "Handy is great and much more mature. Ditar's angle is the batch side:
  dictation and folder transcription to .srt/.md in one package, tuned for Portuguese. If you
  only need dictation, Handy is a fine choice."
- *Why 1 GB?* — "It bundles cuBLAS/cuDNN so it works on NVIDIA out of the box. A CPU-only
  installer is issue #15."
- *Is it safe / not signed?* — "Builds will move to GitHub Actions (#12) and be signed through
  SignPath Foundation. Until then you can run from source in three commands (README → Development)."

## 5. Reddit

**Regras verificadas** (via agregadores, 30/11/2026 — o Reddit bloqueia leitura automática;
**reler a aba "Rules" de cada sub no dia**):

- **r/LocalLLaMA** — regra 4 "Limit Self-Promotion": no máximo 10% do conteúdo da conta é
  autopromoção; **afiliação declarada** obrigatória; proibido o "I found this…".
- **r/opensource, r/brdev, r/speechtech** — não confirmado; ler antes de postar.

**Antes:** a conta precisa ter histórico de participação real no sub (comentários úteis nas
semanas anteriores). Conta só com o post do projeto cai na regra dos 10%.

**r/LocalLLaMA** — flair "Resources" ou "Other":

```
Title: I built an offline Whisper dictation + batch transcription app for Windows (MIT)

I'm the author. Ditar runs faster-whisper locally (large-v3-turbo, int8_float16 on CUDA,
CPU fallback): a global hotkey types what you say into any app, and a CLI turns whole folders
of audio into .srt + readable .md transcripts.

~16x real time on an RTX 3050 6 GB. Nothing leaves the machine — no account, no telemetry.

[GIF]

Repo: https://github.com/eliezercarsoni/ditar
Caveats: Windows only, ~1 GB installer (bundled CUDA), not signed yet, UI in Portuguese.
Feedback on model/compute-type choices welcome — and PRs for the Linux port.
```

**r/opensource** — foco em contribuição:

```
Title: Ditar – local voice dictation for Windows, looking for first contributors (MIT)

[2 frases do que é] We have 10 good-first-issues with context and a starting file each, CI on
every PR, and a 48 h response promise. Biggest open fronts: English UI (i18n), Linux port,
CPU-only installer.
https://github.com/eliezercarsoni/ditar/contribute
```

**r/speechtech** — foco técnico (int8_float16 determinístico, divisão de parágrafos por pausa,
desempenho). Reaproveitar o 2º e 3º parágrafos do comentário do HN.

**r/brdev** — usar o texto do TabNews encurtado (seção 6).

## 6. TabNews (e r/brdev)

**Regras verificadas** ([FAQ](https://www.tabnews.com.br/faq), 30/11/2026): divulgar projeto
próprio é permitido **se agregar valor** — detalhe técnico, experiência, decisões. Se for só
apresentação, o título leva `Pitch:`. Conteúdo puramente comercial é proibido; republicar o
mesmo conteúdo é proibido.

Ir pelo formato técnico, que rende mais e dispensa o `Pitch:`:

```
Título: Ditado de voz 100% local no Windows com faster-whisper: o que aprendi fazendo o Ditar

[Abertura: por que fez, 2–3 frases, na sua voz.]

## O que é
Ditado em qualquer app por atalho global e transcrição em lote de pastas para .srt e .md,
tudo offline, MIT. ~16× tempo real numa RTX 3050 6 GB.

## Três decisões técnicas
1. **int8_float16 em vez de float16** — além de caber na VRAM, deixou a saída determinística
   entre execuções e acabou com a alucinação no fim do áudio.
2. **Colar via clipboard, não digitar** — acento sobrevive; o clipboard anterior é restaurado;
   se outro app segura o clipboard, cai para SendInput e o ditado não se perde.
3. **Atualização delta** — só os arquivos que mudaram, poucos MB em vez do pacote de 1 GB.

## Onde ajuda é bem-vinda
Interface em inglês, port para Linux, instalador só-CPU. 10 issues "good first issue" com
contexto e arquivo de partida.

https://github.com/eliezercarsoni/ditar
```

## 7. AlternativeTo

Cadastro manual (conta do Eliezer), alternativa a **Wispr Flow**, **Dragon NaturallySpeaking** e
**Windows Voice Typing**.

- **Nome:** Ditar · **Licença:** Free, Open Source (MIT) · **Plataforma:** Windows
- **Site:** `https://github.com/eliezercarsoni/ditar`
- **Descrição curta:** Offline voice dictation and batch audio transcription for Windows, powered by faster-whisper.
- **Tags:** dictation, speech-to-text, whisper, transcription, offline, privacy
- **Features:** Works offline · No registration required · Privacy focused · GPU acceleration · Subtitles (.srt) export

## 8. Listas awesome — textos dos PRs

**danielrosehill/Awesome-Whisper-Apps** (sem mínimo; seção Windows):

```
- **[Ditar](https://github.com/eliezercarsoni/ditar)** ![GitHub stars](https://img.shields.io/github/stars/eliezercarsoni/ditar?style=flat-square) - Offline Windows dictation into any app plus batch transcription of folders to SRT and Markdown
```

**primaprashant/awesome-voice-typing** (≥ ~50 ★; ordem alfabética; PR `Add Ditar`; declarar autoria):

```
| [Ditar](https://github.com/eliezercarsoni/ditar)<br/><br/>![stars](https://img.shields.io/github/stars/eliezercarsoni/ditar?style=plastic&label=%E2%98%85) | Windows | Local | Faster Whisper | Global-hotkey dictation into any app with clipboard paste and SendInput fallback, plus a CLI that batch-transcribes folders to SRT and Markdown. |
```

**sindresorhus/awesome-whisper** (≥ 100 ★; um PR por item; título `Add Ditar`; final da categoria Apps):

```
- [Ditar](https://github.com/eliezercarsoni/ditar) - Offline dictation and batch transcription for Windows.
```

## 9. Medir a onda

D+7 e D+30, com os comandos da seção "Medição" do plano de tração. Registrar aqui:

| Data | Estrelas | Downloads | Issues de terceiros | PRs externos | Origem do pico |
|---|---|---|---|---|---|
| | | | | | |
