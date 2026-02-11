import string
import random
from django.apps import apps
from django.db import connection


def generate_random_id(length=12):
    """Generate a random string ID of specified length"""
    return ''.join(random.choices(string.ascii_letters + string.digits, k=length))


def generate_unique_id_for_model(model_class, field_name='id', length=12):
    """Generate a unique ID for a specific model, safe for migrations"""
    # Check if the table exists before querying
    if model_class._meta.db_table not in connection.introspection.table_names():
        return generate_random_id(length)

    while True:
        new_id = generate_random_id(length)
        if not model_class.objects.filter(**{field_name: new_id}).exists():
            return new_id

def generate_unique_user_id():
    User = apps.get_model('user', 'User')
    return generate_unique_id_for_model(User)

def generate_unique_user_address_id():
    UserAddress = apps.get_model('user', 'UserAddress')
    return generate_unique_id_for_model(UserAddress)

# def generate_unique_category_id():
#     Category = apps.get_model('products', 'Category')
#     return generate_unique_id_for_model(Category)

def generate_unique_product_id():
    Product = apps.get_model('products', 'Product')
    return generate_unique_id_for_model(Product)

def generate_unique_product_review_id():
    ProductReview = apps.get_model('products', 'ProductReview')
    return generate_unique_id_for_model(ProductReview)

def generate_unique_product_variant_id():
    ProductVariant = apps.get_model('products', 'ProductVariant')
    return generate_unique_id_for_model(ProductVariant)

def generate_unique_product_image_id():
    ProductImage = apps.get_model('products', 'ProductImage')
    return generate_unique_id_for_model(ProductImage)

def generate_unique_cart_id():
    Cart = apps.get_model('orders', 'Cart')
    return generate_unique_id_for_model(Cart)

def generate_unique_cart_item_id():
    CartItem = apps.get_model('orders', 'CartItem')
    return generate_unique_id_for_model(CartItem)

def generate_unique_order_id():
    Order = apps.get_model('orders', 'Order')
    return generate_unique_id_for_model(Order, length=18)

def generate_unique_shipment_id():
    Shipment = apps.get_model('orders', 'Shipment')
    return generate_unique_id_for_model(Shipment)

def generate_unique_scoring_id():
    Scoring = apps.get_model('essentials', 'Recommendation')
    return generate_unique_id_for_model(Scoring)

def generate_unique_favorite_id():
    Favorite = apps.get_model('products', 'Favorite')
    return generate_unique_id_for_model(Favorite)

def generate_unique_coupon_id():
    Coupon = apps.get_model('core', 'Coupon')
    return generate_unique_id_for_model(Coupon)

def generate_unique_pet_profile_id():
    PetProfile = apps.get_model('core', 'PetProfile')
    return generate_unique_id_for_model(PetProfile)