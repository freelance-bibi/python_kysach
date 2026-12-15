from django.urls import path

from . import views

app_name = 'sales'

urlpatterns = [
    path('cars/<int:car_pk>/request/', views.RequestCreateView.as_view(), name='request_create'),
    path('requests/', views.RequestListView.as_view(), name='request_list'),
    path('requests/<int:pk>/', views.RequestDetailView.as_view(), name='request_detail'),
    path('requests/<int:pk>/process/', views.RequestProcessView.as_view(), name='request_process'),
    path('requests/<int:pk>/delete/', views.RequestDeleteView.as_view(), name='request_delete'),
    path('cars/<int:car_pk>/test-drive/', views.TestDriveCreateView.as_view(), name='testdrive_create'),
    path('test-drives/', views.TestDriveListView.as_view(), name='testdrive_list'),
    path('test-drives/<int:pk>/edit/', views.TestDriveUpdateView.as_view(), name='testdrive_update'),
    path('test-drives/<int:pk>/delete/', views.TestDriveDeleteView.as_view(), name='testdrive_delete'),
    path('requests/<int:request_pk>/deal/', views.DealCreateView.as_view(), name='deal_create'),
    path('deals/', views.DealListView.as_view(), name='deal_list'),
    path('deals/<int:pk>/', views.DealDetailView.as_view(), name='deal_detail'),
    path('deals/<int:pk>/edit/', views.DealUpdateView.as_view(), name='deal_update'),
    path('deals/<int:pk>/delete/', views.DealDeleteView.as_view(), name='deal_delete'),
]
