from rest_framework import viewsets, permissions
from apps.accounts.permissions import CompanyRolePermission
from django.db.models import Sum
from .models import Contact
from .serializers import ContactSerializer
from apps.accounting.views import get_company


class ContactViewSet(viewsets.ModelViewSet):
    serializer_class = ContactSerializer
    permission_classes = [permissions.IsAuthenticated, CompanyRolePermission]

    def get_queryset(self):
        company = get_company(self.request)
        qs = Contact.objects.filter(company=company) if company else Contact.objects.none()
        ctype = self.request.query_params.get('type')
        if ctype:
            qs = qs.filter(contact_type__in=[ctype, 'BOTH'])
        return qs.select_related('currency')

    def perform_create(self, serializer):
        serializer.save(company=get_company(self.request))
