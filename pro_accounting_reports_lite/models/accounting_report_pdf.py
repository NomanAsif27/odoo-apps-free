from odoo import api, models


class ReportAccountingLitePdf(models.AbstractModel):
    """Values of the shared PDF template. Each report has its own small model and template, because
    Odoo names the downloaded PDF after the report record it finds by template."""
    _name = "report.pro_accounting_reports_lite.report_accounting_pdf"
    _description = "Accounting Report Lite PDF"

    @api.model
    def _get_report_values(self, docids, data=None):
        data = data or {}
        report = self.env["pro.accounting.report.lite"].get_report(data.get("report_key"), data.get("options") or {})
        return {"report": report, "doc_ids": docids, "doc_model": "pro.accounting.report.lite"}


class ReportLitePdfProfitLoss(models.AbstractModel):
    _name = "report.pro_accounting_reports_lite.report_pdf_profit_loss"
    _inherit = "report.pro_accounting_reports_lite.report_accounting_pdf"
    _description = "Profit and Loss PDF (Lite)"


class ReportLitePdfBalanceSheet(models.AbstractModel):
    _name = "report.pro_accounting_reports_lite.report_pdf_balance_sheet"
    _inherit = "report.pro_accounting_reports_lite.report_accounting_pdf"
    _description = "Balance Sheet PDF (Lite)"


class ReportLitePdfTrialBalance(models.AbstractModel):
    _name = "report.pro_accounting_reports_lite.report_pdf_trial_balance"
    _inherit = "report.pro_accounting_reports_lite.report_accounting_pdf"
    _description = "Trial Balance PDF (Lite)"
