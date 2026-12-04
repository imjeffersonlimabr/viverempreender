# Viver Empreender — carrosséis diários

Arquivos dos carrosséis do @viverempreender (Instagram e Facebook). A rotina roda todo dia na nuvem (tarefa agendada do Claude) seguindo `ROTINA.md`.

- `ROTINA.md`: o passo a passo diário.
- `render.py`: gera os slides PNG a partir de `posts/AAAA-MM-DD/pauta.json` (Python + Pillow, fonte em `fonts/`).
- `imagens.json`: banco de fotos do Pixabay por tema.
- `posts/AAAA-MM-DD/`: pauta e slides de cada dia (servidos daqui para o Metricool).
- `historico.json`: temas já publicados.
- `fotos-minhas/`: fotos do dono para o último slide.
