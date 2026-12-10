import { _t } from "@web/core/l10n/translation";
import { x2ManyCommands } from "@web/core/orm_plugin";
import { registry } from "@web/core/registry";
import { CheckBox } from "@web/core/checkbox/checkbox";
import { standardFieldProps } from "@web/views/fields/standard_field_props";

import { Component, useProps } from "@odoo/owl";

class ProUserGroupMatrixField extends Component {
    static template = "pro_user_group_matrix.UserGroupMatrixField";
    static components = { CheckBox };
    props = useProps({ ...standardFieldProps });

    get hierarchy() {
        return this.props.record.data.view_group_hierarchy || {};
    }

    get groupsById() {
        return this.hierarchy.groups || {};
    }

    get privilegesById() {
        return this.hierarchy.privileges || {};
    }

    get categories() {
        const baseCategories = [...(this.hierarchy.categories || [])]
            .map((category) => this.buildCategory(category))
            .filter(Boolean);

        const uncategorizedPrivileges = Object.values(this.privilegesById)
            .filter((privilege) => !privilege.category_id)
            .sort((left, right) => (left.sequence || 0) - (right.sequence || 0))
            .flatMap((privilege) => (privilege.group_ids || []).map((groupId) => this.decorateGroup(groupId)))
            .filter(Boolean);

        if (uncategorizedPrivileges.length) {
            baseCategories.push({
                id: "other",
                name: _t("Other"),
                groups: uncategorizedPrivileges,
            });
        }

        const extraGroups = Object.values(this.groupsById)
            .filter((group) => !group.privilege_id)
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
        const impliedBy = this.getExplicitIds().filter((selectedId) => {
            if (selectedId === groupId) {
                return false;
            }
            return this.getAllImpliedIds(selectedId).includes(groupId);
        });

        return {
            id: group.id,
            name: group.name,
            comment: group.comment || "",
            privilegeId: group.privilege_id || privilege?.id || false,
            privilegeName: privilege?.name || "",
            isExplicit: this.isExplicit(group.id),
            isActive: this.isActive(group.id),
            isImplied: !this.isExplicit(group.id) && impliedBy.length > 0,
            impliedByNames: impliedBy.map((selectedId) => this.groupsById[selectedId]?.name).filter(Boolean),
            isDisjoint: this.hasDisjointConflict(group.id),
        };
    }

    getExplicitIds() {
        return [...(this.props.record.data[this.props.name]?.currentIds || [])];
    }

    isExplicit(groupId) {
        return this.getExplicitIds().includes(groupId);
    }

    isActive(groupId) {
        if (this.isExplicit(groupId)) {
            return true;
        }
        return this.getExplicitIds().some((selectedId) =>
            this.getAllImpliedIds(selectedId).includes(groupId)
        );
    }

    hasDisjointConflict(groupId) {
        const disjointIds = this.groupsById[groupId]?.disjoint_ids || [];
        return disjointIds.some((disjointId) => this.isActive(disjointId));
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
        const selectedIds = new Set(this.getExplicitIds());
        if (checked) {
            for (const impliedId of this.getAllImpliedIds(groupId)) {
                if (impliedId !== groupId) {
                    selectedIds.delete(impliedId);
                }
            }
            for (const disjointId of this.groupsById[groupId]?.disjoint_ids || []) {
                selectedIds.delete(disjointId);
            }
            selectedIds.add(groupId);
        } else {
            selectedIds.delete(groupId);
        }

        const normalizedIds = this.normalizeSelection([...selectedIds], groupId);
        return this.props.record.update({
            [this.props.name]: [x2ManyCommands.set(normalizedIds)],
        });
    }

    normalizeSelection(selectedIds, preferredGroupId = false) {
        const selected = new Set(selectedIds);

        for (const groupId of [...selected]) {
            const impliedIds = this.getAllImpliedIds(groupId);
            for (const impliedId of impliedIds) {
                if (impliedId !== groupId) {
                    selected.delete(impliedId);
                }
            }
        }

        for (const groupId of [...selected]) {
            const disjointIds = this.groupsById[groupId]?.disjoint_ids || [];
            for (const disjointId of disjointIds) {
                if (!selected.has(disjointId)) {
                    continue;
                }
                if (groupId === preferredGroupId) {
                    selected.delete(disjointId);
                } else if (disjointId !== preferredGroupId && groupId > disjointId) {
                    selected.delete(groupId);
                }
            }
        }

        return [...selected];
    }
}

export const proUserGroupMatrixField = {
    component: ProUserGroupMatrixField,
    displayName: _t("User Group Matrix"),
    supportedTypes: ["many2many"],
    fieldDependencies: [{ name: "view_group_hierarchy", type: "json", readonly: true }],
    isEmpty: () => false,
};

registry.category("fields").add("pro_user_group_matrix", proUserGroupMatrixField);
