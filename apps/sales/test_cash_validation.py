from decimal import Decimal
from django.core.exceptions import ValidationError
from django.test import TestCase
from django.utils import timezone

from apps.core.models import Tenant, Role, User, Location
from apps.accounting.models import CashTransfer, DigitalFundWithdrawal
from apps.sales.models import Sale, RefundRequest, Shift


class AmountPaidAndCrossPaymentRefundTests(TestCase):
    def setUp(self):
        self.tenant = Tenant.objects.create(
            name='Validation Test Tenant',
            refund_always_cash=True,
        )
        self.shop = Location.objects.create(
            tenant=self.tenant,
            name='Main Shop',
            location_type='SHOP',
        )
        self.cashier_role, _ = Role.objects.get_or_create(name='SHOP_CASHIER')
        self.acct_role, _ = Role.objects.get_or_create(name='ACCOUNTANT')
        self.cashier = User.objects.create_user(
            email='cashier_val@example.com',
            password='pw',
            tenant=self.tenant,
            role=self.cashier_role,
            location=self.shop,
        )
        self.accountant = User.objects.create_user(
            email='acct_val@example.com',
            password='pw',
            tenant=self.tenant,
            role=self.acct_role,
        )

    def test_validate_amount_paid_blocks_negative_and_extreme_typo(self):
        with self.assertRaises(ValidationError):
            Sale.validate_amount_paid(Decimal('270.00'), Decimal('-10.00'))

        with self.assertRaises(ValidationError):
            Sale.validate_amount_paid(Decimal('270.00'), Decimal('528080270.00'), payment_method='MOMO')

        # Normal cash change (e.g. 200 note for 5 item) must still be allowed
        Sale.validate_amount_paid(Decimal('5.00'), Decimal('200.00'), payment_method='CASH')

    def test_cross_payment_refund_caps_to_sale_total(self):
        """Even if a legacy sale has a typo amount_paid > total, refund_always_cash caps adjustments to sale.total."""
        sale = Sale.objects.create(
            tenant=self.tenant,
            shop=self.shop,
            attendant=self.cashier,
            cashier=self.cashier,
            sale_number='S-TYPO-001',
            status='COMPLETED',
            payment_method='MOMO',
            subtotal=Decimal('270.00'),
            total=Decimal('270.00'),
            amount_paid=Decimal('528080270.00'),
        )
        rf = RefundRequest.objects.create(
            tenant=self.tenant,
            sale=sale,
            requested_by=self.cashier,
            refund_amount=Decimal('270.00'),
            reason='Wrong entry',
            status='PENDING',
        )
        rf.approve(self.accountant)
        self.assertEqual(rf.refund_method, 'CASH')
        self.assertEqual(rf.refund_amount, Decimal('270.00'))

        rf.execute_payout(self.cashier)
        ct = CashTransfer.objects.filter(tenant=self.tenant, transfer_type='EXPENDITURE').first()
        dfw = DigitalFundWithdrawal.objects.filter(tenant=self.tenant, fund_source='MOMO').first()
        self.assertIsNotNone(ct)
        self.assertIsNotNone(dfw)
        self.assertEqual(ct.amount, Decimal('270.00'))
        self.assertEqual(dfw.amount, Decimal('-270.00'))

    def test_refund_list_zero_expected_cash_does_not_fallback_to_cash_on_hand(self):
        Shift.objects.create(
            tenant=self.tenant,
            shop=self.shop,
            attendant=self.cashier,
            opening_cash=Decimal('0.00'),
            status='OPEN',
            start_time=timezone.now(),
        )
        # Create an unlinked expenditure so cash_on_hand would be negative if fallback triggered
        CashTransfer.objects.create(
            tenant=self.tenant,
            from_user=self.cashier,
            to_user=self.accountant,
            from_location=self.shop,
            to_location=self.shop,
            amount=Decimal('9999.00'),
            transfer_type='EXPENDITURE',
            status='CONFIRMED',
        )
        self.client.force_login(self.cashier)
        resp = self.client.get('/sales/refund-requests/')
        self.assertEqual(resp.status_code, 200)
        html = resp.content.decode('utf-8')
        self.assertIn('const cashierCashBalance = parseFloat("0.00"', html)
