import { _t } from "@web/core/l10n/translation";
import { x2ManyCommands } from "@web/core/orm_service";
import { registry } from "@web/core/registry";
import { CheckBox } from "@web/core/checkbox/checkbox";
import { standardFieldProps } from "@web/views/fields/standard_field_props";

import { Component } from "@odoo/owl";

class ProUserGroupMatrixField extends Component {
    static template = "pro_user_group_matrix.UserGroupMatrixField";
    static components = { CheckBox };
    static props = { ...standardFieldProps };

    get hierarchy() {
        return this.props.record.data.group_matrix_hierarchy || {};
    }

    get groupsById() {
        return this.hierarchy.groups || {};
    }

    get privilegesById() {
        return this.hierarchy.privileges || {};
    }

    get categories() {
        // Odoo 18 stores the implied groups in groups_id as well, so the selection is
        // split once per render into the rights that were ticked and the inherited ones.
        this.selection = this.computeSelection();

        const baseCategories = [...(this.hierarchy.categories || [])]
            .map((category) => this.buildCategory(category))
            .filter(Boolean);

        const extraGroups = (this.hierarchy.extra_group_ids || [])
            .map((groupId) => this.groupsById[groupId])
            .filter(Boolean)
            .sort((left, right) => left.name.localeCompare(right.name))
            .map((group) => this.decorateGroup(group.id))
            .filter(Boolean);

        if (extraGroups.length) {
            baseCategories.push({
                id: "extra",
                name: _t("Extra Rights"),
                groups: extraGroups,
            });
        }

        return baseCategories
            .map((category) => ({
                ...category,
                columns: this.splitColumns(category.groups),
            }))
            .filter((category) => category.groups.length);
    }

    buildCategory(category) {
        const groups = [];
        const seen = new Set();
        for (const privilegeId of category.privilege_ids || []) {
            const privilege = this.privilegesById[privilegeId];
            if (!privilege) {
                continue;
            }
            for (const groupId of privilege.group_ids || []) {
                if (seen.has(groupId)) {
                    continue;
                }
                seen.add(groupId);
                const group = this.decorateGroup(groupId, privilege);
                if (group) {
                    groups.push(group);
                }
            }
        }
        if (!groups.length) {
            return false;
        }
        return {
            id: category.id,
            name: category.name,
            groups,
        };
    }

    decorateGroup(groupId, privilege = null) {
        const group = this.groupsById[groupId];
        if (!group) {
            return false;
        }
        const { explicitIds, activeIds } = this.selection;
        const impliedBy = [...explicitIds].filter(
            (selectedId) => selectedId !== groupId && this.getAllImpliedIds(selectedId).includes(groupId)
        );

        return {
            id: group.id,
            name: group.name,
            comment: group.comment || "",
            privilegeId: group.privilege_id || privilege?.id || false,
            privilegeName: privilege?.name || "",
            isExplicit: explicitIds.has(group.id),
            isActive: activeIds.has(group.id),
            isImplied: !explicitIds.has(group.id) && impliedBy.length > 0,
            impliedByNames: impliedBy.map((selectedId) => this.groupsById[selectedId]?.name).filter(Boolean),
            isDisjoint: this.hasDisjointConflict(group.id, activeIds),
        };
    }

    getSelectedIds() {
        return [...(this.props.record.data[this.props.name]?.currentIds || [])];
    }

    /**
     * explicitIds: the selected groups that no other selected group implies (what was ticked).
     * activeIds: the selected groups plus everything they imply, saved or not yet saved.
     */
    computeSelection(selectedIds = this.getSelectedIds()) {
        const selected = new Set(selectedIds);
        const impliedIds = new Set();
        for (const groupId of selected) {
            for (const impliedId of this.getAllImpliedIds(groupId)) {
                if (impliedId !== groupId) {
                    impliedIds.add(impliedId);
                }
            }
        }
        const explicitIds = new Set([...selected].filter((groupId) => !impliedIds.has(groupId)));
        const activeIds = new Set([...selected, ...impliedIds]);
        return { explicitIds, activeIds };
    }

    hasDisjointConflict(groupId, activeIds) {
        const disjointIds = this.groupsById[groupId]?.disjoint_ids || [];
        return disjointIds.some((disjointId) => activeIds.has(disjointId));
    }

    getAllImpliedIds(groupId) {
        return this.groupsById[groupId]?.all_implied_ids || [];
    }

    splitColumns(groups) {
        if (!groups.length) {
            return [[], []];
        }
        const midpoint = Math.ceil(groups.length / 2);
        return [groups.slice(0, midpoint), groups.slice(midpoint)];
    }

    getHelpText(group) {
        const parts = [];
        if (group.comment) {
            parts.push(group.comment);
        }
        if (!group.comment && group.privilegeName) {
            parts.push(group.privilegeName);
        }
        if (group.isImplied && group.impliedByNames.length) {
            parts.push(`${_t("Inherited from")}: ${group.impliedByNames.join(", ")}`);
        }
        return parts.join(" ");
    }

    getBadgeLabel(group) {
        if (group.isImplied) {
            return _t("Inherited");
        }
        if (group.isDisjoint) {
            return _t("Conflict");
        }
        return "";
    }

    isDisabled(group) {
        return this.props.readonly || group.isImplied;
    }

    onToggleGroup(groupId, checked) {
        const selectedIds = new Set(this.getSelectedIds());
        if (checked) {
            for (const disjointId of this.groupsById[groupId]?.disjoint_ids || []) {
                selectedIds.delete(disjointId);
            }
            selectedIds.add(groupId);
        } else {
            selectedIds.delete(groupId);
            // The lower levels of the same app were only there because of this right
            // (Sales: Administrator brings Sales: All Documents), so they go with it,
            // unless another ticked right still brings them.
            const privilegeId = this.groupsById[groupId]?.privilege_id;
            const sameAppIds = this.getAllImpliedIds(groupId).filter(
                (impliedId) =>
                    impliedId !== groupId &&
                    privilegeId &&
                    this.groupsById[impliedId]?.privilege_id === privilegeId
            );
            for (const impliedId of sameAppIds) {
                selectedIds.delete(impliedId);
            }
            const { activeIds } = this.computeSelection([...selectedIds]);
            for (const impliedId of sameAppIds) {
                if (activeIds.has(impliedId)) {
                    selectedIds.add(impliedId);
                }
            }
        }

        return this.props.record.update({
            [this.props.name]: [x2ManyCommands.set([...selectedIds])],
        });
    }
}

export const proUserGroupMatrixField = {
    component: ProUserGroupMatrixField,
    displayName: _t("User Group Matrix"),
    supportedTypes: ["many2many"],
    fieldDependencies: [{ name: "group_matrix_hierarchy", type: "json", readonly: true }],
    isEmpty: () => false,
};

registry.category("fields").add("pro_user_group_matrix", proUserGroupMatrixField);
