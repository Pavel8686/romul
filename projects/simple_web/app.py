"""
Веб-приложение на Flask
"""

from flask import Flask

app = Flask(__name__)


@app.route("/")
def index():
    return "Hello from simple_web!"


if __name__ == "__main__":
    app.run(debug=True)
