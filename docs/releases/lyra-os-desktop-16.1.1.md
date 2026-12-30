# Lyra OS 16.1.1 “Odisseia” — notas de lançamento (rascunho)

> **Ainda não publicada.** Prevista para janeiro de 2027, condicionada ao
> [gate](../release-gate.md#1611-changes). Data, commit e checksum entram aqui
> depois do build aprovado.

Atualização da ISO estável do Lyra OS Desktop 16.1, com GNOME, sobre
**openSUSE Leap 16.1**. Traz os pacotes atualizados e as correções acumuladas
desde a ISO de 14/11/2026.

| Campo | Valor |
| --- | --- |
| Versão | `16.1.1` |
| Arquivo | `LyraOS-Desktop-16.1.1-x86_64.iso` |
| Tag | `v16.1.1` |

Quem já usa a 16.1 não precisa reinstalar: as atualizações trazem os pacotes
novos e a identidade "Lyra OS 16.1.1". Os atalhos de teclado e os ajustes de
manutenção do disco valem só para instalações novas.

## O que muda desde a ISO de 14/11/2026

- **Atalhos no estilo do Windows** (Sheliak 2.1): Win+E, Win+I, Win+R,
  Win+Shift+S, Ctrl+Shift+Esc e outros. Win+F1 mostra a lista completa.
- **Win+V** abre o histórico da área de transferência.
- **Win+Shift+T** copia o texto de uma área da tela.
- **Lyra Encaixe:** Win+setas encaixam as janelas em metades e quartos. O
  Super+Home agora minimiza as outras janelas.
- **Lyra Driver** pré-instalado, para instalar e testar o driver NVIDIA.
- **Instalador:** a Euri, mascote do Lyra OS, acompanha cada etapa.
- **Manutenção do disco:** balance mensal leve do Btrfs e menos snapshots
  guardados pelo Snapper.
- **Diagnóstico de hardware:** `nvme-cli` e `sensors` na imagem.
- **Vega:** certificado digital ICP-Brasil, seção Governo e perfis do sistema.
  Um repositório com chave não aprovada não trava mais a instalação de
  aplicativos. O assistente de IA foi removido.
- **Zed 1.33.0** e as atualizações do openSUSE Leap 16.1.

## Escopo e limites

Os da [16.1](lyra-os-desktop-16.1.md#escopo-e-limites), assim como os
[problemas conhecidos](lyra-os-desktop-16.1.md#problemas-conhecidos) e o
suporte, até 3 de novembro de 2028.

## Integridade

```sh
sha256sum -c LyraOS-Desktop-16.1.1-x86_64.iso.sha256
gpg --verify LyraOS-Desktop-16.1.1-x86_64.iso.sha256.asc LyraOS-Desktop-16.1.1-x86_64.iso.sha256
```

A assinatura deve ser válida para a chave oficial de release
(`01B6 3EED BE6B 0791 26A0 116E FA73 53A1 31EC EFEB`).
