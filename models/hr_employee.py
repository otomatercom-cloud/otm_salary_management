# -*- coding: utf-8 -*-
from odoo import fields, models


class HrEmployee(models.Model):
    _inherit = 'hr.employee'

    monthly_gross_salary = fields.Float(
        string='Monthly Gross Salary',
        help='Fixed monthly salary before any deduction for uncovered absence days. '
             'Used by Otomater Salary Management to generate monthly Salary Statements.',
    )
    otm_salary_statement_ids = fields.One2many('otm.salary.statement', 'employee_id', string='Salary Statements')
    otm_salary_statement_count = fields.Integer(compute='_compute_otm_salary_statement_count')

    def _compute_otm_salary_statement_count(self):
        for employee in self:
            employee.otm_salary_statement_count = len(employee.otm_salary_statement_ids)

    def action_view_otm_salary_statements(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'Salary Statements',
            'res_model': 'otm.salary.statement',
            'view_mode': 'list,form',
            'domain': [('employee_id', '=', self.id)],
            'context': {'default_employee_id': self.id},
        }
