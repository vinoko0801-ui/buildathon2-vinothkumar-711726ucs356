
from flask import Flask

app = Flask(__name__)


@app.route("/")
def home():
    return "<h1>Home</h1><a href='/square/7'>Square of 7</a>"


@app.route("/square/<int:n>")
def square(n):
    return f"<h1>{n} × {n} = {n * n}</h1><a href='/'>Home</a>"


@app.route("/cube/<int:n>")
def cube(n):
    return f"<h1>{n} × {n} × {n} = {n * n * n}</h1><a href='/'>Home</a>"


if __name__ == "__main__":
    app.run(debug=True, port=8000)