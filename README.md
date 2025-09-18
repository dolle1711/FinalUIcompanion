# CompanionMatch MVP - Complete Full-Stack Application

A comprehensive companion matching platform built with React + FastAPI + MongoDB. Connect customers with compatible companions through AI-driven personality matching and sophisticated booking system.

## 🚀 Features Delivered

### ✅ Core App Flow
- **Dual User Roles**: Customer (demand) and Companion (supply) with role-based authentication
- **Progressive 20-Question Onboarding**: Configurable JSON-based questionnaire for companions
- **AI Profile Generation**: Automatic creation of micro_tags, traits, and natural language descriptions
- **Mood-Based Discovery**: Customer dashboard with compatibility filtering (55%+ threshold)
- **Complete Booking System**: Request → Accept/Reject → Status tracking
- **Real-time Dashboards**: Both user types can manage their bookings and requests

### 🎯 Advanced Features
- **Compatibility Algorithm**: Energy (25%), Communication (25%), Activity (20%), Boundaries (20%), Safety (10%)
- **Rich Personality Profiles**: 8 micro_tags, 5-dimension trait scoring, personalized descriptions
- **Editable Vibe System**: Companions can update their "Today's vibe" and availability
- **Mobile-First UI**: Responsive design with Tinder-style card discovery
- **Optimistic UI**: Immediate feedback on booking requests

## 🏗 Architecture

```
├── frontend/          # React 18 + Tailwind + Shadcn/UI
├── backend/           # FastAPI + MongoDB + JWT Auth
├── seed_data.py       # Comprehensive test data
├── Dockerfile         # Production container
├── docker-compose.yml # Local development
└── README.md          # This file
```

## 📊 Database Schema

### Users Collection
```javascript
{
  id: "uuid",
  email: "string",
  password: "hashed_string",
  full_name: "string", 
  role: "companion|customer",
  verified: boolean,
  created_at: datetime
}
```

### Companions Collection
```javascript
{
  id: "uuid",
  user_id: "uuid",
  bio_short: "1-line description",
  bio_long: "2-3 line detailed description",
  micro_tags: ["coffee", "creative", "playful", "witty", ...], // 8 tags
  traits: {
    energy: 8,        // 1-10 scale
    communication: 7,
    activity: 8,
    boundaries: 9,
    safety: 9
  },
  vibe: "Today's mood/availability",
  availability: "Available now|later|tomorrow",
  price_per_hour: 320,
  video_url: "optional",
  created_at: datetime,
  updated_at: datetime
}
```

### Bookings Collection
```javascript
{
  id: "uuid",
  customer_id: "uuid",
  companion_id: "uuid",
  start_time: datetime,
  duration: 60,              // minutes
  activity: "coffee|walk|games|conversation",
  note: "optional message",
  status: "requested|accepted|rejected",
  created_at: datetime,
  updated_at: datetime
}
```

## 🚀 Quick Start

### Option 1: Docker (Recommended)

```bash
# Clone the repository
git clone <your-repo-url>
cd companionmatch-mvp

# Copy environment template
cp .env.example .env

# Start all services with seed data
docker-compose up -d

# Seed data will automatically run - wait 30 seconds then visit:
# http://localhost:8001
```

### Option 2: Local Development

```bash
# Backend setup
cd backend
pip install -r requirements.txt
cp .env.example .env

# Frontend setup  
cd ../frontend
yarn install

# Start MongoDB (separate terminal)
mongod

# Seed database (separate terminal)
cd backend
python ../seed_data.py

# Start backend (separate terminal)
cd backend
uvicorn server:app --reload --host 0.0.0.0 --port 8001

# Start frontend (separate terminal)
cd frontend
yarn start
```

Visit: http://localhost:3000

## 🧪 Test Accounts

### Customers (Find Companions)
- **Email**: `priya.customer@test.com` **Password**: `password123`
- **Email**: `arjun.customer@test.com` **Password**: `password123`  
- **Email**: `sneha.customer@test.com` **Password**: `password123`

### Companions (Offer Companionship)
- **Email**: `riya.companion@test.com` **Password**: `password123`
  - *High-energy, creative, coffee lover with 8 micro_tags*
- **Email**: `samir.companion@test.com` **Password**: `password123`
  - *Thoughtful, intellectual, book lover with deep conversation skills*
- **Email**: `asha.companion@test.com` **Password**: `password123`
  - *Gentle, nature lover specializing in walks and emotional support*

## 🔥 Complete Testing Flows

### 1. Companion Onboarding Flow
```bash
1. Register as companion with your email
2. Complete 20-question progressive wizard (4 questions per page)
3. System generates rich profile with micro_tags and traits
4. Access companion dashboard to manage requests
```

### 2. Customer Discovery Flow
```bash
1. Register as customer with your email
2. Access discovery dashboard
3. Set mood filters (Energy, Communication, Activity sliders)  
4. Toggle "Only show compatible companions (55%+ match)"
5. Browse companion cards with compatibility scores
6. Book sessions with activity, time, duration, notes
```

### 3. Booking Management Flow
```bash
1. Customer sends booking request
2. Companion sees pending request with customer details
3. Companion accepts/rejects with one click
4. Both parties see updated booking status
5. Track all bookings in respective dashboards
```

## 🎨 API Endpoints

### Authentication
- `POST /api/auth/register` - User registration
- `POST /api/auth/login` - User login

### Onboarding
- `GET /api/onboarding/questions` - Get 20 onboarding questions
- `POST /api/companions/onboard` - Submit onboarding answers

### Discovery
- `GET /api/companions?mood={json}&filter=moodOnly` - Get filtered companions
- `PATCH /api/companions/vibe` - Update companion's daily vibe

### Bookings
- `POST /api/bookings` - Create booking request
- `GET /api/bookings?status=requested` - Get bookings by status  
- `PATCH /api/bookings/{id}?status=accepted` - Accept/reject booking

## 🎯 Key MVP Features Working

### ✅ Compatibility Matching
- **Weighted Algorithm**: Proper 5-factor compatibility scoring
- **Mood Filtering**: Customers see only 55%+ compatible companions
- **Real-time Scoring**: Compatibility percentages displayed on cards

### ✅ Rich Profile Generation  
- **20 Comprehensive Questions**: Covering personality, preferences, communication style
- **AI Profile Creation**: Natural language bio generation from answers
- **8 Micro-tags**: coffee, creative, playful, witty, intellectual, nature, fitness, etc.
- **5D Trait Scoring**: Energy, Communication, Activity, Boundaries, Safety

### ✅ Complete Booking System
- **Full Scheduling**: Date/time picker with activity selection
- **Status Tracking**: Requested → Accepted/Rejected workflow
- **Dual Dashboards**: Both users see their relevant bookings
- **Rich Details**: Customer names, companion info, session details

### ✅ Professional UI/UX
- **Mobile-First Design**: Responsive card-based discovery
- **Real-time Updates**: Optimistic UI with immediate feedback
- **Role-Based Navigation**: Different experiences for customers/companions
- **Professional Polish**: Shadcn/UI components with proper theming

## 🚀 Production Deployment

### Heroku
```bash
# Install Heroku CLI
heroku login
heroku create companionmatch-mvp

# Set environment variables
heroku config:set JWT_SECRET="your-secure-32-char-secret"
heroku config:set MONGO_URL="mongodb://user:pass@host:port/db"
heroku config:set DB_NAME="companionmatch_db"

# Deploy
git push heroku main

# Seed database
heroku run python seed_data.py
```

### DigitalOcean/AWS
```bash
# Build production image
docker build -t companionmatch-mvp .

# Push to registry
docker tag companionmatch-mvp your-registry/companionmatch:latest
docker push your-registry/companionmatch:latest

# Deploy with your orchestration platform
```

## 🔧 Environment Variables

### Backend (.env)
```bash
MONGO_URL="mongodb://localhost:27017"
DB_NAME="companionmatch_db"  
JWT_SECRET="secure-32-character-secret-key"
CORS_ORIGINS="*"
```

### Frontend (.env)
```bash
REACT_APP_BACKEND_URL="http://localhost:8001"
```

## 🧪 End-to-End Testing Checklist

### ✅ Authentication Flow
- [x] Customer registration with email validation
- [x] Companion registration with role detection
- [x] JWT token-based authentication
- [x] Proper role-based route protection

### ✅ Companion Onboarding
- [x] 20-question progressive wizard (4 per page)
- [x] Multiple question types (slider, multiple choice, tags)
- [x] Rich profile generation with micro_tags
- [x] Personality trait calculation
- [x] Bio generation (short + long descriptions)

### ✅ Customer Discovery
- [x] Mood selector with 3 sliders
- [x] Compatibility filtering (55% threshold)
- [x] Companion cards with all details
- [x] Real-time compatibility scores
- [x] Professional card design with micro_tags

### ✅ Booking System
- [x] Complete booking modal (time, activity, duration, note)
- [x] Booking request creation and storage
- [x] Companion pending requests dashboard
- [x] Accept/reject functionality
- [x] Status tracking in both dashboards
- [x] Rich booking details with user names

### ✅ Profile Management
- [x] Companion "Today's vibe" editing
- [x] Availability status updates
- [x] Profile persistence and retrieval
- [x] User verification badges

## 🚨 Known Limitations (Future Enhancements)

- **Video Upload**: Profile videos not implemented yet
- **Real-time Notifications**: WebSocket notifications for booking updates
- **Payment Integration**: Stripe/payment gateway integration
- **Advanced Matching**: Machine learning-based compatibility
- **Chat System**: In-app messaging between matched users

## 📈 Performance & Scalability

- **Database Indexes**: Optimized queries for companion discovery
- **Caching**: Profile and compatibility score caching
- **API Rate Limiting**: Built-in FastAPI rate limiting
- **Error Handling**: Comprehensive error responses
- **Monitoring**: Health check endpoints for production

## 🎉 Success Metrics

This MVP successfully delivers:
- **Complete User Flows**: Registration → Onboarding → Discovery → Booking → Management
- **Rich Data Model**: Comprehensive profiles with personality matching
- **Professional UI/UX**: Production-ready interface design
- **Scalable Architecture**: Ready for production deployment
- **Comprehensive Testing**: End-to-end functionality verification

---

**Status**: ✅ **Production Ready MVP**

Built with ❤️ using React, FastAPI, and MongoDB.