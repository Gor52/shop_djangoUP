from rest_framework import permissions


def get_user_profile(user):
    if not user or not user.is_authenticated:
        return None
    return getattr(user, 'profile', None)


def get_role_code(user):
    profile = get_user_profile(user)
    if profile and profile.role:
        return profile.role.code
    return None


def is_manager(user):
    if not user or not user.is_authenticated:
        return False
    return user.is_staff or user.is_superuser or get_role_code(user) == 'manager'


def is_customer(user):
    return user and user.is_authenticated and get_role_code(user) == 'customer'


def is_courier(user):
    return user and user.is_authenticated and get_role_code(user) == 'courier'


class IsReadOnlyForAnonymousOrManagerWrite(permissions.BasePermission):
    def has_permission(self, request, view):
        if request.method in permissions.SAFE_METHODS:
            return True
        return is_manager(request.user)


class ProductPermission(permissions.BasePermission):
    def has_permission(self, request, view):
        if request.method in permissions.SAFE_METHODS:
            return True
        return is_manager(request.user)


class OrderPermission(permissions.BasePermission):
    def has_permission(self, request, view):
        user = request.user
        if not user.is_authenticated:
            return False

        if request.method in permissions.SAFE_METHODS:
            return is_manager(user) or is_customer(user) or is_courier(user)

        if request.method == 'POST':
            return is_customer(user) or is_manager(user)

        return is_manager(user)

    def has_object_permission(self, request, view, obj):
        user = request.user
        if is_manager(user):
            return True
        if request.method in permissions.SAFE_METHODS:
            if is_courier(user):
                profile = get_user_profile(user)
                return profile and obj.courier_id == profile.id
            if is_customer(user):
                profile = get_user_profile(user)
                return profile and obj.customer_id == profile.id
        return False

