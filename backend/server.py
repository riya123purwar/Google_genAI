
import google.generativeai as genai
from fastapi import FastAPI, APIRouter, UploadFile, File, Form, HTTPException, BackgroundTasks
from fastapi.responses import StreamingResponse
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
import aiofiles
import json
from pathlib import Path
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
import uuid
from datetime import datetime, timezone
import docx
import fitz  # PyMuPDF for PDFs
import asyncio  # Added for async Gemini calls
from typing import List

class MultiUploadForm(BaseModel):
    startup_name: str
    founder_name: str
    sector: str

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# Configure Gemini with API key from .env
genai.configure(api_key=os.environ["GEMINI_API_KEY"])
model = genai.GenerativeModel("gemini-1.5-flash")  # Correct model name

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

# Create uploads directory
UPLOAD_DIR = Path("uploads")
UPLOAD_DIR.mkdir(exist_ok=True)

# Create the main app without a prefix
app = FastAPI()

# Create a router with the /api prefix
api_router = APIRouter(prefix="/api")

# Define Models FIRST (moved to top)
class InvestmentMemo(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    startup_name: str
    founder_name: str
    document_analysis: Dict[str, Any]
    interview_completed: bool = False
    interview_data: Optional[Dict[str, Any]] = None
    interview_questions: Optional[Dict[str, Any]] = None  # Added
    memo_generated: bool = False
    final_memo: Optional[Dict[str, Any]] = None
    sector: str
    status: str = "document_uploaded"  # document_uploaded, analyzing, analysis_complete, interview_pending, interview_complete, memo_ready, rejected
    rejection_reason: Optional[str] = None  
    current_stage: Optional[str] = None
    stages_completed: List[str] = Field(default_factory=list)
    display_status: Optional[str] = None  # Added for UI display
    status_color: Optional[str] = None  # Added for UI display
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class InvestmentMemoCreate(BaseModel):
    startup_name: str
    founder_name: str
    sector: str

class SectorBenchmark(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    sector: str
    metrics: Dict[str, Any]
    benchmarks: Dict[str, Any]
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class InterviewQuestion(BaseModel):
    question: str
    category: str
    followup: Optional[str] = None

class AnalysisStats(BaseModel):
    total_analyses: int
    active_analyses: int
    interviews_completed: int
    ai_agents_active: int
    rejected_analyses: int  # Added

# Mock sector benchmarks data
SECTOR_BENCHMARKS = {
    "fintech": {
        "avg_revenue_growth": "120% YoY",
        "customer_acquisition_cost": "$45",
        "ltv_cac_ratio": "3.2x",
        "monthly_churn": "3.5%",
        "regulatory_compliance": "95%",
        "key_metrics": ["Revenue Growth", "User Acquisition", "Regulatory Compliance", "Product Market Fit"]
    },
    "saas": {
        "avg_revenue_growth": "100% YoY", 
        "arr_growth": "150% YoY",
        "ltv_cac_ratio": "4.1x",
        "monthly_churn": "2.8%",
        "gross_margin": "82%",
        "key_metrics": ["ARR Growth", "Churn Rate", "LTV/CAC", "Product Stickiness"]
    },
    "healthcare": {
        "avg_revenue_growth": "85% YoY",
        "patient_outcomes": "15% improvement",
        "regulatory_approval": "18 months",
        "clinical_trials": "Phase II",
        "market_penetration": "12%",
        "key_metrics": ["Clinical Efficacy", "Regulatory Path", "Market Size", "Patient Outcomes"]
    },
    "ai": {
        "avg_revenue_growth": "200% YoY",
        "model_accuracy": "94%",
        "data_quality": "90%",
        "inference_speed": "50ms",
        "compute_costs": "$0.12/query",
        "key_metrics": ["Model Performance", "Data Quality", "Scalability", "AI Ethics"]
    },
    "consumer": {
        "avg_revenue_growth": "75% YoY",
        "user_engagement": "65% DAU/MAU",
        "viral_coefficient": "1.8x",
        "avg_order_value": "$85",
        "customer_satisfaction": "4.2/5",
        "key_metrics": ["User Engagement", "Viral Growth", "Brand Loyalty", "Unit Economics"]
    }
}

def extract_text_from_file(file_path: str) -> str:
    """Extract text from Word or PDF file"""
    if file_path.endswith(".docx"):
        doc = docx.Document(file_path)
        return "\n".join([para.text for para in doc.paragraphs])
    elif file_path.endswith(".pdf"):
        text = ""
        pdf = fitz.open(file_path)
        for page in pdf:
            text += page.get_text()
        return text
    else:
        with open(file_path, "r", encoding="utf-8") as f:
            return f.read()

async def analyze_document_with_ai(file_path: str, startup_name: str, sector: str):
    """Analyze uploaded document using Gemini Pro"""
    try:
        logging.info(f"[DOC ANALYSIS START] For startup: {startup_name} in sector {sector}")
        # Extract text from file
        file_content = extract_text_from_file(file_path)
        
        # Create system prompt
        system_prompt = f"""You are an expert investment analyst. Analyze the uploaded document for investment potential.

Focus on extracting these key investment factors:
1. Founder Profile & Market Fit
2. Problem Being Solved & Market Size
3. Uniqueness & Differentiation
4. Team Profile & Commitment  
5. Business Traction & Revenue
6. Capital Requirements & Use
7. Competitive Landscape
8. Risk Assessment

The startup is in the {sector} sector. Provide a structured analysis with scores (1-10) for each factor.
Return your analysis in JSON format with clear reasoning for each score.
DO NOT include markdown, code blocks, or extra text. Return ONLY valid JSON.
EXAMPLE:
{{
  "overall_score": 8.5,
  "founder_profile": {{"score": 9, "reasoning": "Founder has 10 years in fintech and previous exit"}},
  "market_fit": {{"score": 8, "reasoning": "Solves $50B problem with clear product-market fit"}},
  "differentiation": {{"score": 7, "reasoning": "Proprietary algorithm reduces cost by 40%"}},
  "team": {{"score": 8, "reasoning": "Full-stack team with ex-Google and Stripe engineers"}},
  "traction": {{"score": 6, "reasoning": "$200K ARR, 30% MoM growth"}},
  "capital_efficiency": {{"score": 7, "reasoning": "Burn rate sustainable for 18 months"}},
  "risks": ["Regulatory uncertainty", "Competitor X"],
  "strengths": ["Strong IP", "High retention"],
  "recommendation": "Consider for interview"
}}"""

        full_prompt = f"{system_prompt}\n\nDocument content:\n{file_content}"

        logging.info(f"[DOC ANALYSIS] Prompt prepared, length: {len(full_prompt)} characters")
        
        # Use Gemini API directly
        response = await asyncio.to_thread(model.generate_content, full_prompt)
        
        logging.info(f"[DOC ANALYSIS] Raw Gemini response received. Response length: {len(response.text)} characters")
        # Log raw response for debugging
        logging.info(f"=== GEMINI RAW RESPONSE ===\n{response.text}\n=== END ===")

        # Check for blocking reasons
        if response.prompt_feedback.block_reason:
            raise Exception(f"Request blocked: {response.prompt_feedback.block_reason}")

        # Try to extract JSON from response
        raw_text = response.text.strip()

        # Strip markdown code blocks if present
        if raw_text.startswith("```json"):
            raw_text = raw_text[7:].rstrip('`')
        elif raw_text.startswith("```"):
            raw_text = raw_text[3:].rstrip('`')

        raw_text = raw_text.strip()

        # Try to parse as JSON
        try:
            analysis = json.loads(raw_text)
            logging.info(f"[DOC ANALYSIS] JSON successfully parsed.")
        except json.JSONDecodeError as e:
            logging.error(f"[DOC ANALYSIS] JSON PARSE FAILED: {e}")
            logging.error(f"[DOC ANALYSIS] Failed text preview: {raw_text[:500]}...")
            
            # Fallback with explicit structure and score
            analysis = {
                "overall_score": 5.0,
                "founder_profile": {"score": 5, "reasoning": "Could not parse AI response"},
                "market_fit": {"score": 5, "reasoning": "Could not parse AI response"},
                "differentiation": {"score": 5, "reasoning": "Could not parse AI response"},
                "team": {"score": 5, "reasoning": "Could not parse AI response"},
                "traction": {"score": 5, "reasoning": "Could not parse AI response"},
                "capital_efficiency": {"score": 5, "reasoning": "Could not parse AI response"},
                "risks": ["Failed to extract risks"],
                "strengths": ["Failed to extract strengths"],
                "recommendation": "Manual review required",
                "ai_analysis": raw_text  # Keep raw for debugging
            }

        # Ensure all required fields exist
        required_keys = [
            "overall_score", "founder_profile", "market_fit", "differentiation",
            "team", "traction", "capital_efficiency", "risks", "strengths", "recommendation"
        ]
        for key in required_keys:
            if key not in analysis:
                logging.warning(f"Missing key in analysis: {key}")
                analysis[key] = None if key != "overall_score" else 5.0

        # Ensure overall_score is a number
        if not isinstance(analysis.get("overall_score"), (int, float)):
            analysis["overall_score"] = 5.0

        return analysis

    except Exception as e:
        logging.error(f"Document analysis failed: {str(e)}", exc_info=True)
        return {
            "error": str(e),
            "overall_score": 5.0,
            "recommendation": "Manual review required",
            "ai_analysis": "Exception occurred during analysis"
        }

async def generate_interview_questions(analysis: dict, sector: str):
    """Generate AI interview questions based on document analysis"""
    try:
        logging.info(f"[INTERVIEW AGENT START] For sector: {sector}")
        system_prompt = f"""You are an expert investment interviewer. Based on the document analysis, generate 8-10 strategic interview questions that will help assess investment potential.

Focus on areas that need deeper exploration from the analysis. Tailor questions to the {sector} sector.
Include follow-up questions for key areas of concern or interest.

Return questions in JSON format with categories: founder, market, product, traction, team, financials, risks.
DO NOT include markdown, code blocks, or extra text. Return ONLY valid JSON.
EXAMPLE:
{{
  "founder": ["Tell me about your background and why you started this company?"],
  "market": ["How large is your TAM and how do you plan to capture 10% of it?"],
  "product": ["What makes your solution technically superior to existing alternatives?"],
  "traction": ["What are your top 3 metrics showing product-market fit?"],
  "team": ["What skills are missing from your team and how will you address that?"],
  "financials": ["What are your unit economics and burn rate?"],
  "risks": ["What is the biggest regulatory risk you face?"]
}}"""

        full_prompt = f"{system_prompt}\n\nAnalysis data:\n{json.dumps(analysis)}"
        logging.info(f"[INTERVIEW AGENT] Prompt prepared, length: {len(full_prompt)} characters")

        response = await asyncio.to_thread(model.generate_content, full_prompt)
        logging.info(f"[INTERVIEW AGENT] Raw response received. Response length: {len(response.text)}")
        logging.info(f"=== GEMINI INTERVIEW RESPONSE ===\n{response.text}\n=== END ===")

        if response.prompt_feedback.block_reason:
            raise Exception(f"Request blocked: {response.prompt_feedback.block_reason}")

        raw_text = response.text.strip()
        if raw_text.startswith("```json"):
            raw_text = raw_text[7:].rstrip('`')
        elif raw_text.startswith("```"):
            raw_text = raw_text[3:].rstrip('`')
        raw_text = raw_text.strip()

        try:
            questions = json.loads(raw_text)
            logging.info(f"[INTERVIEW AGENT] JSON successfully parsed.")

        except json.JSONDecodeError as e:
            logging.error(f"Interview JSON PARSE FAILED: {e}")
            logging.error(f"[INTERVIEW AGENT] Failed text preview: {raw_text[:500]}...")
            questions = {
                "founder": ["Tell me about your background and what led you to start this company?"],
                "market": ["How large is your addressable market and how do you plan to capture it?"],
                "product": ["What makes your solution unique compared to existing alternatives?"],
                "traction": ["What key metrics demonstrate your product-market fit?"],
                "team": ["How did you assemble your team and what gaps remain?"],
                "financials": ["What are your revenue projections and key assumptions?"],
                "risks": ["What do you see as the biggest risks to your business?"]
            }

        # Validate structure
        categories = ["founder", "market", "product", "traction", "team", "financials", "risks"]
        for cat in categories:
            if cat not in questions or not isinstance(questions[cat], list):
                questions[cat] = []

        return questions

    except Exception as e:
        logging.error(f"Interview question generation failed: {str(e)}", exc_info=True)
        return {"error": str(e)}

async def generate_final_memo(analysis: dict, interview_data: dict, sector: str, startup_name: str):
    """Generate comprehensive investment memo"""
    try:
        logging.info(f"[MEMO AGENT START] For startup: {startup_name} in sector: {sector}")
        system_prompt = f"""You are a senior investment partner writing a comprehensive investment memo. 

Combine the document analysis and interview insights to create a detailed investment recommendation.

Structure the memo with:
1. Executive Summary
2. Investment Thesis  
3. Market Analysis
4. Founder & Team Assessment
5. Product & Technology
6. Business Model & Traction
7. Financial Analysis
8. Risk Assessment
9. Sector Benchmarking
10. Investment Recommendation

Use sector-specific benchmarks for {sector} and provide clear rationale for investment decision.
DO NOT include markdown code blocks. Return plain text only.
"""

        benchmark_data = SECTOR_BENCHMARKS.get(sector.lower(), {})
        
        full_prompt = f"""{system_prompt}
        
Document Analysis: {json.dumps(analysis)}
Interview Data: {json.dumps(interview_data)}
Sector Benchmarks: {json.dumps(benchmark_data)}

Provide detailed memo with clear investment recommendation."""
        logging.info(f"[MEMO AGENT] Full prompt prepared, length: {len(full_prompt)} characters")

        response = await asyncio.to_thread(model.generate_content, full_prompt)
        logging.info(f"[MEMO AGENT] Raw response received. Response length: {len(response.text)}")
        logging.info(f"=== GEMINI MEMO RESPONSE ===\n{response.text[:1000]}...\n=== END ===")

        if response.prompt_feedback.block_reason:
            raise Exception(f"Request blocked: {response.prompt_feedback.block_reason}")

        # Return plain text memo
        return {
            "memo_content": response.text,
            "recommendation": "INVEST" if analysis.get("overall_score", 0) > 7 else "PASS",
            "confidence_level": "High" if analysis.get("overall_score", 0) > 8 else "Medium",
            "generated_at": datetime.now(timezone.utc).isoformat()
        }
        
    except Exception as e:
        logging.error(f"Memo generation failed: {str(e)}", exc_info=True)
        return {"error": str(e)}

# Routes
@api_router.get("/")
async def root():
    return {"message": "Investment Memo AI Platform"}

@api_router.get("/stats", response_model=AnalysisStats)
async def get_stats():
    total = await db.investment_memos.count_documents({})
    active = await db.investment_memos.count_documents({"status": {"$in": ["document_uploaded", "analyzing", "analysis_complete", "interview_pending"]}})
    interviews = await db.investment_memos.count_documents({"interview_completed": True})
    rejected = await db.investment_memos.count_documents({"status": "rejected"})
    
    return AnalysisStats(
        total_analyses=total,
        active_analyses=active,
        interviews_completed=interviews,
        ai_agents_active=5,
        rejected_analyses=rejected
    )

@api_router.post("/upload-document", response_model=InvestmentMemo)
async def upload_document(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    startup_name: str = Form(...),
    founder_name: str = Form(...),
    sector: str = Form(...)
):
    """Upload and analyze startup document"""
    
    # Save uploaded file
    file_path = UPLOAD_DIR / f"{uuid.uuid4()}_{file.filename}"
    
    async with aiofiles.open(file_path, 'wb') as f:
        content = await file.read()
        await f.write(content)
    
    # Create initial memo record with enhanced status tracking
    memo = InvestmentMemo(
        startup_name=startup_name,
        founder_name=founder_name,
        sector=sector,
        document_analysis={},
        status="document_uploaded",
        current_stage="Document Uploaded",
        stages_completed=["Upload"]
    )
    
    # Save to database
    await db.investment_memos.insert_one(memo.dict())
    
    # Background task to analyze document
    background_tasks.add_task(analyze_document_background, str(file_path), memo.id, sector, startup_name)
    
    return memo

async def analyze_document_background(file_path: str, memo_id: str, sector: str, startup_name: str):
    """Background task to analyze document with detailed status tracking"""
    try:
        # Update status to analyzing
        await db.investment_memos.update_one(
            {"id": memo_id},
            {
                "$set": {
                    "status": "analyzing",
                    "current_stage": "AI Document Analysis in Progress",
                    "updated_at": datetime.now(timezone.utc)
                },
                "$push": {"stages_completed": "Analysis Started"}
            }
        )
        
        logging.info(f"Starting analysis for memo_id: {memo_id}, file: {file_path}")
        analysis = await analyze_document_with_ai(file_path, startup_name, sector)
        
        logging.info(f"[ANALYSIS COMPLETE] Memo ID: {memo_id} | Overall Score: {analysis.get('overall_score')}")

        # Check if analysis passed (score > 6)
        if analysis.get("overall_score", 0) > 6:
            # Analysis passed - update status
            await db.investment_memos.update_one(
                {"id": memo_id},
                {
                    "$set": {
                        "document_analysis": analysis,
                        "status": "analysis_complete",
                        "current_stage": "Document Analysis Complete - Generating Interview Questions",
                        "updated_at": datetime.now(timezone.utc)
                    },
                    "$push": {"stages_completed": "Document Analysis Passed"}
                }
            )
            
            # Generate interview questions
            logging.info(f"Generating interview questions for memo_id: {memo_id}")
            questions = await generate_interview_questions(analysis, sector)
            
            await db.investment_memos.update_one(
                {"id": memo_id},
                {
                    "$set": {
                        "interview_questions": questions,
                        "status": "interview_pending",
                        "current_stage": "Stage 1 Complete - Awaiting Interview",
                        "updated_at": datetime.now(timezone.utc)
                    },
                    "$push": {"stages_completed": "Interview Questions Generated"}
                }
            )
            logging.info(f"Interview questions generated for {memo_id}")
            
        else:
            # Analysis failed - reject with detailed reason
            rejection_reason = f"Investment score too low: {analysis.get('overall_score', 0)}/10. "
            
            # Add specific weakness details
            weaknesses = []
            if analysis.get("market_fit", {}).get("score", 0) < 5:
                weaknesses.append(f"Poor market fit ({analysis.get('market_fit', {}).get('score', 0)}/10)")
            if analysis.get("traction", {}).get("score", 0) < 5:
                weaknesses.append(f"Insufficient traction ({analysis.get('traction', {}).get('score', 0)}/10)")
            if analysis.get("team", {}).get("score", 0) < 5:
                weaknesses.append(f"Weak team profile ({analysis.get('team', {}).get('score', 0)}/10)")
            if analysis.get("differentiation", {}).get("score", 0) < 5:
                weaknesses.append(f"Lack of differentiation ({analysis.get('differentiation', {}).get('score', 0)}/10)")
            
            if weaknesses:
                rejection_reason += f"Key issues: {', '.join(weaknesses)}"
            
            await db.investment_memos.update_one(
                {"id": memo_id},
                {
                    "$set": {
                        "document_analysis": analysis,
                        "status": "rejected",
                        "rejection_reason": rejection_reason,
                        "current_stage": "Rejected After Analysis",
                        "updated_at": datetime.now(timezone.utc)
                    },
                    "$push": {"stages_completed": "Analysis Failed - Rejected"}
                }
            )
            logging.warning(f"Analysis failed for {memo_id}: {rejection_reason}")

    except Exception as e:
        logging.error(f"Background analysis failed for {memo_id}: {str(e)}", exc_info=True)
        await db.investment_memos.update_one(
            {"id": memo_id},
            {
                "$set": {
                    "status": "analysis_failed",
                    "rejection_reason": f"Technical error: {str(e)}",
                    "current_stage": "Error in Analysis",
                    "error": str(e),
                    "updated_at": datetime.now(timezone.utc)
                }
            }
        )

@api_router.get("/memos")
async def get_memos():
    """Get all investment memos with enhanced display information"""
    memos = await db.investment_memos.find().sort("created_at", -1).to_list(100)
    
    enhanced_memos = []
    for memo in memos:
        # Add display-friendly status and color
        if memo.get("status") == "rejected":
            memo["display_status"] = "REJECTED"
            memo["status_color"] = "red"
        elif memo.get("status") == "analysis_failed":
            memo["display_status"] = "ERROR"
            memo["status_color"] = "red"
        elif memo.get("status") == "analyzing":
            memo["display_status"] = "ANALYZING"
            memo["status_color"] = "yellow"
        elif memo.get("status") == "interview_pending":
            memo["display_status"] = "STAGE 1 COMPLETE"
            memo["status_color"] = "blue"
        elif memo.get("status") == "interview_complete":
            memo["display_status"] = "STAGE 2 COMPLETE"
            memo["status_color"] = "blue"
        elif memo.get("status") == "memo_ready":
            memo["display_status"] = "COMPLETED"
            memo["status_color"] = "green"
        elif memo.get("status") == "document_uploaded":
            memo["display_status"] = "UPLOADED"
            memo["status_color"] = "gray"
        else:
            memo["display_status"] = "IN PROGRESS"
            memo["status_color"] = "yellow"
        
        enhanced_memos.append(InvestmentMemo(**memo))
    
    return enhanced_memos

@api_router.get("/memos/{memo_id}/status")
async def get_memo_status(memo_id: str):
    """Get detailed status of a specific memo"""
    memo = await db.investment_memos.find_one({"id": memo_id})
    if not memo:
        raise HTTPException(status_code=404, detail="Memo not found")
    
    # Calculate progress
    total_stages = 5  # Upload, Analysis, Interview Questions, Interview, Final Memo
    completed_stages = len(memo.get("stages_completed", []))
    progress_percentage = (completed_stages / total_stages) * 100
    
    return {
        "id": memo_id,
        "startup_name": memo.get("startup_name"),
        "founder_name": memo.get("founder_name"),
        "sector": memo.get("sector"),
        "status": memo.get("status"),
        "display_status": memo.get("display_status"),
        "current_stage": memo.get("current_stage"),
        "stages_completed": memo.get("stages_completed", []),
        "progress_percentage": progress_percentage,
        "rejection_reason": memo.get("rejection_reason"),
        "overall_score": memo.get("document_analysis", {}).get("overall_score"),
        "created_at": memo.get("created_at"),
        "updated_at": memo.get("updated_at")
    }

@api_router.get("/memos/{memo_id}", response_model=InvestmentMemo)
async def get_memo(memo_id: str):
    """Get specific investment memo"""
    memo = await db.investment_memos.find_one({"id": memo_id})
    if not memo:
        raise HTTPException(status_code=404, detail="Memo not found")
    return InvestmentMemo(**memo)

@api_router.post("/memos/{memo_id}/interview")
async def conduct_interview(memo_id: str, interview_responses: Dict[str, str]):
    """Submit interview responses and generate final memo"""
    logging.info(f"[INTERVIEW START] For memo_id: {memo_id}")
    memo = await db.investment_memos.find_one({"id": memo_id})
    if not memo:
        logging.error(f"[INTERVIEW ERROR] Memo not found for memo_id: {memo_id}")
        raise HTTPException(status_code=404, detail="Memo not found")
    
    # Update with interview data
    await db.investment_memos.update_one(
        {"id": memo_id},
        {
            "$set": {
                "interview_data": interview_responses,
                "interview_completed": True,
                "status": "interview_complete",
                "current_stage": "Interview Complete - Generating Memo",
                "updated_at": datetime.now(timezone.utc)
            },
            "$push": {"stages_completed": "Interview Completed"}
        }
    )
    logging.info(f"[INTERVIEW COMPLETE] Interview data updated for memo_id: {memo_id}")
    
    # Generate final memo
    memo_obj = InvestmentMemo(**memo)
    logging.info(f"[MEMO GENERATION START] For memo_id: {memo_id}")
    final_memo = await generate_final_memo(
        memo_obj.document_analysis, 
        interview_responses, 
        memo_obj.sector, 
        memo_obj.startup_name
    )
    logging.info(f"[MEMO GENERATION COMPLETE] Final memo generated for memo_id: {memo_id}")

    # Update with final memo
    await db.investment_memos.update_one(
        {"id": memo_id},
        {
            "$set": {
                "final_memo": final_memo,
                "memo_generated": True,
                "status": "memo_ready",
                "current_stage": "Investment Memo Complete",
                "updated_at": datetime.now(timezone.utc)
            },
            "$push": {"stages_completed": "Final Memo Generated"}
        }
    )
    logging.info(f"[MEMO UPDATE COMPLETE] Final memo updated for memo_id: {memo_id}")
    return {"message": "Interview completed and memo generated", "memo": final_memo}

@api_router.get("/sector-benchmarks/{sector}")
async def get_sector_benchmark(sector: str):
    """Get sector-specific benchmarks"""
    benchmarks = SECTOR_BENCHMARKS.get(sector.lower())
    if not benchmarks:
        raise HTTPException(status_code=404, detail="Sector benchmarks not found")
    
    return {
        "sector": sector,
        "benchmarks": benchmarks,
        "last_updated": datetime.now(timezone.utc).isoformat()
    }

@api_router.get("/sector-benchmarks")
async def get_all_sector_benchmarks():
    """Get all sector benchmarks"""
    return {
        "sectors": list(SECTOR_BENCHMARKS.keys()),
        "benchmarks": SECTOR_BENCHMARKS
    }

# Include the router in the main app
app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get('CORS_ORIGINS', '*').split(','),
    allow_methods=["*"],
    allow_headers=["*"],
)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()

