from sqlmodel import SQLModel
from uuid import UUID

#===================================================
#   User Classes:
#       - UserCreate
#       - UserUpdate
#===================================================

class UserCreate(SQLModel):
    email: str
    display_name: str
    password_hash: str


class UserUpdate(SQLModel):
    email: str | None = None
    display_name: str | None = None
    password_hash: str | None = None

#===================================================
#   Book Classes:
#       - BookCreate
#       - BookUpdate
#===================================================

class BookCreate(SQLModel):
    title: str
    lang: str = "ar"
    direction: str = "rtl"
    created_by: UUID


class BookUpdate(SQLModel):
    title: str | None = None
    lang: str | None = None
    direction: str | None = None

#===================================================
#   Book Member Classes:
#       - BookMemberCreate
#       - BookMemberUpdate
#===================================================

class BookMemberCreate(SQLModel):
    book_id: UUID
    user_id: UUID
    role: str


class BookMemberUpdate(SQLModel):
    role: str

#=======================================================
#   NodeType Classes:
#       - NodeTypeCreate
#========================================================

class NodeTypeCreate(SQLModel):
    book_id: UUID
    key: str
    label: str
    color: str = '#888888'
    description: str = ''


#===================================================
#   Node Classes:
#       - NodeCreate
#       - NodeUpdate
#===================================================

class NodeCreate(SQLModel):
    book_id: UUID
    node_type_id: UUID
    parent_node_id: UUID | None = None
    position: int = 0
    title: str = ''
    note: str = ''
    created_by: UUID


class NodeUpdate(SQLModel):
    node_type_id: UUID | None = None
    parent_node_id: UUID | None = None
    position: int | None = None
    title: str | None = None
    note: str | None = None


#=======================================================
#   EdgeType Classes:
#       - EdgeTypeCreate
#========================================================

class EdgeTypeCreate(SQLModel):
    book_id: UUID
    key: str
    label: str
    is_directed: bool = True
    source_type_id: UUID | None = None
    target_type_id: UUID | None = None


#===================================================
#   Edge Classes:
#       - EdgeCreate
#       - EdgeUpdate
#===================================================

class EdgeCreate(SQLModel):
    book_id: UUID
    edge_type_id: UUID
    source_node_id: UUID
    target_node_id: UUID
    note: str = ''
    version: int = 1
    created_by: UUID


class EdgeUpdate(SQLModel):
    source_node_id: UUID | None = None
    target_node_id: UUID | None = None
    edge_type_id: UUID | None = None
    note: str | None = None


#===================================================
#   Section Classes:
#       - SectionCreate
#       - SectionUpdate
#===================================================

class SectionCreate(SQLModel):
    book_id: UUID
    parent_section_id: UUID | None = None
    position: int = 0
    title: str = ""
    yjs_room: str


class SectionUpdate(SQLModel):
    parent_section_id: UUID | None = None
    position: int | None = None
    title: str | None = None
    yjs_room: str | None = None


#===================================================
#   Segment Classes:
#       - SegmentCreate
#       - SegmentUpdate
#===================================================


class SegmentCreate(SQLModel):
    section_id: UUID
    position: int = 0
    block_type: str = "paragraph"
    plain_text: str = ""
    search_text: str = ""

class SegmentUpdate(SQLModel):
    position: int | None = None
    block_type: str | None = None
    plain_text: str | None = None
    search_text: str | None = None


#===================================================
#   Node Segment Classes:
#       - NodeSegmentCreate
#       - NodeSegmentUpdate
#===================================================

class NodeSegmentCreate(SQLModel):
    node_id: UUID
    segment_id: UUID
    position: int = 0

class NodeSegmentUpdate(SQLModel):
    position: int    