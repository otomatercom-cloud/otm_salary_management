# -*- coding: utf-8 -*-
{
    'name': 'Otomater Salary Management',
    'version': '19.0.1.0.0',
    'category': 'Human Resources',
    'summary': 'Simple monthly salary statements - gross salary minus unpaid/uncovered absence days',
    'description': """
Otomater Salary Management
=============================
A deliberately SIMPLE salary tool - not statutory payroll. No PF, ESI,
professional tax, or TDS. If you need those, use hr_payroll_community
(with otm_payroll_bridge to sync leave/absence data into it) instead -
this module is for cases that don't need the full compliance machinery,
just: fixed monthly salary, reduced for days genuinely uncovered by
attendance or approved leave.

HOW IT WORKS
--------------
1. Set each employee's Monthly Gross Salary (Employees > Work tab).
2. Generate a Salary Statement for a month (single employee, or in bulk
   for everyone) - it counts every working day in that month with NO
   attendance record AND NO approved leave AND that isn't a holiday or
   week-off, using the exact same attendance/leave data as the Attendance
   Exceptions dashboard (this module depends on logic_leave_attendance
   for that data, rather than re-implementing its own absence detection).
3. Deduction = (Gross Salary / 30) x uncovered absence days - the same
   per-day-rate convention hr_payroll_community itself uses, for
   familiarity if you ever do connect this to real payroll later.
4. Confirm the statement to lock it - a confirmed statement won't
   recompute even if attendance/leave records change afterward, so
   historical statements stay stable once finalized.

This module does NOT generate payslips, does NOT handle statutory
deductions, and is NOT a replacement for hr_payroll_community when real
compliance is required.
    """,
    'author': 'Otomater',
    'company': 'Otomater',
    'website': 'https://otomater.com',
    'license': 'OPL-1',
    'depends': ['logic_leave_attendance'],
    'data': [
        'security/otm_salary_management_groups.xml',
        'security/ir.model.access.csv',
        'views/otm_salary_statement_views.xml',
        'views/hr_employee_views.xml',
        'views/res_company_views.xml',
        'wizard/otm_salary_statement_generate_wizard_views.xml',
        'views/otm_salary_management_menus.xml',
    ],
    'installable': True,
    'application': True,
    'auto_install': False,
}
