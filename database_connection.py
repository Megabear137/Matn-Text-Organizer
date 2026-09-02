from sqlmodel import create_engine
from sqlmodel import Relationship
from sqlalchemy import text, Column, CheckConstraint, ForeignKey, String
from sqlalchemy import UUID as SQL_UUID
from dotenv import load_dotenv
import os
from sqlmodel import SQLModel, Field, Session
from uuid import UUID
from datetime import datetime, timezone
from sqlalchemy.exc import IntegrityError
from sqlalchemy.dialects.postgresql import JSONB


load_dotenv()
DB_USER = os.environ["POSTGRES_USER_SECRET"]
DB_PASSWORD = os.environ["POSTGRES_PASS_SECRET"]
DB_HOST = "localhost"
DB_PORT = "5432"
DB_NAME = "matndb"

engine = create_engine(f"postgresql+psycopg://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}") 

class User(SQLModel, table=True):
    __tablename__ = "users"

    id: UUID | None = Field(
                        default=None, 
                        primary_key=True,
                        sa_column_kwargs={"server_default": text("gen_random_uuid()")})
    email: str
    display_name: str
    password_hash: str
    created_at: datetime | None = Field(
                                    default=None,
                                    sa_column_kwargs={"server_default": text("now()")})

class Book(SQLModel, table=True):
    __tablename__ = 'books'

    id: UUID | None = Field(
                        default=None, 
                        primary_key=True,
                        sa_column_kwargs={"server_default": text("gen_random_uuid()")})
    title: str
    lang: str = "ar"

    direction: str = Field(
                        default="rtl",
                        sa_column=Column(
                            "direction",
                            String,
                            CheckConstraint("direction IN ('rtl', 'ltr')"),
                            nullable=False
                        ))
    
    settings: dict = Field(
                        default_factory=dict,
                        sa_column=Column(
                            "settings", 
                            JSONB, 
                            nullable=False))
    
    created_by: UUID = Field(
                        sa_column=Column(
                            "created_by",
                            SQL_UUID,
                            ForeignKey("users.id"),
                            nullable=False
                        )) 
    
    created_at: datetime | None = Field(
                                    default=None,
                                    sa_column_kwargs={"server_default": text("now()")})

    sections: list["Section"] = Relationship(back_populates="book")


class BookMember(SQLModel, table=True):
    __tablename__ = "book_members"

    book_id : UUID = Field(
                        sa_column=Column(
                            "book_id",
                            SQL_UUID,
                            ForeignKey("books.id"),
                            primary_key=True,
                            nullable=False
                        ))
    
    user_id: UUID = Field(
                        sa_column=Column(
                            "user_id",
                            SQL_UUID,
                            ForeignKey("users.id"),
                            primary_key=True,
                            nullable=False
                        )) 
    
    role: str

    added_at: datetime | None = Field(
                                    default=None,
                                    sa_column_kwargs={"server_default": text("now()")})

class NodeType(SQLModel, table=True):
    __tablename__ = 'node_types'

    id: UUID | None = Field(
                        default=None, 
                        primary_key=True,
                        sa_column_kwargs={"server_default": text("gen_random_uuid()")})
    
    book_id : UUID = Field(
                        sa_column=Column(
                            "book_id",
                            SQL_UUID,
                            ForeignKey("books.id"),
                            nullable=False
                        )) 

    key: str

    label: str

    color: str = "#888888"

    description: str = ""

class Node(SQLModel, table=True):
    __tablename__ = 'nodes'

    id: UUID | None = Field(
                        default=None, 
                        primary_key=True,
                        sa_column_kwargs={"server_default": text("gen_random_uuid()")})
    
    book_id : UUID = Field(
                        sa_column=Column(
                            "book_id",
                            SQL_UUID,
                            ForeignKey("books.id"),
                            nullable=False
                        )) 

    node_type_id : UUID = Field(
                        sa_column=Column(
                            "node_type_id",
                            SQL_UUID,
                            ForeignKey("node_types.id"),
                            nullable=False
                        )) 
    
    parent_node_id : UUID | None= Field(
                                    sa_column=Column(
                                    "parent_node_id",
                                    SQL_UUID,
                                    ForeignKey("nodes.id"),
                                    nullable=True
                                )) 
    
    position: int = 0

    title: str = ''

    note: str = ''

    version: int = 1

    created_by: UUID = Field(
                        sa_column=Column(
                            "created_by",
                            SQL_UUID,
                            ForeignKey("users.id"),
                            nullable=False
                        )) 
    
    created_at: datetime | None = Field(
                                    default=None,
                                    sa_column_kwargs={"server_default": text("now()")})

    updated_at: datetime | None = Field(
                                    default=None,
                                    sa_column_kwargs={"server_default": text("now()")})

class EdgeType(SQLModel, table=True):
    __tablename__ = 'edge_types'

    id: UUID | None = Field(
                        default=None, 
                        primary_key=True,
                        sa_column_kwargs={"server_default": text("gen_random_uuid()")})
    
    book_id : UUID = Field(
                        sa_column=Column(
                            "book_id",
                            SQL_UUID,
                            ForeignKey("books.id"),
                            nullable=False
                        )) 

    key: str

    label: str

    is_directed: bool = True

    source_type_id: UUID | None = Field(
                                    sa_column=Column(
                                        "source_type_id",
                                        SQL_UUID,
                                        ForeignKey("node_types.id"),
                                        nullable=True
                                    )) 


    target_type_id: UUID | None = Field(
                                    sa_column=Column(
                                        "target_type_id",
                                        SQL_UUID,
                                        ForeignKey("node_types.id"),
                                        nullable=True
                                    )) 

class Edge(SQLModel, table=True):
    __tablename__ = 'edges'

    id: UUID | None = Field(
                        default=None, 
                        primary_key=True,
                        sa_column_kwargs={"server_default": text("gen_random_uuid()")})
    
    book_id : UUID = Field(
                        sa_column=Column(
                            "book_id",
                            SQL_UUID,
                            ForeignKey("books.id"),
                            nullable=False
                        )) 

    edge_type_id : UUID = Field(
                        sa_column=Column(
                            "edge_type_id",
                            SQL_UUID,
                            ForeignKey("edge_types.id"),
                            nullable=False
                        )) 
    
    source_node_id : UUID = Field(
                            sa_column=Column(
                            "source_node_id",
                            SQL_UUID,
                            ForeignKey("nodes.id"),
                            nullable=False
                        )) 
    
    target_node_id : UUID = Field(
                            sa_column=Column(
                            "target_node_id",
                            SQL_UUID,
                            ForeignKey("nodes.id"),
                            nullable=False
                        )) 
    
    
    note: str = ''

    version: int = 1

    created_by: UUID = Field(
                        sa_column=Column(
                            "created_by",
                            SQL_UUID,
                            ForeignKey("users.id"),
                            nullable=False
                        )) 
    
    created_at: datetime | None = Field(
                                    default=None,
                                    sa_column_kwargs={"server_default": text("now()")})

class Section(SQLModel, table=True):
    __tablename__ = "sections"

    id: UUID | None = Field(
                        default=None, 
                        primary_key=True,
                        sa_column_kwargs={"server_default": text("gen_random_uuid()")})
    
    book_id : UUID = Field(
                        sa_column=Column(
                            "book_id",
                            SQL_UUID,
                            ForeignKey("books.id"),
                            nullable=False)) 

    parent_section_id : UUID | None = Field(
                                sa_column=Column(
                                    "parent_section_id",
                                    SQL_UUID,
                                    ForeignKey("sections.id"),
                                    nullable=True)) 
    
    position: int = 0

    title: str = ""

    yjs_room: str

    created_at: datetime | None = Field(
                                    default=None,
                                    sa_column_kwargs={"server_default": text("now()")})

    book: Book | None = Relationship(back_populates="sections")

    segments: list["Segment"] = Relationship(back_populates="section")

class Segment(SQLModel, table=True):
    __tablename__ = "segments"

    id: UUID | None = Field(
                        default=None, 
                        primary_key=True,
                        sa_column_kwargs={"server_default": text("gen_random_uuid()")})
    
    section_id : UUID = Field(
                        sa_column=Column(
                            "section_id",
                            SQL_UUID,
                            ForeignKey("sections.id"),
                            nullable=False)) 
    
    position: int = 0

    block_type: str = "paragraph"

    plain_text: str = ""

    search_text: str = ""

    updated_at: datetime | None = Field(
                                    default=None,
                                    sa_column_kwargs={"server_default": text("now()")})

    section: Section | None = Relationship(back_populates="segments")

class NodeSegment(SQLModel, table=True):
    __tablename__ = "node_segments"

    node_id : UUID = Field(
                        sa_column=Column(
                        "node_id",
                        SQL_UUID,
                        ForeignKey("nodes.id"),
                        primary_key=True,
                        nullable=False))
    

    segment_id : UUID = Field(
                        sa_column=Column(
                            "segment_id",
                            SQL_UUID,
                            ForeignKey("segments.id"),
                            primary_key=True,
                            nullable=False)) 

    position: int = 0


def get_session():
    with Session(engine) as session:
        yield session