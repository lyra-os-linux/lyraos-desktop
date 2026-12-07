# Atalhos de teclado do Desktop

## ADDED Requirements

### Requirement: Atalhos estilo Windows por padrão
A imagem do Desktop GNOME DEVE definir como padrão: Super+E para Arquivos,
Super+I para Configurações, Super+D para mostrar a área de trabalho, Super+R
para a caixa Executar, Super+Shift+S para a captura de tela e
Super+Ctrl+←/→ para trocar de área de trabalho, Super+X para a grade de
aplicativos, Ctrl+Shift+Esc para o Monitor do Vega e Super+V para o
histórico da área de transferência. A imagem DEVE manter os aceleradores
padrão do GNOME 48 dessas mesmas ações. As notificações DEVEM continuar no
Super+M. A imagem NÃO DEVE reatribuir Super+A, Super+M nem Super+H.

### Requirement: Histórico da área de transferência
A imagem DEVE habilitar por padrão a extensão `clipboard@lyraos.com.br`. O
histórico DEVE ficar só em memória, com até 25 itens não fixados. Ele NÃO
DEVE gravar a seleção PRIMARY nem as cópias marcadas com
`x-kde-passwordManagerHint`.

#### Scenario: colar um item antigo
- **WHEN** o usuário copiou "a" e depois "b", pressiona Super+V e escolhe "a"
- **THEN** "a" volta para a área de transferência e é colado na janela em foco

#### Scenario: senha copiada de um gerenciador
- **WHEN** o KeePassXC copia uma senha com `x-kde-passwordManagerHint`
- **THEN** a senha não aparece no histórico

#### Scenario: usuário novo pressiona Super+E
- **WHEN** um usuário recém-criado pressiona Super+E
- **THEN** o Nautilus abre na pasta pessoal

#### Scenario: Gerenciador de Tarefas
- **WHEN** o usuário pressiona Ctrl+Shift+Esc
- **THEN** o Vega abre (ou vem para frente) na página Monitor

#### Scenario: atalho do GNOME preservado
- **WHEN** o usuário pressiona Alt+F2 ou Print
- **THEN** a caixa Executar ou a captura de tela abre, como no GNOME sem o override

#### Scenario: o usuário mudou o atalho
- **WHEN** o usuário redefiniu Super+D em Configurações > Teclado
- **THEN** o valor do usuário prevalece sobre o padrão do Lyra

### Requirement: Lista de atalhos
A imagem DEVE habilitar por padrão a extensão `shortcuts@lyraos.com.br`. O
Super+F1 DEVE abrir a lista dos atalhos em vigor, lida do gsettings, sem
gravar nenhuma configuração.

#### Scenario: descobrir os atalhos
- **WHEN** um usuário novo pressiona Super+F1
- **THEN** a janela mostra os atalhos acima, como Super+E e Super+V, agrupados
  por categoria

### Requirement: Atalhos de apps, microfone e acessibilidade
A imagem DEVE definir como padrão: Super+B para o navegador, Super+C para a
calculadora, Ctrl+Alt+T para o GNOME Console, Super+Alt+K para silenciar o
microfone, Super+Ctrl+Enter para o leitor de tela e Super+(+)/Super+(−)
para aumentar e diminuir a lupa. A imagem DEVE manter os aceleradores
padrão do GNOME 48 dessas ações.

#### Scenario: abrir o navegador
- **WHEN** um usuário novo pressiona Super+B
- **THEN** o navegador padrão abre

#### Scenario: terminal
- **WHEN** o usuário pressiona Ctrl+Alt+T
- **THEN** o GNOME Console abre

### Requirement: Minimizar as outras janelas
A imagem DEVE habilitar o Super+Home da extensão `shortcuts@lyraos.com.br`.
Para isso, o Super+Home NÃO DEVE continuar em `switch-to-workspace-1`.

#### Scenario: focar uma janela
- **WHEN** há três janelas abertas e o usuário pressiona Super+Home na janela em foco
- **THEN** as outras duas são minimizadas, e um novo Super+Home as restaura
