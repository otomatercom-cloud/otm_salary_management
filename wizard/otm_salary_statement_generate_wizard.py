# -*- coding: utf-8 -*-
from odoo import _, api, fields, models
from odoo.exceptions import UserError


class OtmSalaryStatementGenerateWizard(models.TransientModel):
    """Generate Salary Statements for a month, in bulk - for every active
    employee with a Monthly Gross Salary set, or just the employees
    selected beforehand from the Employees list.
    """
    _name = 'otm.salary.statement.generate.wizard'
    _description = 'Generate Salary Statements'

    month = fields.Selection([
        ('1', 'January'), ('2', 'February'), ('3', 'March'), ('4', 'April'),
        ('5', 'May'), ('6', 'June'), ('7', 'July'), ('8', 'August'),
        ('9', 'September'), ('10', 'October'), ('11', 'November'), ('12', 'December'),
    ], required=True, default=lambda self: str(fields.Date.context_today(self).month))
    year = fields.Integer(required=True, default=lambda self: fields.Date.context_today(self).year)
    employee_ids = fields.Many2many(
        'hr.employee', string='Employees',
        help='Leave empty to generate for every active employee with a Monthly Gross Salary set.',
    )

    def action_generate(self):
        self.ensure_one()
        Statement = self.env['otm.salary.statement']

        employees = self.employee_ids
        if not employees:
            employees = self.env['hr.employee'].search([
                ('active', '=', True),
                ('monthly_gross_salary', '>', 0),
            ])
        if not employees:
            raise UserError(_('No employees to generate for - set a Monthly Gross Salary on at least one employee first.'))

        created = Statement
        skipped = 0
        for employee in employees:
            existing = Statement.search([
                ('employee_id', '=', employee.id),
                ('month', '=', self.month),
                ('year', '=', self.year),
            ], limit=1)
            if existing:
                skipped += 1
                continue
            statement = Statement.create({
                'employee_id': employee.id,
                'month': self.month,
                'year': self.year,
                'gross_salary': employee.monthly_gross_salary,
            })
            statement._compute_deduction()
            created |= statement

        message = _('%d statement(s) generated.') % len(created)
        if skipped:
            message += ' ' + _('%d skipped (already existed).') % skipped

        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': _('Salary Statements Generated'),
                'message': message,
                'type': 'success' if created else 'warning',
            },
        }
