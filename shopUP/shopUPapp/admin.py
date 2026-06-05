from django.contrib import admin
from .models import (
    Role,
    UserProfile,
    Category,
    Supplier,
    Product,
    DeliveryAddress,
    DeliverySlot,
    PaymentMethod,
    PromoCode,
    Order,
    OrderItem,
    Review,
)


admin.site.register(Role)
admin.site.register(UserProfile)
admin.site.register(Category)
admin.site.register(Supplier)
admin.site.register(Product)
admin.site.register(DeliveryAddress)
admin.site.register(DeliverySlot)
admin.site.register(PaymentMethod)
admin.site.register(PromoCode)
admin.site.register(Order)
admin.site.register(OrderItem)
admin.site.register(Review)