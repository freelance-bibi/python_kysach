from django.contrib import messages
from django.contrib.messages.views import SuccessMessageMixin
from django.db.models import Count, ProtectedError, Q
from django.shortcuts import redirect
from django.urls import reverse_lazy
from django.views.generic import (
    CreateView, DeleteView, DetailView, ListView, TemplateView, UpdateView,
)

from .forms import CarFilterForm, CarForm, ManufacturerForm
from .mixins import StaffRequiredMixin
from .models import Car, Manufacturer


class CarYearsListView(TemplateView):
    template_name = 'catalog/home-years.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        sort = self.request.GET.get('sort', 'asc')
        
        if sort == 'desc':
            order = '-year'
        else:
            order = 'year'
        
        context['cars_years'] = Car.objects.order_by(order)
        context['sort'] = sort
        
        return context


class HomeView(TemplateView):
    template_name = 'catalog/home.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['latest_cars'] = (
            Car.objects.filter(status=Car.Status.AVAILABLE)
            .select_related('manufacturer')[:6]
        )
        context['cars_available'] = Car.objects.filter(status=Car.Status.AVAILABLE).count()
        context['cars_total'] = Car.objects.count()
        context['manufacturers'] = Manufacturer.objects.annotate(car_count=Count('cars'))
        return context

class CarListView(ListView):
    model = Car
    template_name = 'catalog/car_list.html'
    context_object_name = 'cars'

    def get_queryset(self):
        queryset = Car.objects.select_related('manufacturer')
        self.filter_form = CarFilterForm(self.request.GET or None)
        if self.filter_form.is_valid():
            data = self.filter_form.cleaned_data
            if data['q']:
                q = data['q'].strip()
                queryset = queryset.filter(
                    Q(model__icontains=q)
                    | Q(manufacturer__name__icontains=q)
                    | Q(color__icontains=q)
                    | Q(vin__icontains=q)
                )
            if data['manufacturer']:
                queryset = queryset.filter(manufacturer=data['manufacturer'])
            if data['body_type']:
                queryset = queryset.filter(body_type=data['body_type'])
            if data['status']:
                queryset = queryset.filter(status=data['status'])
            if data['price_min'] is not None:
                queryset = queryset.filter(price__gte=data['price_min'])
            if data['price_max'] is not None:
                queryset = queryset.filter(price__lte=data['price_max'])
        return queryset

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['filter_form'] = self.filter_form
        return context


class CarDetailView(DetailView):
    model = Car
    template_name = 'catalog/car_detail.html'
    context_object_name = 'car'

    def get_queryset(self):
        return Car.objects.select_related('manufacturer').prefetch_related('options')


class CarCreateView(StaffRequiredMixin, SuccessMessageMixin, CreateView):
    model = Car
    form_class = CarForm
    template_name = 'form.html'
    success_message = 'Автомобиль «%(model)s» добавлен в каталог.'
    extra_context = {'title': 'Новый автомобиль', 'wide': True}


class CarUpdateView(StaffRequiredMixin, SuccessMessageMixin, UpdateView):
    model = Car
    form_class = CarForm
    template_name = 'form.html'
    success_message = 'Изменения сохранены.'
    extra_context = {'title': 'Редактирование автомобиля', 'wide': True}


class CarDeleteView(StaffRequiredMixin, DeleteView):
    model = Car
    template_name = 'confirm_delete.html'
    success_url = reverse_lazy('catalog:car_list')

    def form_valid(self, form):
        try:
            response = super().form_valid(form)
        except ProtectedError:
            messages.error(
                self.request,
                'Нельзя удалить автомобиль: по нему есть заявки или оформлена сделка.',
            )
            return redirect(self.object.get_absolute_url())
        messages.success(self.request, 'Автомобиль удалён из каталога.')
        return response


class ManufacturerListView(ListView):
    model = Manufacturer
    template_name = 'catalog/manufacturer_list.html'
    context_object_name = 'manufacturers'

    def get_queryset(self):
        queryset = Manufacturer.objects.annotate(car_count=Count('cars'))
        q = self.request.GET.get('q', '').strip()
        if q:
            queryset = queryset.filter(Q(name__icontains=q) | Q(country__icontains=q))
        return queryset

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['q'] = self.request.GET.get('q', '')
        return context


class ManufacturerDetailView(DetailView):
    model = Manufacturer
    template_name = 'catalog/manufacturer_detail.html'
    context_object_name = 'manufacturer'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['cars'] = self.object.cars.select_related('manufacturer')
        return context


class ManufacturerCreateView(StaffRequiredMixin, SuccessMessageMixin, CreateView):
    model = Manufacturer
    form_class = ManufacturerForm
    template_name = 'form.html'
    success_message = 'Производитель «%(name)s» добавлен.'
    extra_context = {'title': 'Новый производитель'}


class ManufacturerUpdateView(StaffRequiredMixin, SuccessMessageMixin, UpdateView):
    model = Manufacturer
    form_class = ManufacturerForm
    template_name = 'form.html'
    success_message = 'Изменения сохранены.'
    extra_context = {'title': 'Редактирование производителя'}


class ManufacturerDeleteView(StaffRequiredMixin, DeleteView):
    model = Manufacturer
    template_name = 'confirm_delete.html'
    success_url = reverse_lazy('catalog:manufacturer_list')

    def form_valid(self, form):
        try:
            response = super().form_valid(form)
        except ProtectedError:
            messages.error(
                self.request,
                'Нельзя удалить производителя, пока в каталоге есть его автомобили.',
            )
            return redirect(self.object.get_absolute_url())
        messages.success(self.request, 'Производитель удалён.')
        return response
