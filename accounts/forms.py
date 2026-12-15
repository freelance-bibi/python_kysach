import re

from django import forms
from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth.models import User
from django.db import transaction

from sales.models import Customer


def normalize_phone(value):
    digits = re.sub(r'\D', '', value or '')
    if len(digits) == 11 and digits.startswith('8'):
        digits = '7' + digits[1:]
    return digits


class RegistrationForm(forms.Form):
    full_name = forms.CharField(label='ФИО', max_length=150)
    phone = forms.CharField(
        label='Телефон', max_length=20,
        widget=forms.TextInput(attrs={'placeholder': '+7 900 123-45-67'}),
    )
    password = forms.CharField(label='Пароль', widget=forms.PasswordInput)

    def clean_full_name(self):
        return ' '.join(self.cleaned_data['full_name'].split())

    def clean_phone(self):
        phone = normalize_phone(self.cleaned_data['phone'])
        if len(phone) < 10:
            raise forms.ValidationError('Введите номер телефона (не меньше 10 цифр).')
        if User.objects.filter(username=phone).exists():
            raise forms.ValidationError('Этот телефон уже зарегистрирован.')
        return phone

    @transaction.atomic
    def save(self):
        data = self.cleaned_data
        user = User.objects.create_user(
            username=data['phone'], password=data['password'], first_name=data['full_name'],
        )
        Customer.objects.create(user=user, full_name=data['full_name'], phone=data['phone'])
        return user


class LoginForm(AuthenticationForm):
    def clean_username(self):
        username = self.cleaned_data['username'].strip()
        phone = normalize_phone(username)
        if len(phone) >= 10 and User.objects.filter(username=phone).exists():
            return phone
        return username
