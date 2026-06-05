from decimal import Decimal

from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required, user_passes_test
from django.db.models import Q
from django.shortcuts import render, redirect, get_object_or_404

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

from datetime import date

from .forms import (
    RegisterForm,
    LoginForm,
    AdminUserPasswordForm,
    CheckoutForm,
    CustomerAddressForm,
    RoleForm,
    UserProfileForm,
    CategoryForm,
    SupplierForm,
    ProductForm,
    DeliveryAddressForm,
    DeliverySlotForm,
    PaymentMethodForm,
    PromoCodeForm,
    OrderForm,
    ReviewForm,
)

from .services import (
    ensure_default_roles,
    get_user_profile,
    get_user_role,
    is_customer,
    is_manager,
    is_courier,
)

customer_required = user_passes_test(is_customer, login_url='shopUPapp:login')
courier_required = user_passes_test(is_courier, login_url='shopUPapp:login')


def manager_required(view_func):
    @login_required(login_url='shopUPapp:login')
    def _wrapped(request, *args, **kwargs):
        if not is_manager(request.user):
            messages.error(
                request,
                'Панель управления доступна только менеджеру или администратору сайта.',
            )
            return redirect('shopUPapp:home')
        return view_func(request, *args, **kwargs)

    return _wrapped


def _get_cart(request):
    cart = request.session.get('cart', {})
    return cart if isinstance(cart, dict) else {}


def _save_cart(request, cart):
    request.session['cart'] = cart
    request.session.modified = True


def _get_cart_items(request):
    cart = _get_cart(request)
    items = []
    total = Decimal('0.00')

    for product_id, quantity in cart.items():
        try:
            product = Product.objects.get(pk=int(product_id), is_available=True)
        except (Product.DoesNotExist, ValueError, TypeError):
            continue

        qty = max(int(quantity), 1)
        subtotal = product.price * qty
        total += subtotal
        items.append({
            'product': product,
            'quantity': qty,
            'subtotal': subtotal,
        })

    return items, total


def home(request):
    ensure_default_roles()
    return render(request, 'shopUPapp/home.html')


def about(request):
    return render(request, 'shopUPapp/about.html')


def services(request):
    return render(request, 'shopUPapp/services.html')


def contacts(request):
    return render(request, 'shopUPapp/contacts.html')


def register_view(request):
    if request.user.is_authenticated:
        return redirect('shopUPapp:home')

    ensure_default_roles()
    form = RegisterForm(request.POST or None)

    if request.method == 'POST' and form.is_valid():
        user = form.save()
        profile = get_user_profile(user)
        profile.full_name = user.get_full_name() or user.username
        profile.phone = form.cleaned_data.get('phone', '')
        profile.save()
        login(request, user)
        messages.success(request, 'Регистрация прошла успешно.')
        return redirect('shopUPapp:catalog')

    return render(request, 'shopUPapp/auth/register.html', {'form': form})


def login_view(request):
    if request.user.is_authenticated:
        return redirect('shopUPapp:home')

    form = LoginForm(request, data=request.POST or None)

    if request.method == 'POST' and form.is_valid():
        login(request, form.get_user())
        messages.success(request, 'Вы успешно вошли в аккаунт.')
        return redirect('shopUPapp:home')

    return render(request, 'shopUPapp/auth/login.html', {'form': form})


def logout_view(request):
    logout(request)
    messages.success(request, 'Вы вышли из аккаунта.')
    return redirect('shopUPapp:home')


def catalog(request):
    products = Product.objects.filter(is_available=True).select_related('category')
    categories = Category.objects.all()
    q = request.GET.get('q', '').strip()
    selected_category = request.GET.get('category', '')

    if q:
        products = products.filter(Q(name__icontains=q) | Q(description__icontains=q))

    if selected_category:
        products = products.filter(category_id=selected_category)

    return render(request, 'shopUPapp/catalog.html', {
        'products': products,
        'categories': categories,
        'q': q,
        'selected_category': selected_category,
    })


def product_detail(request, pk):
    product = get_object_or_404(Product, pk=pk, is_available=True)
    reviews = Review.objects.filter(product=product).select_related('customer').order_by('-created_at')

    if request.method == 'POST':
        if not is_customer(request.user):
            messages.error(request, 'Оставлять отзывы могут только покупатели.')
            return redirect('shopUPapp:login')

        profile = get_user_profile(request.user)
        try:
            rating = int(request.POST.get('rating', 0) or 0)
        except (ValueError, TypeError):
            rating = 0
        text = (request.POST.get('text') or '').strip()

        if rating < 1 or rating > 5:
            messages.error(request, 'Оценка должна быть от 1 до 5.')
        else:
            Review.objects.create(
                product=product,
                customer=profile,
                rating=rating,
                text=text or None,
            )
            messages.success(request, 'Спасибо за ваш отзыв!')
            return redirect('shopUPapp:product_detail', pk=product.id)

    return render(request, 'shopUPapp/product_detail.html', {
        'product': product,
        'reviews': reviews,
    })


@customer_required
def cart_view(request):
    items, total = _get_cart_items(request)
    profile = get_user_profile(request.user)
    active_order = Order.objects.filter(
        customer=profile,
    ).exclude(
        status__in=['completed', 'cancelled'],
    ).order_by('-created_at').first()
    return render(request, 'shopUPapp/cart.html', {
        'items': items,
        'total': total,
        'active_order': active_order,
    })


@customer_required
def add_to_cart(request, pk):
    product = get_object_or_404(Product, pk=pk, is_available=True)
    cart = _get_cart(request)
    product_key = str(product.id)
    cart[product_key] = cart.get(product_key, 0) + 1
    _save_cart(request, cart)
    messages.success(request, f'«{product.name}» добавлен в корзину.')
    next_url = request.META.get('HTTP_REFERER')
    if next_url:
        return redirect(next_url)
    return redirect('shopUPapp:catalog')


@customer_required
def update_cart(request, pk):
    if request.method == 'POST':
        product = get_object_or_404(Product, pk=pk, is_available=True)
        cart = _get_cart(request)
        quantity = int(request.POST.get('quantity', 1))

        if quantity > 0:
            cart[str(product.id)] = quantity
        else:
            cart.pop(str(product.id), None)

        _save_cart(request, cart)
        messages.success(request, 'Корзина обновлена.')

    return redirect('shopUPapp:cart')


@customer_required
def remove_from_cart(request, pk):
    cart = _get_cart(request)
    cart.pop(str(pk), None)
    _save_cart(request, cart)
    messages.success(request, 'Товар удалён из корзины.')
    return redirect('shopUPapp:cart')


@customer_required
def checkout(request):
    profile = get_user_profile(request.user)
    active_order = Order.objects.filter(
        customer=profile,
    ).exclude(
        status__in=['completed', 'cancelled'],
    ).order_by('-created_at').first()
    if active_order:
        messages.warning(
            request,
            f'У вас уже есть активный заказ №{active_order.id}. Новый заказ можно оформить после завершения или отмены текущего.',
        )
        return redirect('shopUPapp:order_detail', pk=active_order.id)

    items, total = _get_cart_items(request)
    if not items:
        messages.warning(request, 'Корзина пуста. Добавьте товары перед оформлением.')
        return redirect('shopUPapp:cart')

    form = CheckoutForm(request.POST or None)
    promo_obj = None
    final_total = total
    discount_amount = Decimal('0.00')

    if request.method == 'POST' and form.is_valid():
        code = (form.cleaned_data.get('promo_code') or '').strip()
        if code:
            try:
                promo_obj = PromoCode.objects.get(code__iexact=code, is_active=True)
                if promo_obj.valid_until and promo_obj.valid_until < date.today():
                    form.add_error('promo_code', 'Срок действия промокода истёк.')
                    promo_obj = None
                else:
                    discount_amount = (total * Decimal(promo_obj.discount_percent)) / Decimal('100')
                    final_total = total - discount_amount
            except PromoCode.DoesNotExist:
                form.add_error('promo_code', 'Промокод не найден или неактивен.')

        if not form.errors:
            address = DeliveryAddress.objects.create(
                customer=profile,
                city=form.cleaned_data['city'],
                street=form.cleaned_data['street'],
                house=form.cleaned_data['house'],
                apartment=form.cleaned_data.get('apartment', ''),
                comment=form.cleaned_data.get('comment', ''),
            )
            order = Order.objects.create(
                customer=profile,
                address=address,
                delivery_slot=form.cleaned_data['delivery_slot'],
                payment_method=form.cleaned_data['payment_method'],
                comment=form.cleaned_data.get('comment', ''),
                total_price=final_total,
                status='new',
                promo_code=promo_obj,
            )

            for item in items:
                OrderItem.objects.create(
                    order=order,
                    product=item['product'],
                    quantity=item['quantity'],
                    price=item['product'].price,
                )

            _save_cart(request, {})
            if promo_obj:
                messages.success(
                    request,
                    f'Заказ №{order.id} оформлен! Скидка {promo_obj.discount_percent}% применена: -{discount_amount:.2f} ₽'
                )
            else:
                messages.success(request, f'Заказ №{order.id} успешно оформлен.')
            return redirect('shopUPapp:order_detail', pk=order.id)

    return render(request, 'shopUPapp/checkout.html', {
        'form': form,
        'items': items,
        'total': total,
        'final_total': final_total,
        'discount_amount': discount_amount,
    })


@customer_required
def order_detail(request, pk):
    profile = get_user_profile(request.user)
    order = get_object_or_404(
        Order.objects.select_related(
            'address',
            'delivery_slot',
            'payment_method',
            'promo_code',
        ).prefetch_related('items__product'),
        pk=pk,
        customer=profile,
    )

    items = []
    for order_item in order.items.select_related('product'):
        items.append({
            'product': order_item.product,
            'price': order_item.price,
            'quantity': order_item.quantity,
            'subtotal': order_item.price * order_item.quantity,
        })

    return render(request, 'shopUPapp/order_detail.html', {
        'order': order,
        'items': items,
    })


@customer_required
def order_cancel(request, pk):
    if request.method != 'POST':
        return redirect('shopUPapp:order_detail', pk=pk)

    profile = get_user_profile(request.user)
    order = get_object_or_404(Order, pk=pk, customer=profile)

    if order.status != 'new':
        messages.error(request, 'Отменить заказ можно только пока он новый.')
        return redirect('shopUPapp:order_detail', pk=order.id)

    order.status = 'cancelled'
    order.save(update_fields=['status'])
    messages.success(request, f'Заказ №{order.id} отменён.')
    return redirect('shopUPapp:order_detail', pk=order.id)


@customer_required
def address_list(request):
    profile = get_user_profile(request.user)
    addresses = DeliveryAddress.objects.filter(customer=profile).order_by('city', 'street', 'house')
    return render(request, 'shopUPapp/account/addresses_list.html', {
        'addresses': addresses,
    })


@customer_required
def address_create(request):
    profile = get_user_profile(request.user)
    form = CustomerAddressForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        address = form.save(commit=False)
        address.customer = profile
        address.save()
        messages.success(request, 'Адрес добавлен.')
        return redirect('shopUPapp:address_list')
    return render(request, 'shopUPapp/account/address_form.html', {
        'form': form,
        'title': 'Добавить адрес',
    })


@customer_required
def address_edit(request, pk):
    profile = get_user_profile(request.user)
    address = get_object_or_404(DeliveryAddress, pk=pk, customer=profile)
    form = CustomerAddressForm(request.POST or None, instance=address)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'Адрес обновлён.')
        return redirect('shopUPapp:address_list')
    return render(request, 'shopUPapp/account/address_form.html', {
        'form': form,
        'title': 'Редактировать адрес',
        'address': address,
    })


@customer_required
def address_delete(request, pk):
    profile = get_user_profile(request.user)
    address = get_object_or_404(DeliveryAddress, pk=pk, customer=profile)
    if request.method == 'POST':
        address.delete()
        messages.success(request, 'Адрес удалён.')
        return redirect('shopUPapp:address_list')
    return render(request, 'shopUPapp/account/address_delete.html', {
        'address': address,
    })


@courier_required
def courier_orders(request):
    profile = get_user_profile(request.user)
    orders = Order.objects.filter(courier=profile).select_related(
        'customer',
        'address',
        'delivery_slot',
    )
    return render(request, 'shopUPapp/courier_orders.html', {
        'orders': orders,
    })


PANEL_MODELS = {
    'roles': {
        'model': Role,
        'form': RoleForm,
        'title': 'Роли',
        'single': 'роль',
        'api': 'roles',
    },
    'users': {
        'model': UserProfile,
        'form': UserProfileForm,
        'title': 'Пользователи',
        'single': 'пользователя',
        'api': 'users',
    },
    'categories': {
        'model': Category,
        'form': CategoryForm,
        'title': 'Категории',
        'single': 'категорию',
        'api': 'categories',
    },
    'suppliers': {
        'model': Supplier,
        'form': SupplierForm,
        'title': 'Поставщики',
        'single': 'поставщика',
        'api': 'suppliers',
    },
    'products': {
        'model': Product,
        'form': ProductForm,
        'title': 'Товары',
        'single': 'товар',
        'api': 'products',
    },
    'addresses': {
        'model': DeliveryAddress,
        'form': DeliveryAddressForm,
        'title': 'Адреса доставки',
        'single': 'адрес доставки',
        'api': 'addresses',
    },
    'delivery-slots': {
        'model': DeliverySlot,
        'form': DeliverySlotForm,
        'title': 'Интервалы доставки',
        'single': 'интервал доставки',
        'api': 'delivery-slots',
    },
    'payment-methods': {
        'model': PaymentMethod,
        'form': PaymentMethodForm,
        'title': 'Способы оплаты',
        'single': 'способ оплаты',
        'api': 'payment-methods',
    },
    'promocodes': {
        'model': PromoCode,
        'form': PromoCodeForm,
        'title': 'Промокоды',
        'single': 'промокод',
        'api': 'promocodes',
    },
    'orders': {
        'model': Order,
        'form': OrderForm,
        'title': 'Заказы',
        'single': 'заказ',
        'api': 'orders',
    },
    'reviews': {
        'model': Review,
        'form': ReviewForm,
        'title': 'Отзывы',
        'single': 'отзыв',
        'api': 'reviews',
    },
}


def get_panel_config(model_name):
    return PANEL_MODELS.get(model_name)


@manager_required
def panel_home(request):
    ensure_default_roles()
    sections = [
        {
            'key': key,
            'title': config['title'],
            'count': config['model'].objects.count(),
        }
        for key, config in PANEL_MODELS.items()
    ]
    return render(request, 'shopUPapp/panel/home.html', {
        'sections': sections,
    })


@manager_required
def panel_list(request, model_name):
    config = get_panel_config(model_name)
    if config is None:
        return redirect('shopUPapp:panel_home')

    objects = config['model'].objects.all()

    return render(request, 'shopUPapp/panel/list.html', {
        'model_name': model_name,
        'title': config['title'],
        'single': config['single'],
        'api_resource': config['api'],
        'objects': objects,
    })


@manager_required
def panel_create(request, model_name):
    config = get_panel_config(model_name)
    if config is None:
        return redirect('shopUPapp:panel_home')

    form = config['form'](request.POST or None)

    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, f'{config["single"].capitalize()} успешно добавлен(а).')
        return redirect('shopUPapp:panel_list', model_name=model_name)

    return render(request, 'shopUPapp/panel/form.html', {
        'form': form,
        'model_name': model_name,
        'title': config['title'],
        'single': config['single'],
        'action': 'Добавить',
        'api_resource': config['api'],
        'object_id': '',
    })


@manager_required
def panel_update(request, model_name, pk):
    config = get_panel_config(model_name)
    if config is None:
        return redirect('shopUPapp:panel_home')

    obj = get_object_or_404(config['model'], pk=pk)
    form = config['form'](request.POST or None, instance=obj)

    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, f'{config["single"].capitalize()} успешно обновлён(а).')
        return redirect('shopUPapp:panel_list', model_name=model_name)

    return render(request, 'shopUPapp/panel/form.html', {
        'form': form,
        'model_name': model_name,
        'title': config['title'],
        'single': config['single'],
        'action': 'Редактировать',
        'api_resource': config['api'],
        'object_id': pk,
    })


@manager_required
def panel_order_detail(request, pk):
    order = get_object_or_404(Order, pk=pk)
    items = []
    for order_item in order.items.select_related('product'):
        items.append({
            'product': order_item.product,
            'price': order_item.price,
            'quantity': order_item.quantity,
            'subtotal': order_item.price * order_item.quantity,
        })

    return render(request, 'shopUPapp/panel/order_detail.html', {
        'order': order,
        'order_id': pk,
        'items': items,
    })


@manager_required
def panel_change_password(request, pk):
    user_profile = get_object_or_404(UserProfile, pk=pk)
    form = AdminUserPasswordForm(request.POST or None)

    if request.method == 'POST' and form.is_valid():
        user_profile.user.set_password(form.cleaned_data['password1'])
        user_profile.user.save()
        messages.success(request, 'Пароль пользователя обновлён.')
        return redirect('shopUPapp:panel_list', model_name='users')

    return render(request, 'shopUPapp/panel/change_password.html', {
        'form': form,
        'user_profile': user_profile,
        'profile_id': pk,
    })


@manager_required
def panel_delete(request, model_name, pk):
    config = get_panel_config(model_name)
    if config is None:
        return redirect('shopUPapp:panel_home')

    obj = get_object_or_404(config['model'], pk=pk)

    if request.method == 'POST':
        obj.delete()
        messages.success(request, f'{config["single"].capitalize()} удалён(а).')
        return redirect('shopUPapp:panel_list', model_name=model_name)

    return render(request, 'shopUPapp/panel/delete.html', {
        'object': obj,
        'model_name': model_name,
        'title': config['title'],
        'single': config['single'],
        'api_resource': config['api'],
        'object_id': pk,
    })
