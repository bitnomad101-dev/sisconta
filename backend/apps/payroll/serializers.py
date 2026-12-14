from rest_framework import serializers
from .models import Employee, Payroll, PayrollLine


class EmployeeSerializer(serializers.ModelSerializer):
    class Meta:
        model = Employee
        fields = '__all__'
        read_only_fields = ['company']


class PayrollLineSerializer(serializers.ModelSerializer):
    employee_name = serializers.CharField(source='employee.name', read_only=True)
    position = serializers.CharField(source='employee.position', read_only=True)

    class Meta:
        model = PayrollLine
        fields = '__all__'


class PayrollSerializer(serializers.ModelSerializer):
    lines = PayrollLineSerializer(many=True, read_only=True)

    class Meta:
        model = Payroll
        fields = '__all__'
        read_only_fields = ['company', 'number', 'status', 'gross_total', 'deductions_total',
                            'net_total', 'employer_ss_total', 'ift_total', 'journal_entry',
                            'payment_entry']
