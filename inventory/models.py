from django.db import models
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError

class DistrictMaster(models.Model):
    name = models.CharField(max_length=100, unique=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name

    class Meta:
        ordering = ['name']

class ItemMaster(models.Model):
    name = models.CharField(max_length=200, unique=True)
    item_code = models.CharField(max_length=50, blank=True, null=True)
    unit = models.CharField(max_length=20, default='pcs')
    current_stock = models.IntegerField(default=0)
    low_stock_threshold = models.IntegerField(default=10)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.name} ({self.unit})"

    class Meta:
        ordering = ['name']

class StockIn(models.Model):
    invoice_no = models.CharField(max_length=100)
    invoice_date = models.DateField()
    district = models.ForeignKey(DistrictMaster, on_delete=models.CASCADE)
    item = models.ForeignKey(ItemMaster, on_delete=models.CASCADE)
    quantity = models.PositiveIntegerField()
    rate = models.DecimalField(max_digits=12, decimal_places=2)
    amount = models.DecimalField(max_digits=12, decimal_places=2, editable=False)
    remarks = models.TextField(blank=True, null=True)
    created_by = models.ForeignKey(User, on_delete=models.CASCADE)
    created_at = models.DateTimeField(auto_now_add=True)

    def save(self, *args, **kwargs):

        if self.pk:
            old_obj = StockIn.objects.get(pk=self.pk)
            quantity_diff = self.quantity - old_obj.quantity
        else:
            quantity_diff = self.quantity

        self.amount = self.quantity * self.rate

        super().save(*args, **kwargs)

        # Increase stock
        self.item.current_stock += quantity_diff
        self.item.save()

    def delete(self, *args, **kwargs):

        # Reverse stock
        self.item.current_stock -= self.quantity
        self.item.save()

        super().delete(*args, **kwargs)
class StockOut(models.Model):
    invoice_no = models.CharField(max_length=100)
    invoice_date = models.DateField()
    district = models.ForeignKey(DistrictMaster, on_delete=models.CASCADE)
    item = models.ForeignKey(ItemMaster, on_delete=models.CASCADE)
    quantity = models.PositiveIntegerField()
    rate = models.DecimalField(max_digits=12, decimal_places=2)
    amount = models.DecimalField(max_digits=12, decimal_places=2, editable=False)
    remarks = models.TextField(blank=True, null=True)
    created_by = models.ForeignKey(User, on_delete=models.CASCADE)
    created_at = models.DateTimeField(auto_now_add=True)

    def save(self, *args, **kwargs):

        if self.pk:
            old_obj = StockOut.objects.get(pk=self.pk)
            quantity_diff = self.quantity - old_obj.quantity
        else:
            quantity_diff = self.quantity

        self.amount = self.quantity * self.rate

        super().save(*args, **kwargs)

        # Reduce stock
        self.item.current_stock -= quantity_diff
        self.item.save()

    def delete(self, *args, **kwargs):

        # Return stock back
        self.item.current_stock += self.quantity
        self.item.save()

        super().delete(*args, **kwargs)