# Tarefas

- [x] 1 Atalhos no `kiwi/root/usr/share/glib-2.0/schemas/99-lyra-desktop-defaults.gschema.override`
- [x] 2 Teste em `tests/test_image_build.py`
- [x] 3 `glib-compile-schemas --strict` com os schemas do GNOME 48 e o override
- [x] 3.1 Win+X (`toggle-application-view`) no override
- [x] 3.2 Ctrl+Shift+Esc → `vega-gtk --page monitor` no banco dconf `local`, compilado e lido com `gsettings`
- [x] 3.3 Win+V: extensão `clipboard@lyraos.com.br` (Sheliak 2.0.7), habilitada por padrão, `toggle-message-tray=['<Super>m']`, mínimo `sheliak >= 2.0.7`
- [ ] 4 Qualificação na ISO (sessão Wayland): cada atalho abre a ação esperada em en-US, pt-BR e es-ES
