# KovaaKs Playlist Manager

App Windows em Python + PyQt6 para criar, editar e gerenciar playlists do KovaaKs Aim Trainer.

## Funcionalidades

- **🔍 Busca Online** — Pesquisa playlists diretamente da plataforma kovaaks.com via API REST
- **✏ Editor** — Cria e edita playlists com drag-and-drop de cenários
- **📂 Minhas Playlists** — Lista, abre e deleta playlists locais do jogo
- **💾 Export direto** — Salva `.json` na pasta correta do KovaaKs (detectada automaticamente via Steam)
- **🔑 Login** — Autenticação com conta KovaaKs para acesso completo à API

## Requisitos

- Python 3.10+
- KovaaKs instalado via Steam

## Instalação

```bat
# Execute como administrador se necessário
install.bat
```

Ou manualmente:
```bash
pip install PyQt6 requests
```

## Uso

```bat
run.bat
```

Ou:
```bash
cd kovaaks_manager
python main.py
```

## Estrutura

```
kovaaks_manager/
├── main.py                  # Interface principal (PyQt6)
├── requirements.txt
├── run.bat                  # Atalho para executar
├── install.bat              # Instala dependências
└── core/
    ├── api.py               # Cliente da API kovaaks.com
    └── playlist_manager.py  # Detecção Steam + manipulação de arquivos .json
```

## Detecção automática do KovaaKs

O app lê o registro do Windows para localizar o Steam, depois varre todas as bibliotecas
configuradas buscando a pasta:
```
Steam\steamapps\common\FPSAimTrainer\FPSAimTrainer\Saved\SaveGames\Playlists\
```

Se não encontrar, você pode configurar o caminho manualmente em **Configurações**.

## API KovaaKs

O app usa a API REST não-oficial mapeada pela comunidade (mesmos endpoints do site kovaaks.com).
Login é necessário para buscas e acesso às playlists pessoais.

## Formato de playlist

As playlists são arquivos `.json` com estrutura:
```json
{
  "playlistName": "Minha Rotina",
  "description": "Descrição opcional",
  "scenarios": [
    {
      "scenarioName": "1w4ts Small",
      "scenarioWeight": 1,
      "completionsBeforeAdvancing": 1
    }
  ],
  "tags": ["valorant", "flick"]
}
```
