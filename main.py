from fastapi import FastAPI

app = FastAPI()


@app.get("/greeting/{name}")
def greeting(name: str):
    return f"Hello There {name}!" 

@app.get("/test_book")
def test_book():
    return {
        "name": "Usul al-Shaashi", 
        "author": "Imam al-Shaashi", 
        "available": True }
