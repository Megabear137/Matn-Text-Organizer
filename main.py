from fastapi import FastAPI
from fastapi import Depends
from fastapi import HTTPException
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from fastapi import Request
from sqlmodel import Session, text, select
from database_connection import Book, get_session
from database_connection import User, BookMember
from database_connection import Node, NodeType
from database_connection import Edge, EdgeType
from database_connection import Section, Segment
from database_connection import NodeSegment
from uuid import UUID
from api_classes import BookCreate, BookUpdate
from api_classes import UserCreate, UserUpdate
from api_classes import SectionCreate, SectionUpdate
from api_classes import SegmentCreate, SegmentUpdate
from api_classes import BookMemberCreate, BookMemberUpdate
from api_classes import NodeCreate, NodeUpdate, NodeTypeCreate
from api_classes import EdgeCreate, EdgeUpdate, EdgeTypeCreate
from api_classes import NodeSegmentUpdate, NodeSegmentCreate

app = FastAPI()
jinja = Jinja2Templates("templates")

#====================================================
# HTML Pages:
#   - Home page
#   - Book page
#
#
#====================================================

@app.get("/home", response_class=HTMLResponse)
def home_page(request: Request, session: Session = Depends(get_session)):
    books = session.exec(select(Book)).all()
    return jinja.TemplateResponse(
        request,
        "books.html",
        {"books": books},
    )

@app.get("/books/{book_id}/page", response_class=HTMLResponse)
def book_page(book_id: UUID,
              request: Request, 
              session: Session = Depends(get_session)):
    book = get_book_or_404(book_id, session)
    return jinja.TemplateResponse(
        request,
        "book.html",
        {"book": book}
    )



#===================================================
#   Users Endpoints:                               
#       - GET /users                               
#       - GET /users/{user_id}                          
#       - POST /users                              
#       - PATCH /users/{user_id}                        
#       - DELETE /users/{user_id}                       
#===================================================

@app.get("/users")
def list_users(session: Session = Depends(get_session)):
    statement = select(User)
    users = session.exec(statement)
    return users.all()

@app.get("/users/{user_id}")
def get_user(user_id: UUID,
             session: Session = Depends(get_session)):
    
    user = get_user_or_404(user_id, session)
    return user

@app.post("/users")
def create_user(data: UserCreate, session: Session = Depends(get_session)):
    
    check = session.exec(select(User).where(data.email == User.email)).first()
    if check is not None:
        raise HTTPException(status_code=400, detail="user with email already exists")
    
    user = User(
            email = data.email,
            display_name = data.display_name,
            password_hash = data.password_hash)


    session.add(user)
    session.commit()
    session.refresh(user)
    return user

@app.patch("/users/{user_id}")
def update_user(user_id: UUID,
                data: UserUpdate, 
                session: Session = Depends(get_session)):
    
    update_data = data.model_dump(exclude_unset=True)

    user = get_user_or_404(user_id, session)

    for key, value in update_data.items():
        setattr(user, key, value)

    session.commit()
    session.refresh(user)

    return user
    
@app.delete("/users/{user_id}", status_code=204)
def delete_user(user_id: UUID,
                session: Session = Depends(get_session)):
    
    user = get_user_or_404(user_id, session)
    session.delete(user)
    session.commit()

def get_user_or_404(user_id, session):
    user = session.get(User, user_id)
    if user is None:
        raise HTTPException(
                    status_code=404,
                    detail="User not Found")
    return user


#===================================================
#   Books Endpoints:                               
#       - GET /books                               
#       - GET /books/{book_id}                          
#       - POST /books                              
#       - PATCH /books/{book_id}                        
#       - DELETE /books/{book_id}                       
#===================================================

@app.get("/books")
def list_books(session: Session = Depends(get_session)):
    statement = select(Book)
    books = session.exec(statement)
    return books.all()

@app.get("/books/{book_id}")
def get_book(book_id: UUID,
             session: Session = Depends(get_session)):
    
    book = get_book_or_404(book_id, session)
    return book

@app.post("/books")
def create_book(bookData: BookCreate, session: Session = Depends(get_session)):
    book = Book(
            title = bookData.title,
            lang = bookData.lang,
            direction = bookData.direction,
            created_by = bookData.created_by)
    
    session.add(book)
    session.commit()
    session.refresh(book)
    return book

@app.patch("/books/{book_id}")
def update_book(book_id: UUID,
                bookUpdate: BookUpdate, 
                session: Session = Depends(get_session)):
    update_data = bookUpdate.model_dump(exclude_unset=True)

    book = get_book_or_404(book_id, session)

    for key, value in update_data.items():
        setattr(book, key, value)

    session.commit()
    session.refresh(book)

    return book
    
@app.delete("/books/{book_id}", status_code=204)
def delete_book(book_id: UUID,
                session: Session = Depends(get_session)):
    
    book = get_book_or_404(book_id, session)
    session.delete(book)
    session.commit()

def get_book_or_404(book_id, session):
    book = session.get(Book, book_id)
    if book is None:
        raise HTTPException(
                    status_code=404,
                    detail="Book not Found")
    return book


#===================================================
#   Book Members Endpoints:                               
#       - GET /book_members                               
#       - GET /book_members/{book_id}/{user_ud}                          
#       - POST /book_members                              
#       - PATCH /book_members/{book_id}/{user_id}                        
#       - DELETE /book_members/{book_id}/{user_id}                       
#===================================================

member_roles = ["owner", "text_editor", "annotator", "reader"]

@app.get("/book_members")
def list_book_members(session: Session = Depends(get_session)):
    statement = select(BookMember)
    book_members = session.exec(statement)
    return book_members.all()

@app.get("/book_members/{book_id}/{user_id}")
def get_book_members(book_id: UUID,
                     user_id: UUID,
                     session: Session = Depends(get_session)):
    
    book_member = get_book_member_or_404(book_id, user_id, session)
    return book_member

@app.post("/book_members")
def create_book_member(data: BookMemberCreate, 
                       session: Session = Depends(get_session)):
    
    if data.role not in member_roles:
        raise HTTPException(status_code=400, detail="Invalid role")

    book_member = BookMember(
                    book_id = data.book_id,
                    user_id = data.user_id,
                    role = data.role)
    
    session.add(book_member)
    session.commit()
    session.refresh(book_member)
    return book_member

@app.patch("/book_members/{book_id}/{user_id}")
def update_book_member(book_id: UUID,
                       user_id: UUID,
                       data: BookMemberUpdate, 
                       session: Session = Depends(get_session)):
    
    if data.role and data.role not in member_roles:
        raise HTTPException(status_code=400, detail="Invalid role")

    
    update_data = data.model_dump(exclude_unset=True)

    book_member = get_book_member_or_404(book_id, user_id, session)

    for key, value in update_data.items():
        setattr(book_member, key, value)

    session.commit()
    session.refresh(book_member)

    return book_member
    
@app.delete("/book_members/{book_id}/{user_id}", status_code=204)
def delete_book_member(book_id: UUID,
                       user_id,
                       session: Session = Depends(get_session)):
    
    book_member = get_book_member_or_404(book_id, user_id, session)
    session.delete(book_member)
    session.commit()

def get_book_member_or_404(book_id, user_id, session):
    book_member = session.get(BookMember, {'book_id': book_id, 'user_id': user_id})
    if book_member is None:
        raise HTTPException(
                    status_code=404,
                    detail="Book Member not Found")
    return book_member


#===================================================#
#   Node Types Endpoints
#       - GET /node_types
#       - GET /node_types/{node_type_id}
#       - POST /node_types
#
#===================================================#

@app.get("/node_types")
def list_node_types(session: Session = Depends(get_session)):
    statement = select(NodeType)
    node_types = session.exec(statement)
    return node_types.all()

@app.get("/node_types/{node_type_id}")
def get_node_type(node_type_id: UUID,
                  session: Session = Depends(get_session)):
    
    node_type = session.get(NodeType, node_type_id)
    if node_type is None:
        raise HTTPException(
                    status_code=404,
                    detail="Node Type not Found")
    return node_type

@app.post("/node_types")
def create_node_type(
        data: NodeTypeCreate, 
        session: Session = Depends(get_session)):
    
    node_type = NodeType(
                book_id = data.book_id,
                key = data.key,
                label = data.label,
                color = data.color,
                description = data.description)
    
    session.add(node_type)
    session.commit()
    session.refresh(node_type)
    return node_type


#===================================================#
#   Node Endpoints
#       - GET /nodes
#       - GET /nodes/{node_id}
#       - POST /nodes
#       - PATCH /nodes/{node_id}                        
#       - DELETE /nodes/{node_id}
#===================================================#


@app.get("/nodes")
def list_nodes(session: Session = Depends(get_session)):
    statement = select(Node)
    nodes = session.exec(statement)
    return nodes.all()

@app.get("/nodes/{node_id}")
def get_node(node_id: UUID,
             session: Session = Depends(get_session)):
    
    node = get_node_or_404(node_id, session)
    return node

@app.post("/nodes")
def create_node(data: NodeCreate, session: Session = Depends(get_session)):
    
    node = Node(
            book_id = data.book_id,
            node_type_id = data.node_type_id,
            parent_node_id = data.parent_node_id,
            position = data.position,
            title = data.title,
            note = data.note,
            created_by = data.created_by
        )

    session.add(node)
    session.commit()
    session.refresh(node)
    return node

@app.patch("/nodes/{node_id}")
def update_node(node_id: UUID,
                data: NodeUpdate, 
                session: Session = Depends(get_session)):
    update_data = data.model_dump(exclude_unset=True)

    node = get_node_or_404(node_id, session)

    for key, value in update_data.items():
        setattr(node, key, value)

    session.commit()
    session.refresh(node)

    return node
    
@app.delete("/nodes/{node_id}", status_code=204)
def delete_node(node_id: UUID,
                session: Session = Depends(get_session)):
    
    node = get_node_or_404(node_id, session)
    session.delete(node)
    session.commit()

def get_node_or_404(node_id, session):
    node = session.get(Node, node_id)
    if node is None:
        raise HTTPException(
                    status_code=404,
                    detail="Node not Found")
    return node

#===================================================#
#   Edge Types Endpoints
#       - GET /edge_types
#       - POST /edge_types
#===================================================#

@app.get("/edge_types")
def list_edge_types(session: Session = Depends(get_session)):
    statement = select(EdgeType)
    edge_types = session.exec(statement)
    return edge_types.all()

@app.get("/edge_types/{edge_type_id}")
def get_edge_type(edge_type_id: UUID,
                  session: Session = Depends(get_session)):
    
    edge_type = session.get(EdgeType, edge_type_id)
    if edge_type is None:
        raise HTTPException(
                    status_code=404,
                    detail="Edge Type not Found")
    return edge_type

@app.post("/edge_types")
def create_edge_type(
        data: EdgeTypeCreate, 
        session: Session = Depends(get_session)):
    
    edge_type = EdgeType(
                    book_id = data.book_id,
                    key = data.key,
                    label = data.label,
                    is_directed = data.is_directed,
                    source_type_id = data.source_type_id,
                    target_type_id = data.target_type_id)
    
    session.add(edge_type)
    session.commit()
    session.refresh(edge_type)
    return edge_type


#===================================================#
#   Edge Endpoints
#       - GET /edges
#       - GET /edges/{edge_id}
#       - POST /edges
#       - PATCH /edges/{edge_id}                        
#       - DELETE /edges/{edge_id}
#===================================================#


@app.get("/edges")
def list_edges(session: Session = Depends(get_session)):
    statement = select(Edge)
    nodes = session.exec(statement)
    return nodes.all()

@app.get("/edges/{edge_id}")
def get_edge(edge_id: UUID,
             session: Session = Depends(get_session)):
    
    edge = get_edge_or_404(edge_id, session)
    return edge

@app.post("/edges")
def create_edge(data: EdgeCreate, 
                session: Session = Depends(get_session)):
    
    if data.source_node_id == data.target_node_id:
        raise HTTPException(status_code=400, detail="An edge cannot connect a node to itself")
    
    edge = Edge(
            book_id = data.book_id,
            edge_type_id = data.edge_type_id,
            source_node_id = data.source_node_id,
            target_node_id = data.target_node_id,
            note = data.note,
            version = data.version,
            created_by = data.created_by)

    session.add(edge)
    session.commit()
    session.refresh(edge)
    return edge

@app.patch("/edges/{edge_id}")
def update_edge(edge_id: UUID,
                data: EdgeUpdate, 
                session: Session = Depends(get_session)):
    update_data = data.model_dump(exclude_unset=True)

    edge = get_edge_or_404(edge_id, session)

    for key, value in update_data.items():
        setattr(edge, key, value)

    session.commit()
    session.refresh(edge)

    return edge
    
@app.delete("/edges/{edge_id}", status_code=204)
def delete_edge(edge_id: UUID,
                session: Session = Depends(get_session)):
    
    edge = get_edge_or_404(edge_id, session)
    session.delete(edge)
    session.commit()

def get_edge_or_404(edge_id, session):
    edge = session.get(Edge, edge_id)
    if edge is None:
        raise HTTPException(
                    status_code=404,
                    detail="Edge not Found")
    return edge


#===================================================#
#   Section Endpoints
#       - GET /sections
#       - GET /sections/{section_id}
#       - POST /sections
#       - PATCH /sections/{section_id}                        
#       - DELETE /sections/{section_id}
#===================================================#

@app.get("/sections")
def list_sections(session: Session = Depends(get_session)):
    statement = select(Section)
    sections = session.exec(statement)
    return sections.all()

@app.get("/sections/{section_id}")
def get_section(section_id: UUID,
                session: Session = Depends(get_session)):
    
    section = get_section_or_404(section_id, session)
    return section

@app.post("/sections")
def create_section(data: SectionCreate, 
                    session: Session = Depends(get_session)):
    
    section = Section(
                book_id = data.book_id,
                parent_section_id = data.parent_section_id,
                position = data.position,
                title = data.title,
                yjs_room = data.yjs_room)

    session.add(section)
    session.commit()
    session.refresh(section)
    return section

@app.patch("/sections/{section_id}")
def update_section(section_id: UUID,
                   data: SectionUpdate, 
                   session: Session = Depends(get_session)):
    update_data = data.model_dump(exclude_unset=True)

    section = get_section_or_404(section_id, session)

    for key, value in update_data.items():
        setattr(section, key, value)

    session.commit()
    session.refresh(section)

    return section
    
@app.delete("/sections/{section_id}", status_code=204)
def delete_section(section_id: UUID,
                   session: Session = Depends(get_session)):
    
    section = get_section_or_404(section_id, session)
    session.delete(section)
    session.commit()

def get_section_or_404(section_id, session):
    section = session.get(Section, section_id)
    if section is None:
        raise HTTPException(
                    status_code=404,
                    detail="Section not Found")
    return section

#===================================================#
#   Segments Endpoints
#       - GET /segments
#       - GET /segments/{segment_id}
#       - POST /segments
#       - PATCH /segments/{segment_id}                        
#       - DELETE /segments/{segment_id}
#===================================================#

@app.get("/segments")
def list_segments(session: Session = Depends(get_session)):
    statement = select(Segment)
    segments = session.exec(statement)
    return segments.all()

@app.get("/segments/{segment_id}")
def get_segment(segment_id: UUID,
                session: Session = Depends(get_session)):
    
    segment = get_segment_or_404(segment_id, session)
    return segment

@app.post("/segments")
def create_segment(data: SegmentCreate, 
                    session: Session = Depends(get_session)):
    
    segment = Segment(
                section_id = data.section_id,
                position = data.position,
                block_type = data.block_type,
                plain_text = data.plain_text,
                search_text = data.seatch_text)

    session.add(segment)
    session.commit()
    session.refresh(segment)
    return segment

@app.patch("/segments/{segment_id}")
def update_segment(segment_id: UUID,
                   data: SegmentUpdate, 
                   session: Session = Depends(get_session)):
    update_data = data.model_dump(exclude_unset=True)

    segment = get_segment_or_404(segment_id, session)

    for key, value in update_data.items():
        setattr(segment, key, value)

    session.commit()
    session.refresh(segment)

    return segment
    
@app.delete("/segments/{segment_id}", status_code=204)
def delete_segment(segment_id: UUID,
                   session: Session = Depends(get_session)):
    
    segment = get_segment_or_404(segment_id, session)
    session.delete(segment)
    session.commit()

def get_segment_or_404(segment_id, session):
    segment = session.get(Segment, segment_id)
    if segment is None:
        raise HTTPException(
                    status_code=404,
                    detail="Segment not Found")
    return segment

#===================================================#
#   Node Segment Endpoints
#       - GET /node_segments
#       - GET /nodes/{node_id}/segments
#       - GET /nodes/{node_id}/segments/{segment_id}
#       - POST /node_segments
#       - PATCH /nodes/{node_id}/segments/{segment_id}                     
#       - DELETE /nodes/{node_id}/segments/{segment_id}
#===================================================#

@app.get("/node_segments")
def list_all_node_segments(session: Session = Depends(get_session)):
    statement = select(NodeSegment)
    node_segment = session.exec(statement)
    return node_segment.all()

# List all the segments for node with id 'node_id'
@app.get("/nodes/{node_id}/segments")
def list_node_segments(node_id: UUID,
                       session: Session = Depends(get_session)):
    
    statement = select(NodeSegment).where(NodeSegment.node_id == node_id)
    segments = session.exec
    return segments.all()

@app.get("/nodes/{node_id}/segments/{segment_id}")
def get_node_segment(node_id: UUID,
                     segment_id: UUID,
                     session: Session = Depends(get_session)):
    
    segment = get_node_segment_or_404(node_id, segment_id, session)
    return segment

@app.post("/node_segments")
def create_node_segment(data: NodeSegmentCreate, 
                        session: Session = Depends(get_session)):
    
    node_segment = NodeSegment(
                        node_id = data.node_id,
                        segment_id = data.segment_id,
                        position = data.position
                    )

    session.add(node_segment)
    session.commit()
    session.refresh(node_segment)
    return node_segment

@app.patch("/nodes/{node_id}/segments/{segment_id}")
def update_segment(node_id: UUID,
                   segment_id: UUID,
                   data: SegmentUpdate, 
                   session: Session = Depends(get_session)):
    
    update_data = data.model_dump(exclude_unset=True)

    node_segment = get_node_segment_or_404(node_id, segment_id, session)

    for key, value in update_data.items():
        setattr(node_segment, key, value)

    session.commit()
    session.refresh(node_segment)

    return node_segment
    
@app.delete("/nodes/{node_id}/segments/{segment_id}", status_code=204)
def delete_segment(node_id: UUID,
                   segment_id: UUID,
                   session: Session = Depends(get_session)):
    
    node_segment = get_node_segment_or_404(node_id, segment_id, session)
    session.delete(node_segment)
    session.commit()

def get_node_segment_or_404(node_id, segment_id, session):
    node_segment = session.get(NodeSegment, {'node_id': node_id, 'segment_id': segment_id})
    if node_segment is None:
        raise HTTPException(
                    status_code=404,
                    detail="Node Segment not Found")
    return node_segment
