# Finance Analyst Chat UI

A modern, minimalistic chat interface built with Next.js, Tailwind CSS, and shadcn/ui components for interacting with the Finance Analyst Agent backend.

## Architecture Diagram

```mermaid
flowchart LR
  U[User] --> UI[Next.js Chat UI]
  UI --> APIClient[Axios Client]
  APIClient --> BE[FastAPI Backend]
  BE --> AGENT[LangChain Agent]
  AGENT --> LLM[Groq LLM]
  AGENT --> TOOLS[Finance Tools]
  BE --> APIClient
  APIClient --> UI
```

## Chat Request Flow

```mermaid
sequenceDiagram
  participant User
  participant UI as Chat Interface
  participant FE as Frontend API Client
  participant BE as Backend /brief

  User->>UI: Type message and submit
  UI->>FE: createBrief(query, thread_id)
  FE->>BE: POST /brief
  BE-->>FE: { result: markdown }
  FE-->>UI: Parsed response data
  UI-->>User: Render markdown message
```

## UI Design

The UI follows a clean split-pane chat design:

- Left sidebar for thread creation, switching, and deletion
- Right conversation canvas for message timeline and response rendering
- Fixed input composer at the bottom for fast prompts
- Markdown-first assistant responses with tables, lists, code blocks, and headings
- Minimal visual language using shadcn-style components and neutral spacing

### Design Principles

- Minimal cognitive load: clear hierarchy and fewer competing actions
- Readability first: generous spacing and structured markdown typography
- Fast interaction loop: optimistic user message insertion and loading states
- Thread continuity: each thread maps to a backend thread_id for context retention
- Responsive layout: usable on desktop and mobile widths

## Features

- 💬 **Real-time Chat** - Interactive conversations with the AI-powered finance analyst
- 🧵 **Thread Management** - Create, switch, and delete multiple chat conversations
- 📊 **Markdown Support** - Properly formatted responses with tables, code blocks, and more
- 🎨 **Modern UI** - Clean, minimalistic design using shadcn/ui components
- 📱 **Responsive** - Works seamlessly on desktop and mobile devices
- 🌓 **Dark Mode Ready** - Built-in support for dark mode

## Prerequisites

- Node.js 18+ 
- Yarn or npm
- The backend API running on `http://localhost:8000`

## Installation

1. Navigate to the frontend directory:
```bash
cd frontend
```

2. Install dependencies:
```bash
npm install
# or
yarn install
```

3. Create a `.env.local` file (if it doesn't exist):
```bash
cp .env.example .env.local
```

4. Update `.env.local` if your backend is running on a different URL:
```env
NEXT_PUBLIC_API_URL=http://localhost:8000
```

## Development

Start the development server:
```bash
npm run dev
# or
yarn dev
```

Open [http://localhost:3000](http://localhost:3000) in your browser to see the application.

## Building for Production

Build the application:
```bash
npm run build
npm run start
# or
yarn build
yarn start
```

## Project Structure

```
frontend/
├── app/
│   ├── layout.tsx          # Root layout
│   ├── page.tsx            # Home page
│   └── globals.css         # Global styles
├── components/
│   ├── ui/                 # shadcn UI components
│   │   ├── button.tsx
│   │   ├── input.tsx
│   │   └── scroll-area.tsx
│   ├── chat-interface.tsx  # Main chat component
│   ├── chat-message.tsx    # Individual message display
│   └── thread-sidebar.tsx  # Thread management sidebar
├── lib/
│   ├── api.ts              # API client
│   ├── types.ts            # Type definitions
│   └── utils.ts            # Utility functions
├── package.json
├── tailwind.config.ts
├── tsconfig.json
└── postcss.config.js
```

## Technologies Used

- **Next.js 14** - React framework for production
- **TypeScript** - Type-safe JavaScript
- **Tailwind CSS** - Utility-first CSS framework
- **shadcn/ui** - High-quality React components
- **React Markdown** - Markdown rendering with GitHub Flavored Markdown support
- **Axios** - HTTP client for API calls
- **Lucide React** - Beautiful icons

## Usage

1. **Start a New Chat**: Click the "New Chat" button in the sidebar to create a new conversation
2. **Ask Questions**: Type stock tickers or financial questions (e.g., "AAPL", "What's the valuation signal for TSLA?")
3. **View Responses**: The AI assistant will provide detailed analysis with formatted markdown
4. **Manage Threads**: Click on a conversation in the sidebar to switch threads, or hover to delete them

## API Integration

The frontend communicates with the backend API at:
- **Health Check**: `GET /health`
- **Create Brief**: `POST /brief` 
  - Request: `{ query: string, thread_id: string }`
  - Response: `{ result: string }`

## Customization

### Colors
Modify the CSS variables in `app/globals.css` to customize the color scheme.

### Components
All UI components are in the `components/ui` directory and can be customized to match your design requirements.

### API URL
Change `NEXT_PUBLIC_API_URL` in `.env.local` to point to your backend server.

## Troubleshooting

### Backend Connection Issues
- Ensure the backend is running on `http://localhost:8000`
- Check CORS settings on the backend if requests are blocked
- Verify `NEXT_PUBLIC_API_URL` in `.env.local`

### Module Not Found Errors
- Clear `.next` folder: `rm -rf .next`
- Reinstall dependencies: `rm -rf node_modules && npm install`

## License

MIT
