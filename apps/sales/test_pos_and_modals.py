import json
from decimal import Decimal
from django.conf import settings
from django.test import TestCase

from apps.core.models import Tenant, Role, User, Location
from apps.inventory.models import Product, Category, ShopPrice, Batch
from apps.transfers.models import Transfer, TransferItem


class PosThumbnailsPricesAndModalsTests(TestCase):
    def setUp(self):
        self.tenant = Tenant.objects.create(name='Modal & Price Tenant', allow_negative_stock=True)
        self.shop = Location.objects.create(
            tenant=self.tenant, name='Shop One', location_type='SHOP'
        )
        self.store = Location.objects.create(
            tenant=self.tenant, name='Main Store', location_type='STORES'
        )
        self.cashier_role, _ = Role.objects.get_or_create(name='SHOP_CASHIER')
        self.admin_role, _ = Role.objects.get_or_create(name='ADMIN')
        self.cashier = User.objects.create_user(
            email='cashier_pos@example.com',
            password='pw',
            tenant=self.tenant,
            role=self.cashier_role,
            location=self.shop,
        )
        self.admin = User.objects.create_user(
            email='admin_pos@example.com',
            password='pw',
            tenant=self.tenant,
            role=self.admin_role,
            location=self.shop,
        )
        self.category = Category.objects.create(tenant=self.tenant, name='General')
        self.product = Product.objects.create(
            tenant=self.tenant,
            name='Test Rice',
            sku='RICE-01',
            category=self.category,
            unit_of_measure='BAG',
        )
        self.shop_price = ShopPrice.objects.create(
            tenant=self.tenant,
            product=self.product,
            location=self.shop,
            selling_price=Decimal('120.00'),
            is_active=True,
        )

    def test_media_url_has_leading_slash(self):
        self.assertTrue(settings.MEDIA_URL.startswith('/'))

    def test_api_pos_prices_and_strict_price_check(self):
        self.client.force_login(self.cashier)
        resp = self.client.get('/sales/api/pos/prices/')
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.json()['prices'][str(self.product.pk)], '120.00')

        # Simulate stale price (old price 100.00 vs current 120.00) with strict_price_check=True
        stale_resp = self.client.post(
            '/sales/api/checkout/',
            data=json.dumps({
                'items': [{
                    'product_id': self.product.pk,
                    'quantity': 1,
                    'unit_price': 100.00,
                }],
                'amount_paid': 100.00,
                'payment_method': 'CASH',
                'strict_price_check': True,
            }),
            content_type='application/json',
        )
        self.assertEqual(stale_resp.status_code, 409)
        self.assertTrue(stale_resp.json()['price_changed'])
        self.assertEqual(stale_resp.json()['updated_prices'][str(self.product.pk)], '120.00')

        # Matching current price succeeds
        ok_resp = self.client.post(
            '/sales/api/checkout/',
            data=json.dumps({
                'items': [{
                    'product_id': self.product.pk,
                    'quantity': 1,
                    'unit_price': 120.00,
                }],
                'amount_paid': 120.00,
                'payment_method': 'CASH',
                'strict_price_check': True,
            }),
            content_type='application/json',
        )
        self.assertEqual(ok_resp.status_code, 200)
        self.assertTrue(ok_resp.json()['success'])

    def test_transfer_detail_api_and_batch_list_modal_trigger(self):
        batch = Batch.objects.create(
            tenant=self.tenant,
            product=self.product,
            location=self.store,
            batch_number='B-MODAL-01',
            initial_quantity=Decimal('10.00'),
            current_quantity=Decimal('10.00'),
            unit_cost=Decimal('80.00'),
        )
        transfer = Transfer.objects.create(
            tenant=self.tenant,
            source_location=self.store,
            destination_location=self.shop,
            created_by=self.admin,
            status='DRAFT',
        )
        TransferItem.objects.create(
            tenant=self.tenant,
            transfer=transfer,
            product=self.product,
            batch=batch,
            quantity_requested=Decimal('5.00'),
            unit_cost=Decimal('80.00'),
        )

        self.client.force_login(self.admin)
        t_resp = self.client.get(f'/transfers/api/{transfer.pk}/detail/')
        self.assertEqual(t_resp.status_code, 200)
        tdata = t_resp.json()
        self.assertEqual(tdata['transfer_number'], transfer.transfer_number)
        self.assertEqual(len(tdata['items']), 1)
        self.assertEqual(tdata['items'][0]['batch_number'], 'B-MODAL-01')

        b_resp = self.client.get('/inventory/batches/')
        self.assertEqual(b_resp.status_code, 200)
        self.assertIn(f'data-bs-target="#viewBatchModal{batch.pk}"', b_resp.content.decode('utf-8'))
