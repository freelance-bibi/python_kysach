import re

from django import forms
from django.utils import timezone

from .models import Car, Manufacturer

# VIN: 17 символов, латиница без I, O, Q и цифры
VIN_RE = re.compile(r'^[A-HJ-NPR-Z0-9]{17}$')


class ManufacturerForm(forms.ModelForm):
    class Meta:
        model = Manufacturer
        fields = ['name', 'country', 'founded_year', 'description']
        widgets = {'description': forms.Textarea(attrs={'rows': 4})}

    def clean_name(self):
        return self.cleaned_data['name'].strip()

    def clean_founded_year(self):
        year = self.cleaned_data.get('founded_year')
        if year and year > timezone.localdate().year:
            raise forms.ValidationError('Год основания не может быть больше текущего года.')
        if year and year < 1800:
            raise forms.ValidationError('Укажите год не ранее 1800.')
        return year


class CarForm(forms.ModelForm):
    class Meta:
        model = Car
        fields = [
            'manufacturer', 'model', 'year', 'vin', 'body_type', 'fuel_type',
            'transmission', 'engine_volume', 'power', 'mileage', 'color', 'price',
            'status', 'options', 'description',
        ]
        widgets = {
            'options': forms.CheckboxSelectMultiple,
            'description': forms.Textarea(attrs={'rows': 4}),
        }
        help_texts = {
            'vin': '17 символов: латинские буквы (кроме I, O, Q) и цифры.',
            'engine_volume': 'Для электромобиля оставьте поле пустым.',
        }

    def clean_vin(self):
        vin = self.cleaned_data['vin'].strip().upper()
        if not VIN_RE.match(vin):
            raise forms.ValidationError(
                'VIN должен состоять из 17 символов: цифры и латинские буквы, кроме I, O, Q.'
            )
        return vin

    def clean_year(self):
        year = self.cleaned_data['year']
        if year > timezone.localdate().year + 1:
            raise forms.ValidationError('Год выпуска не может быть больше следующего года.')
        return year

    def clean_power(self):
        power = self.cleaned_data['power']
        if power == 0 or power > 2000:
            raise forms.ValidationError('Мощность должна быть в диапазоне 1–2000 л.с.')
        return power

    def clean(self):
        cleaned = super().clean()
        fuel = cleaned.get('fuel_type')
        volume = cleaned.get('engine_volume')
        if fuel == Car.FuelType.ELECTRIC and volume:
            self.add_error('engine_volume', 'У электромобиля нет объёма двигателя.')
        elif fuel and fuel != Car.FuelType.ELECTRIC and not volume:
            self.add_error('engine_volume', 'Укажите объём двигателя.')
        elif volume is not None and not (0.6 <= float(volume) <= 8.0):
            self.add_error('engine_volume', 'Объём двигателя должен быть от 0,6 до 8,0 л.')
        return cleaned


class CarFilterForm(forms.Form):
    q = forms.CharField(
        label='Поиск', required=False,
        widget=forms.TextInput(attrs={'placeholder': 'Марка, модель, цвет или VIN'}),
    )
    manufacturer = forms.ModelChoiceField(
        label='Производитель', queryset=Manufacturer.objects.all(), required=False,
        empty_label='Все производители',
    )
    body_type = forms.ChoiceField(
        label='Кузов', required=False, choices=[('', 'Любой кузов')] + Car.BodyType.choices,
    )
    status = forms.ChoiceField(
        label='Статус', required=False, choices=[('', 'Любой статус')] + Car.Status.choices,
    )
    price_min = forms.DecimalField(
        label='Цена от', required=False, min_value=0,
        widget=forms.NumberInput(attrs={'placeholder': 'от, ₽'}),
    )
    price_max = forms.DecimalField(
        label='Цена до', required=False, min_value=0,
        widget=forms.NumberInput(attrs={'placeholder': 'до, ₽'}),
    )

    def clean(self):
        cleaned = super().clean()
        low, high = cleaned.get('price_min'), cleaned.get('price_max')
        if low is not None and high is not None and low > high:
            raise forms.ValidationError('Минимальная цена больше максимальной.')
        return cleaned
