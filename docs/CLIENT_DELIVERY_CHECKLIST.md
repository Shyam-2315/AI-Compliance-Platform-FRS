# Client Delivery Checklist

- [x] Backend tests pass
- [x] Frontend build passes
- [x] Alembic upgrade head passes
- [x] Smoke test passes
- [x] Seed demo data passes
- [x] Demo script ready
- [x] UAT test cases ready
- [x] Root README updated
- [x] Backend README updated
- [ ] `.env.example` updated
- [ ] Docker Compose checked
- [ ] Default secrets changed before production
- [ ] `DEBUG=false` in production
- [ ] `MFA_ENABLED=true` in production
- [ ] `CORS_ALLOWED_ORIGINS` restricted in production
- [ ] SMTP configured for production
- [ ] Database backups planned
- [ ] Azure Document Intelligence configured if needed
- [ ] Azure/OpenAI configured if needed
- [ ] HIPAA/BAA note included in delivery materials
- [ ] Client limitations documented
- [ ] Deployment target documented

## Recommended Deployment Target

- Backend: Azure Container Apps or Azure App Service
- Database: Azure Database for PostgreSQL Flexible Server
- Storage: Azure Blob Storage
- Secrets: Azure Key Vault
- Monitoring: Azure Monitor / Application Insights

## Delivery Notes

- Public landing, signup/request access, and create-organization flows are included in the beta demo path.
- Super Admin, Organization Admin, and Claim Analyst flows are now aligned more closely to the FRS.
- Rule engine roadmap structure now includes inactive beta placeholders beyond the 8 active scoring rules.
- Excel export is not included in beta; supported exports remain CSV and PDF.
- Local demo mode remains enabled for controlled client demonstrations.
- Production deployment requires customer-owned secrets, SMTP, backup policy, access review, and BAA/legal approval.
