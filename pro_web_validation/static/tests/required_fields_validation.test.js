import { expect, test } from "@odoo/hoot";
import { advanceFrame } from "@odoo/hoot-mock";
import {
    clickSave,
    contains,
    defineModels,
    fields,
    models,
    mountView,
    onRpc,
} from "@web/../tests/web_test_helpers";

class Contact extends models.Model {
    _name = "pro.validation.contact";

    name = fields.Char({ string: "Name" });
    email = fields.Char({ string: "Email" });
    phone = fields.Char({ string: "Phone" });
    note = fields.Char({ string: "Note" });

    _records = [{ id: 1, name: "Saved contact" }];
}

defineModels([Contact]);

const arch = /* xml */ `
    <form>
        <header>
            <button name="action_confirm" type="object" string="Confirm"/>
        </header>
        <sheet>
            <field name="name" required="1"/>
            <notebook>
                <page string="General" name="general">
                    <field name="note"/>
                </page>
                <page string="Contact Details" name="details">
                    <field name="email" required="1"/>
                    <field name="phone" required="1" readonly="1"/>
                </page>
            </notebook>
        </sheet>
    </form>`;

test("names the missing required field and opens its tab", async () => {
    await mountView({ type: "form", resModel: "pro.validation.contact", arch });

    expect(".o_notebook .nav-link[name='general']").toHaveClass("active");
    await contains(".o_field_widget[name='name'] input").edit("New contact");
    await clickSave();
    await advanceFrame(5);

    expect(".o_notification_content:first").toHaveText("Please complete the required field: Email");
    expect(".o_notification_bar:first").toHaveClass("bg-danger");
    expect(".o_notebook .nav-link[name='details']").toHaveClass("active");
    expect(".o_field_widget[name='email']").toHaveClass("o_field_invalid");
    expect(".o_field_widget[name='email'] input").toBeFocused();
});

test("lists every missing required field", async () => {
    await mountView({ type: "form", resModel: "pro.validation.contact", arch });

    await clickSave();
    await advanceFrame(5);

    // Phone is read-only, so the user cannot fill it in and it is not listed.
    expect(".o_notification_content:first").toHaveText(
        "Please complete the following required fields: Name, Email"
    );
    expect(".o_field_widget[name='name'] input").toBeFocused();
});

test("opens the missing field when an action button cannot save the record", async () => {
    onRpc("action_confirm", () => {
        expect.step("action_confirm");
        return true;
    });
    await mountView({ type: "form", resModel: "pro.validation.contact", resId: 1, arch });

    expect(".o_notebook .nav-link[name='general']").toHaveClass("active");
    await contains("button[name='action_confirm']").click();
    await advanceFrame(5);

    expect(".o_notification_content:first").toHaveText("Please complete the required field: Email");
    expect(".o_notebook .nav-link[name='details']").toHaveClass("active");
    expect(".o_field_widget[name='email'] input").toBeFocused();
    expect.verifySteps([]);
});
