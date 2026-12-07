CREATE TABLE IF NOT EXISTS artigos (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    titulo     TEXT NOT NULL,
    categoria  TEXT NOT NULL,
    autor      TEXT NOT NULL,
    resumo     TEXT NOT NULL,
    conteudo   TEXT NOT NULL,
    criado_em  TEXT NOT NULL
);
