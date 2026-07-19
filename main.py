from fastapi import FastAPI,Depends
from sqlalchemy import Column,String,Integer,create_engine,ForeignKey,DECIMAL,DateTime
from pydantic import BaseModel
from sqlalchemy.orm import sessionmaker,declarative_base
from jose import jwt,JWTError
from datetime import datetime,timedelta
from fastapi.security import OAuth2PasswordBearer,OAuth2PasswordRequestForm
from passlib.context import CryptContext
from fastapi import HTTPException

app=FastAPI()


DATABASE_URL = (
    "mssql+pyodbc://localhost/ecommerce_db"
    "?driver=ODBC+Driver+17+for+SQL+Server"
    "&trusted_connection=yes"
)

engine=create_engine(DATABASE_URL)
SessionLocal=sessionmaker(bind=engine)
Base=declarative_base()

class Users(Base):
    __tablename__="users"
    Id=Column(Integer,primary_key=True,index=True)
    Username=Column(String(100),nullable=False)
    Email=Column(String(100),unique=True,nullable=False)
    Password=Column(String(225),nullable=False)
    Phone=Column(String(15),nullable=True)
    Address=Column(String(300),nullable=True)
    Created_at=Column(DateTime)

    def __repr__(self):
        return f"{self.Id} {self.Username} {self.Email} {self.Password} {self.Phone} {self.Address} {self.Created_at}"

class Categories(Base):
    __tablename__="categories"
    Id=Column(Integer,primary_key=True,index=True)
    Name=Column(String(100),unique=True,nullable=False)
    Description=Column(String(225),nullable=True)
    Created_at=Column(DateTime)

    def __repr__(self):
        return f"{self.Id} {self.Name} {self.Description} {self.Created_at}"

class Products(Base):
    __tablename__="products"
    Id=Column(Integer,primary_key=True,index=True)
    Name=Column(String(100),nullable=False)
    Description=Column(String(225),nullable=True)
    Price=Column(DECIMAL(10,2),nullable=False)
    Stock=Column(Integer,nullable=False)
    Image_url=Column(String(300),nullable=True)
    Category_id=Column(Integer,ForeignKey("categories.Id"))
    Created_at=Column(DateTime)
    def __repr__(self):
        return f"{self.Id} {self.Name} {self.Description} {self.Price} {self.Stock} {self.Image_url} {self.Category_id} {self.Created_at}"

class Cart(Base):
    __tablename__="cart"
    Id=Column(Integer,index=True,primary_key=True)
    User_id=Column(Integer,ForeignKey("users.Id"))
    Product_id=Column(Integer,ForeignKey("products.Id"))
    Quantity=Column(Integer,nullable=False)
    Created_at=Column(DateTime)
    def __repr__(self):
        return f"{self.Id} {self.User_id} {self.Product_id} {self.Quantity} {self.Created_at}"

class Orders(Base):
    __tablename__="orders"
    Id=Column(Integer,primary_key=True,index=True)
    User_id=Column(Integer,ForeignKey("users.Id"))
    Total_amount=Column(DECIMAL(10,2),nullable=False)
    Status=Column(String(50),nullable=False)
    Created_at=Column(DateTime)
    def __repr__(self):
        return f"{self.Id} {self.User_id} {self.Total_amount} {self.Status} {self.Created_at}"

class OrderItems(Base):
    __tablename__="order_items"
    Id=Column(Integer,primary_key=True,index=True)
    Order_id=Column(Integer,ForeignKey("orders.Id"))
    Product_id=Column(Integer,ForeignKey("products.Id"))
    Quantity=Column(Integer,nullable=False)
    Price=Column(DECIMAL(10,2),nullable=False)
    def __repr__(self):
        return f"{self.Id} {self.Order_id} {self.Product_id} {self.Quantity} {self.Price}"
Base.metadata.create_all(bind=engine)

class UserCreate(BaseModel):
    Username:str
    Email:str
    Password:str
    Phone:str
    Address:str

class CategoryCreate(BaseModel):
    Name:str
    Description:str

class ProductsCreate(BaseModel):
    Name:str
    Description:str
    Price:float
    Stock:int
    Image_url:str
    Category_id:int

class CartCreate(BaseModel):
    Product_id:int
    Quantity:int

class OrdersCreate(BaseModel):
    User_id:int
    Total_amount:float
    Status:str

class OrdersitemsCreated(BaseModel):
    Order_id:int
    Product_id:int
    Quantity:int
    Price:float

SECRET_KEY="Teja@123098"
ALGORITHM="HS256"
TOKEN_EXPIRE_MINUTES=50

context=CryptContext(
    schemes=["bcrypt"],
    deprecated="auto"
)

def hash_password(password:str):
    return context.hash(password)

def verify_password(plain_password:str,hash_password:str):
    return context.verify(
        plain_password,
        hash_password
    )
def create_access_token(data:dict):
    to_encode=data.copy()

    expire=datetime.utcnow()+timedelta(
        minutes=TOKEN_EXPIRE_MINUTES
    )
    to_encode.update(
        {"exp":expire}
    )

    token=jwt.encode(
        to_encode,
        SECRET_KEY,
        algorithm=ALGORITHM
    )
    return token
def verify_token(token:str):
    print("Token:",token)
    try:
        payload=jwt.decode(
            token,
            SECRET_KEY,
            algorithms=[ALGORITHM]
        )
        username=payload.get("sub")
        return username
    except JWTError:
        raise HTTPException(
            status_code=401,
            detail="Invalid Token"
        )

OAuth2_scheme=OAuth2PasswordBearer(
    tokenUrl="login"
)
def get_current_user(
    token:str=Depends(OAuth2_scheme)
):
    username=verify_token(token)
    if username is None:
        raise HTTPException(
            status_code=401,
            detail="Invalid token"
        )
    return username
@app.get("/",tags=["Home"])
def hame():
    return{
        "msg":"e-commerce"
    }

@app.post("/login",tags=["Authentication"])
def login(form_data:OAuth2PasswordRequestForm=Depends()):
    session=SessionLocal()
    try:
        user=session.query(Users).filter(
            Users.Username==form_data.username
        ).first()
        if not user:
            raise HTTPException(
                status_code=404,
                detail="User Not Found"
            )
        if not verify_password(
            form_data.password,
            user.Password
        ):
            raise HTTPException(
                status_code=401,
                detail="Invalid Password"
            )
        token=create_access_token(
            {"sub":user.Username}
        )
        return{
            "msg":"login sucessfully",
            "access_token":token,
            "token_type":"bearer"
        }
    finally:
        session.close()

@app.post("/register",tags=["Authentication"])
def register(username:str,password:str,email:str,phone:str,address:str):
    session=SessionLocal()
    try:
        user=session.query(Users).filter(
            Users.Username==username
        ).first()
        if user:
            raise HTTPException(
                status_code=409,
                detail="User alredy existed"
            )
        hashed=hash_password(password)
        print("Original Password:",password)
        print("Hashed Password:",hashed)
        data=Users(
            Username=username,
            Password=hashed,
            Email=email,
            Phone=phone,
            Address=address
        )
        session.add(data)
        session.commit()
        return{
            "msg":"Register Successfully"
        }
    finally:
        session.close()

@app.get("/hash_old_passwords",tags=["Authentication"])
def hash_old_passwords():
    session=SessionLocal()
    try:
        users=session.query(Users).all()
        for user in users:
            if not user.Password.startswith("$2"):
                user.Password=hash_password(user.Password)
        session.commit()
        return{
            "msg":"All old passwords hashed successfully"
        }
    finally:
        session.close()
@app.get("/",tags=["Home"])
def hame():
    return{
        "msg":"e-commerce"
    }

@app.post("/login",tags=["Authentication"])
def login(form_data:OAuth2PasswordRequestForm=Depends()):
    session=SessionLocal()
    try:
        user=session.query(Users).filter(
            Users.Username==form_data.username
        ).first()
        if not user:
            raise HTTPException(
                status_code=404,
                detail="User Not Found"
            )
        if not verify_password(
            form_data.password,
            user.Password
        ):
            raise HTTPException(
                status_code=401,
                detail="Invalid Password"
            )
        token=create_access_token(
            {"sub":user.Username}
        )
        return{
            "msg":"login sucessfully",
            "access_token":token,
            "token_type":"bearer"
        }
    finally:
        session.close()

@app.post("/register",tags=["Authentication"])
def register(username:str,password:str,email:str,phone:str,address:str):
    session=SessionLocal()
    try:
        user=session.query(Users).filter(
            Users.Username==username
        ).first()
        if user:
            raise HTTPException(
                status_code=409,
                detail="User alredy existed"
            )
        hashed=hash_password(password)
        print("Original Password:",password)
        print("Hashed Password:",hashed)
        data=Users(
            Username=username,
            Password=hashed,
            Email=email,
            Phone=phone,
            Address=address
        )
        session.add(data)
        session.commit()
        return{
            "msg":"Register Successfully"
        }
    finally:
        session.close()

@app.get("/hash_old_passwords",tags=["Authentication"])
def hash_old_passwords():
    session=SessionLocal()
    try:
        users=session.query(Users).all()
        for user in users:
            if not user.Password.startswith("$2"):
                user.Password=hash_password(user.Password)
        session.commit()
        return{
            "msg":"All old passwords hashed successfully"
        }
    finally:
        session.close()

@app.post("/add_category",tags=["Categories"])
def add_category(category:CategoryCreate):
    session=SessionLocal()
    add_category=Categories(
        Name=category.Name,
        Description=category.Description
    )
    session.add(add_category)
    session.commit()
    session.refresh(add_category)
    session.close()
    return{
        "category":add_category,
        "msg":"Category Added Successfully"
    }

@app.get("/all_categories",tags=["Categories"])
def all_categories():
    session=SessionLocal()
    all_categories=session.query(Categories).all()
    session.close()
    return{
        "All_categories":all_categories
    }

@app.get("/category/{id}",tags=["Categories"])
def id(id:int):
    session=SessionLocal()
    category=session.query(Categories).filter(
        Categories.Id==id
    ).first()
    session.close()
    return{
        "ID":category
    }

@app.put("/update_category/{id}",tags=["Categories"])
def update_category(id:int,category:CategoryCreate):
    session=SessionLocal()
    update_category=session.query(Categories).filter(
        Categories.Id==id
    ).first()
    update_category.Name=category.Name
    update_category.Description=category.Description
    session.commit()
    session.refresh(update_category)
    session.close()
    return{
        "Update_Category":update_category,
        "msg":"Update Successfully"
    }

@app.delete("/delete_category/{id}",tags=["Categories"])
def delete_category(id:int):
    session=SessionLocal()
    delete_category=session.query(Categories).filter(
        Categories.Id==id
    ).first()
    session.delete(delete_category)
    session.commit()
    session.close()
    return{
        "Delete_Category":delete_category,
        "msg":"Delete Category Successfully"
    }
@app.post("/add_product",tags=["Products"])
def add_product(product:ProductsCreate):
    session=SessionLocal()
    add_product=Products(
        Name=product.Name,
        Description=product.Description,
        Price=product.Price,
        Stock=product.Stock,
        Image_url=product.Image_url,
        Category_id=product.Category_id
    )
    session.add(add_product)
    session.commit()
    session.refresh(add_product)
    session.close()
    return{
        "Add_Product":add_product,
        "msg":"Product Added Sucessfully"
    }

@app.get("/all_products",tags=["Products"])
def all_products():
    session=SessionLocal()
    all_products=session.query(Products).all()
    session.close()
    return{
        "All_Products":all_products,
        "msg":"All Products"
    }

@app.get("/product/{id}",tags=["Products"])
def product_id(id:int):
    session=SessionLocal()
    product_id=session.query(Products).filter(
        Products.Id==id
    ).first()
    session.close()
    return{
        "Product_Id":product_id,
        "msg":"Product"
    }

@app.put("/update_product/{id}",tags=["Products"])
def update_product(id:int,product:ProductsCreate):
    session=SessionLocal()
    update_product=session.query(Products).filter(
        Products.Id==id
    ).first()
    update_product.Name=product.Name
    update_product.Description=product.Description
    update_product.Price=product.Price
    update_product.Stock=product.Stock
    update_product.Image_url=product.Image_url
    update_product.Category_id=product.Category_id
    session.commit()
    session.refresh(update_product)
    session.close()
    return{
        "Update_Product":"Update Product Sucessfully"
    }

@app.delete("/delete_product/{id}",tags=["Products"])
def delete_product(id:int):
    session=SessionLocal()
    delete_product=session.query(Products).filter(
        Products.Id==id
    ).first()
    session.delete(delete_product)
    session.commit()
    session.close()
    return{
        "Delete_Product":delete_product,
        "msg":"Delete Product Sucessfully"
    }

@app.post("/add_cart",tags=["Cart"])
def add_cart(cart:CartCreate):
    session=SessionLocal()
    add_cart=Cart(
        Product_id=cart.Product_id,
        Quantity=cart.Quantity
    )
    session.add(add_cart)
    session.commit()
    session.refresh(add_cart)
    session.close()
    return{
        "Add_Cart":add_cart,
        "msg":"Cart Added Sucessfully"
    }

@app.get("/all_cart",tags=["Cart"])
def all_cart():
    session=SessionLocal()
    all_cart=session.query(Cart).all()
    session.close()
    return{
        "All_Cart":all_cart,
        "msg":"All Cart"
    }

@app.get("/cart/{id}",tags=["Cart"])
def cart(id:int):
    session=SessionLocal()
    cart=session.query(Cart).filter(
        Cart.Id==id
    ).first()
    session.close()
    return cart

@app.put("/update_cart/{id}",tags=["Cart"])
def update_cart(id:int,cart:CartCreate):
    session=SessionLocal()
    update_cart=session.query(Cart).filter(
        Cart.Id==id
    ).first()
    update_cart.Product_id=cart.Product_id
    update_cart.Quantity=cart.Quantity
    session.commit()
    session.refresh(update_cart)
    session.close()
    return{
        "Update_Cart":update_cart,
        "msg":"Update Cart Sucessfully"
    }

@app.delete("/delete_cart/{id}",tags=["Cart"])
def delete_cart(id:int):
    session=SessionLocal()
    delete_cart=session.query(Cart).filter(
        Cart.Id==id
    ).first()
    session.delete(delete_cart)
    session.commit()
    session.close()
    return{
        "Delete_Cart":delete_cart,
        "msg":"Delete Cart Sucessfully"
    }

@app.get("/product",tags=["Protected"])
def product(current_user=Depends(get_current_user)):
    return{
        "current_user":current_user
    }

@app.post("/add_order",tags=["Orders"])
def add_order(order:OrdersCreate):
    session=SessionLocal()
    add_order=Orders(
        User_id=order.User_id,
        Total_amount=order.Total_amount,
        Status=order.Status
    )
    session.add(add_order)
    session.commit()
    session.refresh(add_order)
    session.close()
    return{
        "Add_Order":add_order,
        "msg":"Order Created Sucessfully"
    }

@app.get("/all_orders",tags=["Orders"])
def all_orders():
    session=SessionLocal()
    all_orders=session.query(Orders).all()
    session.close()
    return all_orders

@app.get("/order/{id}",tags=["Orders"])
def order(id:int):
    session=SessionLocal()
    order=session.query(Orders).filter(
        Orders.Id==id
    ).first()
    session.close()
    return order

@app.put("/update_order/{id}",tags=["Orders"])
def update_order(id:int,order:OrdersCreate):
    session=SessionLocal()
    update_order=session.query(Orders).filter(
        Orders.Id==id
    ).first()
    update_order.User_id=order.User_id
    update_order.Total_amount=order.Total_amount
    update_order.Status=order.Status
    session.commit()
    session.refresh(update_order)
    session.close()
    return{
        "Update_Order":update_order,
        "msg":"Update Order Sucessfully"
    }

@app.delete("/delete_order/{id}",tags=["Orders"])
def delete_order(id:int):
    session=SessionLocal()
    delete_order=session.query(Orders).filter(
        Orders.Id==id
    ).first()
    session.delete(delete_order)
    session.commit()
    session.close()
    return{
        "Delete_Order":delete_order,
        "msg":"Delete Order Sucessfully"
    }

@app.post("/add_order_item",tags=["Order Items"])
def add_order_item(item:OrdersitemsCreated):
    session=SessionLocal()
    add_order_item=OrderItems(
        Order_id=item.Order_id,
        Product_id=item.Product_id,
        Quantity=item.Quantity,
        Price=item.Price
    )
    session.add(add_order_item)
    session.commit()
    session.refresh(add_order_item)
    session.close()
    return{
        "Add_Order_Item":add_order_item,
        "msg":"Added Sucessfully"
    }

@app.get("/all_order_items",tags=["Order Items"])
def all_order_items():
    session=SessionLocal()
    all_order_items=session.query(OrderItems).all()
    session.close()
    return all_order_items

@app.get("/order_item/{id}",tags=["Order Items"])
def order_item(id:int):
    session=SessionLocal()
    order_item=session.query(OrderItems).filter(
        OrderItems.Id==id
    ).first()
    session.close()
    return order_item

@app.put("/update_order_item/{id}",tags=["Order Items"])
def update_order_item(id:int,items:OrdersitemsCreated):
    session=SessionLocal()
    update_order_item=session.query(OrderItems).filter(
        OrderItems.Id==id
    ).first()
    update_order_item.Order_id=items.Order_id
    update_order_item.Product_id=items.Product_id
    update_order_item.Quantity=items.Quantity
    update_order_item.Price=items.Price
    session.commit()
    session.refresh(update_order_item)
    session.close()
    return{
        "Update_Order_Item":update_order_item,
        "msg":"Updated Sucessfully"
    }

@app.delete("/delete_order_item/{id}",tags=["Order Items"])
def delete_order_item(id:int):
    session=SessionLocal()
    delete_order_item=session.query(OrderItems).filter(
        OrderItems.Id==id
    ).first()
    session.delete(delete_order_item)
    session.commit()
    session.close()
    return{
        "Delete_Order_Item":delete_order_item,
        "msg":"Deleted Sucessfully"
    }