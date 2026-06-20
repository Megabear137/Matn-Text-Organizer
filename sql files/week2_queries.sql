-- =====================================================================
-- Week 2 — hand-built example dataset + traversal queries
-- Interactive Text Platform
--
-- These are the queries you wrote (and we corrected together) while
-- learning the schema. Two parts:
--   PART A  seed inserts — build a tiny end-to-end dataset
--   PART B  traversal queries — navigate that dataset
--
-- Conventions used below:
--   * book title is 'test_book'
--   * a single demo user, email 'test@example.com'
--   * lookups use CTEs (WITH ...) instead of pasted UUIDs so the whole
--     script is reproducible: every id is found by a human-readable key.
--
-- Run PART A once with "Execute Script" (Alt+X in DBeaver). Re-running
-- will hit UNIQUE constraints (email, yjs_room, type keys) — that's the
-- database protecting you, not a failure of the script.
-- =====================================================================


-- =====================================================================
-- PART A — SEED INSERTS
-- =====================================================================

-- ---------------------------------------------------------------------
-- 1. User + book, chained.
--    Pattern: INSERT ... RETURNING surfaces the generated id; a CTE
--    (WITH) parks that result so the next INSERT can use it. This is the
--    "an insert can't nest inside another insert" workaround — an insert
--    is a statement, not an expression, so you chain via WITH instead.
-- ---------------------------------------------------------------------
WITH new_user AS (
    INSERT INTO users (email, display_name, password_hash)
    VALUES ('test@example.com', 'tester', 'x')   -- 'x' = placeholder, real auth is Phase 2
    RETURNING id
)
INSERT INTO books (title, created_by)
SELECT 'test_book', id FROM new_user;            -- lang/direction take their defaults (ar / rtl)


-- ---------------------------------------------------------------------
-- 2. Book membership — make the creator the owner.
--    A CTE's scope is ONE statement, so each statement that needs `book`
--    re-declares its own WITH book AS (...).
-- ---------------------------------------------------------------------
WITH book AS (
    SELECT id AS book_id, created_by AS owner_id FROM books WHERE title = 'test_book'
)
INSERT INTO book_members (book_id, user_id, role)
SELECT book_id, owner_id, 'owner' FROM book;


-- ---------------------------------------------------------------------
-- 3. Two sections in ONE statement.
--    Technique: a VALUES row-source used in the FROM clause as a tiny
--    inline table, cross-joined against the single `book` row. One book
--    row x two value rows = two sections, each carrying the same book_id.
--    Note: a VALUES used as a table source must be wrapped: (VALUES ...).
-- ---------------------------------------------------------------------
WITH book AS (
    SELECT id AS book_id FROM books WHERE title = 'test_book'
)
INSERT INTO sections (book_id, position, title, yjs_room)
SELECT book.book_id, s.position, s.title, s.room
FROM book,
     (VALUES (0, 'section 1', 'room 1'),
             (1, 'section 2', 'room 2')) AS s(position, title, room);


-- ---------------------------------------------------------------------
-- 4. Three segments into section 1.
--    segments.id has NO default (it mirrors a client-side ProseMirror
--    block id), so we generate it ourselves with gen_random_uuid().
--    Here the uuid is produced in the SELECT; VALUES only carries position.
-- ---------------------------------------------------------------------
WITH section AS (
    SELECT id FROM sections WHERE title = 'section 1'
)
INSERT INTO segments (id, section_id, position)
SELECT gen_random_uuid(), section.id, s.position
FROM section,
     (VALUES (0), (1), (2)) AS s(position);


-- ---------------------------------------------------------------------
-- 5. Node-type vocabulary, scoped to this book.
--    `key`   = machine-facing identifier your code matches on (stable).
--    `label` = human-facing display text (free to edit, can be Arabic).
--    Single quotes = string VALUES. Double quotes would mean identifiers.
-- ---------------------------------------------------------------------
WITH book AS (
    SELECT id FROM books WHERE title = 'test_book'
)
INSERT INTO node_types (book_id, key, label)
SELECT book.id, s.key, s.label
FROM book,
     (VALUES ('claim',  'Claim (دعوة)'),
             ('sughra', 'Minor Premise (صغرى)'),
             ('kubra',  'Major Premise (كبرى)')) AS s(key, label);


-- ---------------------------------------------------------------------
-- 6. A 3-node tree: a root `claim` with two children (`sughra`, `kubra`).
--    Showcases the heaviest chaining you did:
--      * an INSERT...RETURNING inside a CTE (parent_node) feeds the
--        children's parent_node_id,
--      * `types` uses UNION ALL to build a two-row (type_id, position)
--        source from two separate lookups (VALUES can't reference CTEs,
--        so query-derived rows are stitched with UNION ALL),
--      * book_id/created_by are carried out of the RETURNING so the
--        children inherit them.
--    parent_node_id = NULL marks the root; children get the root's id.
-- ---------------------------------------------------------------------
WITH parent_node AS (
    WITH book AS (
        SELECT id, created_by FROM books WHERE title = 'test_book'
    ),
    node_type AS (
        SELECT id FROM node_types WHERE key = 'claim'
    )
    INSERT INTO nodes (book_id, node_type_id, parent_node_id, position, created_by)
    SELECT book.id, node_type.id, NULL, 0, book.created_by
    FROM book, node_type
    RETURNING id, book_id, created_by
),
types AS (
    SELECT id, 0 AS position FROM node_types WHERE key = 'sughra'
    UNION ALL
    SELECT id, 1 AS position FROM node_types WHERE key = 'kubra'
)
INSERT INTO nodes (book_id, node_type_id, parent_node_id, position, created_by)
SELECT parent_node.book_id, types.id, parent_node.id, types.position, parent_node.created_by
FROM parent_node, types;


-- ---------------------------------------------------------------------
-- 7. Attach a segment to a node (the many-to-many "seam").
--    Reproducible version: find the node by type key, the segment by its
--    (section, position) — instead of pasting raw UUIDs.
--    PK is (node_id, segment_id); `position` orders a node's segments.
-- ---------------------------------------------------------------------
WITH book AS (
    SELECT id FROM books WHERE title = 'test_book'
),
the_node AS (
    SELECT n.id
    FROM nodes n
    JOIN node_types t ON t.id = n.node_type_id
    JOIN book ON book.id = n.book_id
    WHERE t.key = 'sughra'
),
the_segment AS (
    SELECT s.id
    FROM segments s
    JOIN sections sec ON sec.id = s.section_id
    WHERE sec.title = 'section 1' AND s.position = 0
)
INSERT INTO node_segments (node_id, segment_id, position)
SELECT the_node.id, the_segment.id, 0
FROM the_node, the_segment;


-- ---------------------------------------------------------------------
-- 8. Edge-type vocabulary. source_type_id / target_type_id record the
--    intended direction (sughra -> kubra) — the optional "linter" hint.
-- ---------------------------------------------------------------------
WITH book AS (SELECT id FROM books WHERE title = 'test_book'),
     src_type AS (SELECT id FROM node_types WHERE key = 'sughra'),
     dst_type AS (SELECT id FROM node_types WHERE key = 'kubra')
INSERT INTO edge_types (book_id, key, label, source_type_id, target_type_id)
SELECT book.id, 'combines_with', 'Combines With', src_type.id, dst_type.id
FROM book, src_type, dst_type;


-- ---------------------------------------------------------------------
-- 9. One typed edge connecting two existing nodes (sughra -> kubra).
--    book_id and created_by are drawn from non-null sources (book/node).
--    The schema's CHECK forbids self-loops (source <> target).
-- ---------------------------------------------------------------------
WITH book AS (SELECT id, created_by FROM books WHERE title = 'test_book'),
     src AS (SELECT n.id, n.created_by FROM nodes n
             JOIN node_types t ON t.id = n.node_type_id
             JOIN book ON book.id = n.book_id
             WHERE t.key = 'sughra'),
     dst AS (SELECT n.id FROM nodes n
             JOIN node_types t ON t.id = n.node_type_id
             JOIN book ON book.id = n.book_id
             WHERE t.key = 'kubra'),
     et  AS (SELECT id FROM edge_types WHERE key = 'combines_with')
INSERT INTO edges (book_id, edge_type_id, source_node_id, target_node_id, created_by)
SELECT book.id, et.id, src.id, dst.id, src.created_by
FROM book, src, dst, et;


-- (Optional) Give a segment real text — exercises UPDATE.
-- The WHERE is load-bearing: omit it and you update EVERY row.
-- WITH section AS (SELECT id FROM sections WHERE title = 'section 1')
-- UPDATE segments SET plain_text = 'الحكم الشرعي خطاب الله'
-- WHERE position = 0 AND section_id = (SELECT id FROM section);


-- =====================================================================
-- PART B — TRAVERSAL QUERIES
-- (replace the literal ids with values from your own tables)
-- =====================================================================

-- ---------------------------------------------------------------------
-- B1. A section's segments in reading order — the reader's linear view.
-- ---------------------------------------------------------------------
SELECT position, block_type, plain_text
FROM segments
WHERE section_id = '<section-uuid>'
ORDER BY position;


-- ---------------------------------------------------------------------
-- B2. A node's direct children — one level down the containment TREE.
-- ---------------------------------------------------------------------
SELECT n.position, nt.key AS type, n.title
FROM nodes n
JOIN node_types nt ON nt.id = n.node_type_id
WHERE n.parent_node_id = '<node-uuid>'
ORDER BY n.position;


-- ---------------------------------------------------------------------
-- B3. What tags a given segment — the "seam" read backwards.
--     Given a paragraph, which nodes annotate it? (Week-6 reader lookup.)
-- ---------------------------------------------------------------------
SELECT t.key AS node_type, n.position
FROM nodes n
JOIN node_types t      ON t.id = n.node_type_id
JOIN node_segments ns  ON ns.node_id = n.id
WHERE ns.segment_id = '<segment-uuid>';


-- ---------------------------------------------------------------------
-- B4. A node's connections — GRAPH navigation, both directions.
--     Outgoing = what this node points at; incoming = what points at it.
--     The two separate indexes on edges(source_node_id)/(target_node_id)
--     are what make each direction fast.
-- ---------------------------------------------------------------------
-- outgoing:
SELECT et.key AS relation, tt.key AS target_type, tn.title AS target_title
FROM edges e
JOIN edge_types et ON et.id = e.edge_type_id
JOIN nodes tn      ON tn.id = e.target_node_id
JOIN node_types tt ON tt.id = tn.node_type_id
WHERE e.source_node_id = '<node-uuid>';

-- incoming:
SELECT et.key AS relation, st.key AS source_type, sn.title AS source_title
FROM edges e
JOIN edge_types et ON et.id = e.edge_type_id
JOIN nodes sn      ON sn.id = e.source_node_id
JOIN node_types st ON st.id = sn.node_type_id
WHERE e.target_node_id = '<node-uuid>';


-- ---------------------------------------------------------------------
-- B5. Sanity check — resolve an edge end-to-end (handy for verifying
--     PART A loaded correctly). Expect: combines_with | sughra | kubra.
-- ---------------------------------------------------------------------
SELECT et.key AS edge, st.key AS source_type, tt.key AS target_type
FROM edges e
JOIN edge_types et ON et.id = e.edge_type_id
JOIN nodes sn      ON sn.id = e.source_node_id
JOIN nodes tn      ON tn.id = e.target_node_id
JOIN node_types st ON st.id = sn.node_type_id
JOIN node_types tt ON tt.id = tn.node_type_id;
