# add-windows-style-shortcuts

## Por quê

Quem chega do Windows procura Win+E, Win+I, Win+D, Win+R, Win+Shift+S,
Win+Ctrl+←/→, Win+X e Ctrl+Shift+Esc e não encontra nada no GNOME 48. Esses atalhos estão vazios
por padrão, e o GNOME já tem todas as ações correspondentes. Os outros
atalhos comuns do Windows (Win, Alt+Tab, Alt+F4, Win+L, Win+setas,
Win+Shift+←/→, Win+1…9, Win+., Win+Espaço, PrtScn) já funcionam igual.

## Exceção ao congelamento

O Desktop 16.1 está em `stage = "release"`. Em 07/12/2026, o mantenedor
autorizou explicitamente essa mudança na `main`, como exceção à regra que
deixaria a funcionalidade para a 16.2.

- **Risco:** baixo. A mudança só altera valores padrão: os atalhos ficam no
  `99-lyra-desktop-defaults.gschema.override`, e o Ctrl+Shift+Esc fica no
  banco dconf `local` (`/etc/dconf/db/local.d/10-lyra-shortcuts`). O
  Ctrl+Shift+Esc é um atalho personalizado, que usa um schema relocável, e
  o GLib 2.84 ignora overrides desse tipo de schema. O perfil
  `/etc/dconf/profile/user` da imagem é idêntico ao que o instalador já
  escreve, e o `config.sh` roda `dconf update`. O pacote `dconf` já vinha
  na imagem como dependência e agora aparece explícito. Nenhum código novo
  entra na imagem; o Vega já aceita `--page monitor`. Os atalhos ficam editáveis em Configurações >
  Teclado. Como um override substitui a lista inteira, cada chave mantém os
  aceleradores padrão do GNOME. Conferimos que nenhum dos aceleradores novos
  colide com os padrões do GNOME 48 nem com as extensões Sheliak.
- **Impacto em quem já instalou:** só muda para quem nunca alterou essas
  chaves, porque o dconf do usuário tem precedência sobre o override.
- **Impacto em sistemas já instalados:** nenhum, porque os arquivos vêm da
  imagem (`kiwi/root`). Só instalações novas recebem os atalhos.
- **Reversão:** remover o bloco "Windows-style shortcuts" do override, o
  `10-lyra-shortcuts`, o `dconf update` do `config.sh` e os testes
  correspondentes.

## O que fica de fora

- Win+A, Win+M e Win+H continuam com o significado que têm no GNOME (grade
  de apps, notificações e minimizar).
- Win+X abre a grade de aplicativos do GNOME. Nos perfis Lyra Clássico e
  Lyra Central, o menu Iniciar da Sheliak continua só no Super. Para abrir
  esse menu pelo Win+X seria preciso mudar o código da extensão.
- O Win+V (histórico da área de transferência) entrou depois, também como
  exceção aprovada em 07/12/2026. Ele usa a extensão nova
  `clipboard@lyraos.com.br` da Sheliak 2.0.7: no Wayland, só o Shell observa
  a área de transferência. O histórico vem ligado por padrão, fica só em
  memória e ignora senhas. Para isso, o Win+V sai das notificações do GNOME,
  que continuam no Win+M, e o mínimo da imagem sobe para `sheliak >= 2.0.7`.
  Os detalhes estão em lyraos-desktop-sheliak#43.
- O Super+F1 (lista dos atalhos ativos) entrou depois, a pedido do
  mantenedor em 07/12/2026, para quem vem do Windows descobrir os atalhos
  acima. Ele usa a extensão nova `shortcuts@lyraos.com.br` da Sheliak 2.0.8,
  habilitada por padrão. A janela só lê o gsettings, então mostra os valores
  que o usuário definiu. O mínimo da imagem sobe para `sheliak >= 2.0.8`.
  Os detalhes estão em `lyraos-desktop-sheliak`, mudança
  `add-shortcuts-overlay`.
- Mais atalhos, também a pedido do mantenedor em 07/12/2026 para a 16.1:
  Win+B (navegador), Win+C (calculadora), Ctrl+Alt+T (Console, como no
  Ubuntu), Win+Alt+K (silenciar o microfone, como no Windows 11),
  Win+Ctrl+Enter (leitor de tela, como o Narrador), Win+(+)/Win+(−) (lupa)
  e Win+Home (minimizar as outras janelas e restaurá-las, como no Windows).
  Os seis primeiros só mudam padrões. O Win+Home é código da extensão
  `shortcuts@lyraos.com.br` (Sheliak 2.0.8) e exige o único padrão do GNOME
  que a imagem remove: o Super+Home deixa de ir para a área de trabalho 1,
  que continua ao alcance do Super+Page Up e do Super+Alt+←.
- As edições KDE e XFCE.
