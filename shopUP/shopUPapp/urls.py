from django.urls import path
from . import views


app_name = 'shopUPapp'


urlpatterns = [
    path('', views.home, name='home'),
    path('about/', views.about, name='about'),
    path('services/', views.services, name='services'),
    path('contacts/', views.contacts, name='contacts'),

    path('register/', views.register_view, name='register'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),

    path('catalog/', views.catalog, name='catalog'),
    path('catalog/<int:pk>/', views.product_detail, name='product_detail'),

    path('cart/', views.cart_view, name='cart'),
    path('cart/add/<int:pk>/', views.add_to_cart, name='add_to_cart'),
    path('cart/update/<int:pk>/', views.update_cart, name='update_cart'),
    path('cart/remove/<int:pk>/', views.remove_from_cart, name='remove_from_cart'),
    path('checkout/', views.checkout, name='checkout'),
    path('orders/<int:pk>/', views.order_detail, name='order_detail'),
    path('orders/<int:pk>/cancel/', views.order_cancel, name='order_cancel'),

    path('account/addresses/', views.address_list, name='address_list'),
    path('account/addresses/create/', views.address_create, name='address_create'),
    path('account/addresses/<int:pk>/edit/', views.address_edit, name='address_edit'),
    path('account/addresses/<int:pk>/delete/', views.address_delete, name='address_delete'),

    path('courier/orders/', views.courier_orders, name='courier_orders'),

    path('panel/', views.panel_home, name='panel_home'),
    path('panel/<str:model_name>/', views.panel_list, name='panel_list'),
    path('panel/<str:model_name>/create/', views.panel_create, name='panel_create'),

    path('panel/orders/<int:pk>/detail/', views.panel_order_detail, name='panel_order_detail'),
    path('panel/users/<int:pk>/password/', views.panel_change_password, name='panel_change_password'),

    path('panel/<str:model_name>/<int:pk>/update/', views.panel_update, name='panel_update'),
    path('panel/<str:model_name>/<int:pk>/delete/', views.panel_delete, name='panel_delete'),
]