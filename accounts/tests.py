from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from sales.models import Customer


class RegistrationTests(TestCase):
    url = reverse('accounts:register')

    def test_registration_creates_customer_and_logs_in(self):
        response = self.client.post(self.url, {
            'full_name': 'Петров Иван Сергеевич', 'phone': '+7 (900) 123-45-67', 'password': '1',
        })
        self.assertRedirects(response, reverse('catalog:car_list'))
        customer = Customer.objects.get(user__username='79001234567')
        self.assertEqual(customer.full_name, 'Петров Иван Сергеевич')
        self.assertEqual(int(self.client.session['_auth_user_id']), customer.user.pk)

    def test_login_by_phone_in_any_format(self):
        self.client.post(self.url, {'full_name': 'Петров Иван', 'phone': '89001234567', 'password': '1'})
        self.client.post(reverse('accounts:logout'))
        response = self.client.post(reverse('accounts:login'), {'username': '+7 900 123 45 67', 'password': '1'})
        self.assertRedirects(response, reverse('catalog:home'))

    def test_invalid_data(self):
        User.objects.create_user('79001234567', password='1')
        response = self.client.post(self.url, {'full_name': '', 'phone': '8 900 123-45-67', 'password': ''})
        self.assertContains(response, 'Этот телефон уже зарегистрирован')
        response = self.client.post(self.url, {'full_name': 'Иван', 'phone': '123', 'password': '1'})
        self.assertContains(response, 'не меньше 10 цифр')
        self.assertEqual(User.objects.count(), 1)

    def test_login_logout(self):
        User.objects.create_user('ivan', password='pass12345')
        response = self.client.post(reverse('accounts:login'), {'username': 'ivan', 'password': 'pass12345'})
        self.assertRedirects(response, reverse('catalog:home'))
        response = self.client.post(reverse('accounts:logout'))
        self.assertRedirects(response, reverse('catalog:home'))
