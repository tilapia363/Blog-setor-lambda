# Setor Lambda

Blog pessoal sobre o universo Half-Life, com artigos, tutoriais, notícias e dicas.

## Funcionalidades

- Página inicial com a lista de artigos, filtro por categoria e busca
- Página com o conteúdo completo de cada artigo
- Área protegida por senha para publicar e excluir artigos
- Layout responsivo com identidade visual própria

## Tecnologias

- **Front-end:** HTML (templates Jinja) e CSS
- **Back-end:** Python com Flask
- **Banco de dados:** SQLite

## Como executar

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python app.py
```

Acesse http://127.0.0.1:5000

O banco `blog.db` é criado automaticamente na primeira execução, com artigos de exemplo.

## Área de publicação

Clique em **Publicar** e informe a senha. A senha padrão é `lambda`, apenas para uso local.
Para trocar, defina a variável de ambiente antes de iniciar:

```bash
export ADMIN_PASSWORD="sua-senha"        # PowerShell: $env:ADMIN_PASSWORD="sua-senha"
```

## Estrutura

```
app.py          rotas e acesso ao banco
schema.sql      estrutura da tabela
seed.py         artigos iniciais
templates/      páginas HTML
static/css/     estilos
```

Projeto de fã, sem vínculo com a Valve.
