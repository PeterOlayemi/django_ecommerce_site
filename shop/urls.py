from django.urls import path

from . import views

urlpatterns = [
    path('shop/', views.shop, name='shop'),
    path('shop/category/<slug:category_slug>/', views.shop, name='shop_by_category'),
    path('product/<slug:slug>/', views.product_detail, name='product_detail'),
    path('cart/', views.cart_view, name='cart'),
    path('cart/add/<int:product_id>/', views.add_to_cart_view, name='add_to_cart'),
    path('cart/update/<int:product_id>/', views.update_cart_quantity, name='update_cart_quantity'),
    path('cart/remove/<int:product_id>/', views.remove_from_cart, name='remove_from_cart'),
    path('checkout/', views.checkout_view, name='checkout'),
    path('payment/<int:order_id>/', views.payment_view, name='payment'),
    path('verify-payment/<int:order_id>/', views.verify_payment, name='verify_payment'),
    path('orders/', views.order_list, name='order_list'),
    path('orders/<int:order_id>/', views.order_detail, name='order_detail'),
    path('order/<int:order_id>/receipt/', views.download_receipt, name='download_receipt'),
    path('review/add/<int:product_id>/', views.add_review, name='add_review'),
    path('review/update/<int:review_id>/', views.update_review, name='update_review'),
    path('review/delete/<int:review_id>/', views.delete_review, name='delete_review'),
    path('search/', views.search_view, name='search'),
]
