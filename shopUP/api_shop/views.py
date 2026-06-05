from django.db.models import Q
from rest_framework import viewsets

from shopUP.shopUPapp.models import (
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

from .permissions import (
    IsReadOnlyForAnonymousOrManagerWrite,
    ProductPermission,
    OrderPermission,
    is_manager,
    is_customer,
    is_courier,
    get_user_profile,
)
from .serializers import (
    RoleSerializer,
    UserProfileSerializer,
    CategorySerializer,
    SupplierSerializer,
    ProductSerializer,
    DeliveryAddressSerializer,
    DeliverySlotSerializer,
    PaymentMethodSerializer,
    PromoCodeSerializer,
    OrderSerializer,
    OrderItemSerializer,
    ReviewSerializer,
)


class RoleViewSet(viewsets.ModelViewSet):
    queryset = Role.objects.all()
    serializer_class = RoleSerializer
    permission_classes = [IsReadOnlyForAnonymousOrManagerWrite]


class UserProfileViewSet(viewsets.ModelViewSet):
    queryset = UserProfile.objects.select_related('user', 'role')
    serializer_class = UserProfileSerializer
    permission_classes = [IsReadOnlyForAnonymousOrManagerWrite]


class CategoryViewSet(viewsets.ModelViewSet):
    queryset = Category.objects.all()
    serializer_class = CategorySerializer
    permission_classes = [IsReadOnlyForAnonymousOrManagerWrite]


class SupplierViewSet(viewsets.ModelViewSet):
    queryset = Supplier.objects.all()
    serializer_class = SupplierSerializer
    permission_classes = [IsReadOnlyForAnonymousOrManagerWrite]


class ProductViewSet(viewsets.ModelViewSet):
    queryset = Product.objects.select_related('category', 'supplier')
    serializer_class = ProductSerializer
    permission_classes = [ProductPermission]

    def get_queryset(self):
        queryset = super().get_queryset()
        search_query = self.request.query_params.get('q')
        if search_query:
            queryset = queryset.filter(
                Q(name__icontains=search_query) | Q(description__icontains=search_query)
            )
        return queryset


class DeliveryAddressViewSet(viewsets.ModelViewSet):
    queryset = DeliveryAddress.objects.select_related('customer')
    serializer_class = DeliveryAddressSerializer
    permission_classes = [IsReadOnlyForAnonymousOrManagerWrite]


class DeliverySlotViewSet(viewsets.ModelViewSet):
    queryset = DeliverySlot.objects.all()
    serializer_class = DeliverySlotSerializer
    permission_classes = [IsReadOnlyForAnonymousOrManagerWrite]


class PaymentMethodViewSet(viewsets.ModelViewSet):
    queryset = PaymentMethod.objects.all()
    serializer_class = PaymentMethodSerializer
    permission_classes = [IsReadOnlyForAnonymousOrManagerWrite]


class PromoCodeViewSet(viewsets.ModelViewSet):
    queryset = PromoCode.objects.all()
    serializer_class = PromoCodeSerializer
    permission_classes = [IsReadOnlyForAnonymousOrManagerWrite]


class OrderViewSet(viewsets.ModelViewSet):
    queryset = Order.objects.all()
    serializer_class = OrderSerializer
    permission_classes = [OrderPermission]

    def get_queryset(self):
        queryset = Order.objects.select_related(
            'customer',
            'address',
            'courier',
            'delivery_slot',
            'payment_method',
            'promo_code',
        ).prefetch_related('items__product')

        user = self.request.user
        if not user.is_authenticated:
            return queryset.none()

        if is_manager(user):
            return queryset

        profile = get_user_profile(user)
        if not profile:
            return queryset.none()

        if is_courier(user):
            return queryset.filter(courier=profile)

        if is_customer(user):
            return queryset.filter(customer=profile)

        return queryset.none()

    def perform_create(self, serializer):
        if is_customer(self.request.user) and not is_manager(self.request.user):
            serializer.save(customer=get_user_profile(self.request.user))
        else:
            serializer.save()


class OrderItemViewSet(viewsets.ModelViewSet):
    queryset = OrderItem.objects.select_related('order', 'product')
    serializer_class = OrderItemSerializer
    permission_classes = [IsReadOnlyForAnonymousOrManagerWrite]


class ReviewViewSet(viewsets.ModelViewSet):
    queryset = Review.objects.select_related('product', 'customer')
    serializer_class = ReviewSerializer
    permission_classes = [IsReadOnlyForAnonymousOrManagerWrite]
