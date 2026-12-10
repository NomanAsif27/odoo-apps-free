/** @odoo-module **/

import { patch } from "@web/core/utils/patch";
import { _t } from "@web/core/l10n/translation";
import { Record } from "@web/model/relational_model/record";
import { FormController } from "@web/views/form/form_controller";

// Opening a notebook page renders asynchronously, so the field may need a few frames to appear.
const FOCUS_ATTEMPTS = 10;

function getMissingEditableFields(record) {
    return [...record._unsetRequiredFields].filter(
        (fieldName) =>
            record.activeFields[fieldName] &&
            !record._isInvisible(fieldName) &&
            !record._isReadonly(fieldName)
    );
}

function getFieldLabel(record, fieldName) {
    return record.fields[fieldName]?.string || fieldName;
}

function escapeSelector(value) {
    return CSS.escape(value);
}

function getFieldWidget(root, fieldName) {
    return root.querySelector(`.o_field_widget[name="${escapeSelector(fieldName)}"]`);
}

function activateNotebookPage(root, archInfo, fieldName) {
    const field = [...archInfo.xmlDoc.querySelectorAll("field[name]")].find(
        (node) => node.getAttribute("name") === fieldName
    );
    const page = field?.closest("page");
    if (!page) {
        return;
    }

    const pageName = page.getAttribute("name");
    const pageTitle = page.getAttribute("string");
    const tabs = [...root.querySelectorAll(".o_notebook .nav-link[role='tab']")];
    const tab = pageName
        ? tabs.find((element) => element.getAttribute("name") === pageName)
        : tabs.find((element) => element.textContent.trim() === pageTitle);
    tab?.click();
}

function focusFirstInvalidField(controller) {
    const record = controller.model.root;
    const [fieldName] = getMissingEditableFields(record);
    const root = controller.rootRef();
    if (!fieldName || !root) {
        return;
    }

    // The form disables its buttons, notebook tabs included, until the save attempt is over,
    // so the tab is opened on the next frame.
    requestAnimationFrame(() => {
        activateNotebookPage(root, controller.archInfo, fieldName);
        focusFieldWhenRendered(root, fieldName, FOCUS_ATTEMPTS);
    });
}

function focusFieldWhenRendered(root, fieldName, attempts) {
    requestAnimationFrame(() => {
        const widget = getFieldWidget(root, fieldName);
        if (!widget) {
            if (attempts > 1) {
                focusFieldWhenRendered(root, fieldName, attempts - 1);
            }
            return;
        }
        widget.scrollIntoView({ behavior: "smooth", block: "center" });
        const input = widget.querySelector("input, textarea, select, [contenteditable='true'], button");
        (input || widget).focus?.({ preventScroll: true });
    });
}

patch(Record.prototype, {
    _displayInvalidFieldNotification() {
        const labels = getMissingEditableFields(this).map((fieldName) => getFieldLabel(this, fieldName));
        if (!labels.length) {
            return super._displayInvalidFieldNotification(...arguments);
        }
        const message =
            labels.length === 1
                ? _t("Please complete the required field: %s", labels[0])
                : _t("Please complete the following required fields: %s", labels.join(", "));
        return this.model.notification.add(message, { type: "danger" });
    },
});

patch(FormController.prototype, {
    async save() {
        const saved = await super.save(...arguments);
        if (saved === false) {
            focusFirstInvalidField(this);
        }
        return saved;
    },

    async beforeExecuteActionButton() {
        const saved = await super.beforeExecuteActionButton(...arguments);
        if (saved === false) {
            focusFirstInvalidField(this);
        }
        return saved;
    },
});
