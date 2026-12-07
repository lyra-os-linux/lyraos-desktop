# add-more-windows-shortcuts

## Por quê

Continuação de `add-windows-style-shortcuts`, pedida pelo mantenedor em
07/12/2026 para depois da 16.1: mais atalhos que quem vem do Windows procura.

## O que muda

- Super+. abre o Caracteres (`gnome-characters`) para escolher um emoji,
  que é copiado ao clicar.
- Super+Pause abre Configurações > Sistema > Sobre.
- Super+U abre as configurações de acessibilidade.
- Os três são atalhos personalizados no banco dconf `local`
  (`lyra-emoji`, `lyra-about`, `lyra-accessibility`), ao lado do
  Ctrl+Shift+Esc e do Ctrl+Alt+T.
- Super+Shift+T copia o texto de uma área da tela (Sheliak 2.0.9,
  `shortcuts@lyraos.com.br`, mudança `add-text-extractor`). A imagem instala
  o `tesseract-ocr` com os dados de inglês, português e espanhol.
- O mínimo da imagem sobe para `sheliak >= 2.0.9`, que também mostra no
  Super+F1 o Super+1…9, o Super+P e os atalhos acima com nome traduzido.

## O que fica de fora

- Ctrl+Shift+Esc e Super+↑/↓ já existem (Vega Monitor e padrão do GNOME).
- Inserir o emoji direto no campo de texto: o Caracteres copia, o usuário cola.

## Impacto

- Super+., Super+Pause, Super+U e Super+Shift+T não têm uso no GNOME 48.
- O tesseract com três idiomas soma cerca de 15 MB à imagem (12 MB medidos, mais a leptonica).
