from flask import Flask, request
from flask_restful import Resource, Api
from flask_sqlalchemy import SQLAlchemy

app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///books.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)
api = Api(app)

# --------------------
# Model
# --------------------
class Book(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    author = db.Column(db.String(100), nullable=False)
    year = db.Column(db.Integer, nullable=False)

    def to_dict(self):
        return {"id": self.id, "title": self.title, "author": self.author, "year": self.year}


# --------------------
# Init DB + Sample Data
# --------------------
def create_db_with_samples():
    db.create_all()
    if Book.query.first() is None:
        samples = [
            Book(title="The Alchemist", author="Paulo Coelho", year=1988),
            Book(title="Wings of Fire", author="A. P. J. Abdul Kalam", year=1999),
            Book(title="The Guide", author="R. K. Narayan", year=1958),
        ]
        db.session.bulk_save_objects(samples)
        db.session.commit()


# --------------------
# Resources
# --------------------
class BookListResource(Resource):
    def get(self):
        # filter by author
        author = request.args.get("author")
        query = Book.query
        if author:
            query = query.filter(Book.author.ilike(f"%{author}%"))

        books = query.all()
        return {"status": 200, "data": [b.to_dict() for b in books]}, 200

    def post(self):
        data = request.get_json()
        if not data or not data.get("title") or not data.get("author") or not data.get("year"):
            return {"status": 400, "message": "Fields 'title', 'author', 'year' are required"}, 400

        try:
            year = int(data["year"])
        except ValueError:
            return {"status": 400, "message": "Year must be an integer"}, 400

        new_book = Book(title=data["title"], author=data["author"], year=year)
        db.session.add(new_book)
        db.session.commit()
        return {"status": 201, "message": "Book created", "data": new_book.to_dict()}, 201


class BookResource(Resource):
    def get(self, id):
        book = Book.query.get(id)
        if not book:
            return {"status": 404, "message": "Book not found"}, 404
        return {"status": 200, "data": book.to_dict()}, 200

    def put(self, id):
        book = Book.query.get(id)
        if not book:
            return {"status": 404, "message": "Book not found"}, 404

        data = request.get_json()
        if "title" in data:
            book.title = data["title"]
        if "author" in data:
            book.author = data["author"]
        if "year" in data:
            try:
                book.year = int(data["year"])
            except ValueError:
                return {"status": 400, "message": "Year must be an integer"}, 400

        db.session.commit()
        return {"status": 200, "message": "Book updated", "data": book.to_dict()}, 200

    def delete(self, id):
        book = Book.query.get(id)
        if not book:
            return {"status": 404, "message": "Book not found"}, 404
        db.session.delete(book)
        db.session.commit()
        return {"status": 200, "message": "Book deleted"}, 200


# --------------------
# Home Route
# --------------------
@app.route("/")
def home():
    return {
        "status": 200,
        "message": "Welcome to Book Collection API 📚",
        "endpoints": {
            "GET /books": "List all books",
            "GET /books?author=xyz": "Filter books by author",
            "POST /books": "Create new book",
            "GET /books/<id>": "Fetch single book",
            "PUT /books/<id>": "Update book",
            "DELETE /books/<id>": "Delete book"
        }
    }


# Register resources
api.add_resource(BookListResource, "/books")
api.add_resource(BookResource, "/books/<int:id>")


if __name__ == "__main__":
    with app.app_context():
        create_db_with_samples()
    app.run(debug=True)
