from django.conf import settings
from django.db import models
from django.urls import reverse
from django.utils import timezone

from catalog.models import Car


class Customer(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='customer',
        verbose_name='Учётная запись',
    )
    full_name = models.CharField('ФИО', max_length=150)
    phone = models.CharField('Телефон', max_length=20, blank=True)
    email = models.EmailField('E-mail', blank=True)

    class Meta:
        ordering = ['full_name']
        verbose_name = 'Покупатель'
        verbose_name_plural = 'Покупатели'

    def __str__(self):
        return self.full_name


class Manager(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='manager',
        verbose_name='Учётная запись',
    )
    full_name = models.CharField('ФИО', max_length=150)
    phone = models.CharField('Телефон', max_length=20)
    position = models.CharField('Должность', max_length=100, default='Менеджер по продажам')

    class Meta:
        ordering = ['full_name']
        verbose_name = 'Менеджер'
        verbose_name_plural = 'Менеджеры'

    def __str__(self):
        return self.full_name


class PurchaseRequest(models.Model):
    class Status(models.TextChoices):
        NEW = 'new', 'Новая'
        IN_PROGRESS = 'in_progress', 'В работе'
        APPROVED = 'approved', 'Одобрена'
        REJECTED = 'rejected', 'Отклонена'
        COMPLETED = 'completed', 'Завершена сделкой'

    customer = models.ForeignKey(
        Customer, on_delete=models.CASCADE, related_name='requests', verbose_name='Покупатель',
    )
    car = models.ForeignKey(
        Car, on_delete=models.PROTECT, related_name='purchase_requests', verbose_name='Автомобиль',
    )
    manager = models.ForeignKey(
        Manager,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='requests',
        verbose_name='Ответственный менеджер',
    )
    comment = models.TextField('Комментарий покупателя', blank=True)
    status = models.CharField('Статус', max_length=20, choices=Status.choices, default=Status.NEW)
    created_at = models.DateTimeField('Создана', auto_now_add=True)
    updated_at = models.DateTimeField('Изменена', auto_now=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Заявка на покупку'
        verbose_name_plural = 'Заявки на покупку'

    def __str__(self):
        return f'Заявка №{self.pk} ({self.car})'

    def get_absolute_url(self):
        return reverse('sales:request_detail', args=[self.pk])

    @property
    def can_make_deal(self):
        return self.status == self.Status.APPROVED and self.car.status != Car.Status.SOLD


class TestDrive(models.Model):
    class Status(models.TextChoices):
        PLANNED = 'planned', 'Запланирован'
        DONE = 'done', 'Проведён'
        CANCELLED = 'cancelled', 'Отменён'

    customer = models.ForeignKey(
        Customer, on_delete=models.CASCADE, related_name='test_drives', verbose_name='Покупатель',
    )
    car = models.ForeignKey(
        Car, on_delete=models.CASCADE, related_name='test_drives', verbose_name='Автомобиль',
    )
    manager = models.ForeignKey(
        Manager,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='test_drives',
        verbose_name='Сопровождающий менеджер',
    )
    scheduled_at = models.DateTimeField('Дата и время')
    status = models.CharField(
        'Статус', max_length=20, choices=Status.choices, default=Status.PLANNED,
    )
    comment = models.TextField('Комментарий', blank=True)

    class Meta:
        ordering = ['-scheduled_at']
        verbose_name = 'Тест-драйв'
        verbose_name_plural = 'Тест-драйвы'

    def __str__(self):
        local = timezone.localtime(self.scheduled_at)
        return f'Тест-драйв {self.car}, {local:%d.%m.%Y %H:%M}'


class Deal(models.Model):
    class PaymentMethod(models.TextChoices):
        CASH = 'cash', 'Наличные'
        TRANSFER = 'transfer', 'Безналичный расчёт'
        CREDIT = 'credit', 'Автокредит'
        TRADE_IN = 'trade_in', 'Трейд-ин с доплатой'

    contract_number = models.CharField('Номер договора', max_length=30, unique=True)
    request = models.OneToOneField(
        PurchaseRequest,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='deal',
        verbose_name='Заявка',
    )
    car = models.OneToOneField(
        Car, on_delete=models.PROTECT, related_name='deal', verbose_name='Автомобиль',
    )
    customer = models.ForeignKey(
        Customer, on_delete=models.PROTECT, related_name='deals', verbose_name='Покупатель',
    )
    manager = models.ForeignKey(
        Manager, on_delete=models.PROTECT, related_name='deals', verbose_name='Менеджер',
    )
    price = models.DecimalField('Итоговая цена, руб.', max_digits=12, decimal_places=2)
    payment_method = models.CharField(
        'Способ оплаты', max_length=20, choices=PaymentMethod.choices,
    )
    deal_date = models.DateField('Дата сделки', default=timezone.localdate)

    class Meta:
        ordering = ['-deal_date', '-pk']
        verbose_name = 'Сделка'
        verbose_name_plural = 'Сделки'

    def __str__(self):
        return f'Договор {self.contract_number} ({self.car})'

    def get_absolute_url(self):
        return reverse('sales:deal_detail', args=[self.pk])
