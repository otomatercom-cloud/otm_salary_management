# -*- coding: utf-8 -*-
import calendar as calendar_module
from datetime import timedelta

from odoo import _, api, fields, models
from odoo.exceptions import UserError


class OtmSalaryStatement(models.Model):
    """One employee's salary for one month - gross salary minus a
    deduction for days genuinely uncovered by attendance or approved
    leave. Deliberately simple: no statutory deductions, no payslip
    generation - just gross minus unpaid-absence deduction.

    Absence detection reuses logic_leave_attendance's own working-day /
    holiday / approved-leave helpers (already used by the Attendance
    Exceptions dashboard), rather than re-implementing that logic here -
    so "who was absent" always means the same thing across both tools.
    """
    _name = 'otm.salary.statement'
    _description = 'Salary Statement'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'year desc, month desc, id desc'

    name = fields.Char(compute='_compute_name', store=True)
    employee_id = fields.Many2one('hr.employee', required=True, tracking=True)
    department_id = fields.Many2one(related='employee_id.department_id', store=True, readonly=True)

    month = fields.Selection([
        ('1', 'January'), ('2', 'February'), ('3', 'March'), ('4', 'April'),
        ('5', 'May'), ('6', 'June'), ('7', 'July'), ('8', 'August'),
        ('9', 'September'), ('10', 'October'), ('11', 'November'), ('12', 'December'),
    ], required=True, default=lambda self: str(fields.Date.context_today(self).month))
    year = fields.Integer(required=True, default=lambda self: fields.Date.context_today(self).year)
    date_from = fields.Date(compute='_compute_date_range', store=True)
    date_to = fields.Date(compute='_compute_date_range', store=True)
    settlement_date = fields.Date(
        help='When this salary is actually expected to be paid - typically some time '
             'after the cycle ends (e.g. a period ending Aug 20 might settle Sept 5-6). '
             'Not auto-computed, since the exact date genuinely varies - set it directly.',
    )

    gross_salary = fields.Float(required=True)
    working_days_in_month = fields.Integer(readonly=True, copy=False)
    absent_days = fields.Float(readonly=True, copy=False, help='Working days with no attendance AND no approved leave AND not a holiday/week-off.')
    per_day_rate = fields.Float(readonly=True, copy=False, help='Gross Salary / 30 - same convention commonly used in statutory payroll, for consistency if this is ever cross-checked against real payroll.')
    deduction_amount = fields.Float(readonly=True, copy=False)
    net_salary = fields.Float(readonly=True, copy=False)

    state = fields.Selection([
        ('draft', 'Draft'),
        ('confirmed', 'Confirmed'),
    ], default='draft', required=True, tracking=True, copy=False)

    _sql_constraints = [
        ('employee_month_year_uniq', 'unique(employee_id, month, year)',
         'A salary statement already exists for this employee and month.'),
    ]

    @api.depends('employee_id', 'month', 'year')
    def _compute_name(self):
        for statement in self:
            if statement.employee_id and statement.month and statement.year:
                month_label = dict(statement._fields['month'].selection).get(statement.month, '')
                statement.name = '%s - %s %s' % (statement.employee_id.name, month_label, statement.year)
            else:
                statement.name = _('New Salary Statement')

    @api.depends('month', 'year', 'employee_id')
    def _compute_date_range(self):
        for statement in self:
            if not (statement.month and statement.year):
                statement.date_from = False
                statement.date_to = False
                continue

            month = int(statement.month)
            year = statement.year
            cycle_start_day = (
                statement.employee_id.company_id.otm_salary_cycle_start_day
                if statement.employee_id else 1
            ) or 1

            if cycle_start_day <= 1:
                # Normal calendar month: 1st to last day.
                last_day = calendar_module.monthrange(year, month)[1]
                statement.date_from = fields.Date.to_date('%s-%02d-01' % (year, month))
                statement.date_to = fields.Date.to_date('%s-%02d-%02d' % (year, month, last_day))
            else:
                # Custom cycle - the cycle ENDS in the selected Month/Year
                # (e.g. cycle_start_day=21, Month=August -> the cycle runs
                # July 21 to Aug 20; "August" is named for where it settles,
                # not where it starts, matching the July21-Aug20 example
                # this was built for).
                if month > 1:
                    start_year, start_month = year, month - 1
                else:
                    start_year, start_month = year - 1, 12
                # Clamp to the actual last day of each month, in case
                # cycle_start_day is higher than a short month has (e.g. 31
                # in a 30-day or February month).
                start_last_day = calendar_module.monthrange(start_year, start_month)[1]
                end_last_day = calendar_module.monthrange(year, month)[1]
                actual_start_day = min(cycle_start_day, start_last_day)
                actual_end_day = min(cycle_start_day - 1, end_last_day)
                statement.date_from = fields.Date.to_date('%s-%02d-%02d' % (start_year, start_month, actual_start_day))
                statement.date_to = fields.Date.to_date('%s-%02d-%02d' % (year, month, actual_end_day))

    @api.onchange('employee_id')
    def _onchange_employee_gross_salary(self):
        if self.employee_id and not self.gross_salary:
            self.gross_salary = self.employee_id.monthly_gross_salary

    def action_compute(self):
        for statement in self:
            if statement.state == 'confirmed':
                raise UserError(_('"%s" is confirmed - reset to draft first if it genuinely needs recomputing.') % statement.name)
            statement._compute_deduction()

    def _compute_deduction(self):
        self.ensure_one()
        employee = self.employee_id
        working_weekdays = employee._get_working_weekdays()
        holiday_dates = employee._get_holiday_dates(self.date_from, self.date_to)
        leave_dates = employee._get_approved_leave_by_date(self.date_from, self.date_to)

        attendances = self.env['hr.attendance'].search([
            ('employee_id', '=', employee.id),
            ('check_in', '>=', fields.Datetime.to_string(fields.Datetime.from_string('%s 00:00:00' % self.date_from))),
            ('check_in', '<', fields.Datetime.to_string(fields.Datetime.from_string('%s 00:00:00' % (self.date_to + timedelta(days=1))))),
        ])
        attended_dates = {fields.Datetime.context_timestamp(employee, a.check_in).date() for a in attendances}

        working_days = 0
        absent_days = 0
        current = self.date_from
        while current <= self.date_to:
            if current.weekday() in working_weekdays and current not in holiday_dates:
                working_days += 1
                if current not in attended_dates and current not in leave_dates:
                    absent_days += 1
            current += timedelta(days=1)

        per_day_rate = (self.gross_salary / 30.0) if self.gross_salary else 0.0
        deduction = per_day_rate * absent_days

        self.write({
            'working_days_in_month': working_days,
            'absent_days': absent_days,
            'per_day_rate': per_day_rate,
            'deduction_amount': deduction,
            'net_salary': self.gross_salary - deduction,
        })

    def action_confirm(self):
        for statement in self:
            if statement.state != 'draft':
                raise UserError(_('Only draft statements can be confirmed.'))
            if not statement.working_days_in_month and not statement.absent_days:
                # never computed at all yet - compute once before locking it
                statement._compute_deduction()
            statement.state = 'confirmed'

    def action_reset_to_draft(self):
        self.write({'state': 'draft'})
