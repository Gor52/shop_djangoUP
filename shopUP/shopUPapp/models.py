from django.db import models
from django.contrib.auth.models import User
from django.core.validators import MinValueValidator, MaxValueValidator


class Role(models.Model):
    ROLE_CHOICES = [
        ('customer', 'Покупатель'),
        ('manager', 'Менеджер магазина'),
        ('courier', 'Курьер'),
    ]

    name = models.CharField(max_length=100, verbose_name='Название роли')
    code = models.CharField(
        max_length=20,
        unique=True,
        choices=ROLE_CHOICES,
        verbose_name='Код роли'
    )
    description = models.TextField(blank=True, null=True, verbose_name='Описание роли')

    def __str__(self):
        return self.name

    class Meta:
        verbose_name = 'Роль'
        verbose_name_plural = 'Роли'


class UserProfile(models.Model):
    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name='profile',
        verbose_name='Пользователь'
    )
    role = models.ForeignKey(
        Role,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        verbose_name='Роль'
    )
    full_name = models.CharField(max_length=150, blank=True, verbose_name='ФИО')
    phone = models.CharField(max_length=30, blank=True, verbose_name='Телефон')

    def save(self, *args, **kwargs):
        if not self.full_name:
            self.full_name = self.user.get_full_name() or self.user.username

        if self.role is None:
            role, created = Role.objects.get_or_create(
                code='customer',
                defaults={
                    'name': 'Покупатель',
                    'description': 'Пользователь, который может оформлять заказы.'
                }
            )
            self.role = role

        super().save(*args, **kwargs)

    def __str__(self):
        role_name = self.role.name if self.role else 'Без роли'
        return f'{self.full_name or self.user.username} — {role_name}'

    class Meta:
        verbose_name = 'Профиль пользователя'
        verbose_name_plural = 'Профили пользователей'


class Category(models.Model):
    name = models.CharField(max_length=100, verbose_name='Название категории')
    description = models.TextField(blank=True, null=True, verbose_name='Описание')

    def __str__(self):
        return self.name

    class Meta:
        verbose_name = 'Категория'
        verbose_name_plural = 'Категории'


class Supplier(models.Model):
    name = models.CharField(max_length=150, verbose_name='Название поставщика')
    phone = models.CharField(max_length=30, blank=True, verbose_name='Телефон')
    email = models.EmailField(blank=True, verbose_name='Email')
    address = models.CharField(max_length=255, blank=True, verbose_name='Адрес')

    def __str__(self):
        return self.name

    class Meta:
        verbose_name = 'Поставщик'
        verbose_name_plural = 'Поставщики'


class Product(models.Model):
    UNIT_CHOICES = [
        ('pcs', 'штука'),
        ('kg', 'килограмм'),
        ('g', 'грамм'),
        ('l', 'литр'),
        ('ml', 'миллилитр'),
    ]

    name = models.CharField(max_length=150, verbose_name='Название товара')
    description = models.TextField(blank=True, null=True, verbose_name='Описание')
    category = models.ForeignKey(Category, on_delete=models.PROTECT, verbose_name='Категория')
    supplier = models.ForeignKey(Supplier, on_delete=models.SET_NULL, null=True, blank=True, verbose_name='Поставщик')
    price = models.DecimalField(max_digits=10, decimal_places=2, verbose_name='Цена')
    unit = models.CharField(max_length=10, choices=UNIT_CHOICES, default='pcs', verbose_name='Единица измерения')
    stock = models.PositiveIntegerField(default=0, verbose_name='Количество на складе')
    image_url = models.URLField(blank=True, null=True, verbose_name='Ссылка на изображение')
    is_available = models.BooleanField(default=True, verbose_name='Доступен к продаже')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='Дата добавления')

    def __str__(self):
        return self.name

    class Meta:
        verbose_name = 'Товар'
        verbose_name_plural = 'Товары'


class DeliveryAddress(models.Model):
    customer = models.ForeignKey(
        UserProfile,
        on_delete=models.CASCADE,
        related_name='addresses',
        verbose_name='Покупатель'
    )
    city = models.CharField(max_length=100, verbose_name='Город')
    street = models.CharField(max_length=150, verbose_name='Улица')
    house = models.CharField(max_length=20, verbose_name='Дом')
    apartment = models.CharField(max_length=20, blank=True, verbose_name='Квартира')
    comment = models.TextField(blank=True, null=True, verbose_name='Комментарий')

    def __str__(self):
        return f'{self.city}, {self.street}, {self.house}'

    class Meta:
        verbose_name = 'Адрес доставки'
        verbose_name_plural = 'Адреса доставки'


class DeliverySlot(models.Model):
    date = models.DateField(verbose_name='Дата доставки')
    start_time = models.TimeField(verbose_name='Начало интервала')
    end_time = models.TimeField(verbose_name='Конец интервала')
    is_active = models.BooleanField(default=True, verbose_name='Активен')
    max_orders = models.PositiveIntegerField(default=5, verbose_name='Максимум заказов')

    def __str__(self):
        return f'{self.date}: {self.start_time} - {self.end_time}'

    class Meta:
        verbose_name = 'Интервал доставки'
        verbose_name_plural = 'Интервалы доставки'


class PaymentMethod(models.Model):
    name = models.CharField(max_length=100, verbose_name='Название способа оплаты')
    code = models.CharField(max_length=50, unique=True, verbose_name='Код способа оплаты')
    description = models.TextField(blank=True, null=True, verbose_name='Описание')
    is_active = models.BooleanField(default=True, verbose_name='Активен')

    def __str__(self):
        return self.name

    class Meta:
        verbose_name = 'Способ оплаты'
        verbose_name_plural = 'Способы оплаты'


class PromoCode(models.Model):
    code = models.CharField(max_length=50, unique=True, verbose_name='Промокод')
    discount_percent = models.PositiveIntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(100)],
        verbose_name='Скидка в процентах'
    )
    is_active = models.BooleanField(default=True, verbose_name='Активен')
    valid_until = models.DateField(blank=True, null=True, verbose_name='Действует до')

    def __str__(self):
        return self.code

    class Meta:
        verbose_name = 'Промокод'
        verbose_name_plural = 'Промокоды'


class Order(models.Model):
    STATUS_CHOICES = [
        ('new', 'Новый'),
        ('processing', 'В обработке'),
        ('delivery', 'В доставке'),
        ('completed', 'Завершён'),
        ('cancelled', 'Отменён'),
    ]

    PAYMENT_STATUS_CHOICES = [
        ('waiting', 'Ожидает оплаты'),
        ('paid', 'Оплачено'),
        ('failed', 'Ошибка оплаты'),
    ]

    customer = models.ForeignKey(
        UserProfile,
        on_delete=models.PROTECT,
        related_name='customer_orders',
        verbose_name='Покупатель'
    )
    address = models.ForeignKey(
        DeliveryAddress,
        on_delete=models.PROTECT,
        verbose_name='Адрес доставки'
    )
    courier = models.ForeignKey(
        UserProfile,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='courier_orders',
        verbose_name='Курьер'
    )
    delivery_slot = models.ForeignKey(
        DeliverySlot,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        verbose_name='Интервал доставки'
    )
    payment_method = models.ForeignKey(
        PaymentMethod,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        verbose_name='Способ оплаты'
    )
    payment_status = models.CharField(
        max_length=20,
        choices=PAYMENT_STATUS_CHOICES,
        default='waiting',
        verbose_name='Статус оплаты'
    )
    paid_at = models.DateTimeField(blank=True, null=True, verbose_name='Дата оплаты')
    promo_code = models.ForeignKey(
        PromoCode,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        verbose_name='Промокод'
    )
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='new', verbose_name='Статус заказа')
    total_price = models.DecimalField(max_digits=10, decimal_places=2, default=0, verbose_name='Сумма заказа')
    comment = models.TextField(blank=True, null=True, verbose_name='Комментарий к заказу')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='Дата создания')

    def __str__(self):
        return f'Заказ №{self.id} — {self.customer}'

    class Meta:
        verbose_name = 'Заказ'
        verbose_name_plural = 'Заказы'


class OrderItem(models.Model):
    order = models.ForeignKey(
        Order,
        on_delete=models.CASCADE,
        related_name='items',
        verbose_name='Заказ'
    )
    product = models.ForeignKey(Product, on_delete=models.PROTECT, verbose_name='Товар')
    quantity = models.PositiveIntegerField(default=1, verbose_name='Количество')
    price = models.DecimalField(max_digits=10, decimal_places=2, verbose_name='Цена товара')

    def __str__(self):
        return f'{self.product} x {self.quantity}'

    class Meta:
        verbose_name = 'Товар в заказе'
        verbose_name_plural = 'Товары в заказах'


class Review(models.Model):
    product = models.ForeignKey(Product, on_delete=models.CASCADE, verbose_name='Товар')
    customer = models.ForeignKey(UserProfile, on_delete=models.CASCADE, verbose_name='Покупатель')
    rating = models.PositiveIntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(5)],
        verbose_name='Оценка'
    )
    text = models.TextField(blank=True, null=True, verbose_name='Текст отзыва')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='Дата отзыва')

    def __str__(self):
        return f'{self.product} — {self.rating}/5'

    class Meta:
        verbose_name = 'Отзыв'
        verbose_name_plural = 'Отзывы'