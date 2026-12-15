from decimal import Decimal

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from .forms import CarForm
from .models import Car, Manufacturer


def make_car(manufacturer, **kwargs):
    data = dict(
        manufacturer=manufacturer, model='Camry', year=2024, vin='JTDAB4K0000000001',
        body_type=Car.BodyType.SEDAN, fuel_type=Car.FuelType.PETROL,
        transmission=Car.Transmission.AUTOMATIC, engine_volume=Decimal('2.5'),
        power=200, color='Белый', price=Decimal('4000000'),
    )
    data.update(kwargs)
    return Car.objects.create(**data)


class CatalogTests(TestCase):
    def setUp(self):
        self.toyota = Manufacturer.objects.create(name='Toyota', country='Япония')
        self.kia = Manufacturer.objects.create(name='Kia', country='Южная Корея')
        self.camry = make_car(self.toyota)
        self.rio = make_car(self.kia, model='Rio', vin='KNAAB4K0000000002', price=Decimal('1500000'))
        self.staff = User.objects.create_user('staff', password='pass12345', is_staff=True)
        self.client_user = User.objects.create_user('buyer', password='pass12345')

    def test_str(self):
        self.assertEqual(str(self.camry), 'Toyota Camry (2024)')

    def test_pages_available(self):
        for url in [
            reverse('catalog:home'), reverse('catalog:car_list'),
            self.camry.get_absolute_url(), reverse('catalog:manufacturer_list'),
            self.toyota.get_absolute_url(),
        ]:
            self.assertEqual(self.client.get(url).status_code, 200, url)

    def test_search_and_filter(self):
        response = self.client.get(reverse('catalog:car_list'), {'q': 'rio'})
        self.assertEqual(list(response.context['cars']), [self.rio])
        response = self.client.get(reverse('catalog:car_list'), {'manufacturer': self.toyota.pk})
        self.assertEqual(list(response.context['cars']), [self.camry])
        response = self.client.get(reverse('catalog:car_list'), {'price_max': '2000000'})
        self.assertEqual(list(response.context['cars']), [self.rio])

    def test_create_requires_staff(self):
        url = reverse('catalog:car_create')
        self.assertRedirects(self.client.get(url), f"{reverse('accounts:login')}?next={url}")
        self.client.login(username='buyer', password='pass12345')
        self.assertEqual(self.client.get(url).status_code, 403)
        self.client.login(username='staff', password='pass12345')
        self.assertEqual(self.client.get(url).status_code, 200)

    def test_staff_crud_manufacturer(self):
        self.client.login(username='staff', password='pass12345')
        self.client.post(reverse('catalog:manufacturer_create'), {'name': 'Lada', 'country': 'Россия'})
        lada = Manufacturer.objects.get(name='Lada')
        self.client.post(reverse('catalog:manufacturer_update', args=[lada.pk]), {'name': 'Lada', 'country': 'РФ'})
        lada.refresh_from_db()
        self.assertEqual(lada.country, 'РФ')
        self.client.post(reverse('catalog:manufacturer_delete', args=[lada.pk]))
        self.assertFalse(Manufacturer.objects.filter(name='Lada').exists())

    def test_manufacturer_with_cars_is_protected(self):
        self.client.login(username='staff', password='pass12345')
        self.client.post(reverse('catalog:manufacturer_delete', args=[self.toyota.pk]))
        self.assertTrue(Manufacturer.objects.filter(pk=self.toyota.pk).exists())


class CarFormTests(TestCase):
    def setUp(self):
        self.toyota = Manufacturer.objects.create(name='Toyota', country='Япония')

    def form(self, **overrides):
        data = {
            'manufacturer': self.toyota.pk, 'model': 'RAV4', 'year': 2024, 'vin': 'jtdab4k0000000003',
            'body_type': 'suv', 'fuel_type': 'petrol', 'transmission': 'automatic',
            'engine_volume': '2.0', 'power': 150, 'mileage': 0, 'color': 'Серый',
            'price': '3000000', 'status': 'available',
        }
        data.update(overrides)
        return CarForm(data=data)

    def test_valid_form_normalizes_vin(self):
        form = self.form()
        self.assertTrue(form.is_valid(), form.errors)
        self.assertEqual(form.cleaned_data['vin'], 'JTDAB4K0000000003')

    def test_invalid_vin(self):
        self.assertIn('vin', self.form(vin='ABC').errors)
        self.assertIn('vin', self.form(vin='JTDAB4K000000000O').errors)  # буква O запрещена

    def test_engine_volume_rules(self):
        self.assertIn('engine_volume', self.form(engine_volume='').errors)
        self.assertIn('engine_volume', self.form(fuel_type='electric').errors)
        self.assertTrue(self.form(fuel_type='electric', engine_volume='').is_valid())

    def test_future_year_rejected(self):
        self.assertIn('year', self.form(year=2100).errors)
