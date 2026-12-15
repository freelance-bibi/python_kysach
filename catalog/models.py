from django.core.validators import MinValueValidator
from django.db import models
from django.urls import reverse


class Manufacturer(models.Model):
    name = models.CharField('Название', max_length=100, unique=True)
    country = models.CharField('Страна', max_length=100)
    founded_year = models.PositiveIntegerField('Год основания', null=True, blank=True)
    description = models.TextField('Описание', blank=True)

    class Meta:
        ordering = ['name']
        verbose_name = 'Производитель'
        verbose_name_plural = 'Производители'

    def __str__(self):
        return self.name

    def get_absolute_url(self):
        return reverse('catalog:manufacturer_detail', args=[self.pk])


class CarOption(models.Model):
    name = models.CharField('Название опции', max_length=100, unique=True)

    class Meta:
        ordering = ['name']
        verbose_name = 'Опция комплектации'
        verbose_name_plural = 'Опции комплектации'

    def __str__(self):
        return self.name


class Car(models.Model):
    class BodyType(models.TextChoices):
        SEDAN = 'sedan', 'Седан'
        HATCHBACK = 'hatchback', 'Хэтчбек'
        WAGON = 'wagon', 'Универсал'
        SUV = 'suv', 'Кроссовер / внедорожник'
        COUPE = 'coupe', 'Купе'
        MINIVAN = 'minivan', 'Минивэн'
        PICKUP = 'pickup', 'Пикап'

    class FuelType(models.TextChoices):
        PETROL = 'petrol', 'Бензин'
        DIESEL = 'diesel', 'Дизель'
        HYBRID = 'hybrid', 'Гибрид'
        ELECTRIC = 'electric', 'Электро'

    class Transmission(models.TextChoices):
        MANUAL = 'manual', 'Механика'
        AUTOMATIC = 'automatic', 'Автомат'
        ROBOT = 'robot', 'Робот'
        CVT = 'cvt', 'Вариатор'

    class Status(models.TextChoices):
        AVAILABLE = 'available', 'В наличии'
        RESERVED = 'reserved', 'Забронирован'
        SOLD = 'sold', 'Продан'

    manufacturer = models.ForeignKey(
        Manufacturer,
        on_delete=models.PROTECT,
        related_name='cars',
        verbose_name='Производитель',
    )
    model = models.CharField('Модель', max_length=100)
    year = models.PositiveIntegerField('Год выпуска', validators=[MinValueValidator(1950)])
    vin = models.CharField('VIN-номер', max_length=17, unique=True)
    body_type = models.CharField('Тип кузова', max_length=20, choices=BodyType.choices)
    fuel_type = models.CharField('Тип топлива', max_length=20, choices=FuelType.choices)
    transmission = models.CharField('Коробка передач', max_length=20, choices=Transmission.choices)
    engine_volume = models.DecimalField(
        'Объём двигателя, л', max_digits=3, decimal_places=1, null=True, blank=True,
    )
    power = models.PositiveIntegerField('Мощность, л.с.')
    mileage = models.PositiveIntegerField('Пробег, км', default=0)
    color = models.CharField('Цвет', max_length=50)
    price = models.DecimalField(
        'Цена, руб.', max_digits=12, decimal_places=2, validators=[MinValueValidator(1)],
    )
    status = models.CharField(
        'Статус', max_length=20, choices=Status.choices, default=Status.AVAILABLE,
    )
    options = models.ManyToManyField(
        CarOption, blank=True, related_name='cars', verbose_name='Опции комплектации',
    )
    description = models.TextField('Описание', blank=True)
    created_at = models.DateTimeField('Добавлен', auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Автомобиль'
        verbose_name_plural = 'Автомобили'

    def __str__(self):
        return f'{self.manufacturer} {self.model} ({self.year})'

    def get_absolute_url(self):
        return reverse('catalog:car_detail', args=[self.pk])

    @property
    def is_available(self):
        return self.status == self.Status.AVAILABLE
    
    