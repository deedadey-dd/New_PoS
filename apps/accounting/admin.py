from django.contrib import admin
from .models import CashTransfer, DigitalFundWithdrawal


@admin.register(CashTransfer)
class CashTransferAdmin(admin.ModelAdmin):
    list_display = (
        'id', 'tenant', 'transfer_type', 'status', 'destination',
        'amount', 'from_user', 'to_user', 'from_location', 'created_at'
    )
    list_filter = ('status', 'transfer_type', 'destination', 'tenant')
    search_fields = ('notes', 'cancellation_reason', 'from_user__email', 'to_user__email')
    raw_id_fields = ('from_user', 'to_user', 'from_location', 'to_location', 'confirmed_by')
    readonly_fields = ('created_at',)


@admin.register(DigitalFundWithdrawal)
class DigitalFundWithdrawalAdmin(admin.ModelAdmin):
    list_display = ('id', 'tenant', 'fund_source', 'amount', 'shop', 'accountant', 'created_at')
    list_filter = ('fund_source', 'tenant')
    search_fields = ('notes', 'accountant__email', 'shop__name')
    raw_id_fields = ('shop', 'provider_config', 'accountant')
    readonly_fields = ('created_at',)

