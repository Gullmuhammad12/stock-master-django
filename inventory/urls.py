from django.urls import path
from . import views
from django.contrib.auth import views as auth_views

urlpatterns = [
    path('', views.DashboardView.as_view(), name='dashboard'),
    path('stockin/add/', views.StockInCreateView.as_view(), name='stockin_create'),
    path('stockout/add/', views.StockOutCreateView.as_view(), name='stockout_create'),
    path('stockin/list/', views.StockInListView.as_view(), name='stockin_list'),
    path('stockout/list/', views.StockOutListView.as_view(), name='stockout_list'),
    path('stockin/delete/<int:pk>/', views.StockInDeleteView.as_view(), name='stockin_delete'),
    path('stockout/delete/<int:pk>/', views.StockOutDeleteView.as_view(), name='stockout_delete'),
    path('stockin/edit/<int:pk>/', views.StockInUpdateView.as_view(), name='stockin_edit'),
    path('stockout/edit/<int:pk>/', views.StockOutUpdateView.as_view(), name='stockout_edit'),
    path('export/<str:model_type>/', views.ExportExcelView.as_view(), name='export_excel'),
    path('import/<str:model_type>/', views.ImportExcelView.as_view(), name='import_excel'),
    path('print/<str:model_type>/<int:pk>/', views.PrintInvoiceView.as_view(), name='print_invoice'),
    path('item-report/', views.ItemStockReportView.as_view(), name='item_report'),
    path('district-report/', views.DistrictReportView.as_view(), name='district_report'),

    # District Management
    path('districts/', views.DistrictListView.as_view(), name='district_list'),
    path('districts/add/', views.DistrictCreateView.as_view(), name='district_create'),
    path('districts/<int:pk>/edit/', views.DistrictUpdateView.as_view(), name='district_edit'),
    path('districts/<int:pk>/delete/', views.DistrictDeleteView.as_view(), name='district_delete'),

     # Item Management
    path('items/', views.ItemListView.as_view(), name='item_list'),
    path('items/add/', views.ItemCreateView.as_view(), name='item_create'),
    path('items/<int:pk>/edit/', views.ItemUpdateView.as_view(), name='item_edit'),
    path('items/<int:pk>/delete/', views.ItemDeleteView.as_view(), name='item_delete'),

    path('register/', views.register, name='register'),
    path('login/', auth_views.LoginView.as_view(template_name='inventory/login.html'), name='login'),
    path('logout/', auth_views.LogoutView.as_view(next_page='login'), name='logout'),
]