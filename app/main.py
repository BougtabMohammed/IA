from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from .schema import BriefRequest, BriefResponse
from .agent import run_agent

app = FastAPI(title="Finance Analyst Agent API", version="1.0")

# Add CORS middleware
app.add_middleware(
	CORSMiddleware,
	allow_origins=["http://localhost:3000", "localhost:3000"],
	allow_credentials=True,
	allow_methods=["*"],
	allow_headers=["*"],
)


@app.get("/health")
def health() -> dict[str, str]:
	return {"status": "ok"}


@app.post("/brief", response_model=BriefResponse)
def create_brief(request: BriefRequest) -> BriefResponse:
	result = run_agent(query=request.query, thread_id=request.thread_id)
	return BriefResponse(result=result)