# Deployment Checklist - CompanionMatch MVP

## ✅ Pre-Deployment Verification

### Environment Setup
- [ ] **MongoDB Connection**: Verify connection string works
- [ ] **JWT Secret**: Set to secure random string (32+ characters)
- [ ] **CORS Origins**: Configure for your domain(s)
- [ ] **Environment Files**: All required variables set

### Database
- [ ] **Seed Data**: Run `python backend/seed_data.py` 
- [ ] **Test Accounts**: Verify seed accounts work
  - Customers: alice@example.com, bob@example.com, carol@example.com
  - Companions: emma@example.com, david@example.com, sophia@example.com
  - Password: password123
- [ ] **Indexes**: Add performance indexes if needed

### Application Testing
- [ ] **Backend APIs**: All endpoints respond correctly
- [ ] **Frontend Build**: `yarn build` completes successfully
- [ ] **Authentication**: Login/register works for both user types
- [ ] **Core Flows**: Customer matching and companion booking flows work
- [ ] **Error Handling**: Proper error messages display

## 🚀 Deployment Options

### Option 1: Docker (Recommended)

```bash
# 1. Copy environment template
cp .env.production .env

# 2. Edit .env with your values
vim .env

# 3. Build and start
docker-compose up -d

# 4. Seed database (first time only)
docker-compose exec app python backend/seed_data.py

# 5. Test deployment
curl https://your-domain.com/api/
```

### Option 2: Heroku

```bash
# 1. Install Heroku CLI and login
heroku login

# 2. Create app
heroku create your-app-name

# 3. Add MongoDB addon
heroku addons:create mongolab:sandbox

# 4. Set environment variables
heroku config:set JWT_SECRET="your-32-character-secret-key"
heroku config:set DB_NAME="companion_match_db"
heroku config:set CORS_ORIGINS="https://your-app-name.herokuapp.com"

# 5. Deploy
git push heroku main

# 6. Seed database
heroku run python backend/seed_data.py

# 7. Open app
heroku open
```

### Option 3: DigitalOcean/AWS

```bash
# 1. Build production image
docker build -t companion-match .

# 2. Push to registry
docker tag companion-match your-registry/companion-match:latest
docker push your-registry/companion-match:latest

# 3. Deploy with your orchestration platform
kubectl apply -f k8s-deployment.yaml
# or
docker stack deploy -c docker-compose.yml companion-match
```

## 🔒 Security Configuration

### Required Environment Variables
```bash
# Production values - DO NOT use defaults
JWT_SECRET="your-very-secure-32-plus-character-jwt-secret-key"
MONGO_URL="mongodb://username:password@host:port/database"
DB_NAME="companion_match_db"
CORS_ORIGINS="https://yourdomain.com,https://www.yourdomain.com"
```

### Security Hardening
- [ ] **HTTPS Only**: Ensure all traffic uses SSL/TLS
- [ ] **Strong JWT Secret**: 32+ random characters
- [ ] **MongoDB Auth**: Enable authentication on MongoDB
- [ ] **CORS Restriction**: Limit to your domain(s) only
- [ ] **Rate Limiting**: Consider adding API rate limits
- [ ] **Input Validation**: All inputs validated server-side

## 📊 Post-Deployment Testing

### Smoke Tests
```bash
# Health check
curl https://your-domain.com/api/

# Authentication test
curl -X POST https://your-domain.com/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"alice@example.com","password":"password123"}'

# Matching test (requires auth token)
curl -X POST https://your-domain.com/api/matching/find-matches \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -d '{"energy_preference":7,"communication_preference":8,"activity_preference":6}'
```

### User Acceptance Tests
1. **Customer Journey**:
   - [ ] Register new customer account
   - [ ] Login with customer account
   - [ ] Adjust mood preferences
   - [ ] View companion matches
   - [ ] Send booking request

2. **Companion Journey**:
   - [ ] Register new companion account
   - [ ] Complete 20-question onboarding
   - [ ] View generated profile
   - [ ] Login to companion dashboard
   - [ ] View and respond to booking requests

3. **Cross-User Integration**:
   - [ ] Customer booking appears in companion dashboard
   - [ ] Companion acceptance updates customer view
   - [ ] Multiple companions handle requests independently

## 📈 Monitoring & Maintenance

### Performance Monitoring
- [ ] **Response Times**: API endpoints < 500ms
- [ ] **Database Performance**: Query optimization
- [ ] **Memory Usage**: Monitor container resources
- [ ] **Error Rates**: Track 4xx/5xx responses

### Maintenance Tasks
- [ ] **Database Backups**: Set up automated backups
- [ ] **Log Rotation**: Configure log management
- [ ] **Dependency Updates**: Regular security updates
- [ ] **Seed Data Refresh**: Periodic test data updates

### Scaling Considerations
- [ ] **Database Indexes**: Add for high-traffic queries
- [ ] **Caching**: Redis for frequent match queries
- [ ] **CDN**: Static asset delivery
- [ ] **Load Balancing**: Multiple app instances

## 🆘 Troubleshooting Guide

### Common Deployment Issues

**"Connection refused" errors:**
```bash
# Check if services are running
docker-compose ps
# Check service logs
docker-compose logs app
docker-compose logs mongodb
```

**Authentication failures:**
```bash
# Verify JWT secret is set
echo $JWT_SECRET
# Check database connection
docker-compose exec app python -c "from motor.motor_asyncio import AsyncIOMotorClient; print('DB accessible')"
```

**No companion matches:**
```bash
# Verify seed data exists
docker-compose exec app python -c "import asyncio; from backend.server import db; print(asyncio.run(db.companion_profiles.count_documents({})))"
# Re-run seed script if needed
docker-compose exec app python backend/seed_data.py
```

**Frontend build issues:**
```bash
# Check environment variables
cat frontend/.env
# Verify REACT_APP_BACKEND_URL is correct
# Clear cache and rebuild
rm -rf frontend/node_modules frontend/.next
cd frontend && yarn install && yarn build
```

### Emergency Rollback
```bash
# Docker deployment
docker-compose down
git checkout previous-working-commit
docker-compose up -d

# Heroku deployment
heroku rollback
```

## ✅ Go-Live Checklist

Final verification before announcing launch:

- [ ] **All core features tested and working**
- [ ] **Performance meets requirements (< 2s page loads)**
- [ ] **Security hardening complete**
- [ ] **Monitoring and alerts configured**
- [ ] **Backup procedures in place**
- [ ] **Documentation updated**
- [ ] **Support procedures defined**
- [ ] **User accounts created for testing**

## 📞 Support Information

**Technical Contact**: [Your contact information]
**Documentation**: https://your-domain.com/docs
**Status Page**: https://status.your-domain.com
**Support Email**: support@your-domain.com

---

**Deployment Status**: Ready for Production ✅
**Last Updated**: [Date]
**Version**: MVP v1.0