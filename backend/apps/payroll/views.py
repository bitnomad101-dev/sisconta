from rest_framework import viewsets, permissions
from apps.accounts.permissions import CompanyRolePermission
from rest_framework import status
from rest_framework.decorators import action
from rest_framework.response import Response
from .models import Employee, Payroll
from .serializers import EmployeeSerializer, PayrollSerializer
from .services import calculate_payroll, post_payroll, pay_payroll
from apps.accounting.views import get_company


class EmployeeViewSet(viewsets.ModelViewSet):
    serializer_class = EmployeeSerializer
    permission_classes = [permissions.IsAuthenticated, CompanyRolePermission]

    def get_queryset(self):
        c = get_company(self.request)
        return Employee.objects.filter(company=c) if c else Employee.objects.none()

    def perform_create(self, serializer):
        serializer.save(company=get_company(self.request))


class PayrollViewSet(viewsets.ModelViewSet):
    serializer_class = PayrollSerializer
    permission_classes = [permissions.IsAuthenticated, CompanyRolePermission]
    http_method_names = ['get', 'post', 'head', 'options']

    def get_queryset(self):
        c = get_company(self.request)
        return Payroll.objects.filter(company=c).prefetch_related('lines__employee') if c else Payroll.objects.none()

    def create(self, request, *args, **kwargs):
        c = get_company(request)
        data = request.data
        payroll = calculate_payroll(
            c, int(data['month']), int(data['year']), data['date'], user=request.user,
        )
        return Response(self.get_serializer(payroll).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=['post'])
    def approve(self, request, pk=None):
        payroll = post_payroll(self.get_object(), request.user)
        return Response(self.get_serializer(payroll).data)

    @action(detail=True, methods=['post'])
    def pay(self, request, pk=None):
        from apps.banking.models import BankAccount
        bank = None
        if request.data.get('bank_account'):
            bank = BankAccount.objects.filter(pk=request.data['bank_account'], company=get_company(request)).first()
        payroll = pay_payroll(self.get_object(), request.data.get('date'), request.user, bank)
        return Response(self.get_serializer(payroll).data)
