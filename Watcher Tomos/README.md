# Sistema de Monitoramento de Tomografias

Base inicial em Python para detectar novas pastas de exames, registrar pendencias localmente e preparar a evolucao do sistema de alertas progressivos.

## Estrutura

- `main.py`: ponto de entrada da aplicacao.
- `watcher.py`: monitoramento continuo da pasta com suporte a `watchdog` e fallback por polling.
- `validator.py`: regras iniciais para extracao e normalizacao do nome do paciente.
- `notifier.py`: politica de alertas progressivos sem interface grafica.
- `state_store.py`: persistencia local de exames pendentes em JSON.
- `models.py`: modelos de dominio do monitoramento.
- `app_config.py`: gerenciamento central de configuracao local.
- `settings_app.py`: interface grafica para configurar a aplicacao.
- `tray_app.py`: aplicativo principal em bandeja do sistema.
- `state.json`: armazenamento local inicial.

## Como executar

```bash
python main.py "/caminho/da/pasta/exportacao"
```

Opcoes uteis:

```bash
python main.py "/caminho/da/pasta/exportacao" --state-file state.json --log-file monitor.log --scan-interval 30
```

Tambem e possivel iniciar por configuracao local, sem argumento na linha de comando, desde que exista um `config.json` ao lado da aplicacao:

```bash
python main.py --config config.example.json
```

Para abrir a interface de configuracao:

```bash
python settings_app.py
```

Para abrir o aplicativo de bandeja durante desenvolvimento:

```bash
python tray_app.py
```

## Comportamento atual

1. Valida se o diretorio monitorado existe.
2. Carrega o estado local dos exames pendentes.
3. Registra pastas ja existentes como pendentes no bootstrap.
4. Detecta novas pastas automaticamente.
5. Extrai o nome do paciente a partir do nome da pasta.
6. Inicia contagem de tempo usando o timestamp local do sistema de arquivos.
7. Avalia alertas progressivos em 10, 20 e 30 minutos.
8. Registra eventos criticos em log local, sem envio externo.

## Observacoes

- O sistema permanece funcional offline.
- Se `watchdog` nao estiver instalado, o monitor continua operando em modo polling.
- Em Linux, o horario de criacao da pasta pode depender do suporte do sistema de arquivos. Nessa situacao, o monitor usa o melhor timestamp local disponivel.
- A marcacao de exame como concluido e a interface de alertas ainda nao foram implementadas nesta etapa.
- Em Windows, por padrao, `config.json`, `state.json` e `monitor.log` ficam em `%APPDATA%\RadioralMonitor` para evitar problemas de permissao em `Arquivos de Programas`.
- O executavel principal do Windows foi preparado para rodar em bandeja do sistema, com menu para iniciar, parar e abrir configuracoes.

## Instalacao no Windows

Existe uma base inicial para distribuicao como aplicativo instalado em `packaging/windows`.

- `config.example.json`: modelo de configuracao local.
- `packaging/windows/build_installer.bat`: gera executavel com PyInstaller.
- `packaging/windows/installer.iss`: gera instalador com Inno Setup.
- `settings_app.py`: gera a interface de configuracao que acompanha a instalacao.
- `packaging/windows/generate_icon.py`: gera o icone `.ico` usado no build.
- `packaging/windows/version_info.txt`: metadados de versao para o executavel Windows.

Em uma maquina Windows, o fluxo fica:

```bat
py -3 -m venv venv
venv\Scripts\activate
packaging\windows\build_installer.bat
```

Se o Inno Setup 6 estiver instalado, o resultado final sera um instalador em `dist\installer\RadioralMonitorSetup.exe`.

Esse instalador agora:

1. Instala o monitor e a interface de configuracao.
2. Pergunta qual pasta deve ser monitorada.
3. Salva a configuracao em `%APPDATA%\RadioralMonitor\config.json`.
4. Pode criar inicializacao automatica com o Windows.
5. Instala um executavel principal em bandeja do sistema.
6. Abre a interface de configuracao ao fim da instalacao.