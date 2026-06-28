# Client Delivery Checklist

- [ ] Backend tests pass
- [ ] Frontend build passes
- [ ] Alembic upgrade head passes
- [ ] Smoke test passes
- [ ] Seed demo data passes
- [ ] Demo script ready
- [ ] UAT test cases ready
- [ ] Root README updated
- [ ] Backend README updated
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

- Local demo mode remains enabled for controlled client demonstrations.
- Production deployment requires customer-owned secrets, SMTP, backup policy, access review, and BAA/legal approval.
