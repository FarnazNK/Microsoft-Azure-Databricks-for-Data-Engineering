# Security configuration checklist

Apply per environment and have an independent administrator review. See docs/enterprise/security.md for the privilege matrix.

- Azure RBAC: platform provisioner only has authorized time-bound deployment/role assignment rights. ADF and Access Connector receive scoped storage roles from the Bicep foundation. Do not grant runtime identities Owner.
- Unity Catalog: grant parent USE privileges and READ VOLUME only as needed; use SELECT/MODIFY on pre-created managed tables and SELECT on approved Gold views for consumers. Grant rights to account groups, not personal accounts. Test that raw, quarantine and other environments are inaccessible.
- Private networking: verify DNS for blob/dfs, ADF managed endpoints, approved workspace network and egress. Public access must not be used as a shortcut.
- Entra MFA/PIM, Key Vault rotation for unavoidable legacy secrets, OIDC deployment identities, audit logs, retention and alerting require actual tenant setup.
- GitHub: require independent PR review and CI, restrict deployment environments, configure push protection/secret scanning where available. Only synthetic data. Never include actual credentials or private resource identifiers.
