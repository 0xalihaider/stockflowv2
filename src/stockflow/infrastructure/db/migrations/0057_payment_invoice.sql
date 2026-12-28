-- 0057: payment invoices. The server owns the status; local_document_id remembers on this PC which entry used an
-- approved invoice before the server has said so.
CREATE TABLE payment_invoice (
    id                TEXT PRIMARY KEY NOT NULL,
    invoice_no        TEXT NOT NULL,
    invoice_date      TEXT NOT NULL,
    recipient_type    TEXT NOT NULL,
    recipient_id      TEXT,
    recipient_name    TEXT NOT NULL,
    amount            TEXT NOT NULL,
    purpose           TEXT NOT NULL,
    category          TEXT NOT NULL,
    method            TEXT NOT NULL,
    reference         TEXT NOT NULL DEFAULT '',
    remarks           TEXT NOT NULL DEFAULT '',
    authorizer_name   TEXT NOT NULL DEFAULT '',
    status            TEXT NOT NULL DEFAULT 'draft',
    prepared_by       TEXT,
    prepared_by_name  TEXT NOT NULL DEFAULT '',
    signed_path       TEXT,
    uploaded_by_name  TEXT,
    decided_by_name   TEXT,
    decided_at        TEXT,
    reason            TEXT,
    paid_document_id  TEXT,
    paid_doc_no       TEXT,
    paid_at           TEXT,
    history           TEXT NOT NULL DEFAULT '[]' CHECK (json_valid(history)),
    version           INTEGER NOT NULL DEFAULT 0,
    sync_state        TEXT NOT NULL DEFAULT 'pending',
    local_document_id TEXT,
    updated_at        TEXT NOT NULL
) STRICT;
CREATE INDEX payment_invoice_status ON payment_invoice (status);
