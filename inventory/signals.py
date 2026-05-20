from django.db.models.signals import post_save, pre_save
from django.dispatch import receiver
from django.core.exceptions import ValidationError
from .models import StockIn, StockOut, ItemMaster

@receiver(post_save, sender=StockIn)
def update_stock_on_in(sender, instance, created, **kwargs):
    if created:
        item = instance.item
        item.current_stock += instance.quantity
        item.save()

@receiver(pre_save, sender=StockOut)
def check_stock_before_out(sender, instance, **kwargs):
    if instance.pk is None:  # Only for new records
        item = instance.item
        available = item.current_stock
        if instance.quantity > available:
            raise ValidationError(f"Insufficient stock! Available: {available}")

@receiver(post_save, sender=StockOut)
def update_stock_on_out(sender, instance, created, **kwargs):
    if created:
        item = instance.item
        item.current_stock -= instance.quantity
        item.save()