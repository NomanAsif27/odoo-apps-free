import { expect, test } from "@odoo/hoot";
import { click, queryAll } from "@odoo/hoot-dom";
import { animationFrame } from "@odoo/hoot-mock";
import {
    clickSave,
    defineModels,
    fields,
    models,
    mountView,
    onRpc,
} from "@web/../tests/web_test_helpers";

const INTERNAL = 1;
const PORTAL = 2;
const SALES_USER = 10;
const SALES_ADMIN = 11;
const MULTI_COMPANY = 20;

const hierarchy = {
    groups: {
        [INTERNAL]: { id: INTERNAL, name: "Internal User", comment: "", privilege_id: 100, disjoint_ids: [PORTAL], implied_ids: [], all_implied_ids: [INTERNAL] },
        [PORTAL]: { id: PORTAL, name: "Portal", comment: "", privilege_id: 100, disjoint_ids: [INTERNAL], implied_ids: [], all_implied_ids: [PORTAL] },
        [SALES_USER]: { id: SALES_USER, name: "User: Own Documents Only", comment: "", privilege_id: 101, disjoint_ids: [], implied_ids: [INTERNAL], all_implied_ids: [SALES_USER, INTERNAL] },
        [SALES_ADMIN]: { id: SALES_ADMIN, name: "Administrator", comment: "", privilege_id: 101, disjoint_ids: [], implied_ids: [SALES_USER], all_implied_ids: [SALES_ADMIN, SALES_USER, INTERNAL] },
        [MULTI_COMPANY]: { id: MULTI_COMPANY, name: "Multi Companies", comment: "", privilege_id: false, disjoint_ids: [], implied_ids: [], all_implied_ids: [MULTI_COMPANY] },
    },
    privileges: {
        100: { id: 100, name: "User types", category_id: 1000, sequence: 0, group_ids: [INTERNAL, PORTAL] },
        101: { id: 101, name: "Sales", category_id: 1001, sequence: 1, group_ids: [SALES_USER, SALES_ADMIN] },
    },
    categories: [
        { id: 1000, name: "User types", privilege_ids: [100] },
        { id: 1001, name: "Sales", privilege_ids: [101] },
    ],
};

class MatrixGroup extends models.Model {
    _name = "pro.matrix.group";

    name = fields.Char();

    _records = [
        { id: INTERNAL, name: "Internal User" },
        { id: PORTAL, name: "Portal" },
        { id: SALES_USER, name: "User: Own Documents Only" },
        { id: SALES_ADMIN, name: "Administrator" },
        { id: MULTI_COMPANY, name: "Multi Companies" },
    ];
}

class MatrixUser extends models.Model {
    _name = "pro.matrix.user";

    name = fields.Char();
    group_ids = fields.Many2many({ relation: "pro.matrix.group" });
    view_group_hierarchy = fields.Json();

    // Odoo 20 stores only the groups that were ticked: Administrator brings the lower level and Internal User.
    _records = [
        { id: 1, name: "Sales Manager", group_ids: [SALES_ADMIN], view_group_hierarchy: hierarchy },
        { id: 2, name: "Employee", group_ids: [INTERNAL], view_group_hierarchy: hierarchy },
    ];
}

defineModels([MatrixGroup, MatrixUser]);

const arch = /* xml */ `
    <form>
        <sheet>
            <notebook>
                <page name="access_rights" string="Access Rights">
                    <field name="group_ids" widget="pro_user_group_matrix" nolabel="1"/>
                </page>
            </notebook>
        </sheet>
    </form>`;

function row(name) {
    return `.o_pro_group_row:has(.o_pro_group_label:contains(${name}))`;
}

test("shows the rights grouped by app, with inherited rights marked", async () => {
    await mountView({ type: "form", resModel: "pro.matrix.user", resId: 1, arch });

    // One section per app, then Extra Rights.
    expect(queryAll(".o_pro_group_category_header h4").map((el) => el.textContent)).toEqual([
        "User types",
        "Sales",
        "Extra Rights",
    ]);
    expect(`${row("Administrator")} input`).toBeChecked();
    expect(`${row("Administrator")} input`).toBeEnabled();
    expect(`${row("Administrator")} .o_pro_group_badge`).toHaveCount(0);

    expect(`${row("User: Own Documents Only")} input`).toBeChecked();
    expect(`${row("User: Own Documents Only")} input`).not.toBeEnabled();
    expect(`${row("User: Own Documents Only")} .o_pro_group_badge`).toHaveText("Inherited");
    expect(`${row("User: Own Documents Only")} .o_pro_group_help`).toHaveText("Sales Inherited from: Administrator");

    expect(`${row("Internal User")} .o_pro_group_badge`).toHaveText("Inherited");
    expect(`${row("Portal")} input`).not.toBeChecked();
    expect(`${row("Multi Companies")} input`).not.toBeChecked();
});

test("flags conflicting rights", async () => {
    await mountView({ type: "form", resModel: "pro.matrix.user", resId: 1, arch });

    await click(`${row("Portal")} input`);
    await animationFrame();
    expect(`${row("Portal")} input`).toBeChecked();
    // Internal User is still brought by the Sales rights, so Portal is in conflict.
    expect(`${row("Portal")} .o_pro_group_badge`).toHaveText("Conflict");
});

test("unticking a right removes the rights it brought", async () => {
    onRpc("web_save", ({ args }) => {
        expect.step("web_save");
        expect(args[1]).toInclude("group_ids");
    });
    await mountView({ type: "form", resModel: "pro.matrix.user", resId: 1, arch });

    await click(`${row("Administrator")} input`);
    await animationFrame();
    expect(`${row("Administrator")} input`).not.toBeChecked();
    expect(`${row("User: Own Documents Only")} input`).not.toBeChecked();
    expect(`${row("User: Own Documents Only")} input`).toBeEnabled();
    expect(`${row("Internal User")} input`).not.toBeChecked();

    await click(`${row("User: Own Documents Only")} input`);
    await animationFrame();
    await clickSave();
    expect.verifySteps(["web_save"]);
    expect(`${row("Administrator")} input`).not.toBeChecked();
    expect(`${row("User: Own Documents Only")} input`).toBeChecked();
    expect(`${row("Internal User")} .o_pro_group_badge`).toHaveText("Inherited");
});

test("ticking a right marks what it brings as inherited", async () => {
    await mountView({ type: "form", resModel: "pro.matrix.user", resId: 2, arch });

    expect(`${row("User: Own Documents Only")} input`).not.toBeChecked();
    await click(`${row("Administrator")} input`);
    await animationFrame();
    expect(`${row("User: Own Documents Only")} input`).toBeChecked();
    expect(`${row("User: Own Documents Only")} .o_pro_group_badge`).toHaveText("Inherited");
    expect(`${row("Internal User")} .o_pro_group_badge`).toHaveText("Inherited");
});
