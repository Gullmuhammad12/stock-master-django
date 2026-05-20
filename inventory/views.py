from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.views.generic import ListView, CreateView, TemplateView, DetailView, View, UpdateView, DeleteView
from django.urls import reverse_lazy
from django.db.models import Sum
from django.http import HttpResponse
from .models import StockIn, StockOut, ItemMaster, DistrictMaster
from .forms import StockInForm, StockOutForm, UserRegistrationForm
import pandas as pd
from datetime import datetime

# ------------------------ Authentication ------------------------
def register(request):
    if request.method == 'POST':
        form = UserRegistrationForm(request.POST)
        if form.is_valid():
            user = form.save()
            from django.contrib.auth import login
            login(request, user)
            messages.success(request, 'Registration successful! Welcome to Inventory System.')
            return redirect('dashboard')
    else:
        form = UserRegistrationForm()
    return render(request, 'inventory/register.html', {'form': form})

# ------------------------ Dashboard ------------------------
class DashboardView(LoginRequiredMixin, TemplateView):
    template_name = 'inventory/dashboard.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user = self.request.user
        is_admin = user.is_superuser or user.is_staff

        if is_admin:
            stock_in_total = StockIn.objects.aggregate(total=Sum('amount'))['total'] or 0
            stock_out_total = StockOut.objects.aggregate(total=Sum('amount'))['total'] or 0
            recent_in = StockIn.objects.all()[:10]
            recent_out = StockOut.objects.all()[:10]
        else:
            stock_in_total = StockIn.objects.filter(created_by=user).aggregate(total=Sum('amount'))['total'] or 0
            stock_out_total = StockOut.objects.filter(created_by=user).aggregate(total=Sum('amount'))['total'] or 0
            recent_in = StockIn.objects.filter(created_by=user)[:10]
            recent_out = StockOut.objects.filter(created_by=user)[:10]

        items = ItemMaster.objects.all()
        total_current_stock = sum(item.current_stock for item in items)
        low_stock_items = [item for item in items if item.current_stock <= item.low_stock_threshold]

        context.update({
            'stock_in_total': stock_in_total,
            'stock_out_total': stock_out_total,
            'total_current_stock': total_current_stock,
            'low_stock_items': low_stock_items,
            'recent_in': recent_in,
            'recent_out': recent_out,
            'items': items,
        })
        return context

# ------------------------ Stock IN ------------------------
class StockInCreateView(LoginRequiredMixin, CreateView):
    model = StockIn
    form_class = StockInForm
    template_name = 'inventory/stockin_form.html'
    success_url = reverse_lazy('stockin_list')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['title'] = 'Add Stock IN'
        return context

    def form_valid(self, form):
        form.instance.created_by = self.request.user
        response = super().form_valid(form)
        messages.success(self.request, f'Stock IN added successfully! Invoice: {form.instance.invoice_no}')
        return response

class StockInListView(LoginRequiredMixin, ListView):
    model = StockIn
    template_name = 'inventory/stockin_list.html'
    context_object_name = 'page_obj'
    paginate_by = 20

    def get_queryset(self):
        queryset = StockIn.objects.select_related('district', 'item', 'created_by')
        if not (self.request.user.is_superuser or self.request.user.is_staff):
            queryset = queryset.filter(created_by=self.request.user)
        
        invoice = self.request.GET.get('invoice')
        item = self.request.GET.get('item')
        district = self.request.GET.get('district')
        if invoice:
            queryset = queryset.filter(invoice_no__icontains=invoice)
        if item:
            queryset = queryset.filter(item__name__icontains=item)
        if district:
            queryset = queryset.filter(district__name__icontains=district)
        return queryset.order_by('-invoice_date', '-created_at')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['invoice_search'] = self.request.GET.get('invoice', '')
        context['item_search'] = self.request.GET.get('item', '')
        context['district_search'] = self.request.GET.get('district', '')
        return context

class StockInDeleteView(LoginRequiredMixin,  DeleteView):
    model = StockIn
    success_url = reverse_lazy('stockin_list')

    def delete(self, request, *args, **kwargs):
        obj = self.get_object()
        # Reverse stock addition
        item = obj.item
        item.current_stock -= obj.quantity
        item.save()
        messages.success(request, f'Stock IN record {obj.invoice_no} deleted. Stock adjusted.')
        return super().delete(request, *args, **kwargs)

# ------------------------ Stock OUT ------------------------
class StockOutCreateView(LoginRequiredMixin, CreateView):
    model = StockOut
    form_class = StockOutForm
    template_name = 'inventory/stockout_form.html'
    success_url = reverse_lazy('stockout_list')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['title'] = 'Add Stock OUT'
        return context

    def form_valid(self, form):
        form.instance.created_by = self.request.user
        response = super().form_valid(form)
        messages.success(self.request, f'Stock OUT added successfully! Invoice: {form.instance.invoice_no}')
        return response

class StockOutListView(LoginRequiredMixin, ListView):
    model = StockOut
    template_name = 'inventory/stockout_list.html'
    context_object_name = 'page_obj'
    paginate_by = 20

    def get_queryset(self):
        queryset = StockOut.objects.select_related('district', 'item', 'created_by')
        if not (self.request.user.is_superuser or self.request.user.is_staff):
            queryset = queryset.filter(created_by=self.request.user)
        
        invoice = self.request.GET.get('invoice')
        item = self.request.GET.get('item')
        district = self.request.GET.get('district')
        if invoice:
            queryset = queryset.filter(invoice_no__icontains=invoice)
        if item:
            queryset = queryset.filter(item__name__icontains=item)
        if district:
            queryset = queryset.filter(district__name__icontains=district)
        return queryset.order_by('-invoice_date', '-created_at')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['invoice_search'] = self.request.GET.get('invoice', '')
        context['item_search'] = self.request.GET.get('item', '')
        context['district_search'] = self.request.GET.get('district', '')
        return context

class StockOutDeleteView(LoginRequiredMixin,  DeleteView):
    model = StockOut
    success_url = reverse_lazy('stockout_list')

    def delete(self, request, *args, **kwargs):
        obj = self.get_object()
        # Reverse stock deduction
        item = obj.item
        item.current_stock += obj.quantity
        item.save()
        messages.success(request, f'Stock OUT record {obj.invoice_no} deleted. Stock adjusted.')
        return super().delete(request, *args, **kwargs)

# ------------------------ Reports ------------------------
class ItemStockReportView(LoginRequiredMixin, ListView):
    model = ItemMaster
    template_name = 'inventory/item_stock_report.html'
    context_object_name = 'items'

    def get_queryset(self):
        queryset = ItemMaster.objects.all()
        if not (self.request.user.is_superuser or self.request.user.is_staff):
            user_items_in = StockIn.objects.filter(created_by=self.request.user).values_list('item', flat=True)
            user_items_out = StockOut.objects.filter(created_by=self.request.user).values_list('item', flat=True)
            user_items = set(list(user_items_in) + list(user_items_out))
            queryset = queryset.filter(id__in=user_items)
        return queryset

class DistrictReportView(LoginRequiredMixin, TemplateView):
    template_name = 'inventory/district_report.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        districts = DistrictMaster.objects.all()
        report_data = []
        user = self.request.user
        is_admin = user.is_superuser or user.is_staff

        for district in districts:
            if is_admin:
                stock_in_qty = StockIn.objects.filter(district=district).aggregate(Sum('quantity'))['quantity__sum'] or 0
                stock_out_qty = StockOut.objects.filter(district=district).aggregate(Sum('quantity'))['quantity__sum'] or 0
            else:
                stock_in_qty = StockIn.objects.filter(district=district, created_by=user).aggregate(Sum('quantity'))['quantity__sum'] or 0
                stock_out_qty = StockOut.objects.filter(district=district, created_by=user).aggregate(Sum('quantity'))['quantity__sum'] or 0
            
            report_data.append({
                'district': district,
                'stock_in_qty': stock_in_qty,
                'stock_out_qty': stock_out_qty,
                'balance_qty': stock_in_qty - stock_out_qty
            })
        context['report_data'] = report_data
        return context

# ------------------------ Print Invoice ------------------------
class PrintInvoiceView(LoginRequiredMixin, DetailView):
    template_name = 'inventory/invoice_print.html'

    def get_object(self, queryset=None):
        model_type = self.kwargs.get('model_type')
        pk = self.kwargs.get('pk')
        if model_type == 'in':
            return get_object_or_404(StockIn, pk=pk)
        else:
            return get_object_or_404(StockOut, pk=pk)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['invoice'] = self.get_object()
        context['type'] = 'IN' if self.kwargs.get('model_type') == 'in' else 'OUT'
        return context

    def dispatch(self, request, *args, **kwargs):
        obj = self.get_object()
        if not (request.user.is_superuser or request.user.is_staff) and obj.created_by != request.user:
            messages.error(request, 'Access denied.')
            return redirect('dashboard')
        return super().dispatch(request, *args, **kwargs)
# ------------------------ Excel Import/Export ------------------------
class ExportExcelView(LoginRequiredMixin, View):
    def get(self, request, model_type):
        is_admin = request.user.is_superuser or request.user.is_staff
        if model_type == 'in':
            queryset = StockIn.objects.all() if is_admin else StockIn.objects.filter(created_by=request.user)
            data = []
            for record in queryset:
                data.append({
                    'Invoice No': record.invoice_no,
                    'Invoice Date': record.invoice_date,
                    'District': record.district.name,
                    'Item': record.item.name,
                    'Quantity': record.quantity,
                    'Rate': float(record.rate),
                    'Amount': float(record.amount),
                    'Remarks': record.remarks or '',
                    'Created By': record.created_by.username,
                    'Date': record.created_at.strftime('%Y-%m-%d %H:%M'),
                })
            df = pd.DataFrame(data)
            response = HttpResponse(content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
            response['Content-Disposition'] = 'attachment; filename=stock_in_report.xlsx'
            df.to_excel(response, index=False, engine='openpyxl')
            return response
        else:
            queryset = StockOut.objects.all() if is_admin else StockOut.objects.filter(created_by=request.user)
            data = []
            for record in queryset:
                data.append({
                    'Invoice No': record.invoice_no,
                    'Invoice Date': record.invoice_date,
                    'District': record.district.name,
                    'Item': record.item.name,
                    'Quantity': record.quantity,
                    'Rate': float(record.rate),
                    'Amount': float(record.amount),
                    'Remarks': record.remarks or '',
                    'Created By': record.created_by.username,
                    'Date': record.created_at.strftime('%Y-%m-%d %H:%M'),
                })
            df = pd.DataFrame(data)
            response = HttpResponse(content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
            response['Content-Disposition'] = 'attachment; filename=stock_out_report.xlsx'
            df.to_excel(response, index=False, engine='openpyxl')
            return response

class ImportExcelView(LoginRequiredMixin, TemplateView):
    template_name = 'inventory/import_excel.html'

    def post(self, request, model_type):
        if request.FILES.get('excel_file'):
            excel_file = request.FILES['excel_file']
            try:
                df = pd.read_excel(excel_file, engine='openpyxl')
                required_columns = ['Invoice No', 'Invoice Date', 'District', 'Item', 'Quantity', 'Rate']
                if not all(col in df.columns for col in required_columns):
                    messages.error(request, f"Missing required columns. Required: {required_columns}")
                    return redirect('dashboard')
                
                success_count = 0
                error_count = 0
                
                for _, row in df.iterrows():
                    try:
                        district, _ = DistrictMaster.objects.get_or_create(name=row['District'])
                        item, _ = ItemMaster.objects.get_or_create(name=row['Item'])
                        invoice_date = pd.to_datetime(row['Invoice Date']).date()
                        
                        if model_type == 'in':
                            StockIn.objects.create(
                                invoice_no=str(row['Invoice No']),
                                invoice_date=invoice_date,
                                district=district,
                                item=item,
                                quantity=int(row['Quantity']),
                                rate=float(row['Rate']),
                                remarks=row.get('Remarks', ''),
                                created_by=request.user
                            )
                        else:
                            if item.current_stock >= int(row['Quantity']):
                                StockOut.objects.create(
                                    invoice_no=str(row['Invoice No']),
                                    invoice_date=invoice_date,
                                    district=district,
                                    item=item,
                                    quantity=int(row['Quantity']),
                                    rate=float(row['Rate']),
                                    remarks=row.get('Remarks', ''),
                                    created_by=request.user
                                )
                            else:
                                error_count += 1
                                continue
                        success_count += 1
                    except Exception as e:
                        error_count += 1
                        continue
                
                messages.success(request, f"Import completed! Success: {success_count}, Errors: {error_count}")
            except Exception as e:
                messages.error(request, f"Error reading file: {str(e)}")
            return redirect('dashboard')
        return self.get(request, model_type)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['model_type'] = self.kwargs.get('model_type')
        return context

# ------------------------ Item Management (Admin Only) ------------------------
class ItemListView(LoginRequiredMixin, ListView):
    model = ItemMaster
    template_name = 'inventory/item_list.html'
    context_object_name = 'items'
    paginate_by = 20

    def get_queryset(self):
        queryset = super().get_queryset()
        search = self.request.GET.get('search')
        if search:
            queryset = queryset.filter(name__icontains=search)
        return queryset

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['search'] = self.request.GET.get('search', '')
        return context

class ItemCreateView(LoginRequiredMixin, CreateView):
    model = ItemMaster
    template_name = 'inventory/item_form.html'
    fields = ['name', 'item_code', 'unit', 'low_stock_threshold']
    success_url = reverse_lazy('item_list')

    def form_valid(self, form):
        messages.success(self.request, f'Item "{form.instance.name}" created successfully.')
        return super().form_valid(form)

class ItemUpdateView(LoginRequiredMixin,  UpdateView):
    model = ItemMaster
    template_name = 'inventory/item_form.html'
    fields = ['name', 'item_code', 'unit', 'low_stock_threshold']
    success_url = reverse_lazy('item_list')

    def form_valid(self, form):
        messages.success(self.request, f'Item "{form.instance.name}" updated successfully.')
        return super().form_valid(form)

class ItemDeleteView(LoginRequiredMixin,  DeleteView):
    model = ItemMaster
    template_name = 'inventory/item_confirm_delete.html'
    success_url = reverse_lazy('item_list')

    def delete(self, request, *args, **kwargs):
        obj = self.get_object()
        messages.success(request, f'Item "{obj.name}" deleted successfully.')
        return super().delete(request, *args, **kwargs)

# ------------------------ District Management (Admin Only) ------------------------
class DistrictListView(LoginRequiredMixin, ListView):
    model = DistrictMaster
    template_name = 'inventory/district_list.html'
    context_object_name = 'districts'
    paginate_by = 20

    def get_queryset(self):
        queryset = super().get_queryset()
        search = self.request.GET.get('search')
        if search:
            queryset = queryset.filter(name__icontains=search)
        return queryset

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['search'] = self.request.GET.get('search', '')
        return context

class DistrictCreateView(LoginRequiredMixin,  CreateView):
    model = DistrictMaster
    template_name = 'inventory/district_form.html'
    fields = ['name']
    success_url = reverse_lazy('district_list')

    def form_valid(self, form):
        messages.success(self.request, f'District "{form.instance.name}" created successfully.')
        return super().form_valid(form)

class DistrictUpdateView(LoginRequiredMixin, UpdateView):
    model = DistrictMaster
    template_name = 'inventory/district_form.html'
    fields = ['name']
    success_url = reverse_lazy('district_list')

    def form_valid(self, form):
        messages.success(self.request, f'District "{form.instance.name}" updated successfully.')
        return super().form_valid(form)

class DistrictDeleteView(LoginRequiredMixin, DeleteView):
    model = DistrictMaster
    template_name = 'inventory/district_confirm_delete.html'
    success_url = reverse_lazy('district_list')

    def delete(self, request, *args, **kwargs):
        obj = self.get_object()
        messages.success(request, f'District "{obj.name}" deleted successfully.')
        return super().delete(request, *args, **kwargs)

class StockInDeleteView(LoginRequiredMixin,  DeleteView):
    model = StockIn
    template_name = 'inventory/stockin_confirm_delete.html'
    success_url = reverse_lazy('stockin_list')

    def delete(self, request, *args, **kwargs):
        obj = self.get_object()
        # Reverse stock addition: decrease current stock
        item = obj.item
        item.current_stock += obj.quantity
        item.save()
        messages.success(request, f'Stock IN record {obj.invoice_no} deleted. Stock adjusted.')
        return super().delete(request, *args, **kwargs)

class StockOutDeleteView(LoginRequiredMixin,DeleteView):
    model = StockOut
    template_name = 'inventory/stockout_confirm_delete.html'
    success_url = reverse_lazy('stockout_list')

    def delete(self, request, *args, **kwargs):
        obj = self.get_object()
        # Reverse stock deduction: increase current stock back
        item = obj.item
        item.current_stock += obj.quantity
        item.save()
        messages.success(request, f'Stock OUT record {obj.invoice_no} deleted. Stock adjusted.')
        return super().delete(request, *args, **kwargs)

class StockInUpdateView(LoginRequiredMixin, UpdateView):
    model = StockIn
    form_class = StockInForm
    template_name = 'inventory/stockin_form.html'  # reuse same form
    success_url = reverse_lazy('stockin_list')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['title'] = 'Edit Stock IN'
        return context

    def form_valid(self, form):
        old_quantity = self.get_object().quantity
        new_quantity = form.cleaned_data['quantity']
        quantity_diff = new_quantity - old_quantity

        response = super().form_valid(form)

        # Adjust stock balance
        item = form.instance.item
        item.current_stock += quantity_diff
        item.save()

        messages.success(self.request, f'Stock IN record {form.instance.invoice_no} updated. Stock adjusted.')
        return response

class StockOutUpdateView(LoginRequiredMixin, UpdateView):
    model = StockOut
    form_class = StockOutForm
    template_name = 'inventory/stockout_form.html'
    success_url = reverse_lazy('stockout_list')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['title'] = 'Edit Stock OUT'
        return context

    def form_valid(self, form):
        old_quantity = self.get_object().quantity
        new_quantity = form.cleaned_data['quantity']
        quantity_diff = new_quantity - old_quantity

        response = super().form_valid(form)

        # Adjust stock balance: for OUT, increasing quantity reduces stock more
        item = form.instance.item
        item.current_stock -= quantity_diff
        item.save()

        messages.success(self.request, f'Stock OUT record {form.instance.invoice_no} updated. Stock adjusted.')
        return response