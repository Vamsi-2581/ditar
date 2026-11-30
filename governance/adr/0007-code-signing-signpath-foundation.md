---
name: adr-0007-code-signing-signpath-foundation
description: ADR-0007 — code signing via SignPath Foundation (grátis para OSS) a partir do build CPU-only; Azure Artifact Signing descartado por elegibilidade (pessoa física só EUA/Canadá). Substitui a rota do ADR-0005.
alwaysApply: false
adr: 7
titulo: 'Code signing: SignPath Foundation no build CPU-only; Azure descartado por elegibilidade'
status: proposto
data: 2026-11-30
impacto: 'Troca a rota de assinatura do ADR-0005 (Azure, inelegível para pessoa física no Brasil) por SignPath Foundation, que é gratuita mas exige build verificável em CI e pacote sem componente proprietário'
---

# ADR-0007: Code signing — SignPath Foundation no build CPU-only; Azure descartado

- **Status:** proposto
- **Data:** 2026-11-30
- **Decisores:** Eliezer Carsoni (dono do produto / GP), Claude Code
- **Substitui:** a escolha de rota do [ADR-0005](0005-code-signing-trusted-signing-gatilho.md)
  (o diagnóstico do SmartScreen e o gatilho continuam valendo).

## Contexto
O gatilho do ADR-0005 disparou: o [plano de tração](../plano-tracao.md) decide divulgar o Ditar em
escala (Show HN, Reddit, listas) em jan/2027, e o aviso do SmartScreen derruba a conversão de quem
não conhece o projeto.

O pré-requisito que o ADR-0005 mandava validar **antes de pagar** falhou:

- **Azure Artifact Signing** (ex-Trusted Signing): pessoa física só é elegível **nos EUA e no
  Canadá** (Microsoft Q&A e documentação, out/2026). Fora disso, só via organização num país da
  lista. O Ditar é publicado em CPF, no Brasil → **inelegível**.
- **SignPath Foundation**: certificado e serviço **gratuitos para OSS**. Condições relevantes
  (signpath.org/terms): licença OSI sem dual-licensing (MIT ✅); **nenhum componente proprietário**
  no pacote, salvo "System Libraries"; binário **construído a partir do fonte de forma
  verificável** em build system confiável (ex.: GitHub Actions); aprovação manual de cada release;
  MFA no GitHub e no SignPath; projeto já lançado e documentado ✅.
- **O instalador atual embarca cuBLAS/cuDNN/nvrtc da NVIDIA** — redistribuíveis proprietários,
  que dificilmente contam como "System Libraries". O build CPU-only (issue #15) não os tem.
- **Cert OV de CA** (ex.: Certum Open Source Code Signing): aberto a pessoa física fora dos
  EUA/Canadá, pago, e o SmartScreen só silencia depois de acumular reputação.

## Decisão
1. **Rota principal: SignPath Foundation**, começando pelo **build CPU-only** (#15), que cumpre a
   regra de "nenhum componente proprietário".
2. **Pré-requisito técnico:** o instalador passa a ser construído no **GitHub Actions** (#12) — a
   SignPath exige origem verificável; build local não serve.
3. **Build CUDA:** perguntar à SignPath, na candidatura, se os redistribuíveis da NVIDIA são
   aceitos. Se não forem, o build CUDA segue sem assinatura (ou com cert OV, a decidir) e o README
   recomenda o instalador CPU assinado para quem não tem NVIDIA.
4. **Candidatura à SignPath** é ação do Eliezer (cria conta e aceita termos) — só depois de #12 e
   #15 estarem prontos, porque a SignPath exige o artefato já publicado na forma a assinar.

**Descartadas:** Azure Artifact Signing (inelegível); cert EV com token (caro, quebra CI); cert OV
agora (pago e sem efeito imediato no SmartScreen — fica como plano B para o build CUDA).

## Consequências
- **+** Custo zero de assinatura; cadeia de build verificável vira também argumento de confiança
  para contribuidores.
- **+** #12 e #15 deixam de ser "melhorias" e viram caminho crítico do lançamento — prioridade
  clara para contribuidores.
- **−** Até #12 e #15 fecharem, o lançamento da fase 2 sai com instalador não assinado.
- **−** Aprovação manual por release na SignPath adiciona um passo ao fluxo de release.
- **−** O build CUDA pode ficar sem assinatura se a SignPath recusar os binários da NVIDIA.

## Rastreabilidade
- Issues: [#12 build no CI](https://github.com/eliezercarsoni/ditar/issues/12),
  [#15 instalador CPU-only](https://github.com/eliezercarsoni/ditar/issues/15).
- Plano: [plano-tracao.md](../plano-tracao.md), fase 1.
- Antecessor: [ADR-0005](0005-code-signing-trusted-signing-gatilho.md).
