# Lyra OS

Lyra OS é uma distribuição Linux desktop baseada no openSUSE Leap 16.1,
voltada a uma experiência GNOME simples, estável e integrada ao ecossistema
Lyra. Este repositório contém a descrição KIWI usada para gerar a ISO live e
o instalador da edição **Odisseia 16.1.1** para computadores x86_64.

## Versão 16.1

O **Lyra OS Desktop GNOME 16.1 “Odisseia”** foi lançado em **3 de novembro de
2026**, com controle parental básico ([ADR 0019](docs/adr/0019-basic-parental-controls.md)).
As notas, o checksum e o download estão em
[`docs/releases/lyra-os-desktop-16.1.md`](docs/releases/lyra-os-desktop-16.1.md);
a política de versionamento está em
[`docs/release-versioning.md`](docs/release-versioning.md). O GNOME é a única
edição Desktop: KDE Plasma e XFCE foram abandonados
([ADR 0018](docs/adr/0018-abandon-kde-xfce.md)).

A decisão de 16/09/2026 prevê **uma única ISO Desktop GNOME**, sem a pilha
NVIDIA pré-instalada. Desde 31/10/2026 o Vega não instala o driver NVIDIA
(spec `remove-nvidia-integration` do `lyra-ecosystem`): o usuário segue o
[guia de instalação](https://github.com/lyra-os-linux/lyraos-desktop/discussions/234), com os pacotes oficiais da NVIDIA para o Leap
16.1. Histórico da decisão no [plano NVIDIA](docs/nvidia-iso.md).

A [situação do GNOME](docs/status-gnome.md) registra o que foi integrado e
qualificado ao longo do ciclo.

## Políticas e privacidade

O [épico do ECA Digital](https://github.com/lyra-os-linux/lyraos-desktop/issues/11)
e seus gates técnicos, jurídicos e de privacidade continuam registrados.
Essa trilha não equivale a uma declaração de conformidade já obtida.

> [!NOTE]
> A 16.1 é a versão estável publicada em 3 de novembro de 2026. A branch `main`
> segue o desenvolvimento da próxima versão (16.2); as correções da 16.1 entram
> pela branch `release/16.1`. Veja a
> [política de releases](docs/release-versioning.md).

## Principais características

- openSUSE Leap 16.1 com GNOME;
- sessão live e instalador nativo em Rust/Tauri, com HTML/CSS integrado ao
  WebKitGTK do sistema;
- Btrfs com Snapper e snapshots automáticos durante operações do Zypper;
- recuperação por snapshots no menu do GRUB;
- inicialização UEFI e suporte ao Secure Boot com o shim do openSUSE;
- escolha na instalação entre ZRAM com Zstandard, swap em disco ou nenhuma
  memória virtual;
- Firefox, VLC, Flatpak e Flathub;
- Vega GTK, Welcome e os aplicativos Lyra fornecidos em RPM pelo OBS;
- Sheliak como pacote de seis extensões independentes: Lyra Dock, Painel,
  Menus, Busca, Animações e Desktop Icons;
- identidade visual Lyra OS no desktop e no GRUB;
- `lyra-report` para diagnóstico local e sob demanda, sem telemetria ou envio
  automático de dados.

O instalador seleciona o caminho de **BIOS** ou **UEFI** pelo firmware da
sessão live. BIOS usa GPT com uma partição de boot de 2 MiB; UEFI usa uma ESP
no próprio disco e mantém um caminho de boot alternativo quando a NVRAM não
está disponível. Secure Boot requer UEFI e usa shim/GRUB do openSUSE.
**Intel TDX não é requisito do Lyra Installer.** A qualificação da ISO completa
continua obrigatória; veja os testes e limites em
[`docs/installer-firmware-requirements.md`](docs/installer-firmware-requirements.md).

O desktop habilita somente o Packman Essentials para as compilações completas
de FFmpeg e VLC; o Packman completo não é usado. A pilha GStreamer vem dos
pacotes oficiais compatíveis com a versão da base Leap. Os repositórios
oficiais do Leap têm prioridade sobre os repositórios OBS do ecossistema Lyra
no sistema instalado.

## Estado atual

A 16.1 usa exclusivamente o Lyra Installer nativo em
[`installer/`](installer/). A imagem instala seu RPM e abre o frontend na
sessão live; a confirmação final aciona o backend privilegiado e apresenta o
resultado da execução. Não há segundo instalador, configuração alternativa ou
fallback na imagem.

O gate completo da candidata final foi aprovado em 30/10/2026 e a ISO foi
promovida por tag à 16.1 estável em 03/11/2026. Como ela ainda se identificava
como a última candidata, a ISO estável foi reconstruída em 14/11/2026 com a
identidade `16.1`. As correções da suíte GNOME
integram a release; cenários dependentes de hardware, firmware e equipamento
continuam registrados nas notas de lançamento e nas issues do repositório.

O GitHub valida fontes e contratos; o OBS compila e publica pacotes RPM; o KIWI
constrói a ISO **localmente**; o SourceForge distribui os artefatos aprovados.
Veja o [fluxo de imagens](docs/image-builds.md).

Consulte a [documentação técnica do KIWI](kiwi/README.md) para conhecer as
decisões de implementação, limitações e verificações já realizadas.

## Ciclo atual e próximos ciclos

O instalador e as interfaces próprias do Lyra OS 16.1 têm como escopo
`en-US`, `pt-BR` e `es-ES`, com inglês como padrão e fallback. A presença dos
catálogos e os testes dos componentes não dispensam a revisão da release
nos três idiomas.

A 16.1 tem **2 anos de suporte**, até **3 de novembro de 2028**, e recebe
correções pela branch `release/16.1`. A `main` desenvolve a próxima versão
(16.2), que volta a percorrer Alpha, Beta e RC. Veja a
[política de versões](docs/release-versioning.md) e o [roadmap](docs/roadmap.md).
Promoções continuam condicionadas ao [release gate](docs/release-gate.md).

## Preparando o ambiente

O ambiente de desenvolvimento suportado é o Lyra OS ou o openSUSE Leap 16.1.
Clone o repositório e execute o bootstrap como usuário comum:

```bash
git clone https://github.com/lyra-os-linux/lyraos-desktop.git
cd lyraos-desktop
./scripts/bootstrap-development.sh --dry-run
./scripts/bootstrap-development.sh
```

O modo `--dry-run` mostra as ações antes de modificar o sistema. O script pede
`sudo` apenas quando precisa instalar pacotes ou configurar virtualização; não
execute o próprio script com `sudo`.

As opções disponíveis podem ser consultadas com:

```bash
./scripts/bootstrap-development.sh --help
```

Depois de uma instalação limpa ou troca da máquina de desenvolvimento, siga o
[guia de recuperação da estação](docs/development-workstation-recovery.md)
antes de retomar builds ou publicações.

Veja o [guia de contribuição](CONTRIBUTING.md) para configuração de Git,
GitHub, OBS e dos demais projetos do ecossistema.

## Gerando e testando a ISO

O caminho recomendado compila a imagem, executa verificações no resultado,
cria um disco virtual novo e inicia a sessão live no QEMU/KVM:

```bash
./kiwi/test/build-and-run-vm.sh
```

Para testar com Secure Boot:

```bash
./kiwi/test/build-and-run-vm.sh --secure-boot
```

Os cenários de firmware do instalador (#89) usam a mesma ISO com flags
mutuamente exclusivas: `--secure-boot` (OVMF com chaves Microsoft), `--bios`
(SeaBIOS, sem OVMF nem NVRAM) e `--no-nvram` (OVMF com armazenamento de
variáveis somente leitura: nada persiste entre reinicializações, e o disco
instalado precisa iniciar por `EFI/boot/bootx64.efi`). Sem flag, a VM usa
OVMF padrão com NVRAM persistente. Para `--boot-installed`, repita a mesma
flag usada na instalação.

Para exercitar também o caminho do instalador sem variáveis EFI (caso
`uefi-no-nvram` do #89), edite a entrada "Lyra OS" no menu do GRUB da live
(`e`), acrescente `efi=noruntime` à linha `linux` e inicie com **Ctrl+X**
(F10 não dispara o boot neste tema). Depois da instalação, ejete a ISO no
monitor do QEMU (`eject -f ide2-cd0`) antes de reiniciar: sem entrada NVRAM o
firmware prefere o CD ao loader alternativo do disco.

O comando faz as três etapas em sequência: constrói a ISO, cria disco/NVRAM
novos e executa a VM. A instância anterior e seus artefatos são substituídos
somente depois que a nova ISO passa pelas validações. Depois de concluir a
instalação, reinicie o guest sem fechar o QEMU: a ISO é usada somente no
primeiro boot da execução e o reinício segue pelo disco instalado, preservando
o estado UEFI desse teste.

Para desenvolvimento, o helper compila e injeta automaticamente o instalador
do workspace, evitando abrir uma versão antiga publicada no OBS. Um candidato
de release deve obrigatoriamente testar o RPM publicado, sem override local:

```bash
./kiwi/test/build-and-run-vm.sh --published-installer
```

Para construir e validar o candidato sem abrir QEMU nem alterar o disco/NVRAM
de uma VM de teste existente:

```bash
./kiwi/test/build-and-run-vm.sh --build-only --published-installer
```

O helper espera KVM disponível para o usuário atual, uma sessão gráfica, 8 GiB
de memória para a VM e espaço para um disco virtual de 24 GiB. Os builds, ISOs,
discos e logs ficam em `kiwi/.kiwi/test-<uid>/` e não são versionados. Use
`--skip-build` para reutilizar a ISO existente em uma VM nova. Execute com
`--help` para consultar os ajustes de disco, memória e CPUs por variável de
ambiente.

O modo `--build-only` também produz o manifesto rastreável ao lado da ISO e
monitora o cache do carregador de bibliotecas do host enquanto o KIWI executa
scriptlets privilegiados. Não invoque `sudo kiwi-ng system build` diretamente
na estação de trabalho: isso pula tanto a proteção do host quanto as validações
posteriores da imagem.

O build precisa de acesso à rede para baixar pacotes e registrar o Flathub na
imagem. O helper recomendado também gera, ao lado da ISO, um manifesto
`*.iso.manifest.json` com versão, commit, data, estado da árvore e SHA-256.

Depois de concluir uma instalação, inicie novamente o mesmo disco, sem anexar
a ISO e sem recriar o disco ou o estado UEFI, com:

```bash
./kiwi/test/build-and-run-vm.sh --boot-installed
```

## Estrutura do repositório

| Caminho | Conteúdo |
|---|---|
| [`kiwi/config.xml`](kiwi/config.xml) | definição da imagem, repositórios e pacotes |
| [`kiwi/config.sh`](kiwi/config.sh) | configuração executada dentro da imagem |
| [`kiwi/root/`](kiwi/root/) | arquivos sobrepostos na raiz da ISO |
| [`kiwi/test/build-and-run-vm.sh`](kiwi/test/build-and-run-vm.sh) | build, validações e execução no QEMU |
| [`release.toml`](release.toml) | fonte única da versão e do nome dos artefatos |
| [`docs/release-versioning.md`](docs/release-versioning.md) | convenção para Alpha, Beta, RC, release, tags e notas |
| [`docs/diagnostics.md`](docs/diagnostics.md) | coleta, anonimização, revisão e compartilhamento de diagnósticos |
| [`performance.toml`](performance.toml) | orçamento de regressão para boot, RAM, instalação, CPU e I/O |
| [`docs/performance.md`](docs/performance.md) | ambiente, repetições, agregação e publicação do baseline |
| [`docs/hardware-matrix.md`](docs/hardware-matrix.md) | matriz reproduzível de validação em hardware real |
| [`installer/`](installer/) | frontend Rust/GTK e núcleo do novo Lyra Installer |
| [`docs/installer-architecture.md`](docs/installer-architecture.md) | arquitetura e gates do Lyra Installer |
| [`docs/installer-state-machine.md`](docs/installer-state-machine.md) | estados, contratos, cancelamento e recuperação |
| [`docs/adr/`](docs/adr/) | decisões técnicas aceitas do instalador |
| [`docs/roadmap.md`](docs/roadmap.md) | metas dos próximos ciclos do Lyra OS |
| [`docs/evaluation/lyra-os-comparative-assessment.md`](docs/evaluation/lyra-os-comparative-assessment.md) | avaliação comparativa e métrica de evolução do projeto |
| [`PROMPT-LYRA-OS.md`](PROMPT-LYRA-OS.md) | especificação de produto da primeira versão |
| [`CONTRIBUTING.md`](CONTRIBUTING.md) | preparação da estação e fluxo de contribuição |

## Privacidade

O Lyra OS não implementa telemetria automática. A ferramenta `lyra-report` só
é executada por solicitação do usuário, cria um arquivo local com permissão
restrita, anonimiza a coleta e nunca envia o relatório. O conteúdo saneado é
mostrado antes da confirmação; ainda assim, deve ser revisado antes de ser
compartilhado. Consulte o [guia de diagnóstico](docs/diagnostics.md).

## Contribuindo

Antes de enviar uma mudança, confira o diff, mantenha credenciais fora do
repositório e valide o fluxo afetado. Instruções detalhadas estão em
[`CONTRIBUTING.md`](CONTRIBUTING.md).

## Licença

O código e a documentação próprios deste projeto são distribuídos sob a
[GNU General Public License versão 3](LICENSE) (GPL-3.0). Arquivos e recursos
originados de terceiros permanecem sob as licenças indicadas nos próprios
arquivos ou nos respectivos metadados.
