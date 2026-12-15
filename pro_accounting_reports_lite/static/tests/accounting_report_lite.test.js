import { describe, expect, test } from "@odoo/hoot";
import { click, queryAll, queryAllTexts, queryFirst } from "@odoo/hoot-dom";
import { animationFrame } from "@odoo/hoot-mock";
import { defineMailModels } from "@mail/../tests/mail_test_helpers";
import { WebClient } from "@web/webclient/webclient";
import { getService, mountWithCleanup, onRpc, patchWithCleanup } from "@web/../tests/web_test_helpers";
import { filterLines, toggledOptions } from "@pro_accounting_reports_lite/report_view/accounting_report_lite";

defineMailModels();
describe.current.tags("desktop");

const PRO_URL = "https://apps.odoo.com/apps/modules/19.0/pro_accounting_reports";

function fakeReport(options) {
    const unfolded = options.unfold_all || (options.unfolded || []).includes("node:revenue");
    const lines = [
        { id: "node:revenue", parent_id: false, name: "Revenue", level: 0, kind: "group",
          values: [100], display: ["$ 100.00"], unfoldable: true, unfolded, locked: false },
    ];
    if (unfolded) {
        lines.push({ id: "node:revenue|account:1", parent_id: "node:revenue", name: "400000 Product Sales",
                     level: 1, kind: "account", values: [100], display: ["$ 100.00"], unfoldable: false,
                     unfolded: false, locked: true });
    }
    lines.push({ id: "node:net_profit", parent_id: false, name: "Net Profit", level: 0, kind: "total",
                 values: [100], display: ["$ 100.00"], unfoldable: false, unfolded: false, locked: false });
    return {
        key: "profit_loss", title: "Profit and Loss", subtitle: "01/01/2026 - 12/31/2026", companies: "YourCompany",
        columns: [{ name: "Balance", subname: "", type: "monetary" }],
        lines,
        filters: { date: ["this_month", "this_year", "custom"], single_date: false },
        options: { date_filter: "this_year", date_from: "2026-01-01", date_to: "2026-12-31", include_draft: false,
                   hide_zero: true, unfold_all: false, unfolded: [], ...options },
        pro_url: PRO_URL,
    };
}

async function openReport(calls) {
    onRpc("pro.accounting.report.lite", "get_report", ({ args }) => {
        calls.push(args[1]);
        return fakeReport(args[1]);
    });
    await mountWithCleanup(WebClient);
    await getService("action").doAction({
        type: "ir.actions.client", tag: "pro_accounting_report_lite", params: { report: "profit_loss" },
    });
}

test("search keeps matching lines, their parents and totals", () => {
    const lines = [
        { id: "a", parent_id: false, name: "Revenue", kind: "group" },
        { id: "a|1", parent_id: "a", name: "400100 Services", kind: "account" },
        { id: "t", parent_id: false, name: "Net Profit", kind: "total" },
    ];
    expect(filterLines(lines, "services").map((l) => l.id)).toEqual(["a", "a|1", "t"]);
    expect(toggledOptions({ unfold_all: false, unfolded: [] }, lines, { id: "a", unfolded: false })).toEqual({
        unfolded: ["a"], unfold_all: false,
    });
});

test("report renders, unfolds and changes dates", async () => {
    const calls = [];
    await openReport(calls);
    expect(".o_pro_lite_title").toHaveText("Profit and Loss");
    expect(queryAllTexts(".o_pro_lite_table tbody td.o_pro_lite_name")).toEqual(["Revenue", "Net Profit"]);
    await click("tr[data-line-id='node:revenue']");
    await animationFrame();
    expect(calls.at(-1).unfolded).toEqual(["node:revenue"]);
    expect(queryAll("tr[data-line-id='node:revenue|account:1'] .o_pro_lite_open").length).toBe(1);

    await click(".o_pro_lite_date_button");
    await animationFrame();
    await click(".o_pro_lite_date_this_month");
    await animationFrame();
    expect(calls.at(-1).date_filter).toBe("this_month");
});

test("custom dates are sent to the server", async () => {
    const calls = [];
    await openReport(calls);
    await click(".o_pro_lite_date_button");
    await animationFrame();
    await click(".o_pro_lite_date_custom");
    await animationFrame();
    for (const [selector, value] of [[".o_pro_lite_from", "2026-02-01"], [".o_pro_lite_to", "2026-02-28"]]) {
        const input = queryFirst(selector);
        input.value = value;
        input.dispatchEvent(new Event("input", { bubbles: true }));
    }
    await animationFrame();
    await click(".o_pro_lite_apply_dates");
    await animationFrame();
    expect([calls.at(-1).date_filter, calls.at(-1).date_from, calls.at(-1).date_to]).toEqual([
        "custom", "2026-02-01", "2026-02-28",
    ]);
});

test("full version features open the upgrade dialog without reloading the report", async () => {
    const calls = [];
    const opened = [];
    patchWithCleanup(window, { open: (url) => opened.push(url) });
    await openReport(calls);
    const loads = calls.length;
    for (const selector of [".o_pro_lite_xlsx", ".o_pro_lite_comparison_button", ".o_pro_lite_journal_button"]) {
        await click(selector);
        await animationFrame();
        expect(".modal .o_pro_lite_dialog").toHaveCount(1);
        await click(".modal .btn-secondary");
        await animationFrame();
        expect(".modal").toHaveCount(0);
    }
    expect(calls.length).toBe(loads);

    await click(".o_pro_lite_switch");
    await animationFrame();
    expect(queryAll(".o_pro_lite_report_menu .o_pro_lite_locked").length).toBe(6);
    await click(".o_pro_lite_report_general_ledger");
    await animationFrame();
    expect(".modal-title").toHaveText("General Ledger");
    await click(".modal .o_pro_lite_get_pro");
    await animationFrame();
    expect(opened).toEqual([PRO_URL]);
    expect(".modal").toHaveCount(0);
});

test("the account link of an unfolded line is a full version feature", async () => {
    const calls = [];
    await openReport(calls);
    await click("tr[data-line-id='node:revenue']");
    await animationFrame();
    const loads = calls.length;
    await click("tr[data-line-id='node:revenue|account:1'] .o_pro_lite_open");
    await animationFrame();
    expect(".modal-title").toHaveText("Open journal items");
    expect(calls.length).toBe(loads);
});
