from django.shortcuts import render, get_object_or_404, redirect
from django.core.paginator import Paginator
from django.contrib.auth.signals import user_logged_in
from django.dispatch import receiver
from django.contrib.auth.decorators import login_required
import requests
from django.http import HttpResponse
from django.conf import settings
from django.contrib import messages
from django.core.mail import EmailMultiAlternatives
from django.template.loader import render_to_string
from io import BytesIO
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4
from django.db.models import Q

from .models import *
from .forms import *

# Create your views here.

def shop(request, category_slug=None):
    categories = Category.objects.all()
    products = Product.objects.order_by('-created_at')

    selected_category = None

    if category_slug:
        selected_category = get_object_or_404(Category, slug=category_slug)
        products = products.filter(category=selected_category)

    paginator = Paginator(products, 12)
    page = request.GET.get("page")
    paged_products = paginator.get_page(page)

    context = {
        "products": paged_products,
        "categories": categories,
        "selected_category": selected_category,
    }

    return render(request, "shop/shop.html", context)

def product_detail(request, slug):
    product = get_object_or_404(Product, slug=slug)

    reviews = product.reviews.all()

    context = {
        "product": product,
        "reviews": reviews,
        "review_count": reviews.count(),
    }
    return render(request, "shop/product_detail.html", context)

def get_cart(request):
    if request.user.is_authenticated:
        cart, _ = Cart.objects.get_or_create(user=request.user)
        return cart
    else:
        if 'cart' not in request.session:
            request.session['cart'] = {}
        return request.session['cart']

def add_to_cart(request, product_id, quantity=1):
    product = Product.objects.get(id=product_id)
    quantity = int(quantity)

    if request.user.is_authenticated:
        cart, _ = Cart.objects.get_or_create(user=request.user)
        item, created = CartItem.objects.get_or_create(
            cart=cart,
            product=product
        )
        
        new_quantity = item.quantity + quantity
        if new_quantity > product.stock:
            messages.error(request, f"Only {product.stock} units of {product.name} are available.")
            return

        item.quantity += quantity
        item.save()
        messages.success(request, f"{product.name} added to cart.")
        return

    cart = request.session.get('cart', {})
    product_id_str = str(product_id)

    current_qty = cart.get(product_id_str, 0)
    new_quantity = current_qty + quantity
    if new_quantity > product.stock:
        messages.error(request, f"Only {product.stock} units of {product.name} are available.")
        return

    cart[product_id_str] = new_quantity
    request.session['cart'] = cart
    request.session.modified = True
    messages.success(request, f"{product.name} added to cart.")

@receiver(user_logged_in)
def merge_guest_cart(sender, user, request, **kwargs):
    session_cart = request.session.get('cart', {})
    if not session_cart:
        return

    cart, _ = Cart.objects.get_or_create(user=user)

    for product_id, quantity in session_cart.items():
        product = Product.objects.get(id=product_id)
        item, created = CartItem.objects.get_or_create(cart=cart, product=product)
        item.quantity += quantity
        item.save()

    request.session['cart'] = {}
    request.session.modified = True

def cart_view(request):
    if request.user.is_authenticated:
        cart = get_cart(request)
        items = cart.items.all()
        total = cart.total_price
        total_items = cart.total_items
    else:
        session_cart = get_cart(request)
        items = []
        total = 0
        total_items = 0
        for product_id, quantity in session_cart.items():
            product = Product.objects.get(id=product_id)
            item_total = quantity * product.price
            total += item_total
            total_items += quantity

            items.append({
                "product": product,
                "quantity": quantity,
                "total_price": item_total
            })

    return render(request, 'shop/cart.html', {
        'items': items,
        'total': total,
        'total_items': total_items
    })

def add_to_cart_view(request, product_id):
    quantity = int(request.POST.get('quantity', 1))
    add_to_cart(request, product_id, quantity)
    product = Product.objects.get(id=product_id)
    return redirect('product_detail', slug=product.slug)

def update_cart_quantity(request, product_id):
    quantity = int(request.POST.get("quantity", 1))

    if request.user.is_authenticated:
        cart = get_cart(request)
        item = CartItem.objects.get(cart=cart, product_id=product_id)
        item.quantity = quantity
        item.save()
    else:
        cart = request.session.get("cart", {})
        cart[str(product_id)] = quantity
        request.session["cart"] = cart
        request.session.modified = True

    messages.success(request, 'Cart updated successfully')
    return redirect("cart")

def remove_from_cart(request, product_id):
    if request.user.is_authenticated:
        cart = get_cart(request)
        CartItem.objects.filter(cart=cart, product_id=product_id).delete()
    else:
        cart = request.session.get("cart", {})
        cart.pop(str(product_id), None)
        request.session["cart"] = cart
        request.session.modified = True

    messages.success(request, 'Product removed from cart')
    return redirect("cart")

@login_required
def checkout_view(request):
    cart = get_cart(request)

    if request.user.is_authenticated:
        items = cart.items.all()
        total = cart.total_price
    else:
        session_cart = get_cart(request)
        items = []
        total = 0
        for product_id, quantity in session_cart.items():
            product = Product.objects.get(id=product_id)
            subtotal = product.price * quantity
            total += subtotal
            items.append({
                "product": product,
                "quantity": quantity,
                "subtotal": subtotal
            })

    for item in items:
        product = item.product if request.user.is_authenticated else item["product"]
        qty = item.quantity if request.user.is_authenticated else item["quantity"]

        if qty > product.stock:
            messages.error(
                request,
                f"Sorry, '{product.name}' has only {product.stock} left in stock."
            )
            return redirect("cart")

    if request.method == "POST":
        form = CheckoutForm(request.POST)
        if form.is_valid():
            order = Order.objects.create(
                user=request.user if request.user.is_authenticated else None,
                total_amount=total,
                **form.cleaned_data
            )

            if request.user.is_authenticated:
                for item in items:
                    OrderItem.objects.create(
                        order=order,
                        product=item.product,
                        quantity=item.quantity,
                        price=item.product.price
                    )
                cart.items.all().delete()

            else:
                for item in items:
                    OrderItem.objects.create(
                        order=order,
                        product=item["product"],
                        quantity=item["quantity"],
                        price=item["product"].price
                    )
                request.session['cart'] = {}

            return redirect("payment", order_id=order.id)
    else:
        form = CheckoutForm()

    return render(request, "shop/checkout.html", {
        "items": items,
        "total": total,
        "form": form,
    })

@login_required
def payment_view(request, order_id):
    order = Order.objects.get(id=order_id)
    total = order.total_amount

    context = {
        "order": order,
        "total": total,
        "paystack_public_key": settings.PAYSTACK_PUBLIC_KEY,
    }
    return render(request, "shop/payment.html", context)

def generate_pdf_receipt(order):
    buffer = BytesIO()
    p = canvas.Canvas(buffer, pagesize=A4)
    width, height = A4

    y = height - 50

    p.setFont("Helvetica-Bold", 16)
    p.drawString(50, y, f"Cartify: Order Receipt - {order.order_id}")
    y -= 35

    p.setFont("Helvetica-Bold", 14)
    p.drawString(50, y, "Customer Information")
    y -= 25

    p.setFont("Helvetica", 12)
    p.drawString(50, y, f"Name: {order.user.username}")
    y -= 20
    p.drawString(50, y, f"Email: {order.user.email}")
    y -= 20
    p.drawString(50, y, f"Phone: {order.phone}")
    y -= 35

    p.setFont("Helvetica-Bold", 14)
    p.drawString(50, y, "Shipping Address")
    y -= 25

    p.setFont("Helvetica", 12)
    p.drawString(50, y, f"{order.street}")
    y -= 20
    p.drawString(50, y, f"{order.city}, {order.state}")
    y -= 20
    p.drawString(50, y, f"{order.country}")
    y -= 35

    p.setFont("Helvetica-Bold", 14)
    p.drawString(50, y, "Order Items")
    y -= 25

    p.setFont("Helvetica", 12)
    for item in order.items.all():
        line = f"{item.product.name} — {item.quantity} x ₦{item.price} = ₦{item.quantity * item.price}"
        p.drawString(50, y, line)
        y -= 20

        if y < 60:
            p.showPage()
            y = height - 50
            p.setFont("Helvetica", 12)

    y -= 20
    p.setFont("Helvetica-Bold", 14)
    p.drawString(50, y, f"Total Amount: ₦{order.total_amount}")

    p.showPage()
    p.save()

    pdf = buffer.getvalue()
    buffer.close()
    return pdf

@login_required
def download_receipt(request, order_id):
    order = get_object_or_404(Order, id=order_id, user=request.user)

    pdf = generate_pdf_receipt(order)

    response = HttpResponse(pdf, content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="receipt-{order.order_id}.pdf"'
    return response

@login_required
def verify_payment(request, order_id):
    reference = request.GET.get("reference")
    url = f"{settings.PAYSTACK_BASE_URL}/transaction/verify/{reference}"

    headers = {
        "Authorization": f"Bearer {settings.PAYSTACK_SECRET_KEY}",
        "Content-Type": "application/json",
    }

    response = requests.get(url, headers=headers).json()

    if response["status"] and response["data"]["status"] == "success":
        Payment.objects.create(
            user=request.user,
            amount=response["data"]["amount"] / 100,
            reference=reference,
            status="success",
        )

        order = get_object_or_404(Order, id=order_id)
        order.paid = True
        order.status = 'processing'
        order.save()

        items = order.items.all()
        for item in items:
            product = item.product
            qty = item.quantity
            product.stock -= qty
            product.save()

        subject = "Cartify: Your Order Has Been Confirmed"
        from_email = settings.DEFAULT_FROM_EMAIL
        to_email = [request.user.email]

        context = {
            "user": request.user,
            "order": order,
            "items": items
        }

        text_content = render_to_string("emails/order_confirmation.txt", context)
        html_content = render_to_string("emails/order_confirmation.html", context)

        msg = EmailMultiAlternatives(subject, text_content, from_email, to_email)
        msg.attach_alternative(html_content, "text/html")

        pdf = generate_pdf_receipt(order)
        msg.attach(
            f"Receipt_{order.order_id}.pdf",
            pdf,
            "application/pdf"
        )
        msg.send()

        messages.success(request, "Payment successful, thank you for your purchase. Check your email for confirmation!")

        return redirect('order_detail', order_id=order.id)

    return HttpResponse("Payment verification failed.")

@login_required
def order_list(request):
    orders = Order.objects.filter(user=request.user).order_by('-created_at')
    return render(request, 'shop/order_list.html', {'orders': orders})

@login_required
def order_detail(request, order_id):
    order = get_object_or_404(Order, id=order_id, user=request.user)
    items = order.items.all()

    return render(request, 'shop/order_detail.html', {
        'order': order,
        'items': items
    })

@login_required
def add_review(request, product_id):
    product = get_object_or_404(Product, id=product_id)

    if Review.objects.filter(product=product, user=request.user).exists():
        messages.error(request, "You have already reviewed this product.")
        return redirect("product_detail", slug=product.slug)

    if request.method == "POST":
        form = ReviewForm(request.POST)
        if form.is_valid():
            Review.objects.create(
                product=product,
                user=request.user,
                rating=form.cleaned_data["rating"],
                review=form.cleaned_data["review"],
            )
            messages.success(request, "Review submitted successfully.")
            return redirect("product_detail", slug=product.slug)
    else:
        form = ReviewForm()

    return render(request, "shop/update_review.html", {"form": form, "product": product})

@login_required
def update_review(request, review_id):
    review = get_object_or_404(Review, id=review_id, user=request.user)
    product = review.product

    if request.method == "POST":
        form = ReviewForm(request.POST, instance=review)
        if form.is_valid():
            form.save()
            messages.success(request, "Review updated successfully.")
            return redirect("product_detail", slug=product.slug)
    else:
        form = ReviewForm(instance=review)

    return render(request, "shop/update_review.html", {
        "form": form,
        "product": product,
        "review": review
    })

@login_required
def delete_review(request, review_id):
    review = get_object_or_404(Review, id=review_id, user=request.user)

    if request.method == "POST":
        review.delete()
        messages.success(request, "Review deleted successfully.")
        return redirect("product_detail", slug=review.product.slug)

    return render(request, "shop/delete_review_confirm.html", {
        "review": review
    })

def search_view(request):
    query = request.GET.get("q", "")
    rating_filter = request.GET.get("rating")

    products = Product.objects.all()

    if query:
        products = products.filter(
            Q(name__icontains=query) |
            Q(description__icontains=query) |
            Q(category__name__icontains=query)
        ).distinct()

    if rating_filter:
        products = products.filter(rating__gte=rating_filter)

    categories = Category.objects.filter(products__in=products).distinct()
    
    paginator = Paginator(products, 6)
    page_number = request.GET.get("page")
    page_obj = paginator.get_page(page_number)

    return render(request, "shop/search.html", {
        "query": query,
        "products": page_obj,
        "categories": categories,
        "rating_filter": rating_filter,
    })
