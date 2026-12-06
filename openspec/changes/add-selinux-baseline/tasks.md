# Tarefas

- [ ] 1 Pacotes SELinux explícitos em `kiwi/config.xml`, com a ordem de instalação decidida na proposta-mãe
- [ ] 2 `kiwi/config.sh`: `SELINUX=permissive`, `SELINUXTYPE=targeted`, PAM conferido, sem `enforcing=1`
- [ ] 3 Gate de build em `tests/` (política presente, modo, macro do plugin ausente)
- [ ] 4 Rotulagem da ISO live e do sistema instalado pelo `installer/`
- [ ] 5 Qualificação: GDM/Wayland, `pkexec` (Lyra Driver, Vega), `snapper` e rollback, `zypper`, Flatpak, `lyra-vms`, NVIDIA G06/G07, suspensão, apps de repositórios de fornecedores (VS Code, Cursor)
- [ ] 6 Registrar a evidência e o checksum da candidata
