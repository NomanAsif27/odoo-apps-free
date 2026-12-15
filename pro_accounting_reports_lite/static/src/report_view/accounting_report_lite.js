import { Component, onMounted, onWillStart, onWillUnmount, proxy, signal, t, useProps } from "@odoo/owl";
import { Dialog } from "@web/core/dialog/dialog";
import { _t } from "@web/core/l10n/translation";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";
import { useSetupAction } from "@web/search/action_hook";
import { standardActionServiceProps } from "@web/webclient/actions/action_plugin";

export const DATE_FILTER_LABELS = {
    today: _t("Today"),
    this_month: _t("This month"),
    this_quarter: _t("This quarter"),
    this_year: _t("This financial year"),
    last_month: _t("Last month"),
    last_quarter: _t("Last quarter"),
    last_year: _t("Last financial year"),
    custom: _t("Custom"),
};

const SINGLE_DATE_LABELS = {
    today: _t("Today"),
    last_month: _t("End of last month"),
    last_quarter: _t("End of last quarter"),
    last_year: _t("End of last financial year"),
    custom: _t("Custom date"),
};

/** The reports of this app, opened from the report switcher. */
export const FREE_REPORTS = [
    { key: "profit_loss", name: _t("Profit and Loss"), action: "pro_accounting_reports_lite.action_profit_loss" },
    { key: "balance_sheet", name: _t("Balance Sheet"), action: "pro_accounting_reports_lite.action_balance_sheet" },
    { key: "trial_balance", name: _t("Trial Balance"), action: "pro_accounting_reports_lite.action_trial_balance" },
];

/** Features of the full version (Accounting Reports for Community), shown with a PRO badge. */
export const PRO_FEATURES = {
    general_ledger: {
        name: _t("General Ledger"),
        text: _t("Every account with its journal items, initial balance and running balance."),
    },
    partner_ledger: {
        name: _t("Partner Ledger"),
        text: _t("What each customer and vendor owes, item by item, with their running balance."),
    },
    aged_receivable: {
        name: _t("Aged Receivable"),
        text: _t("Open customer invoices by age: not due, 1-30, 31-60, 61-90, 91-120 days and older."),
    },
    aged_payable: {
        name: _t("Aged Payable"),
        text: _t("Open vendor bills by age, so you see what to pay first."),
    },
    tax_report: {
        name: _t("Tax Report and Tax Return"),
        text: _t("Tax collected and paid per tax, and your country's tax return with its boxes."),
    },
    bank_reconciliation: {
        name: _t("Bank Reconciliation"),
        text: _t("Import bank statements and match each bank line with invoices, bills and payments."),
    },
    comparison: {
        name: _t("Compare periods"),
        text: _t("Put this period next to the previous period or the same period last year, up to 12 columns."),
    },
    journals: {
        name: _t("Filter by journal"),
        text: _t("Run a report on some journals only, for example sales or one bank account."),
    },
    excel: {
        name: _t("Excel export"),
        text: _t("Download the report as an Excel file with every line unfolded, ready for your accountant."),
    },
    drill_down: {
        name: _t("Open journal items"),
        text: _t("Click any account to see the journal items behind the amount and open each entry."),
    },
};

export const PRO_REPORTS = [
    "general_ledger", "partner_ledger", "aged_receivable", "aged_payable", "tax_report", "bank_reconciliation",
];

/** Lines to show for a search text: matching lines plus their parents, and totals. */
export function filterLines(lines, search) {
    const text = (search || "").trim().toLowerCase();
    if (!text) {
        return lines;
    }
    const byId = Object.fromEntries(lines.map((line) => [line.id, line]));
    const keep = new Set();
    for (const line of lines) {
        if (line.kind === "total" || line.name.toLowerCase().includes(text)) {
            let current = line;
            while (current && !keep.has(current.id)) {
                keep.add(current.id);
                current = byId[current.parent_id];
            }
        }
    }
    return lines.filter((line) => keep.has(line.id));
}

/** Options after folding or unfolding one line. */
export function toggledOptions(options, lines, line) {
    let unfolded = new Set(options.unfolded || []);
    let unfoldAll = options.unfold_all;
    if (line.unfolded) {
        if (unfoldAll) {
            unfoldAll = false;
            unfolded = new Set(lines.filter((l) => l.unfolded).map((l) => l.id));
        }
        for (const id of [...unfolded]) {
            if (id === line.id || id.startsWith(`${line.id}|`)) {
                unfolded.delete(id);
            }
        }
    } else {
        unfolded.add(line.id);
    }
    return { unfolded: [...unfolded], unfold_all: unfoldAll };
}

export class ProFeatureDialog extends Component {
    static template = "pro_accounting_reports_lite.ProFeatureDialog";
    static components = { Dialog };
    props = useProps({ feature: t.string(), url: t.string(), close: t.function() });

    get feature() {
        return PRO_FEATURES[this.props.feature];
    }

    get others() {
        return Object.entries(PRO_FEATURES)
            .filter(([key]) => key !== this.props.feature)
            .map(([, feature]) => feature.name);
    }

    openStore() {
        window.open(this.props.url, "_blank", "noopener");
        this.props.close();
    }
}

export class AccountingReportLite extends Component {
    static template = "pro_accounting_reports_lite.AccountingReport";
    props = useProps(standardActionServiceProps);

    setup() {
        this.orm = useService("orm");
        this.actionService = useService("action");
        this.dialog = useService("dialog");
        this.reportKey = this.props.action.params?.report || this.props.action.context?.report;
        this.options = { ...(this.props.state?.options || {}) };
        this.freeReports = FREE_REPORTS;
        this.proReports = PRO_REPORTS.map((key) => ({ key, name: PRO_FEATURES[key].name }));
        // Signals, for t-model.
        this.search = signal("");
        this.customFrom = signal("");
        this.customTo = signal("");
        this.state = proxy({
            report: null,
            loading: false,
            open: null,
        });
        useSetupAction({ getLocalState: () => ({ options: this.options }) });
        onWillStart(() => this.load());
        this.onDocumentClick = (ev) => {
            if (this.state.open && !ev.target.closest(".o_pro_lite_dropdown")) {
                this.state.open = null;
            }
        };
        onMounted(() => document.addEventListener("click", this.onDocumentClick, true));
        onWillUnmount(() => document.removeEventListener("click", this.onDocumentClick, true));
    }

    // ------------------------------------------------------------------ data
    async load(changes = {}) {
        this.options = { ...this.options, ...changes };
        this.state.loading = true;
        try {
            const report = await this.orm.call("pro.accounting.report.lite", "get_report", [
                this.reportKey,
                this.options,
            ]);
            this.options = report.options;
            this.state.report = report;
            this.customFrom.set(report.options.date_from || "");
            this.customTo.set(report.options.date_to || "");
        } finally {
            this.state.loading = false;
        }
    }

    get report() {
        return this.state.report;
    }

    get visibleLines() {
        return filterLines(this.report.lines, this.search());
    }

    get dateLabels() {
        return this.report.filters.single_date ? SINGLE_DATE_LABELS : DATE_FILTER_LABELS;
    }

    get dateButtonLabel() {
        const filter = this.options.date_filter;
        return filter === "custom" ? this.report.subtitle : this.dateLabels[filter];
    }

    get anyUnfoldable() {
        return this.report.lines.some((line) => line.unfoldable);
    }

    // ------------------------------------------------------------------ pro features
    showPro(feature, ev) {
        ev?.stopPropagation();
        this.state.open = null;
        this.dialog.add(ProFeatureDialog, { feature, url: this.report.pro_url });
    }

    openReport(report) {
        this.state.open = null;
        if (report.key !== this.reportKey) {
            return this.actionService.doAction(report.action, { clearBreadcrumbs: true });
        }
    }

    // ------------------------------------------------------------------ filters
    toggleDropdown(name) {
        this.state.open = this.state.open === name ? null : name;
    }

    setDateFilter(filter) {
        if (filter === "custom") {
            this.state.open = "date_custom";
            return;
        }
        this.state.open = null;
        this.load({ date_filter: filter });
    }

    applyCustomDates() {
        this.state.open = null;
        this.load({
            date_filter: "custom",
            date_from: this.customFrom(),
            date_to: this.customTo(),
        });
    }

    toggleOption(name) {
        this.load({ [name]: !this.options[name] });
    }

    toggleUnfoldAll() {
        this.load({ unfold_all: !this.options.unfold_all, unfolded: [] });
    }

    // ------------------------------------------------------------------ lines
    onLineClick(line) {
        if (line.unfoldable) {
            this.load(toggledOptions(this.options, this.report.lines, line));
        }
    }

    lineClass(line) {
        const classes = [`o_pro_lite_line_${line.kind}`, `o_pro_lite_level_${Math.min(line.level, 4)}`];
        if (line.unfoldable) {
            classes.push("o_pro_lite_clickable");
        }
        return classes.join(" ");
    }

    cellClass(index) {
        return this.report.columns[index].type === "monetary" ? "text-end text-nowrap" : "text-nowrap";
    }

    // ------------------------------------------------------------------ exports
    async printPdf() {
        const action = await this.orm.call("pro.accounting.report.lite", "action_print_pdf", [
            this.reportKey,
            this.options,
        ]);
        return this.actionService.doAction(action);
    }
}

registry.category("actions").add("pro_accounting_report_lite", AccountingReportLite);
