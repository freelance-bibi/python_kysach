from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.messages.views import SuccessMessageMixin
from django.db import transaction
from django.db.models import Count, Q, Sum
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse_lazy
from django.utils import timezone
from django.views.generic import (
    CreateView, DeleteView, DetailView, ListView, UpdateView,
)

from catalog.mixins import StaffRequiredMixin
from catalog.models import Car

from .forms import (
    DealFilterForm, DealForm, PurchaseRequestForm, RequestFilterForm,
    RequestProcessForm, TestDriveForm, TestDriveProcessForm,
)
from .models import Customer, Deal, PurchaseRequest, TestDrive

ACTIVE_STATUSES = [
    PurchaseRequest.Status.NEW,
    PurchaseRequest.Status.IN_PROGRESS,
    PurchaseRequest.Status.APPROVED,
]


def get_or_create_customer(user):
    customer = getattr(user, 'customer', None)
    if customer is None:
        customer = Customer.objects.create(
            user=user,
            full_name=user.get_full_name() or user.username,
            email=user.email,
        )
    return customer


class CustomerActionMixin(LoginRequiredMixin):
    def dispatch(self, request, *args, **kwargs):
        if not request.user.is_authenticated:
            return self.handle_no_permission()
        self.car = get_object_or_404(Car, pk=kwargs['car_pk'])
        if request.user.is_staff:
            messages.warning(
                request,
                'Сотрудники оформляют заявки от имени клиентов через административную панель.',
            )
            return redirect(self.car.get_absolute_url())
        self.customer = get_or_create_customer(request.user)
        return super().dispatch(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['car'] = self.car
        return context


class OwnOrStaffQuerysetMixin(LoginRequiredMixin):
    def get_queryset(self):
        queryset = super().get_queryset()
        if self.request.user.is_staff:
            return queryset
        return queryset.filter(customer__user=self.request.user)


class RequestCreateView(CustomerActionMixin, CreateView):
    model = PurchaseRequest
    form_class = PurchaseRequestForm
    template_name = 'sales/car_action_form.html'
    extra_context = {
        'title': 'Заявка на покупку автомобиля',
        'submit_label': 'Отправить заявку',
        'hint': 'Менеджер автосалона рассмотрит заявку и свяжется с вами для оформления покупки.',
    }

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs.update(car=self.car, customer=self.customer)
        return kwargs

    def form_valid(self, form):
        form.instance.car = self.car
        form.instance.customer = self.customer
        messages.success(
            self.request,
            'Заявка отправлена. Менеджер свяжется с вами в ближайшее время.',
        )
        return super().form_valid(form)


class RequestListView(OwnOrStaffQuerysetMixin, ListView):
    model = PurchaseRequest
    template_name = 'sales/request_list.html'
    context_object_name = 'requests'

    def get_queryset(self):
        queryset = super().get_queryset().select_related(
            'customer', 'manager', 'car', 'car__manufacturer',
        )
        self.filter_form = RequestFilterForm(self.request.GET or None)
        if self.filter_form.is_valid():
            data = self.filter_form.cleaned_data
            if data['status']:
                queryset = queryset.filter(status=data['status'])
            if data['q']:
                q = data['q'].strip()
                queryset = queryset.filter(
                    Q(customer__full_name__icontains=q)
                    | Q(car__model__icontains=q)
                    | Q(car__manufacturer__name__icontains=q)
                )
        return queryset

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['filter_form'] = self.filter_form
        return context


class RequestDetailView(OwnOrStaffQuerysetMixin, DetailView):
    model = PurchaseRequest
    template_name = 'sales/request_detail.html'
    context_object_name = 'purchase_request'


class RequestProcessView(StaffRequiredMixin, SuccessMessageMixin, UpdateView):
    model = PurchaseRequest
    form_class = RequestProcessForm
    template_name = 'sales/request_process.html'
    context_object_name = 'purchase_request'
    success_message = 'Заявка обновлена.'

    def dispatch(self, request, *args, **kwargs):
        if request.user.is_authenticated and request.user.is_staff:
            obj = self.get_object()
            if obj.status == PurchaseRequest.Status.COMPLETED:
                messages.warning(request, 'По заявке уже оформлена сделка.')
                return redirect(obj.get_absolute_url())
        return super().dispatch(request, *args, **kwargs)

    def get_initial(self):
        initial = super().get_initial()
        manager = getattr(self.request.user, 'manager', None)
        if manager and not self.object.manager:
            initial['manager'] = manager
        return initial

    @transaction.atomic
    def form_valid(self, form):
        response = super().form_valid(form)
        car = self.object.car
        # если одобрили - бронируем машину, если нет - снимаем бронь
        if self.object.status == PurchaseRequest.Status.APPROVED and car.is_available:
            car.status = Car.Status.RESERVED
            car.save(update_fields=['status'])
        elif self.object.status != PurchaseRequest.Status.APPROVED and car.status == Car.Status.RESERVED:
            has_other = PurchaseRequest.objects.filter(
                car=car, status=PurchaseRequest.Status.APPROVED,
            ).exists()
            if not has_other:
                car.status = Car.Status.AVAILABLE
                car.save(update_fields=['status'])
        return response


class RequestDeleteView(OwnOrStaffQuerysetMixin, DeleteView):
    model = PurchaseRequest
    template_name = 'confirm_delete.html'
    success_url = reverse_lazy('sales:request_list')

    def get_queryset(self):
        queryset = super().get_queryset().exclude(status=PurchaseRequest.Status.COMPLETED)
        if not self.request.user.is_staff:
            queryset = queryset.filter(status=PurchaseRequest.Status.NEW)
        return queryset

    @transaction.atomic
    def form_valid(self, form):
        car = self.object.car
        was_approved = self.object.status == PurchaseRequest.Status.APPROVED
        response = super().form_valid(form)
        if was_approved and car.status == Car.Status.RESERVED:
            car.status = Car.Status.AVAILABLE
            car.save(update_fields=['status'])
        messages.success(self.request, 'Заявка удалена.')
        return response


class TestDriveCreateView(CustomerActionMixin, CreateView):
    model = TestDrive
    form_class = TestDriveForm
    template_name = 'sales/car_action_form.html'
    extra_context = {
        'title': 'Запись на тест-драйв',
        'submit_label': 'Записаться',
        'hint': 'Тест-драйвы проводятся каждый день с 9:00 до 19:00, длительность до 1 часа.',
    }
    success_url = reverse_lazy('sales:testdrive_list')

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['car'] = self.car
        return kwargs

    def form_valid(self, form):
        form.instance.car = self.car
        form.instance.customer = self.customer
        messages.success(self.request, 'Вы записаны на тест-драйв.')
        return super().form_valid(form)


class TestDriveListView(OwnOrStaffQuerysetMixin, ListView):
    model = TestDrive
    template_name = 'sales/testdrive_list.html'
    context_object_name = 'test_drives'

    def get_queryset(self):
        queryset = super().get_queryset().select_related(
            'customer', 'manager', 'car', 'car__manufacturer',
        )
        status = self.request.GET.get('status', '')
        if status in TestDrive.Status.values:
            queryset = queryset.filter(status=status)
        return queryset

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['statuses'] = TestDrive.Status.choices
        context['current_status'] = self.request.GET.get('status', '')
        return context


class TestDriveUpdateView(StaffRequiredMixin, SuccessMessageMixin, UpdateView):
    model = TestDrive
    form_class = TestDriveProcessForm
    template_name = 'form.html'
    success_url = reverse_lazy('sales:testdrive_list')
    success_message = 'Тест-драйв обновлён.'
    extra_context = {'title': 'Редактирование тест-драйва'}


class TestDriveDeleteView(OwnOrStaffQuerysetMixin, DeleteView):
    model = TestDrive
    template_name = 'confirm_delete.html'
    success_url = reverse_lazy('sales:testdrive_list')

    def get_queryset(self):
        queryset = super().get_queryset()
        if not self.request.user.is_staff:
            queryset = queryset.filter(status=TestDrive.Status.PLANNED)
        return queryset

    def form_valid(self, form):
        messages.success(self.request, 'Запись на тест-драйв удалена.')
        return super().form_valid(form)


class DealCreateView(StaffRequiredMixin, CreateView):
    model = Deal
    form_class = DealForm
    template_name = 'sales/deal_form.html'

    def dispatch(self, request, *args, **kwargs):
        self.purchase_request = get_object_or_404(PurchaseRequest, pk=kwargs['request_pk'])
        if request.user.is_authenticated and request.user.is_staff:
            if not self.purchase_request.can_make_deal:
                messages.error(
                    request,
                    'Сделку можно оформить только по одобренной заявке на непроданный автомобиль.',
                )
                return redirect(self.purchase_request.get_absolute_url())
        return super().dispatch(request, *args, **kwargs)

    def get_initial(self):
        pr = self.purchase_request
        today = timezone.localdate()
        return {
            'contract_number': f'ДКП-{today:%Y%m%d}-{pr.pk:04d}',
            'manager': pr.manager or getattr(self.request.user, 'manager', None),
            'price': pr.car.price,
            'deal_date': today,
        }

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['purchase_request'] = self.purchase_request
        return context

    @transaction.atomic
    def form_valid(self, form):
        pr = self.purchase_request
        form.instance.request = pr
        form.instance.car = pr.car
        form.instance.customer = pr.customer
        response = super().form_valid(form)
        # машина продана, остальные заявки на неё отклоняем
        pr.car.status = Car.Status.SOLD
        pr.car.save(update_fields=['status'])
        pr.status = PurchaseRequest.Status.COMPLETED
        pr.save(update_fields=['status', 'updated_at'])
        PurchaseRequest.objects.filter(car=pr.car, status__in=ACTIVE_STATUSES).update(
            status=PurchaseRequest.Status.REJECTED,
        )
        TestDrive.objects.filter(car=pr.car, status=TestDrive.Status.PLANNED).update(
            status=TestDrive.Status.CANCELLED,
        )
        messages.success(self.request, f'Сделка {self.object.contract_number} оформлена.')
        return response


class DealListView(StaffRequiredMixin, ListView):
    model = Deal
    template_name = 'sales/deal_list.html'
    context_object_name = 'deals'

    def get_queryset(self):
        queryset = Deal.objects.select_related('car', 'car__manufacturer', 'customer', 'manager')
        self.filter_form = DealFilterForm(self.request.GET or None)
        if self.filter_form.is_valid():
            data = self.filter_form.cleaned_data
            if data['q']:
                q = data['q'].strip()
                queryset = queryset.filter(
                    Q(contract_number__icontains=q)
                    | Q(customer__full_name__icontains=q)
                    | Q(car__model__icontains=q)
                    | Q(car__manufacturer__name__icontains=q)
                )
            if data['date_from']:
                queryset = queryset.filter(deal_date__gte=data['date_from'])
            if data['date_to']:
                queryset = queryset.filter(deal_date__lte=data['date_to'])
            if data['payment_method']:
                queryset = queryset.filter(payment_method=data['payment_method'])
        return queryset

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['filter_form'] = self.filter_form
        context['totals'] = self.object_list.aggregate(count=Count('pk'), revenue=Sum('price'))
        return context


class DealDetailView(StaffRequiredMixin, DetailView):
    model = Deal
    template_name = 'sales/deal_detail.html'
    context_object_name = 'deal'


class DealUpdateView(StaffRequiredMixin, SuccessMessageMixin, UpdateView):
    model = Deal
    form_class = DealForm
    template_name = 'form.html'
    success_message = 'Сделка обновлена.'
    extra_context = {'title': 'Редактирование сделки'}


class DealDeleteView(StaffRequiredMixin, DeleteView):
    model = Deal
    template_name = 'confirm_delete.html'
    success_url = reverse_lazy('sales:deal_list')

    @transaction.atomic
    def form_valid(self, form):
        deal = self.object
        car, pr = deal.car, deal.request
        response = super().form_valid(form)
        if pr is not None:
            pr.status = PurchaseRequest.Status.APPROVED
            pr.save(update_fields=['status', 'updated_at'])
            car.status = Car.Status.RESERVED
        else:
            car.status = Car.Status.AVAILABLE
        car.save(update_fields=['status'])
        messages.success(self.request, 'Сделка аннулирована, автомобиль возвращён в продажу.')
        return response
