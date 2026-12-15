from datetime import timedelta

from django import forms
from django.utils import timezone

from catalog.models import Car

from .models import Deal, PurchaseRequest, TestDrive

# часы работы для тест-драйвов
WORK_HOUR_START = 9
WORK_HOUR_END = 19
MAX_DAYS_AHEAD = 60


class DateTimeLocalInput(forms.DateTimeInput):
    input_type = 'datetime-local'

    def __init__(self, **kwargs):
        super().__init__(format='%Y-%m-%dT%H:%M', **kwargs)


class PurchaseRequestForm(forms.ModelForm):
    class Meta:
        model = PurchaseRequest
        fields = ['comment']
        widgets = {
            'comment': forms.Textarea(attrs={
                'rows': 4,
                'placeholder': 'Например: интересует покупка в кредит, удобное время для звонка…',
            }),
        }

    def __init__(self, *args, car=None, customer=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.car = car
        self.customer = customer

    def clean(self):
        cleaned = super().clean()
        if self.car.status == Car.Status.SOLD:
            raise forms.ValidationError('Этот автомобиль уже продан.')
        active = PurchaseRequest.objects.filter(
            customer=self.customer,
            car=self.car,
            status__in=[
                PurchaseRequest.Status.NEW,
                PurchaseRequest.Status.IN_PROGRESS,
                PurchaseRequest.Status.APPROVED,
            ],
        )
        if active.exists():
            raise forms.ValidationError(
                'У вас уже есть активная заявка на этот автомобиль.'
            )
        return cleaned


class RequestProcessForm(forms.ModelForm):
    class Meta:
        model = PurchaseRequest
        fields = ['manager', 'status']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # статус "завершена" ставится только когда оформляют сделку
        self.fields['status'].choices = [
            choice for choice in PurchaseRequest.Status.choices
            if choice[0] != PurchaseRequest.Status.COMPLETED
        ]

    def clean(self):
        cleaned = super().clean()
        status = cleaned.get('status')
        car = self.instance.car
        if status == PurchaseRequest.Status.APPROVED:
            if car.status == Car.Status.SOLD:
                self.add_error('status', 'Автомобиль уже продан, заявку нельзя одобрить.')
            other = (
                PurchaseRequest.objects
                .filter(car=car, status=PurchaseRequest.Status.APPROVED)
                .exclude(pk=self.instance.pk)
                .first()
            )
            if other:
                self.add_error(
                    'status',
                    f'Автомобиль уже забронирован по заявке №{other.pk}.',
                )
            if not cleaned.get('manager'):
                self.add_error('manager', 'Для одобрения заявки назначьте менеджера.')
        return cleaned


class BaseTestDriveForm(forms.ModelForm):
    car = None  # задаётся в наследниках

    def get_car(self):
        return self.car

    def clean_scheduled_at(self):
        value = self.cleaned_data['scheduled_at']
        local = timezone.localtime(value)
        if not (WORK_HOUR_START <= local.hour < WORK_HOUR_END):
            raise forms.ValidationError(
                f'Тест-драйвы проводятся с {WORK_HOUR_START}:00 до {WORK_HOUR_END}:00.'
            )
        return value

    def clean(self):
        cleaned = super().clean()
        when = cleaned.get('scheduled_at')
        car = self.get_car()
        if car and car.status == Car.Status.SOLD:
            raise forms.ValidationError('Автомобиль продан, тест-драйв невозможен.')
        if when and car:
            busy = TestDrive.objects.filter(
                car=car,
                status=TestDrive.Status.PLANNED,
                scheduled_at__gt=when - timedelta(hours=1),
                scheduled_at__lt=when + timedelta(hours=1),
            ).exclude(pk=self.instance.pk)
            if busy.exists():
                self.add_error(
                    'scheduled_at',
                    'На это время автомобиль уже занят. Выберите другое время '
                    '(между тест-драйвами должен быть минимум час).',
                )
        return cleaned


class TestDriveForm(BaseTestDriveForm):
    class Meta:
        model = TestDrive
        fields = ['scheduled_at', 'comment']
        widgets = {
            'scheduled_at': DateTimeLocalInput(),
            'comment': forms.Textarea(attrs={'rows': 3}),
        }

    def __init__(self, *args, car=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.car = car

    def clean_scheduled_at(self):
        value = super().clean_scheduled_at()
        now = timezone.now()
        if value <= now:
            raise forms.ValidationError('Дата тест-драйва должна быть в будущем.')
        if value > now + timedelta(days=MAX_DAYS_AHEAD):
            raise forms.ValidationError(
                f'Запись возможна не более чем на {MAX_DAYS_AHEAD} дней вперёд.'
            )
        return value


class TestDriveProcessForm(BaseTestDriveForm):
    class Meta:
        model = TestDrive
        fields = ['manager', 'scheduled_at', 'status', 'comment']
        widgets = {
            'scheduled_at': DateTimeLocalInput(),
            'comment': forms.Textarea(attrs={'rows': 3}),
        }

    def get_car(self):
        return self.instance.car


class DealForm(forms.ModelForm):
    class Meta:
        model = Deal
        fields = ['contract_number', 'manager', 'price', 'payment_method', 'deal_date']
        widgets = {'deal_date': forms.DateInput(attrs={'type': 'date'}, format='%Y-%m-%d')}

    def clean_contract_number(self):
        return self.cleaned_data['contract_number'].strip().upper()

    def clean_price(self):
        price = self.cleaned_data['price']
        if price <= 0:
            raise forms.ValidationError('Цена должна быть больше нуля.')
        return price

    def clean_deal_date(self):
        deal_date = self.cleaned_data['deal_date']
        if deal_date > timezone.localdate():
            raise forms.ValidationError('Дата сделки не может быть в будущем.')
        return deal_date


class RequestFilterForm(forms.Form):
    status = forms.ChoiceField(
        label='Статус', required=False,
        choices=[('', 'Все статусы')] + PurchaseRequest.Status.choices,
    )
    q = forms.CharField(
        label='Поиск', required=False,
        widget=forms.TextInput(attrs={'placeholder': 'Покупатель или автомобиль'}),
    )


class DealFilterForm(forms.Form):
    q = forms.CharField(
        label='Поиск', required=False,
        widget=forms.TextInput(attrs={'placeholder': 'Договор, покупатель, автомобиль'}),
    )
    date_from = forms.DateField(
        label='С', required=False, widget=forms.DateInput(attrs={'type': 'date'}),
    )
    date_to = forms.DateField(
        label='По', required=False, widget=forms.DateInput(attrs={'type': 'date'}),
    )
    payment_method = forms.ChoiceField(
        label='Оплата', required=False,
        choices=[('', 'Любой способ оплаты')] + Deal.PaymentMethod.choices,
    )
