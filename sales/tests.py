from datetime import datetime, time, timedelta
from decimal import Decimal

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from catalog.models import Car, Manufacturer

from .models import Customer, Deal, Manager, PurchaseRequest, TestDrive


class SalesProcessTests(TestCase):
    def setUp(self):
        brand = Manufacturer.objects.create(name='Kia', country='Южная Корея')
        self.car = Car.objects.create(
            manufacturer=brand, model='Sportage', year=2024, vin='KNAAB4K0000000001',
            body_type='suv', fuel_type='petrol', transmission='automatic',
            engine_volume=Decimal('2.0'), power=150, color='Зелёный', price=Decimal('3390000'),
        )
        self.buyer = User.objects.create_user('buyer', password='pass12345', first_name='Пётр', last_name='Иванов')
        self.customer = Customer.objects.create(user=self.buyer, full_name='Иванов Пётр', phone='+79001234567')
        self.other = User.objects.create_user('other', password='pass12345')
        Customer.objects.create(user=self.other, full_name='Другой покупатель')
        staff = User.objects.create_user('staff', password='pass12345', is_staff=True)
        self.manager = Manager.objects.create(user=staff, full_name='Соколов Андрей')

    def test_full_purchase_process(self):
        # покупатель оставляет заявку
        self.client.login(username='buyer', password='pass12345')
        self.client.post(reverse('sales:request_create', args=[self.car.pk]), {'comment': 'Хочу купить'})
        pr = PurchaseRequest.objects.get()
        self.assertEqual(pr.status, PurchaseRequest.Status.NEW)
        self.assertEqual(pr.customer, self.customer)

        # менеджер одобряет, машина бронируется
        self.client.login(username='staff', password='pass12345')
        self.client.post(reverse('sales:request_process', args=[pr.pk]),
                         {'manager': self.manager.pk, 'status': 'approved'})
        pr.refresh_from_db()
        self.car.refresh_from_db()
        self.assertEqual(pr.status, PurchaseRequest.Status.APPROVED)
        self.assertEqual(self.car.status, Car.Status.RESERVED)

        # оформляем сделку
        response = self.client.post(reverse('sales:deal_create', args=[pr.pk]), {
            'contract_number': 'дкп-1', 'manager': self.manager.pk, 'price': '3300000',
            'payment_method': 'cash', 'deal_date': timezone.localdate().isoformat(),
        })
        deal = Deal.objects.get()
        self.assertRedirects(response, deal.get_absolute_url())
        self.assertEqual(deal.contract_number, 'ДКП-1')
        pr.refresh_from_db()
        self.car.refresh_from_db()
        self.assertEqual(pr.status, PurchaseRequest.Status.COMPLETED)
        self.assertEqual(self.car.status, Car.Status.SOLD)

        # сделка есть в истории продаж
        response = self.client.get(reverse('sales:deal_list'))
        self.assertContains(response, 'ДКП-1')
        self.assertEqual(response.context['totals']['revenue'], Decimal('3300000'))

    def test_duplicate_request_rejected(self):
        self.client.login(username='buyer', password='pass12345')
        url = reverse('sales:request_create', args=[self.car.pk])
        self.client.post(url, {'comment': ''})
        response = self.client.post(url, {'comment': ''})
        self.assertContains(response, 'уже есть активная заявка')
        self.assertEqual(PurchaseRequest.objects.count(), 1)

    def test_request_for_sold_car_rejected(self):
        self.car.status = Car.Status.SOLD
        self.car.save()
        self.client.login(username='buyer', password='pass12345')
        response = self.client.post(reverse('sales:request_create', args=[self.car.pk]), {'comment': ''})
        self.assertContains(response, 'уже продан')
        self.assertFalse(PurchaseRequest.objects.exists())

    def test_deal_only_for_approved_request(self):
        pr = PurchaseRequest.objects.create(customer=self.customer, car=self.car)
        self.client.login(username='staff', password='pass12345')
        response = self.client.get(reverse('sales:deal_create', args=[pr.pk]))
        self.assertRedirects(response, pr.get_absolute_url())

    def test_customer_sees_only_own_requests(self):
        PurchaseRequest.objects.create(customer=self.customer, car=self.car)
        self.client.login(username='other', password='pass12345')
        response = self.client.get(reverse('sales:request_list'))
        self.assertEqual(len(response.context['requests']), 0)
        pr = PurchaseRequest.objects.get()
        self.assertEqual(self.client.get(pr.get_absolute_url()).status_code, 404)

    def test_history_requires_staff(self):
        self.client.login(username='buyer', password='pass12345')
        self.assertEqual(self.client.get(reverse('sales:deal_list')).status_code, 403)


class TestDriveTests(TestCase):
    def setUp(self):
        brand = Manufacturer.objects.create(name='Haval', country='Китай')
        self.car = Car.objects.create(
            manufacturer=brand, model='Jolion', year=2025, vin='LGWAB4K0000000001',
            body_type='suv', fuel_type='petrol', transmission='robot',
            engine_volume=Decimal('1.5'), power=150, color='Красный', price=Decimal('2199000'),
        )
        User.objects.create_user('buyer', password='pass12345')
        self.client.login(username='buyer', password='pass12345')
        self.url = reverse('sales:testdrive_create', args=[self.car.pk])

    def slot(self, days, hour):
        day = timezone.localdate() + timedelta(days=days)
        return datetime.combine(day, time(hour, 0)).strftime('%Y-%m-%dT%H:%M')

    def test_booking(self):
        self.client.post(self.url, {'scheduled_at': self.slot(1, 11)})
        self.assertEqual(TestDrive.objects.count(), 1)

    def test_past_date_and_off_hours_rejected(self):
        response = self.client.post(self.url, {'scheduled_at': self.slot(-1, 11)})
        self.assertContains(response, 'должна быть в будущем')
        response = self.client.post(self.url, {'scheduled_at': self.slot(1, 22)})
        self.assertContains(response, 'Тест-драйвы проводятся')
        self.assertFalse(TestDrive.objects.exists())

    def test_busy_slot_rejected(self):
        self.client.post(self.url, {'scheduled_at': self.slot(1, 11)})
        response = self.client.post(self.url, {'scheduled_at': self.slot(1, 11)})
        self.assertContains(response, 'уже занят')
        self.assertEqual(TestDrive.objects.count(), 1)
