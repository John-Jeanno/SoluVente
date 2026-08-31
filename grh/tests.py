from datetime import time
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import Client, TestCase
from django.urls import reverse

from .models import AttendanceRecord, Contract, ContractType, Department, Employee, LeaveRequest, LeaveType, PayrollEntry


class GrhCoreTests(TestCase):
    def setUp(self):
        self.department = Department.objects.create(code='ADM', name='Administration')
        self.contract_type = ContractType.objects.create(code='CDI', name='CDI')
        self.employee = Employee.objects.create(
            matricule='EMP-001',
            first_name='Awa',
            last_name='Diop',
            department=self.department,
            job_title='Responsable RH',
        )

    def test_contract_total_monthly_compensation(self):
        contract = Contract.objects.create(
            employee=self.employee,
            contract_type=self.contract_type,
            start_date='2026-01-01',
            base_salary=Decimal('250000.00'),
            housing_allowance=Decimal('50000.00'),
            transport_allowance=Decimal('25000.00'),
            other_allowance=Decimal('10000.00'),
        )

        self.assertEqual(contract.total_monthly_compensation, Decimal('335000.00'))

    def test_generated_identifiers_are_assigned_when_blank(self):
        department = Department.objects.create(name='Support')
        contract_type = ContractType.objects.create(name='Consultant')
        leave_type = LeaveType.objects.create(name='Autorisation spéciale')
        employee = Employee.objects.create(
            first_name='Moussa',
            last_name='Fall',
            department=department,
            job_title='Assistant',
        )
        contract = Contract.objects.create(
            employee=employee,
            contract_type=contract_type,
            start_date='2026-02-01',
        )

        self.assertTrue(department.code.startswith('DEP-'))
        self.assertTrue(contract_type.code.startswith('CT-'))
        self.assertTrue(leave_type.code.startswith('LVT-'))
        self.assertTrue(employee.matricule.startswith('EMP-'))
        self.assertTrue(contract.reference.startswith('CTR-'))

    def test_payroll_entry_uses_active_contract_and_computes_net_salary(self):
        contract = Contract.objects.create(
            employee=self.employee,
            contract_type=self.contract_type,
            start_date='2026-01-01',
            base_salary=Decimal('200000.00'),
            housing_allowance=Decimal('30000.00'),
            transport_allowance=Decimal('20000.00'),
            status=Contract.Status.ACTIVE,
        )

        payroll = PayrollEntry.objects.create(
            employee=self.employee,
            year=2026,
            month=3,
            bonus=Decimal('10000.00'),
            overtime_amount=Decimal('5000.00'),
            deduction_amount=Decimal('15000.00'),
        )

        self.assertEqual(payroll.contract, contract)
        self.assertEqual(payroll.gross_salary, Decimal('250000.00'))
        self.assertEqual(payroll.net_salary, Decimal('250000.00'))

    def test_leave_request_computes_days_count(self):
        leave_type = LeaveType.objects.create(code='ANNUEL', name='Congé annuel')
        leave_request = LeaveRequest.objects.create(
            employee=self.employee,
            leave_type=leave_type,
            start_date='2026-04-01',
            end_date='2026-04-05',
        )

        self.assertEqual(leave_request.days_count, 5)

    def test_attendance_record_computes_late_minutes_and_worked_hours(self):
        attendance = AttendanceRecord.objects.create(
            employee=self.employee,
            date='2026-03-30',
            scheduled_start=time(8, 0),
            scheduled_end=time(17, 0),
            check_in_time=time(8, 20),
            check_out_time=time(17, 10),
        )

        self.assertEqual(attendance.status, AttendanceRecord.Status.LATE)
        self.assertEqual(attendance.late_minutes, 20)
        self.assertEqual(attendance.worked_hours, Decimal('8.83'))

    def test_dashboard_requires_staff_and_renders(self):
        user = get_user_model().objects.create_superuser('admin_grh', 'admin.grh@example.com', 'StrongPassword123!')
        client = Client()
        client.force_login(user)

        AttendanceRecord.objects.create(
            employee=self.employee,
            date='2026-03-30',
            check_in_time=time(8, 0),
            check_out_time=time(17, 0),
        )

        response = client.get(reverse('grh:dashboard'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Ressources humaines')
        self.assertContains(response, 'Pointage du jour')
        self.assertContains(response, 'Pointages récents')

    def test_payroll_pdf_returns_pdf_response(self):
        user = get_user_model().objects.create_superuser('admin_pdf', 'admin.pdf@example.com', 'StrongPassword123!')
        client = Client()
        client.force_login(user)
        contract = Contract.objects.create(
            employee=self.employee,
            contract_type=self.contract_type,
            start_date='2026-01-01',
            base_salary=Decimal('200000.00'),
            housing_allowance=Decimal('20000.00'),
            transport_allowance=Decimal('10000.00'),
            status=Contract.Status.ACTIVE,
        )
        payroll = PayrollEntry.objects.create(
            employee=self.employee,
            contract=contract,
            year=2026,
            month=3,
            gross_salary=Decimal('230000.00'),
            bonus=Decimal('10000.00'),
            deduction_amount=Decimal('5000.00'),
        )
        AttendanceRecord.objects.create(
            employee=self.employee,
            date='2026-03-02',
            check_in_time=time(8, 0),
            check_out_time=time(17, 0),
        )

        response = client.get(reverse('grh:payroll_pdf', args=[payroll.pk]))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response['Content-Type'], 'application/pdf')
        self.assertTrue(response.content.startswith(b'%PDF'))

    def test_admin_add_form_accepts_blank_matricule(self):
        user = get_user_model().objects.create_superuser('admin_auto', 'admin.auto@example.com', 'StrongPassword123!')
        client = Client()
        client.force_login(user)

        response = client.get(reverse('admin:grh_employee_add'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Laisser vide pour génération automatique.')

        response = client.post(
            reverse('admin:grh_employee_add'),
            {
                'matricule': '',
                'first_name': 'Fatou',
                'last_name': 'Sarr',
                'birth_date': '',
                'status': Employee.Status.ACTIVE,
                'department': str(self.department.pk),
                'job_title': 'Comptable',
                'hire_date': '2026-03-30',
                'email': '',
                'phone': '',
                'address': '',
                'emergency_contact_name': '',
                'emergency_contact_phone': '',
                'notes': '',
                '_save': 'Enregistrer',
            },
        )

        self.assertEqual(response.status_code, 302)
        employee = Employee.objects.get(first_name='Fatou', last_name='Sarr')
        self.assertTrue(employee.matricule.startswith('EMP-'))

    def test_admin_add_forms_accept_blank_generated_codes_and_reference(self):
        user = get_user_model().objects.create_superuser('admin_codes', 'admin.codes@example.com', 'StrongPassword123!')
        client = Client()
        client.force_login(user)

        for route_name in (
            'admin:grh_department_add',
            'admin:grh_contracttype_add',
            'admin:grh_leavetype_add',
            'admin:grh_contract_add',
        ):
            response = client.get(reverse(route_name))
            self.assertEqual(response.status_code, 200)
            self.assertContains(response, 'Laisser vide pour génération automatique.')

        department_response = client.post(
            reverse('admin:grh_department_add'),
            {
                'code': '',
                'name': 'Finance',
                'description': '',
                '_save': 'Enregistrer',
            },
        )
        self.assertEqual(department_response.status_code, 302)
        department = Department.objects.get(name='Finance')
        self.assertTrue(department.code.startswith('DEP-'))

        contract_type_response = client.post(
            reverse('admin:grh_contracttype_add'),
            {
                'code': '',
                'name': 'CDD',
                'default_duration_months': '12',
                'renewable': 'on',
                'description': '',
                '_save': 'Enregistrer',
            },
        )
        self.assertEqual(contract_type_response.status_code, 302)
        generated_contract_type = ContractType.objects.get(name='CDD')
        self.assertTrue(generated_contract_type.code.startswith('CT-'))

        leave_type_response = client.post(
            reverse('admin:grh_leavetype_add'),
            {
                'code': '',
                'name': 'Maladie',
                'is_paid': 'on',
                'annual_quota': '10',
                'description': '',
                '_save': 'Enregistrer',
            },
        )
        self.assertEqual(leave_type_response.status_code, 302)
        leave_type = LeaveType.objects.get(name='Maladie')
        self.assertTrue(leave_type.code.startswith('LVT-'))

        contract_response = client.post(
            reverse('admin:grh_contract_add'),
            {
                'reference': '',
                'employee': str(self.employee.pk),
                'contract_type': str(self.contract_type.pk),
                'status': Contract.Status.ACTIVE,
                'payroll_cycle': Contract.PayrollCycle.MONTHLY,
                'start_date': '2026-03-01',
                'end_date': '',
                'base_salary': '150000.00',
                'housing_allowance': '20000.00',
                'transport_allowance': '10000.00',
                'other_allowance': '5000.00',
                'notes': '',
                '_save': 'Enregistrer',
            },
        )
        self.assertEqual(contract_response.status_code, 302)
        contract = Contract.objects.get(employee=self.employee, start_date='2026-03-01')
        self.assertTrue(contract.reference.startswith('CTR-'))
