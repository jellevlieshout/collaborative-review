# Collaborative Code Review Frontend

A modern React frontend application for collaborative AI-assisted code reviews, built with React Router v7, Bun, TypeScript, and shadcn/ui.

## Features

### 🔐 Authentication & Authorization
- User registration and login
- JWT token-based authentication
- Password reset functionality
- Protected routes with automatic redirects
- User profile management

### 🔗 Repository Integration
- GitHub OAuth integration
- Repository connection management
- Enable/disable AI review per repository
- View active pull requests per repository

### 📊 Review Dashboard
- Overview of all reviews with statistics
- Advanced filtering by:
  - Repository
  - Status (pending, in progress, completed, failed)
  - Reviewer type (AI, human, both)
  - Severity level (low, medium, high)
- Real-time search functionality
- Review status indicators

### 🤖 AI Review Results
- Comprehensive AI analysis display
- File-by-file review findings
- Severity-based categorization
- Code suggestions with syntax highlighting
- Collapsible sections for better organization
- Line-by-line comments

### 👥 Human Review Workflow
- Add review comments
- Approve or request changes
- Inline code commenting
- Visual distinction between AI and human comments
- Real-time comment updates

### 🚦 Review Timeline
- Chronological event history
- Webhook triggers
- AI review progress
- Human interventions
- Final decisions

### ⚙️ Settings & Preferences
- Profile information management
- Email notification toggles
- Integration management (GitHub, GitLab, Bitbucket)
- Account deletion (danger zone)

## Project Structure

```
modules/frontend/
├── app/
│   ├── components/
│   │   ├── ui/              # shadcn/ui components
│   │   └── app-layout.tsx   # Main application layout with navigation
│   ├── contexts/
│   │   └── auth-context.tsx # Authentication context provider
│   ├── routes/
│   │   ├── home.tsx         # Landing page with auth redirect
│   │   ├── login.tsx        # Login page
│   │   ├── register.tsx     # Registration page
│   │   ├── forgot-password.tsx
│   │   ├── dashboard.tsx    # Main dashboard
│   │   ├── repositories.tsx # Repository management
│   │   ├── reviews.tsx      # Reviews list with filters
│   │   ├── reviews.$id.tsx  # Review detail page
│   │   ├── pull-requests.tsx
│   │   └── settings.tsx     # User settings
│   ├── root.tsx             # Root layout with theme support
│   ├── routes.ts            # Route configuration
│   └── app.css              # Global styles
├── lib/
│   └── api-client.ts        # API client with axios
├── public/                  # Static assets
├── bin/                     # Build scripts
├── package.json
├── tsconfig.json
├── vite.config.ts
└── polytope.yml             # Polytope configuration
```

## Tech Stack

- **Framework**: React 19 with React Router v7
- **Runtime**: Bun
- **Language**: TypeScript
- **Styling**: Tailwind CSS
- **UI Components**: shadcn/ui (built on Radix UI)
- **Icons**: Lucide React
- **HTTP Client**: Axios
- **Date Formatting**: date-fns
- **Forms**: React Hook Form with Zod validation
- **Containerization**: Polytope

## Getting Started

### Prerequisites

- Bun installed
- Polytope CLI installed
- Backend API running at `http://localhost:3030` (or configure `VITE_API_BASE_URL`)

### Installation

The frontend is automatically set up when you run the Polytope tool. To add dependencies:

```bash
polytope run frontend-add --packages "package-name another-package"
```

### Running the Application

Start the development server:

```bash
polytope run frontend
```

The application will be available at `http://localhost:51732` (or the port configured in polytope.yml).

### Environment Variables

Create a `.env` file or configure in polytope.yml:

```
VITE_API_BASE_URL=http://localhost:3030
```

## API Integration

The frontend communicates with the backend API through the `apiClient` service located in `lib/api-client.ts`. This client:

- Manages JWT authentication tokens
- Handles request/response interceptors
- Provides type-safe API methods
- Automatically redirects to login on 401 errors

### Available API Methods

```typescript
// Authentication
apiClient.login(email, password)
apiClient.register(email, password, name)
apiClient.logout()
apiClient.getCurrentUser()
apiClient.forgotPassword(email)

// Repositories
apiClient.getRepositories()
apiClient.getRepository(id)
apiClient.connectGitHub(code)
apiClient.toggleRepositoryAI(repoId, enabled)

// Reviews
apiClient.getReviews(filters)
apiClient.getReview(id)
apiClient.getAIResults(reviewId)
apiClient.getReviewTimeline(reviewId)

// Comments
apiClient.getComments(reviewId)
apiClient.addComment(reviewId, content, fileId, line)
apiClient.submitReviewDecision(reviewId, decision, comment)

// Settings
apiClient.updateUserSettings(settings)
```

## Theming

The application supports automatic light/dark mode based on system preferences:

- Theme detection happens before React hydration
- Uses shadcn/ui's semantic color system
- All components automatically adapt to theme changes
- Never use fixed Tailwind colors (e.g., `bg-white`, `text-black`)

### Theme-Aware Color Classes

Always use semantic classes:
- `bg-background`, `text-foreground`
- `bg-card`, `text-card-foreground`
- `bg-primary`, `text-primary-foreground`
- `bg-secondary`, `text-secondary-foreground`
- `border-border`, `bg-muted`, etc.

## Component Guidelines

### Using shadcn/ui Components

Always use shadcn/ui components instead of creating custom ones:

```tsx
// ✅ Good
import { Button } from '~/components/ui/button';
<Button variant="destructive" onClick={handleClick}>Delete</Button>

// ❌ Bad - Don't create custom buttons
<button className="px-4 py-2 bg-primary...">Delete</button>
```

### Import Path Aliases

The project uses specific import aliases:

- `~/*` → `./app/*` (for app directory)
- `@/*` → `./*` (for project root)

```tsx
// ✅ Correct
import { Button } from '~/components/ui/button';
import { apiClient } from '@/lib/api-client';

// ❌ Wrong
import { apiClient } from '~/lib/api-client';
```

## Authentication Flow

1. User visits home page (`/`)
2. `AuthContext` checks for existing token
3. If authenticated: redirect to `/dashboard`
4. If not authenticated: redirect to `/login`
5. On login success: token stored in localStorage
6. All subsequent API requests include auth token
7. On 401 error: token cleared, redirect to `/login`

## Routes

| Route | Description | Auth Required |
|-------|-------------|---------------|
| `/` | Home (redirects to dashboard or login) | No |
| `/login` | Login page | No |
| `/register` | Registration page | No |
| `/forgot-password` | Password reset | No |
| `/dashboard` | Main dashboard with stats | Yes |
| `/pull-requests` | All pull requests | Yes |
| `/reviews` | Reviews list with filters | Yes |
| `/reviews/:id` | Review detail with AI results and timeline | Yes |
| `/repositories` | Repository management | Yes |
| `/settings` | User settings | Yes |

## Building for Production

```bash
# Build the application
bun run build

# Preview production build
bun run preview
```

## Troubleshooting

### TypeScript Errors

The project may show TypeScript errors in the IDE before dependencies are fully installed. Run the frontend to ensure all dependencies are loaded.

### API Connection Issues

1. Ensure backend is running at the configured URL
2. Check `VITE_API_BASE_URL` environment variable
3. Verify CORS is properly configured on the backend

### Authentication Issues

1. Clear localStorage if tokens are stale
2. Check token expiration on backend
3. Verify axios interceptors are properly configured

## Contributing

When adding new features:

1. Use existing shadcn/ui components
2. Follow the established routing patterns
3. Maintain theme compatibility with semantic colors
4. Update API client with new endpoints
5. Add proper TypeScript types
6. Test authentication flows

## License

This project is part of the collaborative code review system.
