-- DDL do Modelo Dimensional — MercadoFacil
-- Compatível com PostgreSQL / Amazon Redshift / Athena (com adaptações de tipo)

-- ---------------------------------------------------------------------
-- Dimensões
-- ---------------------------------------------------------------------

CREATE TABLE dim_tempo (
    tempo_sk    INT           NOT NULL,
    ts_epoch    BIGINT        NOT NULL,
    data        DATE          NOT NULL,
    hora        SMALLINT      NOT NULL CHECK (hora BETWEEN 0 AND 23),
    dia_semana  SMALLINT      NOT NULL CHECK (dia_semana BETWEEN 1 AND 7),
    mes         SMALLINT      NOT NULL CHECK (mes BETWEEN 1 AND 12),
    ano         SMALLINT      NOT NULL,
    trimestre   SMALLINT      NOT NULL CHECK (trimestre BETWEEN 1 AND 4),
    CONSTRAINT pk_dim_tempo PRIMARY KEY (tempo_sk)
);

CREATE TABLE dim_produto (
    produto_sk     INT            NOT NULL,
    product_id     INT            NOT NULL,
    titulo         VARCHAR(500)   NOT NULL,
    categoria      VARCHAR(100)   NOT NULL,
    marca          VARCHAR(100)   NOT NULL,
    preco_catalogo DECIMAL(10, 2) NOT NULL CHECK (preco_catalogo >= 0),
    CONSTRAINT pk_dim_produto PRIMARY KEY (produto_sk),
    CONSTRAINT uq_dim_produto_natural UNIQUE (product_id)
);

CREATE TABLE dim_usuario (
    usuario_sk  INT      NOT NULL,
    user_id     INT      NOT NULL,
    user_bucket SMALLINT NOT NULL,
    CONSTRAINT pk_dim_usuario PRIMARY KEY (usuario_sk),
    CONSTRAINT uq_dim_usuario_natural UNIQUE (user_id)
);

CREATE TABLE dim_tipo_evento (
    tipo_evento_sk SMALLINT    NOT NULL,
    event_type     VARCHAR(20) NOT NULL,
    gera_receita   BOOLEAN     NOT NULL,
    CONSTRAINT pk_dim_tipo_evento PRIMARY KEY (tipo_evento_sk),
    CONSTRAINT uq_dim_tipo_evento_name UNIQUE (event_type)
);

-- Carga inicial dos tipos de evento conhecidos
INSERT INTO dim_tipo_evento (tipo_evento_sk, event_type, gera_receita) VALUES
    (1, 'view',         FALSE),
    (2, 'add_to_cart',  FALSE),
    (3, 'purchase',     TRUE);

-- ---------------------------------------------------------------------
-- Tabela Fato
-- ---------------------------------------------------------------------

CREATE TABLE fato_evento (
    evento_sk      BIGINT         NOT NULL,
    event_id       VARCHAR(30)    NOT NULL,
    tempo_sk       INT            NOT NULL,
    produto_sk     INT            NOT NULL,
    usuario_sk     INT            NOT NULL,
    tipo_evento_sk SMALLINT       NOT NULL,
    preco_evento   DECIMAL(10, 2) NOT NULL CHECK (preco_evento >= 0),
    converteu      SMALLINT       NOT NULL CHECK (converteu IN (0, 1)),
    CONSTRAINT pk_fato_evento PRIMARY KEY (evento_sk),
    CONSTRAINT uq_fato_evento_id   UNIQUE (event_id),
    CONSTRAINT fk_fato_tempo       FOREIGN KEY (tempo_sk)       REFERENCES dim_tempo       (tempo_sk),
    CONSTRAINT fk_fato_produto     FOREIGN KEY (produto_sk)     REFERENCES dim_produto     (produto_sk),
    CONSTRAINT fk_fato_usuario     FOREIGN KEY (usuario_sk)     REFERENCES dim_usuario     (usuario_sk),
    CONSTRAINT fk_fato_tipo_evento FOREIGN KEY (tipo_evento_sk) REFERENCES dim_tipo_evento (tipo_evento_sk)
);

-- ---------------------------------------------------------------------
-- Índices analíticos (relevantes para consultas de DW)
-- ---------------------------------------------------------------------

CREATE INDEX idx_fato_produto     ON fato_evento (produto_sk);
CREATE INDEX idx_fato_usuario     ON fato_evento (usuario_sk);
CREATE INDEX idx_fato_tempo       ON fato_evento (tempo_sk);
CREATE INDEX idx_fato_tipo        ON fato_evento (tipo_evento_sk);
CREATE INDEX idx_fato_converteu   ON fato_evento (converteu) WHERE converteu = 1;

-- ---------------------------------------------------------------------
-- Consulta analítica: taxa de conversão e receita por categoria/mês
-- ---------------------------------------------------------------------

SELECT
    p.categoria,
    t.ano,
    t.mes,
    COUNT(*)                                                        AS total_eventos,
    SUM(f.converteu)                                                AS total_compras,
    ROUND(SUM(f.converteu) * 100.0 / COUNT(*), 2)                  AS taxa_conversao_pct,
    SUM(CASE WHEN te.gera_receita THEN f.preco_evento ELSE 0 END)  AS receita
FROM fato_evento f
JOIN dim_produto      p  ON f.produto_sk     = p.produto_sk
JOIN dim_tempo        t  ON f.tempo_sk        = t.tempo_sk
JOIN dim_tipo_evento  te ON f.tipo_evento_sk  = te.tipo_evento_sk
WHERE t.data >= CURRENT_DATE - INTERVAL '3 months'
GROUP BY p.categoria, t.ano, t.mes
ORDER BY p.categoria, t.ano, t.mes;
