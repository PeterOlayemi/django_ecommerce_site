from django.core.management.base import BaseCommand
from django.core.files import File
from faker import Faker
from io import BytesIO
import requests
import random

from shop.models import Product, Category

class Command(BaseCommand):
    help = "Seed database with categories and products using real images"

    def handle(self, *args, **kwargs):
        fake = Faker()

        # -----------------------
        # 1️⃣ CREATE MANY CATEGORIES
        # -----------------------
        category_names = [
            "Electronics", "Fashion", "Home Appliances", "Beauty",
            "Sports", "Groceries", "Toys", "Books",
            "Computers", "Smartphones", "Furniture", "Kitchen",
            "Accessories", "Cameras", "Gaming", "Health"
        ]

        categories = []
        for name in category_names:
            cat, created = Category.objects.get_or_create(name=name)
            categories.append(cat)

        self.stdout.write(self.style.SUCCESS(f"Created {len(categories)} categories"))

        # -----------------------
        # 2️⃣ CREATE PRODUCTS
        # -----------------------
        NUM_PRODUCTS = 200  # Change this to 1000+ if needed

        for _ in range(NUM_PRODUCTS):
            name = fake.sentence(nb_words=3)

            product = Product.objects.create(
                name=name,
                description=fake.paragraph(nb_sentences=4),
                price=round(random.uniform(2000, 150000), 2),
                stock=random.randint(10, 200),
                is_available=True,
            )

            # 2 to 4 random categories
            product.category.set(random.sample(categories, random.randint(1, 3)))

            # -----------------------
            # 3️⃣ FETCH REAL PRODUCT IMAGE
            # -----------------------
            # Using Unsplash (always accessible)
            image_url = f"https://source.unsplash.com/600x600/?product,shop,item,{random.choice(category_names)}"

            try:
                response = requests.get(image_url)
                if response.status_code == 200:
                    img_data = response.content
                    product.image.save(
                        f"{product.slug}.jpg",
                        File(BytesIO(img_data)),
                        save=True
                    )
            except Exception as e:
                self.stdout.write(self.style.WARNING(f"Image error: {e}"))

        self.stdout.write(self.style.SUCCESS(f"Successfully seeded {NUM_PRODUCTS} products with images"))
