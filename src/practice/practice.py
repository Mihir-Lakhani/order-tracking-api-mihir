from fastapi import FastAPI

app = FastAPI()


@app.get("/")
def greet():
    return "Hello"


products = [
    {
        "id": 1,
        "name": "Laptop",
        "description": "Laptop with 16GB RAM and 512GB SSD",
        "price": 55000.0,
        "quantity": 10,
        "category": "Electronics",
    },
    {
        "id": 2,
        "name": "Headphones",
        "description": "Wireless headphones with noise cancellation",
        "price": 2500.0,
        "quantity": 25,
        "category": "Electronics",
    },
    {
        "id": 3,
        "name": "Notebook",
        "description": "A4 notebook with 200 pages",
        "price": 120.0,
        "quantity": 100,
        "category": "Stationery",
    },
    {
        "id": 4,
        "name": "Water Bottle",
        "description": "One-litre stainless steel bottle",
        "price": 650.0,
        "quantity": 40,
        "category": "Kitchen",
    },
]


@app.get("/products")
def get_all_products():
    return products


@app.get("/products/{id}")
def get_all_products(id: int):
    return next(
        (product for product in products if product["id"] == id),
        f"Product Not Fouund with id {id}",
    )
