-- Synthetic Azure SQL lab, not native SQL Server CDC. Run only in a new sandbox database.
-- The source must expose a committed, immutable, gap-free sequence.
CREATE TABLE dbo.finance_outbox (
    event_id bigint NOT NULL PRIMARY KEY CHECK (event_id > 0),
    op char(1) NOT NULL CHECK (op IN ('I','U','D')),
    symbol varchar(12) NOT NULL,
    trade_date date NOT NULL,
    close decimal(18,6) NULL,
    volume bigint NULL,
    CHECK ((op = 'D' AND close IS NULL AND volume IS NULL)
        OR (op IN ('I','U') AND close IS NOT NULL AND close > 0 AND volume IS NOT NULL AND volume >= 0))
);
INSERT INTO dbo.finance_outbox VALUES
(1,'I','DEMO','2025-01-02',100,1000),
(2,'I','DEMO','2025-01-03',102,1100),
(3,'U','DEMO','2025-01-02',101,1050),
(4,'D','DEMO','2025-01-03',NULL,NULL),
(5,'I','DEMO','2025-01-06',103,1200);
-- As authorized database admin, create external ADF identity and grant SELECT on this table only.
-- Do not grant INSERT, UPDATE, DELETE or db_owner to the ADF identity.
