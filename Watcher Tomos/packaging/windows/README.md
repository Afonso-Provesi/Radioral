# Distribuicao Windows

Esta pasta prepara o monitor para instalacao no Windows com experiencia parecida com aplicativos comuns.

## Fluxo recomendado

1. Criar ambiente virtual no Windows.
2. Instalar dependencias e PyInstaller.
3. Gerar executavel do monitor e executavel de configuracao.
4. Empacotar com Inno Setup para criar um instalador com assistente.

## Passos

```bat
py -3 -m venv venv
venv\Scripts\activate
packaging\windows\build_installer.bat
```

## Resultado

- `dist\RadioralMonitor.exe`: executavel do monitor para rodar em segundo plano.
- `dist\RadioralMonitorSettings.exe`: interface grafica para configurar a pasta monitorada.
- `dist\installer\RadioralMonitorSetup.exe`: instalador Windows, se o Inno Setup estiver instalado.

O build tambem gera automaticamente:

- `packaging\windows\assets\radioral.ico`: icone usado no executavel e no instalador.
- Metadados de versao de arquivo com base em `packaging\windows\version_info.txt`.

## Configuracao

O instalador ja solicita a pasta monitorada. Depois disso, a configuracao fica em `%APPDATA%\RadioralMonitor\config.json` e pode ser alterada pela interface `Configurar Radioral Monitor`.

Estrutura gerada:

```json
{
  "watch_dir": "C:/Clineview/Exportacao",
  "state_file": "C:/Users/<usuario>/AppData/Roaming/RadioralMonitor/state.json",
  "log_file": "C:/Users/<usuario>/AppData/Roaming/RadioralMonitor/monitor.log",
  "scan_interval": 30
}
```

O instalador tambem pode criar inicializacao automatica no Windows por uma opcao marcada durante a instalacao.

O executavel principal foi pensado para uso cotidiano: ele sobe em bandeja do sistema, inicia o monitor, permite parar o servico, abrir configuracao e acessar a pasta de dados sem terminal.