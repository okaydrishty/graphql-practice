from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from typing import List,   Optional
from sqlmodel import SQLModel, Field, create_engine, Relationship, Session, select
from sqlmodel import Session as session

DATABASE_URL="sqlite:///./test.db"
engine = create_engine(DATABASE_URL)

class Post(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    title: str
    content: str
    author_id: int= Field(foreign_key="user.id")
    author:"user"= Relationship(back_populates="posts")

class User(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    name: str
    email: str
    posts: List[Post] = Relationship(back_populates="author")
 
 
import strawberry
from strawberry.fastapi import GraphQLRouter

SQLModel.metadata.create_all(engine)

@strawberry.type
class PostType:
    id: int
    title: str
    content: str
    author_id: int

@strawberry.type
class UserType:
    id: int
    name: str
    email: str
    posts: List[PostType]


#two types of query resolvers- mutation(post or put) and query (get
# query resolver for getting all users
# mutation resolver for creating a new user) 

@strawberry.type
class Query:
    @strawberry.field
    def users(self,id:int) ->UserType:
        with session(engine) as session:
            users = session.get(User, id)
            if not users:
                raise HTTPException(status_code=404, detail="User not found")
            return UserType(ID=users.id, name=users.name, email=users.email, posts=[PostType(id=post.id, title=post.title, content=post.content, author_id=post.author_id) for post in users.posts])
    @strawberry.field
    def get_post(self, id: int) -> PostType:
        with session(engine) as session:
            post = session.get(Post, id)
            if not post:
                raise HTTPException(status_code=404, detail="Post not found")
            return PostType(id=post.id, title=post.title, content=post.content, author_id=post.author_id)
        

@strawberry.type
class Mutation:
    @strawberry.mutation
    def create_user(self, name: str, email: str) -> UserType:
        with session(engine) as session:
            user = User(name=name, email=email)
            session.add(user)
            session.commit()
            session.refresh(user)
            return UserType(id=user.id, name=user.name, email=user.email, posts=[])
    @strawberry.mutation
    def create_post(self, title: str, content: str, author_id: int) -> PostType:
        with session(engine) as session:
            post = Post(title=title, content=content, author_id=author_id)
            session.add(post)
            session.commit()
            session.refresh(post)
            return PostType(id=post.id, title=post.title, content=post.content, author_id=post.author_id)
        



schema = strawberry.Schema(query=Query, mutation=Mutation)
graphql_app = GraphQLRouter(schema)
app = FastAPI()
app.include_router(graphql_app, prefix="/graphql")