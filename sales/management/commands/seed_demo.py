from datetime import datetime, time, timedelta
from decimal import Decimal

from django.contrib.auth.models import User
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from catalog.models import Car, CarOption, Manufacturer
from sales.models import Customer, Deal, Manager, PurchaseRequest, TestDrive

MANUFACTURERS = [
    ('Toyota', 'Япония', 1937, 'JTD', 'Японский производитель, один из крупнейших автопроизводителей мира.'),
    ('BMW', 'Германия', 1916, 'WBA', 'Немецкий производитель автомобилей премиум-класса.'),
    ('Kia', 'Южная Корея', 1944, 'KNA', 'Южнокорейский производитель доступных и надёжных автомобилей.'),
    ('Lada', 'Россия', 1966, 'XTA', 'Российская марка автомобилей АО «АвтоВАЗ».'),
    ('Hyundai', 'Южная Корея', 1967, 'KMH', 'Южнокорейская автомобилестроительная компания.'),
    ('Mercedes-Benz', 'Германия', 1926, 'WDD', 'Немецкая марка легковых автомобилей премиум-класса.'),
    ('Haval', 'Китай', 2013, 'LGW', 'Китайская марка кроссоверов и внедорожников.'),
    ('Volkswagen', 'Германия', 1937, 'WVW', 'Немецкий автопроизводитель, «народный автомобиль».'),
    ('Tesla', 'США', 2003, '5YJ', 'Американский производитель электромобилей.'),
]

OPTIONS = [
    'Климат-контроль', 'Подогрев сидений', 'Камера заднего вида', 'Парктроник',
    'Адаптивный круиз-контроль', 'Кожаный салон', 'Панорамная крыша', 'Светодиодные фары',
    'Мультимедиа с CarPlay/Android Auto', 'Бесключевой доступ', 'Полный привод',
    'Подогрев руля',
]

# марка, модель, год, кузов, топливо, КПП, объём, мощность, пробег, цвет, цена, опции (индексы)
CARS = [
    ('Toyota', 'Camry', 2024, 'sedan', 'petrol', 'automatic', '2.5', 200, 0, 'Белый перламутр', 4290000, [0, 1, 2, 7, 8, 9]),
    ('Toyota', 'RAV4', 2023, 'suv', 'hybrid', 'cvt', '2.5', 222, 0, 'Серебристый', 4650000, [0, 1, 2, 4, 10]),
    ('Toyota', 'Corolla', 2022, 'sedan', 'petrol', 'cvt', '1.6', 122, 35000, 'Серый', 2350000, [0, 2, 8]),
    ('BMW', 'X5 xDrive40i', 2023, 'suv', 'petrol', 'automatic', '3.0', 381, 0, 'Чёрный сапфир', 11900000, [0, 1, 2, 3, 4, 5, 6, 7, 9, 10, 11]),
    ('BMW', '320d', 2022, 'sedan', 'diesel', 'automatic', '2.0', 190, 28000, 'Синий', 5400000, [0, 1, 3, 5, 7]),
    ('Kia', 'Sportage', 2024, 'suv', 'petrol', 'automatic', '2.0', 150, 0, 'Зелёный', 3390000, [0, 1, 2, 8, 11]),
    ('Kia', 'Rio', 2021, 'sedan', 'petrol', 'automatic', '1.6', 123, 54000, 'Красный', 1590000, [1, 8]),
    ('Kia', 'K5', 2023, 'sedan', 'petrol', 'automatic', '2.5', 194, 0, 'Белый', 3150000, [0, 1, 2, 3, 7, 9]),
    ('Lada', 'Vesta SW Cross', 2025, 'wagon', 'petrol', 'cvt', '1.8', 122, 0, 'Оранжевый', 1750000, [1, 2, 8]),
    ('Lada', 'Niva Travel', 2024, 'suv', 'petrol', 'manual', '1.7', 80, 0, 'Тёмно-зелёный', 1290000, [1, 10]),
    ('Lada', 'Granta', 2025, 'sedan', 'petrol', 'manual', '1.6', 90, 0, 'Белый', 980000, [1]),
    ('Hyundai', 'Tucson', 2023, 'suv', 'petrol', 'automatic', '2.0', 150, 0, 'Серый металлик', 3590000, [0, 1, 2, 3, 8, 10]),
    ('Hyundai', 'i30', 2021, 'hatchback', 'petrol', 'automatic', '1.6', 128, 41000, 'Синий', 1890000, [0, 2, 8]),
    ('Mercedes-Benz', 'E 200', 2023, 'sedan', 'petrol', 'automatic', '2.0', 197, 0, 'Чёрный', 7800000, [0, 1, 2, 3, 4, 5, 7, 9]),
    ('Mercedes-Benz', 'GLE 450', 2022, 'suv', 'petrol', 'automatic', '3.0', 367, 18000, 'Белый', 9990000, [0, 1, 2, 3, 4, 5, 6, 7, 9, 10, 11]),
    ('Haval', 'Jolion', 2025, 'suv', 'petrol', 'robot', '1.5', 150, 0, 'Красный', 2199000, [0, 1, 2, 8]),
    ('Haval', 'F7', 2024, 'suv', 'petrol', 'robot', '2.0', 190, 0, 'Синий', 2899000, [0, 1, 2, 3, 6, 8, 10]),
    ('Volkswagen', 'Golf', 2020, 'hatchback', 'petrol', 'robot', '1.4', 150, 62000, 'Серый', 1950000, [0, 3, 8]),
    ('Volkswagen', 'Tiguan', 2022, 'suv', 'petrol', 'robot', '2.0', 180, 23000, 'Белый', 3750000, [0, 1, 2, 3, 10]),
    ('Tesla', 'Model 3', 2022, 'sedan', 'electric', 'automatic', None, 283, 15000, 'Красный', 4490000, [0, 1, 2, 4, 6, 9]),
]


def aware(days, hour, minute=0):
    day = timezone.localdate() + timedelta(days=days)
    return timezone.make_aware(datetime.combine(day, time(hour, minute)))


def set_dates(request, created_days_ago, updated_days_ago):
    PurchaseRequest.objects.filter(pk=request.pk).update(
        created_at=aware(-created_days_ago, 10, 30),
        updated_at=aware(-updated_days_ago, 16, 15),
    )


class Command(BaseCommand):
    help = 'Заполняет базу демонстрационными данными автосалона.'

    def add_arguments(self, parser):
        parser.add_argument('--reset', action='store_true', help='Удалить существующие данные перед заполнением.')

    @transaction.atomic
    def handle(self, *args, **options):
        if options['reset']:
            Deal.objects.all().delete()
            TestDrive.objects.all().delete()
            PurchaseRequest.objects.all().delete()
            Car.objects.all().delete()
            CarOption.objects.all().delete()
            Manufacturer.objects.all().delete()
            Customer.objects.all().delete()
            Manager.objects.all().delete()
            User.objects.filter(username__in=[
                'admin', 'manager', 'manager2', 'client', 'smirnova', 'kuznetsov', 'popova',
            ]).delete()
        elif Manufacturer.objects.exists():
            self.stdout.write(self.style.WARNING('Данные уже есть. Используйте --reset для пересоздания.'))
            return

        User.objects.create_superuser('admin', 'admin@example.com', 'admin', first_name='Администратор')

        managers = []
        for username, last, first, middle, phone in [
            ('manager', 'Соколов', 'Андрей', 'Николаевич', '+7 900 111-22-33'),
            ('manager2', 'Морозова', 'Ольга', 'Игоревна', '+7 900 444-55-66'),
        ]:
            user = User.objects.create_user(
                username, f'{username}@example.com', 'manager123',
                first_name=first, last_name=last, is_staff=True,
            )
            managers.append(Manager.objects.create(
                user=user, full_name=f'{last} {first} {middle}', phone=phone,
            ))
        sokolov, morozova = managers

        customers = {}
        for username, last, first, middle, phone in [
            ('client', 'Иванов', 'Пётр', 'Сергеевич', '+7 910 123-45-67'),
            ('smirnova', 'Смирнова', 'Анна', 'Викторовна', '+7 920 234-56-78'),
            ('kuznetsov', 'Кузнецов', 'Дмитрий', 'Олегович', '+7 930 345-67-89'),
            ('popova', 'Попова', 'Елена', 'Андреевна', '+7 950 456-78-90'),
        ]:
            user = User.objects.create_user(
                username, f'{username}@example.com', 'client123', first_name=first, last_name=last,
            )
            customers[username] = Customer.objects.create(
                user=user, full_name=f'{last} {first} {middle}', phone=phone, email=user.email,
            )

        manufacturers, wmi = {}, {}
        for name, country, year, code, description in MANUFACTURERS:
            manufacturers[name] = Manufacturer.objects.create(
                name=name, country=country, founded_year=year, description=description,
            )
            wmi[name] = code
        options = [CarOption.objects.create(name=name) for name in OPTIONS]

        cars = {}
        for index, (brand, model, year, body, fuel, gear, volume, power, mileage, color, price, opts) in enumerate(CARS, 1):
            car = Car.objects.create(
                manufacturer=manufacturers[brand], model=model, year=year,
                vin=f'{wmi[brand]}A{year % 100:02d}K{index:010d}',
                body_type=body, fuel_type=fuel, transmission=gear,
                engine_volume=Decimal(volume) if volume else None,
                power=power, mileage=mileage, color=color, price=Decimal(price),
                description=(
                    f'{brand} {model} {year} года в цвете «{color.lower()}». '
                    + ('Новый автомобиль с официальной гарантией производителя.' if mileage == 0
                       else 'Автомобиль с пробегом, прошёл диагностику в сервисном центре.')
                ),
            )
            car.options.set([options[i] for i in opts])
            cars[model] = car

        def sell(model, customer, manager, price, method, days_ago, number):
            car = cars[model]
            request = PurchaseRequest.objects.create(
                customer=customer, car=car, manager=manager,
                status=PurchaseRequest.Status.COMPLETED,
            )
            set_dates(request, days_ago + 6, days_ago)
            Deal.objects.create(
                contract_number=number, request=request, car=car, customer=customer,
                manager=manager, price=Decimal(price), payment_method=method,
                deal_date=timezone.localdate() - timedelta(days=days_ago),
            )
            car.status = Car.Status.SOLD
            car.save(update_fields=['status'])

        P = Deal.PaymentMethod
        sell('Rio', customers['popova'], morozova, 1550000, P.CASH, 75, 'ДКП-2026-0001')
        sell('Corolla', customers['kuznetsov'], sokolov, 2300000, P.CREDIT, 40, 'ДКП-2026-0002')
        sell('320d', customers['smirnova'], sokolov, 5350000, P.TRANSFER, 20, 'ДКП-2026-0003')
        sell('Golf', customers['kuznetsov'], morozova, 1900000, P.TRADE_IN, 8, 'ДКП-2026-0004')

        S = PurchaseRequest.Status
        r_new = PurchaseRequest.objects.create(
            customer=customers['client'], car=cars['Camry'], status=S.NEW,
            comment='Интересует покупка в кредит, первоначальный взнос 30%.',
        )
        r_work = PurchaseRequest.objects.create(
            customer=customers['smirnova'], car=cars['Sportage'], manager=sokolov, status=S.IN_PROGRESS,
            comment='Прошу перезвонить после 18:00.',
        )
        r_ok = PurchaseRequest.objects.create(
            customer=customers['popova'], car=cars['Tucson'], manager=morozova, status=S.APPROVED,
        )
        cars['Tucson'].status = Car.Status.RESERVED
        cars['Tucson'].save(update_fields=['status'])
        r_no = PurchaseRequest.objects.create(
            customer=customers['client'], car=cars['X5 xDrive40i'], manager=sokolov, status=S.REJECTED,
            comment='Рассматриваю обмен своего автомобиля по трейд-ин.',
        )

        for request, created, updated in [(r_no, 16, 12), (r_ok, 11, 4), (r_work, 6, 2), (r_new, 1, 1)]:
            set_dates(request, created, updated)

        T = TestDrive.Status
        TestDrive.objects.create(customer=customers['client'], car=cars['Camry'], scheduled_at=aware(2, 11), status=T.PLANNED)
        TestDrive.objects.create(customer=customers['kuznetsov'], car=cars['Jolion'], manager=sokolov, scheduled_at=aware(3, 15), status=T.PLANNED)
        TestDrive.objects.create(customer=customers['smirnova'], car=cars['Sportage'], manager=sokolov, scheduled_at=aware(-5, 12), status=T.DONE,
                                 comment='Клиенту понравилась динамика, обсуждаем комплектацию.')
        TestDrive.objects.create(customer=customers['popova'], car=cars['Tucson'], manager=morozova, scheduled_at=aware(-10, 16), status=T.DONE)
        TestDrive.objects.create(customer=customers['client'], car=cars['X5 xDrive40i'], scheduled_at=aware(-14, 10), status=T.CANCELLED)

        self.stdout.write(self.style.SUCCESS(
            f'Готово. Производителей: {Manufacturer.objects.count()}, машин: {Car.objects.count()}, '
            f'заявок: {PurchaseRequest.objects.count()}, сделок: {Deal.objects.count()}'
        ))
