from django.contrib.auth.models import User

from .models import Role, UserProfile


def ensure_default_roles():
    defaults = [
        ('customer', 'Покупатель', 'Пользователь, который может оформлять заказы.'),
        ('manager', 'Менеджер магазина', 'Управляет каталогом, заказами и пользователями.'),
        ('courier', 'Курьер', 'Доставляет назначенные заказы.'),
    ]
    for code, name, description in defaults:
        Role.objects.get_or_create(
            code=code,
            defaults={'name': name, 'description': description},
        )


def get_user_profile(user):
    if not user or not user.is_authenticated:
        return None
    profile, _ = UserProfile.objects.get_or_create(user=user)
    return profile


def get_user_role(user):
    profile = get_user_profile(user)
    if profile and profile.role:
        return profile.role.code
    return None


def is_customer(user):
    return user and user.is_authenticated and get_user_role(user) == 'customer'


def is_manager(user):
    if not user or not user.is_authenticated:
        return False
    return user.is_staff or user.is_superuser or get_user_role(user) == 'manager'


def is_courier(user):
    return user and user.is_authenticated and get_user_role(user) == 'courier'
