from django import forms
from .models import StockIn, StockOut, ItemMaster, DistrictMaster
from django.contrib.auth.models import User
from django.contrib.auth.forms import UserCreationForm


class DistrictForm(forms.ModelForm):
    class Meta:
        model = DistrictMaster
        fields = ['name']
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Enter district name'}),
        }

class ItemForm(forms.ModelForm):
    class Meta:
        model = ItemMaster
        fields = ['name', 'item_code','current_stock', 'unit', 'low_stock_threshold']
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Enter item name'}),
            'item_code': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Enter item code'}),
            'current_stock': forms.NumberInput(attrs={'class': 'form-control', 'min': 0}),
            'unit': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Enter unit (e.g. pcs, kg)'}),
            'low_stock_threshold': forms.NumberInput(attrs={'class': 'form-control', 'min': 0}),
        }
class StockInForm(forms.ModelForm):
    class Meta:
        model = StockIn
        fields = ['invoice_no', 'invoice_date', 'district', 'item', 'quantity', 'rate', 'remarks']
        widgets = {
            'invoice_date': forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
            'invoice_no': forms.TextInput(attrs={'class': 'form-control'}),
            'district': forms.Select(attrs={'class': 'form-control'}),
            'item': forms.Select(attrs={'class': 'form-control'}),
            'quantity': forms.NumberInput(attrs={'class': 'form-control', 'min': 1}),
            'rate': forms.NumberInput(attrs={'class': 'form-control', 'min': 0, 'step': 0.01}),
            'remarks': forms.Textarea(attrs={'class': 'form-control', 'rows': 2}),
        }

    def clean_invoice_no(self):
        invoice_no = self.cleaned_data.get('invoice_no')
        district = self.cleaned_data.get('district')
        item = self.cleaned_data.get('item')
        if StockIn.objects.filter(invoice_no=invoice_no, district=district, item=item).exists():
            raise forms.ValidationError("Invoice with same district and item already exists.")
        return invoice_no

class StockOutForm(forms.ModelForm):
    class Meta:
        model = StockOut
        fields = ['invoice_no', 'invoice_date', 'district', 'item', 'quantity', 'rate', 'remarks']
        widgets = {
            'invoice_date': forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
            'invoice_no': forms.TextInput(attrs={'class': 'form-control'}),
            'district': forms.Select(attrs={'class': 'form-control'}),
            'item': forms.Select(attrs={'class': 'form-control'}),
            'quantity': forms.NumberInput(attrs={'class': 'form-control', 'min': 1}),
            'rate': forms.NumberInput(attrs={'class': 'form-control', 'min': 0, 'step': 0.01}),
            'remarks': forms.Textarea(attrs={'class': 'form-control', 'rows': 2}),
        }

    def clean(self):
        cleaned_data = super().clean()
        item = cleaned_data.get('item')
        quantity = cleaned_data.get('quantity')
        if item and quantity:
            if quantity > item.current_stock:
                raise forms.ValidationError(f"Insufficient stock! Available: {item.current_stock}")
        return cleaned_data



class UserRegistrationForm(forms.ModelForm):
    username = forms.CharField(
        max_length=150,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Enter username'})
    )
    email = forms.EmailField(
        widget=forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'Enter email address'})
    )
    password1 = forms.CharField(
        label='Password',
        widget=forms.PasswordInput(attrs={'class': 'form-control', 'placeholder': 'Enter password'})
    )
    password2 = forms.CharField(
        label='Confirm Password',
        widget=forms.PasswordInput(attrs={'class': 'form-control', 'placeholder': 'Confirm password'})
    )

    class Meta:
        model = User
        fields = ['username', 'email', 'password1', 'password2']

    def clean_password2(self):
        password1 = self.cleaned_data.get('password1')
        password2 = self.cleaned_data.get('password2')
        if password1 and password2 and password1 != password2:
            raise forms.ValidationError("Passwords don't match")
        return password2

    def save(self, commit=True):
        user = super().save(commit=False)
        user.set_password(self.cleaned_data['password1'])
        if commit:
            user.save()
        return user