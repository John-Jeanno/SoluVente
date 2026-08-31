import calendar
from decimal import Decimal
from io import BytesIO
from datetime import date as dt_date, timedelta

from django.contrib.admin.views.decorators import staff_member_required
from django.db.models import Count, Sum
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, render
from django.utils import timezone
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import cm
from reportlab.pdfgen import canvas

from .models import AttendanceRecord, Contract, Department, Employee, LeaveRequest, PayrollEntry


@staff_member_required
def dashboard(request):
    today = timezone.localdate()
    current_month = today.month
    current_year = today.year
    renewal_limit = today + timedelta(days=45)
    month_attendances = AttendanceRecord.objects.filter(date__year=current_year, date__month=current_month)
    today_attendances = AttendanceRecord.objects.filter(date=today)

    payrolls = PayrollEntry.objects.filter(year=current_year, month=current_month)
    payroll_totals = payrolls.aggregate(
        gross_total=Sum('gross_salary'),
        net_total=Sum('net_salary'),
    )
    attendance_totals = month_attendances.aggregate(total_hours=Sum('worked_hours'))

    context = {
        'today': today,
        'employee_count': Employee.objects.count(),
        'active_employee_count': Employee.objects.filter(status=Employee.Status.ACTIVE).count(),
        'active_contract_count': Contract.objects.filter(status=Contract.Status.ACTIVE).count(),
        'pending_leave_count': LeaveRequest.objects.filter(status=LeaveRequest.Status.PENDING).count(),
        'present_today_count': today_attendances.filter(status__in=[AttendanceRecord.Status.PRESENT, AttendanceRecord.Status.LATE, AttendanceRecord.Status.REMOTE, AttendanceRecord.Status.HALF_DAY]).count(),
        'late_today_count': today_attendances.filter(status=AttendanceRecord.Status.LATE).count(),
        'absent_today_count': today_attendances.filter(status=AttendanceRecord.Status.ABSENT).count(),
        'attendance_hours_total': attendance_totals['total_hours'] or Decimal('0.00'),
        'gross_payroll_total': payroll_totals['gross_total'] or 0,
        'net_payroll_total': payroll_totals['net_total'] or 0,
        'department_stats': Department.objects.annotate(employee_total=Count('employees')).order_by('-employee_total', 'name'),
        'contracts_ending_soon': Contract.objects.filter(
            status=Contract.Status.ACTIVE,
            end_date__isnull=False,
            end_date__lte=renewal_limit,
            end_date__gte=today,
        ).select_related('employee', 'contract_type').order_by('end_date')[:8],
        'recent_payrolls': payrolls.select_related('employee').order_by('-updated_at')[:8],
        'pending_leaves': LeaveRequest.objects.filter(status=LeaveRequest.Status.PENDING).select_related('employee', 'leave_type').order_by('start_date')[:8],
        'recent_attendances': today_attendances.select_related('employee').order_by('employee__last_name')[:10],
    }
    return render(request, 'grh/dashboard.html', context)


def _draw_amount(c, x_right, y, label, amount, bold=False):
    label_font = 'Helvetica-Bold' if bold else 'Helvetica'
    value_font = 'Helvetica-Bold' if bold else 'Helvetica'
    c.setFont(label_font, 11)
    c.drawString(2.2 * cm, y, label)
    value = f'{amount:,.2f} FCFA'.replace(',', ' ')
    c.setFont(value_font, 11)
    c.drawRightString(x_right, y, value)


@staff_member_required
def payroll_pdf(request, pk):
    payroll = get_object_or_404(PayrollEntry.objects.select_related('employee', 'contract', 'employee__department'), pk=pk)
    _, last_day = calendar.monthrange(payroll.year, payroll.month)
    period_start = dt_date(payroll.year, payroll.month, 1)
    period_end = dt_date(payroll.year, payroll.month, last_day)
    attendances = AttendanceRecord.objects.filter(employee=payroll.employee, date__range=(period_start, period_end))
    attendance_stats = {
        'present': attendances.filter(status=AttendanceRecord.Status.PRESENT).count(),
        'late': attendances.filter(status=AttendanceRecord.Status.LATE).count(),
        'absent': attendances.filter(status=AttendanceRecord.Status.ABSENT).count(),
        'remote': attendances.filter(status=AttendanceRecord.Status.REMOTE).count(),
        'hours': attendances.aggregate(total=Sum('worked_hours'))['total'] or Decimal('0.00'),
    }

    buffer = BytesIO()
    c = canvas.Canvas(buffer, pagesize=A4)
    width, height = A4

    c.setTitle(f'Bulletin de paie {payroll.bulletin_reference}')
    c.setStrokeColor(colors.HexColor('#d8e4ec'))
    c.setFillColor(colors.HexColor('#16324a'))

    c.setFont('Helvetica-Bold', 22)
    c.drawString(2 * cm, height - 2.2 * cm, 'Bulletin de paie')

    c.setFont('Helvetica', 11)
    c.setFillColor(colors.HexColor('#62748a'))
    c.drawString(2 * cm, height - 3 * cm, 'SoluVente - Gestion des ressources humaines')
    c.drawRightString(width - 2 * cm, height - 2.2 * cm, payroll.bulletin_reference)
    c.drawRightString(width - 2 * cm, height - 3 * cm, f'Période: {payroll.period_label}')

    y = height - 4.4 * cm
    c.setFillColor(colors.HexColor('#16324a'))
    c.setFont('Helvetica-Bold', 12)
    c.drawString(2 * cm, y, 'Employé')
    c.drawString(11 * cm, y, 'Contrat')

    y -= 0.6 * cm
    c.setFont('Helvetica', 11)
    c.drawString(2 * cm, y, payroll.employee.full_name)
    c.drawString(11 * cm, y, payroll.contract.contract_type.name if payroll.contract else 'Non renseigné')
    y -= 0.5 * cm
    c.drawString(2 * cm, y, f'Matricule: {payroll.employee.matricule}')
    c.drawString(11 * cm, y, f'Département: {payroll.employee.department.name if payroll.employee.department else "-"}')
    y -= 0.5 * cm
    c.drawString(2 * cm, y, f'Poste: {payroll.employee.job_title}')
    c.drawString(11 * cm, y, f'Statut paiement: {payroll.get_payment_status_display()}')

    y -= 1 * cm
    c.setLineWidth(1)
    c.line(2 * cm, y, width - 2 * cm, y)

    y -= 0.9 * cm
    c.setFont('Helvetica-Bold', 12)
    c.drawString(2 * cm, y, 'Rémunération')
    y -= 0.7 * cm
    _draw_amount(c, width - 2 * cm, y, 'Salaire brut', payroll.gross_salary, bold=True)
    y -= 0.55 * cm
    _draw_amount(c, width - 2 * cm, y, 'Primes', payroll.bonus)
    y -= 0.55 * cm
    _draw_amount(c, width - 2 * cm, y, 'Heures supplémentaires', payroll.overtime_amount)
    y -= 0.55 * cm
    _draw_amount(c, width - 2 * cm, y, 'Retenues', payroll.deduction_amount)

    y -= 0.8 * cm
    c.setLineWidth(0.8)
    c.line(2 * cm, y, width - 2 * cm, y)
    y -= 0.65 * cm
    _draw_amount(c, width - 2 * cm, y, 'Salaire net', payroll.net_salary, bold=True)

    y -= 1.1 * cm
    c.setFont('Helvetica-Bold', 12)
    c.drawString(2 * cm, y, 'Présence et pointage')
    y -= 0.7 * cm
    c.setFont('Helvetica', 11)
    c.drawString(2 * cm, y, f'Présences: {attendance_stats["present"]}')
    c.drawString(6.5 * cm, y, f'Retards: {attendance_stats["late"]}')
    c.drawString(10.5 * cm, y, f'Absences: {attendance_stats["absent"]}')
    c.drawString(14.8 * cm, y, f'Télétravail: {attendance_stats["remote"]}')
    y -= 0.6 * cm
    c.drawString(2 * cm, y, f'Heures pointées sur la période: {attendance_stats["hours"]} h')

    if payroll.payment_date:
        y -= 1.1 * cm
        c.setFont('Helvetica-Bold', 12)
        c.drawString(2 * cm, y, 'Paiement')
        y -= 0.7 * cm
        c.setFont('Helvetica', 11)
        c.drawString(2 * cm, y, f'Date de paiement: {payroll.payment_date.strftime("%d/%m/%Y")}')

    if payroll.notes:
        y -= 1.1 * cm
        c.setFont('Helvetica-Bold', 12)
        c.drawString(2 * cm, y, 'Notes')
        y -= 0.7 * cm
        c.setFont('Helvetica', 10)
        text_obj = c.beginText(2 * cm, y)
        text_obj.setLeading(14)
        for line in payroll.notes.splitlines()[:8]:
            text_obj.textLine(line[:110])
        c.drawText(text_obj)

    footer_text = 'Document généré automatiquement par SoluVente GRH'
    c.setFont('Helvetica', 9)
    c.setFillColor(colors.HexColor('#64748b'))
    c.drawString(2 * cm, 1.6 * cm, footer_text)
    c.drawRightString(width - 2 * cm, 1.6 * cm, timezone.localtime().strftime('%d/%m/%Y %H:%M'))

    c.showPage()
    c.save()
    buffer.seek(0)

    response = HttpResponse(buffer.getvalue(), content_type='application/pdf')
    response['Content-Disposition'] = f'inline; filename="bulletin_{payroll.employee.matricule}_{payroll.year}{payroll.month:02d}.pdf"'
    return response
