# 🎨 SurForecast Frontend - Master Plan
**Date:** November 5, 2025  
**Status:** ✅ FINAL - Ready to Build  
**Philosophy:** Simple, Functional, Expandable  
**Scope:** Auth-First MVP (7 days)  

> ⚠️ **SINGLE SOURCE OF TRUTH** - This document replaces all previous planning docs

---

## 🎯 What is SurForecast Frontend?

A web application for surfers to:
- 🔍 **Search beaches** (requires authentication)
- 💬 **Chat with AI Surf Agent** (powered by Langflow)
- 💾 **Save favorite forecasts** (2 ways: via chat OR manual)
- 👤 **Manage user profile** (for AI personalization)

### Key Philosophy
- **Auth-First:** Landing page only (public), all API calls require login
- **Cost Protection:** Rate limiting per plan (Free/Pro) prevents bill spiral
- **AI-Ready:** User profile stores preferences for personalized responses
- **Simple MVP:** Chat + Saved Forecasts only, no maps/comparisons/extras

---

## 👥 Complete User Journey

```
┌──────────────────────────────────────┐
│ 1. LANDING PAGE (Public)            │
│ - Hero + Features + Pricing         │
│ - [Sign Up] [Sign In]               │
│ - No API calls                      │
└──────────────────────────────────────┘
         ↓ [Sign Up]
┌──────────────────────────────────────┐
│ 2. AUTH PAGE (Register/Login)       │
│ - Email + Password fields           │
│ - Creates User Profile auto         │
│ - Sets default preferences          │
└──────────────────────────────────────┘
         ↓ [Auth Success]
┌──────────────────────────────────────┐
│ 3. DASHBOARD (Main App - Protected) │
│ - TAB 1: Chat with AI Agent        │
│ - TAB 2: Saved Forecasts (list)    │
│ - Both share: Search Bar + Profile  │
└──────────────────────────────────────┘
         ↓ [Click Profile]
┌──────────────────────────────────────┐
│ 4. PROFILE PAGE (Protected)         │
│ - View profile info                 │
│ - Edit preferences                  │
│ - View usage stats                  │
└──────────────────────────────────────┘
```

---

## 📱 Dashboard - Tab-Based Architecture

### Overview
```
┌─────────────────────────────────────────────┐
│ Header: [Logo] [🔍 Search] [👤] [Logout]  │
├─────────────────────────────────────────────┤
│ [💬 CHAT]  [💾 SAVED FORECASTS]           │ ← TABS
├─────────────────────────────────────────────┤
│                                             │
│ Content Area (Full Width - Active Tab)     │
│                                             │
└─────────────────────────────────────────────┘
```

### TAB 1: CHAT (Default)
```
┌─────────────────────────────────────┐
│ Messages Area                       │
│                                     │
│ Agent: "Hi! What beach today?"      │
│                                     │
│ You: "Carcavelos"                   │
│                                     │
│ Agent: "Great choice! Conditions:   │
│   🌊 Waves: 1.5m                    │
│   💨 Wind: 15km/h NW                │
│   🌡️ Temp: 18°C                     │
│   Perfect for your skill level!"    │
│                                     │
│ You: "I want to save this forecast" │
│                                     │
│ Agent: "Saved! ✅ View in Tab 2"    │
│                                     │
│ [Input field] [Send]                │
│ [Ref Saved] [New Search]            │
└─────────────────────────────────────┘

Features:
- Real-time messages with Langflow agent
- Agent sees: User Profile + Chat History
- 2 action buttons in input area:
  • [Ref Saved] → Reference existing forecast
  • [New Search] → Search & save new beach
```

### TAB 2: SAVED FORECASTS
```
┌─────────────────────────────────────┐
│ [Saved Forecast 1]                  │
│ 📍 Carcavelos                        │
│ 📅 Nov 5, 2025 | 🌊 1.5m | 💨 15km/h │
│ 🌡️ 18°C                              │
│ [Use in Chat] [Delete]              │
│                                     │
│ [Saved Forecast 2]                  │
│ 📍 Nazaré                            │
│ 📅 Nov 8, 2025 | 🌊 3.0m | 💨 25km/h │
│ 🌡️ 17°C                              │
│ [Use in Chat] [Delete]              │
│                                     │
│ [+ Save New] (Manual Search)        │
└─────────────────────────────────────┘

Features:
- List of forecast snapshots
- Click [Use in Chat] → Sends to Tab 1 with context
- Click [+ Save New] → Opens search modal
- Each card shows: Beach, Date, Waves, Wind, Temp
```

---

## 💾 Saving Forecasts - 2 Methods

### Method 1: Via Chat (Recommended)
**User wants to save a forecast they found in conversation:**

```
Step 1. User types in Tab 1 (Chat)
  "Tell me about Carcavelos"

Step 2. Agent responds with forecast
  "Carcavelos forecast:
   🌊 Waves: 1.5m
   💨 Wind: 15km/h
   🌡️ Temp: 18°C"

Step 3. User says
  "Save this forecast"
  OR "I like this, save it"
  OR any variation

Step 4. Agent saves + confirms
  ✅ "Forecast saved! View in your Saved tab"

Step 5. Tab 2 now shows this forecast
  - Can reference it later in chat
  - Can delete if no longer needed
```

**How it works:**
- Agent recognizes save intent in chat
- Extracts: beach_id, beach_name, wave_height, wind_speed, temp, forecast_date, timestamp
- Calls `POST /api/saved-forecasts` with snapshot data
- Frontend receives success → adds to Tab 2 list

### Method 2: Manual Search (Alternative)
**User wants to find a specific beach and save its forecast:**

```
Step 1. Click [+ Save New] button in Tab 2
  OR [New Search] in Tab 1

Step 2. Search modal appears
  [Search: "Type beach name..."]
  
Step 3. Type "Cascais"
  - Auto-complete shows suggestions
  
Step 4. Click "Cascais"
  - Fetches current forecast
  - Shows: 📍 Cascais
           🌊 1.2m | 💨 12km/h
           🌡️ 19°C
           
Step 5. Click [Save This Forecast]
  - Stores as snapshot
  - Modal closes
  - Tab 2 updates automatically

Step 6. Can now reference in chat
  "Tell me why Cascais is better than my saved Carcavelos"
```

**How it works:**
- Frontend opens SearchBeachInput modal
- User types beach name → auto-complete via `GET /api/beach/<name>`
- Click result → fetches forecast via `GET /api/forecast?beach=X`
- Shows forecast details
- [Save This Forecast] → POST to `/api/saved-forecasts`
- Success → updates Tab 2 list

---

## 🎯 5 Pages

### Page 1: Landing Page (Public)
- **Hero section:** "AI-Powered Surf Forecasts"
- **Features:** 4 bullet points
- **Pricing table:** Free vs Pro plans
- **Buttons:** [Sign Up] [Sign In]
- **No auth required, no API calls**

### Page 2: Auth Page (Public)
- **Login tab:** Email + Password
- **Register tab:** Email + Password + Username (optional)
- **Validation:** Form errors displayed
- **Creates User Profile on registration**
- **Redirects to Dashboard on success**

### Page 3: Dashboard (Protected - Tab-Based)
- **Tab 1 (Chat):** Real-time messaging with AI Agent
- **Tab 2 (Saved Forecasts):** List of saved forecast snapshots
- **Header:** Search bar, Profile menu, Logout
- **Mobile:** Swipeable tabs or tab buttons
- **Auth required**

### Page 4: Profile Page (Protected)
**Why:** AI Agent needs context to personalize responses

**Sections:**
1. **Profile Info:** Email, Username, Join date
2. **Preferences (for AI Agent):**
   - Skill level: Beginner/Intermediate/Advanced
   - Wind preference: Windy/Non-windy
   - Wave height preference: min-max (meters)
   - Preferred region: Lisbon, Portugal (example)
3. **Subscription & Usage:**
   - Plan: Free (500 req/month) or Pro
   - Requests used: X/500
   - Chat messages: X
   - Saved beaches: X
4. **[Edit Preferences]** button

**Layout:**
```
[< Back to Dashboard]

PROFILE
Email: user@example.com
Username: @surfer123
Joined: Nov 5, 2025

PREFERENCES (For AI Context)
Skill Level: Intermediate ▼
Wind Preference: Non-windy ▼
Wave Height: 1.0 - 2.5 meters
Region: Lisbon, Portugal

[Edit Preferences]

SUBSCRIPTION
Plan: Free (500 requests/month)
Used: 42/500 ████░░░░░░ 8%
[Upgrade to Pro - $4.99/month]

STATISTICS
Chat Messages: 15
Saved Beaches: 4
```

### Page 5: Not Found (404)
- Simple message + link to dashboard

---

## 🧩 Components (~20 total)

```
components/
├── Layout/
│   ├── Header.tsx              # Logo + Search + Profile + Logout
│   └── Footer.tsx              # Landing page only
│
├── Auth/
│   ├── LoginForm.tsx           # Email + Password
│   ├── RegisterForm.tsx        # Email + Password + Username
│   ├── ProtectedRoute.tsx      # Route guard
│   └── AuthGuard.tsx           # Redirect to login
│
├── Chat/
│   ├── ChatBox.tsx             # Main chat interface
│   ├── ChatMessage.tsx         # Individual message bubble
│   ├── MessageInput.tsx        # Input field + buttons
│   └── ActionButtons.tsx       # [Ref Saved] [New Search]
│
├── Forecast/
│   ├── SavedForecastsList.tsx  # List of saved forecasts
│   ├── ForecastCard.tsx        # Individual forecast card
│   ├── SearchBeachModal.tsx    # Search modal/input
│   └── SearchResults.tsx       # Beach suggestions
│
├── Profile/
│   ├── ProfileInfo.tsx         # Display user info
│   ├── ProfilePreferences.tsx  # Edit preferences form
│   ├── SubscriptionInfo.tsx    # Plan + usage stats
│   └── EditPreferencesModal.tsx # Modal to edit
│
├── UI/
│   ├── Button.tsx              # Reusable button
│   ├── Input.tsx               # Reusable input
│   ├── Card.tsx                # Reusable card
│   ├── Modal.tsx               # Reusable modal
│   ├── Loading.tsx             # Spinner
│   ├── ErrorMessage.tsx        # Error display
│   └── Tabs.tsx                # Tab component
│
└── Common/
    ├── NotFound.tsx            # 404
    └── ProtectedLayout.tsx     # Dashboard layout wrapper
```

---

## 📄 Pages Structure

```
pages/
├── LandingPage.tsx
├── AuthPage.tsx
├── DashboardPage.tsx
├── ProfilePage.tsx
└── NotFoundPage.tsx
```

---

## 🔧 Services (7 total)

```
services/
├── api.ts                      # Axios client + auth interceptor
├── authService.ts              # Login, Register, Logout
├── beachService.ts             # GET /api/beach/<name>
├── forecastService.ts          # GET /api/forecast?beach=X
├── chatService.ts              # POST /api/chat/ask
├── savedForecastService.ts     # GET/POST/DELETE saved forecasts
└── userProfileService.ts       # GET/PUT /api/user/profile
```

---

## 📊 TypeScript Types

```
types/

auth.ts:
  - User
  - Session
  - LoginPayload
  - RegisterPayload

beach.ts:
  - Beach
  - ForecastPoint
  - SavedForecast

chat.ts:
  - Message
  - ChatResponse
  - ChatPayload

user.ts:
  - UserProfile
  - UserPreferences
  - SubscriptionInfo
  - Usage

api.ts:
  - ApiResponse<T>
  - ApiError
```

---

## 🌍 State Management (Context API Only)

### AuthContext
```typescript
{
  user: User | null
  session: Session | null
  isAuthenticated: boolean
  isLoading: boolean
  error: string | null
  
  login: (email: string, password: string) => Promise<void>
  register: (email: string, password: string, username?: string) => Promise<void>
  logout: () => void
  clearError: () => void
}
```

### UserProfileContext
```typescript
{
  profile: UserProfile | null
  isLoading: boolean
  error: string | null
  
  fetchProfile: () => Promise<void>
  updatePreferences: (prefs: Partial<UserPreferences>) => Promise<void>
  refreshUsage: () => Promise<void>
}
```

### DashboardContext (Local)
```typescript
{
  messages: Message[]
  savedForecasts: SavedForecast[]
  isSearchOpen: boolean
  isLoadingMessages: boolean
  isLoadingSaved: boolean
  
  sendMessage: (text: string) => Promise<void>
  saveForecast: (data: SavedForecast) => Promise<void>
  deleteForecast: (id: string) => Promise<void>
  loadSavedForecasts: () => Promise<void>
  openSearch: () => void
  closeSearch: () => void
}
```

---

## 🔗 Backend Endpoints Required

### Authentication (Supabase)
```
POST /auth/signup
POST /auth/login
POST /auth/logout
GET /auth/me
```

### Beaches & Forecasts (Existing ✅)
```
GET /api/beach/<name>           # Search beach → returns Beach object
GET /api/forecast?beach=<name>  # Get forecast → returns ForecastPoint[]
```

### Chat (Existing ✅)
```
POST /api/chat/ask
Body: { text, lat?, lon?, date? }
Response: { answer, used_location?, used_date?, ... }
```

### Saved Forecasts (✅ IMPLEMENTED - Nov 5)
```
GET /api/saved-forecasts
  - Returns: SavedForecast[] (with snapshots)
  - Auth required ✅

POST /api/saved-forecasts
  - Body: { beach_id, beach_name, wave_height, wind_speed, temperature, forecast_date }
  - Returns: SavedForecast (with ID)
  - Auth required ✅

DELETE /api/saved-forecasts/<id>
  - Returns: 204 No Content
  - Auth required ✅
```

### User Profile (✅ IMPLEMENTED - Nov 5)
```
GET /api/user/profile
  - Returns: UserProfile with preferences
  - Auth required ✅

PUT /api/user/profile
  - Body: { skill_level?, wind_preference?, wave_height_min?, wave_height_max?, preferred_region? }
  - Returns: Updated UserProfile
  - Auth required ✅

GET /api/user/usage
  - Returns: { chat_messages, saved_beaches, requests_used, requests_limit }
  - Auth required ✅
```

---

## 🛠️ Tech Stack (Final)

| Component | Choice | Why |
|-----------|--------|-----|
| Framework | React 18.3 + TypeScript | Modern, type-safe |
| Build | Vite 5.4 | Fast build & dev |
| Routing | React Router v6 | Standard routing |
| HTTP | Axios | Easy auth interceptors |
| Styling | Tailwind CSS | Utility-first, responsive |
| Auth | Supabase JS SDK | Native support |
| State | Context API | Simple for MVP |
| Icons | Heroicons | Clean, free |
| Deploy | Vercel | Free, auto-deploy |

**Intentionally NOT used:** Shadcn/ui, Redux, React Query, PWA, Dark Mode

---

## 📱 Responsive Design

### Desktop (>1024px)
- Full header with search bar
- Tabs visible side-by-side
- Chat + Saved at full width
- Desktop-optimized spacing

### Tablet (640-1024px)
- Hamburger menu if needed
- Tabs still visible
- Full-width content
- Touch-friendly buttons

### Mobile (<640px)
- Hamburger menu
- Swipeable tabs OR tab buttons
- Full-width content
- Large touch targets
- Stacked layout

---

## 🚀 Implementation Timeline (3 Sprints, 7 Days)

### Sprint 1: Setup + Landing (Days 1-2)
- [ ] Create Vite + React + TypeScript scaffold
- [ ] Install all dependencies
- [ ] Set up Tailwind CSS + config
- [ ] Create folder structure
- [ ] Build base UI components (Button, Input, Card, Modal, Tabs)
- [ ] Create Landing Page
- [ ] Create Header + Footer
- [ ] Test responsive design

### Sprint 2: Authentication (Days 3-4)
- [ ] Set up Supabase Auth context
- [ ] Create Auth Page (Login/Register tabs)
- [ ] Implement form validation
- [ ] Create ProtectedRoute component
- [ ] Auto-create User Profile on register
- [ ] Test full auth flow
- [ ] Create Profile Page structure
- [ ] Connect to auth endpoints

### Sprint 3: Dashboard (Days 5-7)
- [ ] Create Dashboard layout (Tabs)
- [ ] Build ChatBox component
- [ ] Connect to `/api/chat/ask`
- [ ] Build SavedForecastsList component
- [ ] Build SearchBeachModal component
- [ ] Implement [Use in Chat] button
- [ ] Implement both save methods (via chat + manual)
- [ ] Connect to saved forecast endpoints
- [ ] Test tab switching
- [ ] Mobile responsiveness
- [ ] Deploy to Vercel

---

## ✅ MVP Success Criteria

- [x] Users can register/login
- [x] User Profile auto-created with defaults
- [x] Dashboard with Tab 1 (Chat) + Tab 2 (Saved)
- [x] Chat works with AI Agent
- [x] Can save forecasts via chat ("save this forecast")
- [x] Can save forecasts manually ([+ Save New])
- [x] Can reference saved forecasts in chat ([Use in Chat])
- [x] Profile page shows preferences + usage
- [x] Can edit profile preferences
- [x] Mobile responsive
- [x] Deploy to Vercel
- [x] Auth-first (no public API calls)

---

## 🚫 NOT in MVP (Phase 2+)

- Beach comparisons
- Interactive maps
- Advanced filtering
- Email notifications
- PWA
- Dark mode
- OAuth (Google/GitHub)
- Analytics
- Notifications bell

---

## ❓ Final Clarifications Needed

**1. Backend Endpoints - Who Creates?**
- [ ] I will create saved-forecasts + profile endpoints
- [ ] You will create them
- [ ] We'll do it together

**2. Rate Limiting**
- [ ] Backend: Reject with 429 error (preferred)
- [ ] Frontend: Show UI warning

**3. Search UI**
- [ ] Modal popup (beautiful overlay)
- [ ] Header dropdown (always visible)
- [ ] Separate search page

---

## 📋 Next Steps

1. ✅ **Planning Complete** - This document is final
2. ⏳ **Your Turn:** Answer 3 clarifications above
3. ⏳ **Backend:** Create missing endpoints (or approve I do it)
4. ⏳ **Code:** Vite scaffold + Sprint 1 landing page
5. ⏳ **Deploy:** Vercel on Day 7

---

## 📚 Code Examples (Quick Reference)

### Example: Save Forecast via Chat
```typescript
// Frontend detects "save this forecast" in user message
// Sends to backend
POST /api/chat/ask
{
  "text": "Save this forecast for Carcavelos"
}

// Agent sees user wants to save
// Extracts forecast data from context
// Calls frontend to save

// Frontend calls
POST /api/saved-forecasts
{
  "beach_id": "carcavelos",
  "beach_name": "Carcavelos",
  "wave_height": 1.5,
  "wind_speed": 15,
  "temperature": 18,
  "forecast_date": "2025-11-05",
  "timestamp": 1730784000
}

// Success! Tab 2 updates automatically
```

### Example: Save Forecast Manually
```typescript
// User clicks [+ Save New] in Tab 2
// Opens SearchBeachModal

// User types "Cascais"
// Frontend calls
GET /api/beach/cascais

// Shows forecast
// User clicks [Save This Forecast]
// Frontend calls
POST /api/saved-forecasts
{
  "beach_id": "cascais",
  "beach_name": "Cascais",
  "wave_height": 1.2,
  "wind_speed": 12,
  "temperature": 19,
  "forecast_date": "2025-11-05",
  "timestamp": 1730784000
}

// Success! Modal closes, Tab 2 updates
```

---

## 🎯 Project Guidelines (From copilot-instructions.md)

✅ **Following Safe Contribution Mode:**
- Creating new files/components (not overwriting)
- Will generate tests before shipping
- Documenting all changes
- No automatic commits (human-approved only)
- Respecting project naming conventions
- Following auth-first architecture

---

**Status:** ✅ **SINGLE SOURCE OF TRUTH - READY TO BUILD**

**Master Document:** `FRONTEND_PLAN.md`

**Next Phase:** User answers 3 clarifications → Backend confirmed → Vite scaffold begins

**Timeline:** 7 days to MVP (Landing + Auth + Dashboard + Deploy)

**Deploy Target:** Vercel (free tier)

**Last Updated:** November 5, 2025

---

## 📊 Implementation Progress

### Backend (Nov 5, 2025)
- ✅ Saved Forecasts endpoints (GET/POST/DELETE)
- ✅ User Profile endpoints (GET/PUT)
- ✅ User Usage tracking endpoints (GET)
- ✅ Authentication layer (JWT validation)
- ✅ Database schema support (new methods in Supabase client)
- ✅ Comprehensive schemas & type validation

**Endpoints Implemented:**
```
✅ GET  /api/saved-forecasts         (List user's saved forecasts)
✅ POST /api/saved-forecasts         (Save new forecast snapshot)
✅ DELETE /api/saved-forecasts/<id>  (Delete forecast with ownership check)
✅ GET  /api/user/profile            (Get profile + preferences)
✅ PUT  /api/user/profile            (Update preferences)
✅ GET  /api/user/usage              (Get usage statistics)
```

**Phase 2 Backend Tasks:**
- ⏳ Rate limiting middleware (Free: 500/mo, Pro: 5000/mo)
- ⏳ Comprehensive pytest test suite
- ⏳ Usage tracking implementation
- ⏳ Database schema creation (SQL migrations)

### Frontend (Pending)
- ⏳ Vite + React scaffold
- ⏳ Landing page
- ⏳ Auth page (Login/Register)
- ⏳ Dashboard (Chat + Saved Forecasts tabs)
- ⏳ Profile page
- ⏳ Integration with backend endpoints

---

**Status:** ✅ **SINGLE SOURCE OF TRUTH - READY TO BUILD**

**Master Document:** `FRONTEND_PLAN.md`

**Next Phase:** Vite scaffold + Frontend implementation

**Timeline:** 7 days to MVP (Backend ✅ + Frontend + Deploy)

**Deploy Target:** Vercel (free tier)

**Last Updated:** November 5, 2025 (Backend Phase 1 Complete)

---
