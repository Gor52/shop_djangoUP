from django.urls import path, include
from rest_framework.routers import DefaultRouter

from .views import (
    RoleViewSet,
    UserProfileViewSet,
    CategoryViewSet,
    SupplierViewSet,
    ProductViewSet,
    DeliveryAddressViewSet,
    DeliverySlotViewSet,
    PaymentMethodViewSet,
    PromoCodeViewSet,
    OrderViewSet,
    OrderItemViewSet,
    ReviewViewSet,
)

router = DefaultRouter()
router.register(r'roles', RoleViewSet)
router.register(r'users', UserProfileViewSet)
router.register(r'categories', CategoryViewSet)
router.register(r'suppliers', SupplierViewSet)
router.register(r'products', ProductViewSet)
router.register(r'addresses', DeliveryAddressViewSet)
router.register(r'delivery-slots', DeliverySlotViewSet)
router.register(r'payment-methods', PaymentMethodViewSet)
router.register(r'promocodes', PromoCodeViewSet)
router.register(r'orders', OrderViewSet)
router.register(r'order-items', OrderItemViewSet)
router.register(r'reviews', ReviewViewSet)

urlpatterns = [
    path('', include(router.urls)),
]
