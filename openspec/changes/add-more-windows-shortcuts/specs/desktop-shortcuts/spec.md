## ADDED Requirements

### Requirement: Emoji, Sobre e Acessibilidade
A imagem DEVE definir como atalhos personalizados padrão, sem trava:
Super+. para o Caracteres, Super+Pause para Configurações > Sistema > Sobre
e Super+U para as configurações de acessibilidade.

#### Scenario: escolher um emoji
- **WHEN** um usuário novo pressiona Super+.
- **THEN** o Caracteres abre

#### Scenario: ver a versão do sistema
- **WHEN** um usuário novo pressiona Super+Pause
- **THEN** as Configurações abrem em Sobre

### Requirement: Copiar texto da tela
A imagem DEVE instalar o `tesseract-ocr` com os dados de inglês, português e
espanhol e exigir `sheliak >= 2.0.9`, para que o Super+Shift+T funcione.

#### Scenario: copiar o texto de uma imagem
- **WHEN** o usuário pressiona Super+Shift+T e arrasta sobre um texto em pt-BR
- **THEN** o texto vai para a área de transferência
