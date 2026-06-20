-- =====================================================================
-- Interactive Text Platform — PostgreSQL schema (v1)
-- Target: PostgreSQL 15+
--
-- Design choices baked in (from our discussion):
--   * Graph lives in Postgres, mutated via the API  ........ "option b"
--   * Text lives in per-section Yjs (CRDT) docs; this DB stores a
--     queryable PROJECTION of that text (the `segments` table) so the
--     graph can hang off stable block IDs without owning the text.
--   * Vocabulary (node/edge types) is DATA, not hardcoded → general-purpose.
--   * Annotating ≠ editing: enforced by `member_role`, not schema shape.
-- =====================================================================

CREATE EXTENSION IF NOT EXISTS pgcrypto;   -- gen_random_uuid()
CREATE EXTENSION IF NOT EXISTS pg_trgm;    -- fuzzy / substring search


-- ---------------------------------------------------------------------
-- People & access
-- ---------------------------------------------------------------------

CREATE TABLE users (
    id            uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    email         text NOT NULL UNIQUE,
    display_name  text NOT NULL,
    password_hash text NOT NULL,
    created_at    timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE books (
    id          uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    title       text NOT NULL,
    lang        text NOT NULL DEFAULT 'ar',          -- primary language (BCP-47)
    direction   text NOT NULL DEFAULT 'rtl'
                  CHECK (direction IN ('rtl','ltr')),
    settings    jsonb NOT NULL DEFAULT '{}'::jsonb,
    created_by  uuid NOT NULL REFERENCES users(id),
    created_at  timestamptz NOT NULL DEFAULT now()
);

-- The permission split you asked for: text_editor may change the matn;
-- annotator may only build the graph; reader is view-only.
CREATE TYPE member_role AS ENUM ('owner','text_editor','annotator','reader');

CREATE TABLE book_members (
    book_id  uuid NOT NULL REFERENCES books(id) ON DELETE CASCADE,
    user_id  uuid NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    role     member_role NOT NULL,
    added_at timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (book_id, user_id)
);


-- ---------------------------------------------------------------------
-- Text structure (the chunking + anchoring layer)
-- ---------------------------------------------------------------------

-- A section = one Yjs sub-document = one independently-loaded chunk.
-- Sections form the PHYSICAL document tree (book → part → chapter).
-- Chunking here is what keeps a 500-page book from being one giant CRDT.
CREATE TABLE sections (
    id                uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    book_id           uuid NOT NULL REFERENCES books(id) ON DELETE CASCADE,
    parent_section_id uuid REFERENCES sections(id) ON DELETE CASCADE,
    position          integer NOT NULL DEFAULT 0,     -- order among siblings
    title             text NOT NULL DEFAULT '',
    yjs_room          text NOT NULL UNIQUE,           -- CRDT room / doc key
    created_at        timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX ON sections (book_id);
CREATE INDEX ON sections (parent_section_id, position);

-- A segment = one stable block (paragraph, heading, list item) inside a
-- section's Yjs doc. `id` is generated CLIENT-SIDE as the ProseMirror block
-- id and mirrored here so the graph/annotations have a stable FK target
-- that survives edits. This table is a PROJECTION: upsert it whenever a
-- section's doc is saved. The Yjs doc — not this table — owns the rich text.
CREATE TYPE block_type AS ENUM
    ('paragraph','heading1','heading2','heading3','list_item','quote');

CREATE TABLE segments (
    id          uuid PRIMARY KEY,                    -- == ProseMirror block id
    section_id  uuid NOT NULL REFERENCES sections(id) ON DELETE CASCADE,
    position    integer NOT NULL,                    -- order within section
    block_type  block_type NOT NULL DEFAULT 'paragraph',
    plain_text  text NOT NULL DEFAULT '',            -- denormalized, for display/search
    -- App fills this with NORMALIZED text (strip Arabic tashkil & tatweel,
    -- unify alif/hamza/ta-marbuta) so search can be diacritic-insensitive.
    search_text text NOT NULL DEFAULT '',
    updated_at  timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX ON segments (section_id, position);
CREATE INDEX segments_search_trgm ON segments USING gin (search_text gin_trgm_ops);


-- ---------------------------------------------------------------------
-- Configurable vocabulary (types as DATA → works for any book)
-- book_id NULL ⇒ a global default type available to every book.
-- ---------------------------------------------------------------------

CREATE TABLE node_types (
    id          uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    book_id     uuid REFERENCES books(id) ON DELETE CASCADE,
    key         text NOT NULL,                       -- e.g. 'claim','kubra','sughra'
    label       text NOT NULL,
    color       text NOT NULL DEFAULT '#888888',
    description text NOT NULL DEFAULT '',
    UNIQUE (book_id, key)
);

CREATE TABLE edge_types (
    id             uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    book_id        uuid REFERENCES books(id) ON DELETE CASCADE,
    key            text NOT NULL,                    -- e.g. 'supports','responds_to'
    label          text NOT NULL,
    is_directed    boolean NOT NULL DEFAULT true,
    -- Optional constraints powering the structural "linter": which node
    -- types may sit at each end of this edge. NULL = unconstrained.
    source_type_id uuid REFERENCES node_types(id) ON DELETE SET NULL,
    target_type_id uuid REFERENCES node_types(id) ON DELETE SET NULL,
    UNIQUE (book_id, key)
);


-- ---------------------------------------------------------------------
-- The graph itself
-- ---------------------------------------------------------------------

-- A node = a tagged group / sub-group (a claim, a dalil, a kubra...).
-- parent_node_id gives you the GROUP→SUBGROUP TREE (single parent).
-- Cross-cutting typed links (claim→evidence) live in `edges`, not here.
CREATE TABLE nodes (
    id             uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    book_id        uuid NOT NULL REFERENCES books(id) ON DELETE CASCADE,
    node_type_id   uuid NOT NULL REFERENCES node_types(id),
    parent_node_id uuid REFERENCES nodes(id) ON DELETE SET NULL,
    position       integer NOT NULL DEFAULT 0,       -- order among siblings
    title          text NOT NULL DEFAULT '',
    note           text NOT NULL DEFAULT '',         -- editor's commentary
    version        integer NOT NULL DEFAULT 1,       -- optimistic concurrency
    created_by     uuid NOT NULL REFERENCES users(id),
    created_at     timestamptz NOT NULL DEFAULT now(),
    updated_at     timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX ON nodes (book_id);
CREATE INDEX ON nodes (parent_node_id, position);

-- Which text segments a node covers. Ordered, many-to-many: a node can
-- span several segments, and a segment can belong to several nodes
-- (overlapping annotations are allowed and expected).
CREATE TABLE node_segments (
    node_id    uuid NOT NULL REFERENCES nodes(id) ON DELETE CASCADE,
    segment_id uuid NOT NULL REFERENCES segments(id) ON DELETE CASCADE,
    position   integer NOT NULL DEFAULT 0,
    PRIMARY KEY (node_id, segment_id)
);
CREATE INDEX ON node_segments (segment_id);          -- "what tags this segment?"

-- A typed, directed connection between two nodes
-- (claim → evidence, kubra → sughra, objection → response...).
CREATE TABLE edges (
    id             uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    book_id        uuid NOT NULL REFERENCES books(id) ON DELETE CASCADE,
    edge_type_id   uuid NOT NULL REFERENCES edge_types(id),
    source_node_id uuid NOT NULL REFERENCES nodes(id) ON DELETE CASCADE,
    target_node_id uuid NOT NULL REFERENCES nodes(id) ON DELETE CASCADE,
    note           text NOT NULL DEFAULT '',
    version        integer NOT NULL DEFAULT 1,
    created_by     uuid NOT NULL REFERENCES users(id),
    created_at     timestamptz NOT NULL DEFAULT now(),
    CHECK (source_node_id <> target_node_id)
);
CREATE INDEX ON edges (book_id);
CREATE INDEX ON edges (source_node_id);
CREATE INDEX ON edges (target_node_id);


-- ---------------------------------------------------------------------
-- Version snapshots (durable text history / restore)
-- pycrdt-store handles the live incremental history; this is your
-- named, restorable checkpoint layer.
-- ---------------------------------------------------------------------

CREATE TABLE section_snapshots (
    id          uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    section_id  uuid NOT NULL REFERENCES sections(id) ON DELETE CASCADE,
    label       text NOT NULL DEFAULT '',
    yjs_state   bytea NOT NULL,                      -- Yjs snapshot bytes
    created_by  uuid REFERENCES users(id),
    created_at  timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX ON section_snapshots (section_id, created_at DESC);


-- ---------------------------------------------------------------------
-- Realtime fan-out for graph edits (this is what makes "option b" live)
-- Single self-hosted server ⇒ Postgres LISTEN/NOTIFY, no Redis needed.
-- Your API process LISTENs on 'graph_changes' and relays each payload to
-- the websocket clients currently viewing that book.
-- ---------------------------------------------------------------------

CREATE OR REPLACE FUNCTION notify_graph_change() RETURNS trigger AS $$
DECLARE bid uuid;
BEGIN
    bid := COALESCE(NEW.book_id, OLD.book_id);
    PERFORM pg_notify('graph_changes',
        json_build_object(
            'book_id', bid,
            'table',   TG_TABLE_NAME,
            'op',      TG_OP,
            'id',      COALESCE(NEW.id, OLD.id)
        )::text);
    RETURN COALESCE(NEW, OLD);
END $$ LANGUAGE plpgsql;

CREATE TRIGGER nodes_notify AFTER INSERT OR UPDATE OR DELETE ON nodes
    FOR EACH ROW EXECUTE FUNCTION notify_graph_change();
CREATE TRIGGER edges_notify AFTER INSERT OR UPDATE OR DELETE ON edges
    FOR EACH ROW EXECUTE FUNCTION notify_graph_change();


-- ---------------------------------------------------------------------
-- Example: seeding the Usul al-Fiqh vocabulary.
-- This is ONLY data — a legal, scientific, or literary book would seed a
-- different vocabulary with zero schema change. (Bind :book_id first.)
-- ---------------------------------------------------------------------
/*
INSERT INTO node_types (book_id, key, label, color) VALUES
  (:book_id, 'claim',  'Claim (da''wa)',          '#1D9E75'),
  (:book_id, 'dalil',  'Evidence (dalil)',        '#378ADD'),
  (:book_id, 'kubra',  'Major premise (kubra)',   '#7F77DD'),
  (:book_id, 'sughra', 'Minor premise (sughra)',  '#D85A30'),
  (:book_id, 'itirad', 'Objection (i''tirad)',    '#E24B4A'),
  (:book_id, 'jawab',  'Response (jawab)',        '#639922');

INSERT INTO edge_types (book_id, key, label) VALUES
  (:book_id, 'supports',     'supports'),
  (:book_id, 'evidence_for', 'is evidence for'),
  (:book_id, 'premise_of',   'is premise of'),
  (:book_id, 'responds_to',  'responds to');
*/
