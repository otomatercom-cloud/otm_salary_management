# -*- coding: utf-8 -*-
from odoo import fields, models


class ResCompany(models.Model):
    _inherit = 'res.company'

    otm_salary_cycle_start_day = fields.Integer(
        string='Salary Cycle Start Day', default=1,
        help='Day of the month a salary cycle starts on. Leave at 1 for a normal '
             'calendar month (1st to last day). Set to e.g. 21 for a cycle like '
             '"21st of one month to 20th of the next" - a Salary Statement\'s Month/Year '
             'then means the cycle ENDING in that month (e.g. "August" = July 21 to Aug 20).',
    )
