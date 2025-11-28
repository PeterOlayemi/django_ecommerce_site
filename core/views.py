from django.shortcuts import render

from shop.models import Product

# Create your views here.

def home(request):
    trending = Product.objects.order_by('-rating')[:6]

    return render(request, "core/home.html", {
        "trending": trending,
    })
