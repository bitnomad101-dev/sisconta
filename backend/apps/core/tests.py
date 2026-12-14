from datetime import date
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework.test import APIClient

from apps.core.models import CompanyMembership
from apps.core.testing import BaseSiscontaTest


class CoreApiTests(BaseSiscontaTest):
    def setUp(self):
        super().setUp()
        self.user = get_user_model().objects.get(username='admin')
        self.client = APIClient()
        self.client.force_authenticate(user=self.user)

    def test_login_returns_token(self):
        anonymous = APIClient()
        response = anonymous.post(
            '/api/v1/auth/login/',
            {'username': 'admin', 'password': 'admin123'},
            format='json',
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn('token', response.data)
        self.assertEqual(response.data['user']['username'], 'admin')

    def test_endpoints_require_authentication(self):
        anonymous = APIClient()
        for url in ('/api/v1/dashboard/', '/api/v1/accounting/entries/',
                    '/api/v1/billing/invoices/'):
            response = anonymous.get(url)
            self.assertIn(response.status_code, (401, 403))

    def test_manual_entry_with_multiple_currencies_balances_in_cup(self):
        response = self.client.post('/api/v1/accounting/entries/', {
            'date': '2026-01-15',
            'description': 'Cobro en divisa',
            'lines': [
                {'account': self.accounts['109.02'].id, 'debit': '100.00', 'credit': '0',
                 'currency': self.usd.id, 'exchange_rate': '24'},
                {'account': self.accounts['500.01'].id, 'debit': '0', 'credit': '2400.00',
                 'currency': self.cup.id, 'exchange_rate': '1'},
            ],
        }, format='json')
        self.assertEqual(response.status_code, 201, response.data)
        self.assertEqual(Decimal(response.data['total_debit']), Decimal('2400.00'))
        self.assertEqual(Decimal(response.data['total_credit']), Decimal('2400.00'))

    def test_manual_entry_unbalanced_in_cup_is_rejected(self):
        response = self.client.post('/api/v1/accounting/entries/', {
            'date': '2026-01-15',
            'description': 'Asiento inválido',
            'lines': [
                {'account': self.accounts['109.02'].id, 'debit': '100.00', 'credit': '0',
                 'currency': self.usd.id, 'exchange_rate': '24'},
                {'account': self.accounts['500.01'].id, 'debit': '0', 'credit': '100.00',
                 'currency': self.cup.id, 'exchange_rate': '1'},
            ],
        }, format='json')
        self.assertEqual(response.status_code, 400, response.data)

    def test_company_writes_require_superuser_or_company_admin(self):
        viewer = get_user_model().objects.create_user(
            username='viewer', password='viewer12345')
        CompanyMembership.objects.create(user=viewer, company=self.company, role='viewer')
        viewer_client = APIClient()
        viewer_client.force_authenticate(user=viewer)

        response = viewer_client.patch(
            f'/api/v1/companies/{self.company.id}/', {'name': 'No permitido'}, format='json')
        self.assertEqual(response.status_code, 403, response.data)
        response = viewer_client.post('/api/v1/companies/', {'name': 'Otra'}, format='json')
        self.assertEqual(response.status_code, 403, response.data)

        admin = get_user_model().objects.create_user(
            username='companyadmin', password='companyadmin12345')
        CompanyMembership.objects.create(user=admin, company=self.company, role='admin')
        admin_client = APIClient()
        admin_client.force_authenticate(user=admin)
        response = admin_client.patch(
            f'/api/v1/companies/{self.company.id}/', {'phone': '555-0100'}, format='json')
        self.assertEqual(response.status_code, 200, response.data)

    def test_dashboard_and_reports(self):
        response = self.client.get('/api/v1/dashboard/')
        self.assertEqual(response.status_code, 200)
        for key in ('company', 'kpis', 'series', 'recent_invoices', 'rates', 'alerts'):
            self.assertIn(key, response.data)

        response = self.client.get(
            '/api/v1/accounting/reports/trial-balance/',
            {'start': '2026-01-01', 'end': '2026-12-31'},
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data['total_debit'], response.data['total_credit'])

        response = self.client.get(
            '/api/v1/accounting/reports/balance-sheet/',
            {'end': '2026-12-31'},
        )
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.data['balanced'])

    def test_dashboard_aging_and_tax_summary_use_cup_for_foreign_invoices(self):
        from apps.billing.services import create_invoice
        invoice = create_invoice(
            self.company, 'SALE', self.customer, date(2026, 1, 15), date(2026, 2, 15),
            self.usd, Decimal('24'),
            [{'product': self.service, 'description': 'Servicio USD',
              'quantity': Decimal('1'), 'unit_price': Decimal('100'),
              'discount_pct': Decimal('0'), 'tax': self.taxes['ISERV']}],
        )
        self.assertEqual(invoice.total, Decimal('110.00'))

        response = self.client.get('/api/v1/dashboard/')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(Decimal(response.data['kpis']['receivables']), Decimal('2640.00'))

        response = self.client.get(
            '/api/v1/billing/aging/', {'type': 'SALE', 'as_of': '2026-01-20'})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(Decimal(response.data['rows'][0]['balance_cup']), Decimal('2640.00'))
        self.assertEqual(Decimal(response.data['buckets']['current']), Decimal('2640.00'))
        self.assertEqual(Decimal(response.data['total']), Decimal('2640.00'))

        response = self.client.get(
            '/api/v1/taxes/summary/', {'start': '2026-01-01', 'end': '2026-01-31'})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(Decimal(response.data['total_sales_tax']), Decimal('240.00'))

    def test_create_master_data_without_company_field(self):
        response = self.client.post('/api/v1/contacts/', {
            'contact_type': 'CUSTOMER', 'name': 'Cliente API',
            'currency': self.cup.id,
        }, format='json')
        self.assertEqual(response.status_code, 201, response.data)
        self.assertEqual(response.data['company'], self.company.id)

        response = self.client.post('/api/v1/inventory/products/', {
            'code': 'API001', 'name': 'Producto API', 'product_type': 'SERVICE',
            'sale_price': '100.00', 'purchase_price': '0.00',
            'controls_inventory': False,
        }, format='json')
        self.assertEqual(response.status_code, 201, response.data)
        self.assertEqual(response.data['company'], self.company.id)

        response = self.client.post('/api/v1/inventory/warehouses/', {
            'name': 'Almacén API', 'code': 'ALM-API',
        }, format='json')
        self.assertEqual(response.status_code, 201, response.data)
        self.assertEqual(response.data['company'], self.company.id)

    def test_cross_company_tax_is_rejected(self):
        from apps.core.models import Company
        from apps.taxes.models import Tax
        other = Company.objects.create(name='Otra empresa', code='OTHER')
        other_tax = Tax.objects.create(
            company=other, code='OTRO', name='Impuesto ajeno', tax_type='SALES',
            rate=Decimal('10'), base='SALES', account=self.accounts['440.0001'],
        )
        contact = self.client.post('/api/v1/contacts/', {
            'contact_type': 'CUSTOMER', 'name': 'Cliente impuesto ajeno',
            'currency': self.cup.id,
        }, format='json').data
        response = self.client.post('/api/v1/billing/invoices/', {
            'invoice_type': 'SALE', 'contact': contact['id'], 'date': '2026-01-15',
            'currency': self.cup.id, 'exchange_rate': '1',
            'lines': [{
                'description': 'Servicio', 'quantity': '1', 'unit_price': '100',
                'discount_pct': '0', 'tax': other_tax.id,
            }],
        }, format='json')
        self.assertEqual(response.status_code, 400)
        self.assertIn('lines', response.data)

    def test_payment_currency_must_match_invoice(self):
        contact = self.client.post('/api/v1/contacts/', {
            'contact_type': 'CUSTOMER', 'name': 'Cliente moneda',
            'currency': self.cup.id,
        }, format='json').data
        invoice = self.client.post('/api/v1/billing/invoices/', {
            'invoice_type': 'SALE', 'contact': contact['id'], 'date': '2026-01-15',
            'currency': self.cup.id, 'exchange_rate': '1',
            'lines': [{
                'description': 'Servicio', 'quantity': '1', 'unit_price': '100',
                'discount_pct': '0',
            }],
        }, format='json').data
        response = self.client.post('/api/v1/billing/payments/', {
            'invoice': invoice['id'], 'payment_type': 'RECEIPT', 'date': '2026-01-20',
            'amount': '100.00', 'currency': self.usd.id, 'exchange_rate': '24',
            'method': 'TRANSFER',
        }, format='json')
        self.assertEqual(response.status_code, 400)

    def test_invoice_and_payment_flow_via_api(self):
        contact = self.client.post('/api/v1/contacts/', {
            'contact_type': 'CUSTOMER', 'name': 'Cliente factura API',
            'currency': self.cup.id,
        }, format='json').data
        product = self.client.post('/api/v1/inventory/products/', {
            'code': 'API002', 'name': 'Servicio API', 'product_type': 'SERVICE',
            'sale_price': '500.00', 'controls_inventory': False,
            'income_account': self.accounts['900.02'].id,
            'default_tax': self.taxes['ISERV'].id,
        }, format='json').data

        response = self.client.post('/api/v1/billing/invoices/', {
            'invoice_type': 'SALE',
            'contact': contact['id'],
            'date': '2026-01-15',
            'due_date': '2026-02-15',
            'currency': self.cup.id,
            'exchange_rate': '1',
            'lines': [{
                'product': product['id'], 'description': 'Servicio API',
                'quantity': '1', 'unit_price': '500', 'discount_pct': '0',
                'tax': self.taxes['ISERV'].id,
            }],
        }, format='json')
        self.assertEqual(response.status_code, 201, response.data)
        invoice_id = response.data['id']
        self.assertEqual(Decimal(response.data['total']), Decimal('550.00'))
        self.assertEqual(response.data['status'], 'ISSUED')

        response = self.client.post('/api/v1/billing/payments/', {
            'invoice': invoice_id,
            'payment_type': 'RECEIPT',
            'date': '2026-01-20',
            'amount': '550.00',
            'currency': self.cup.id,
            'exchange_rate': '1',
            'method': 'TRANSFER',
        }, format='json')
        self.assertEqual(response.status_code, 201, response.data)

        response = self.client.get(f'/api/v1/billing/invoices/{invoice_id}/')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data['status'], 'PAID')
        self.assertEqual(Decimal(response.data['balance']), Decimal('0.00'))

    def test_tax_declaration_file_and_pay_via_api(self):
        response = self.client.post('/api/v1/taxes/declarations/', {
            'tax': self.taxes['IU'].id,
            'period_start': '2026-01-01',
            'period_end': '2026-12-31',
            'base_amount': '10000.00',
            'rate': '35.00',
            'amount': '3500.00',
            'due_date': '2027-03-31',
        }, format='json')
        self.assertEqual(response.status_code, 201, response.data)
        declaration_id = response.data['id']

        response = self.client.post(
            f'/api/v1/taxes/declarations/{declaration_id}/file/', {}, format='json')
        self.assertEqual(response.status_code, 200, response.data)
        self.assertEqual(response.data['status'], 'FILED')

        response = self.client.post(
            f'/api/v1/taxes/declarations/{declaration_id}/pay/',
            {'date': '2027-03-15'}, format='json')
        self.assertEqual(response.status_code, 200, response.data)
        self.assertEqual(response.data['status'], 'PAID')
