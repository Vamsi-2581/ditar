---
name: plano-tracao
description: Plano de tração do Ditar rumo ao critério "Community builders" do Claude for Open Source (20 contribuidores externos com PR mergeado em 12 meses). Metas, fases e verificação.
---

# Plano de tração — Ditar

**Criado em:** 30/11/2026 · **Candidatura:** enviada em 30/11/2026 (via "apply anyway")
**Meta-alvo:** critério *Community builders* do Claude for Open Source — **20 contribuidores
externos únicos com PR mergeado em 12 meses** — até **30/11/2027**. Reaplicar com números em
**31/05/2027** se a primeira candidatura não passar.

Por que esse critério: é o único alcançável por um app de usuário final. Downloads de registry
(200 mil/mês) e dependentes (500 repos) são métrica de biblioteca; o Ditar é instalador.

## Linha de base (30/11/2026)

| Métrica | Valor |
|---|---|
| Estrelas | 0 |
| Forks | 0 |
| Downloads do instalador (todas as releases) | 5 |
| Contribuidores externos | 0 |
| Issues abertas por terceiros | 0 |

## Fase 0 — Vitrine (dez/2026, 1ª quinzena) — feita em 30/11/2026, falta o GIF

Quem chega precisa entender em 10 segundos e achar por onde entrar.

- [x] `README.md` em **inglês** (o atual vira `README.pt-BR.md`, com link cruzado no topo).
- [ ] GIF de 10 s do ditado ao vivo no topo do README.
- [x] Descrição do repo em inglês; `homepage` apontando para a release mais recente.
- [x] `CONTRIBUTING.md` (rodar do fonte, estilo, como abrir PR), `CODE_OF_CONDUCT.md`, `SECURITY.md`.
- [x] Templates de issue (bug, feature) e de PR.
- [x] Habilitar **Discussions**.
- [x] **10 issues `good first issue`** + 5 `help wanted`, cada uma com contexto e arquivo de partida.

**Verify:** `gh api repos/eliezercarsoni/ditar/community/profile --jq .health_percentage` = 100 ✅ (30/11/2026);
`gh issue list -R eliezercarsoni/ditar -l "good first issue"` ≥ 10 ✅ (#1–#10; help wanted #11–#15).

## Fase 1 — Tirar barreira de entrada (dez/2026, 2ª quinzena)

- [x] **CI no GitHub Actions**: ruff + pytest em cada push/PR (`.github/workflows/ci.yml`,
      30/11/2026). O job de build do instalador ficou para contribuidor: issue #12.
- [x] **Rodar do fonte sem GPU** documentado (README e CONTRIBUTING) e verificado em 30/11/2026:
      `ditar.py --check --device cpu` carrega `large-v3-turbo` (12,5 s) e `small` (1,3 s).
- [x] **Code signing** reavaliado → [ADR-0007](adr/0007-code-signing-signpath-foundation.md)
      (proposto): Azure inelegível para pessoa física no Brasil; rota = SignPath Foundation
      (grátis para OSS), que exige build no CI (#12) e pacote sem binário proprietário (#15).
- [ ] **Candidatura à SignPath Foundation** (ação do Eliezer) — depois de #12 e #15 fechados.
- [x] Instalador leve avaliado: virou a issue #15 (`help wanted`), agora no caminho crítico da
      assinatura.

**Verify:** PR de teste vindo de um fork passa no CI sem intervenção — confirma-se no 1º PR
externo.

## Fase 2 — Lançamento (jan/2027)

Uma onda concentrada, não posts soltos. Só depois das fases 0 e 1: tráfego sem porta de entrada
é tráfego perdido. **Textos, regras de cada canal e ordem da onda:
[kit-lancamento.md](lancamento/kit-lancamento.md)** (preparado em 30/11/2026).

Ajuste de ângulo (30/11/2026): "alternativa offline ao Wispr Flow para Windows" já tem dono —
Handy, 40,8 mil estrelas, multiplataforma. O Ditar entra por **ditado + transcrição em lote no
mesmo pacote** e **pt-BR com acento**.

- [ ] Pré-requisitos do dia D: GIF, #5, aviso de SmartScreen no README, 6 h livres.
- [ ] **AlternativeTo** (D-14) e PR em *Awesome-Whisper-Apps* (D-7).
- [ ] **Show HN** — ter a qui, 10–12 h BRT.
- [ ] TabNews (artigo técnico, sem `Pitch:`) no dia D; Reddit um sub por dia: r/LocalLLaMA,
      r/brdev, r/opensource, r/speechtech (reler a aba Rules no dia; afiliação declarada).
- [ ] *awesome-voice-typing* ao passar de ~50 ★; *sindresorhus/awesome-whisper* ao passar de 100 ★.

**Verify:** estrelas ≥ 100 e downloads ≥ 300 até 28/02/2027.

## Fase 3 — Porta de contribuição contínua (fev–nov/2027)

- [ ] **Épico Linux/macOS**: quebrar o port em issues pequenas (hotkey, injeção de texto, tray,
      empacotamento). É o tipo de trabalho que atrai contribuidor de fora.
- [ ] **i18n da interface** — uma issue por idioma; contribuição de entrada clássica.
- [ ] SLA: **responder PR em até 48 h**, revisar em até 7 dias. Contribuidor ignorado não volta.
- [ ] Agradecer cada contribuidor nas notas de release (`all-contributors` ou equivalente).

## Metas e marcos

| Data | Estrelas | Downloads acumulados | Contribuidores externos |
|---|---|---|---|
| 28/02/2027 | 100 | 300 | 3 |
| 31/05/2027 (reaplicar) | 300 | 1.000 | 8 |
| 30/11/2027 | 600 | 3.000 | **20** |

## Medição (rodar 1×/mês)

```bash
gh api repos/eliezercarsoni/ditar --jq '{stars:.stargazers_count,forks:.forks_count}'
gh api repos/eliezercarsoni/ditar/releases --jq '[.[].assets[]|select(.name|test("Setup"))|.download_count]|add'
gh api "repos/eliezercarsoni/ditar/contributors?per_page=100" --jq '[.[]|select(.login!="eliezercarsoni")]|length'
```

## Riscos

- **Instalador de 1 GB + SmartScreen** é o maior freio de adoção — por isso a fase 1 vem antes do lançamento.
- **Só Windows + NVIDIA** limita o público; o épico Linux/macOS é ao mesmo tempo alcance e porta de contribuição.
- **Tempo do mantenedor**: a fase 3 exige constância (SLA de 48 h). Reservar um bloco fixo semanal.
