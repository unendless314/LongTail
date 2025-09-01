"""
OpenAI API Client with retry logic, rate limiting, and budget control.
"""
import json
import time
import asyncio
import threading
from typing import Dict, List, Optional, Any
from dataclasses import dataclass
import os
try:
    import openai
    from openai import OpenAI
except ImportError:
    openai = None
    OpenAI = None
import logging
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type
from .prompt_loader import PromptLoader
from .budget_tracker import BudgetTracker

logger = logging.getLogger(__name__)

# Define a safe exception tuple for Tenacity that works even when OpenAI is unavailable
if openai is not None:
    OPENAI_EXC = (openai.RateLimitError, openai.APITimeoutError, openai.APIError)
else:
    # Fallback: retry on generic Exception; avoids AttributeError at import time
    OPENAI_EXC = (Exception,)


@dataclass
class APICallResult:
    """Result of an OpenAI API call."""
    success: bool
    response: Optional[Dict[str, Any]] = None
    error: Optional[str] = None
    tokens_used: int = 0
    cost_usd: float = 0.0
    duration_ms: int = 0


class RateLimiter:
    """Thread-safe rate limiter for API calls."""
    
    def __init__(self, max_requests_per_minute: int = 60):
        self.max_requests = max_requests_per_minute
        self.requests = []
        self.lock = threading.Lock()
    
    def can_make_request(self) -> bool:
        """Check if a request can be made without exceeding rate limit."""
        with self.lock:
            now = time.time()
            # Remove requests older than 1 minute
            self.requests = [req_time for req_time in self.requests if now - req_time < 60]
            return len(self.requests) < self.max_requests
    
    def record_request(self):
        """Record a request timestamp."""
        with self.lock:
            self.requests.append(time.time())
    
    def wait_time(self) -> float:
        """Calculate how long to wait before next request."""
        with self.lock:
            now = time.time()
            # Prune entries older than 60 seconds
            self.requests = [req for req in self.requests if now - req < 60]
            if len(self.requests) < self.max_requests:
                return 0.0
            # Wait until the oldest request exits the window
            oldest_request = min(self.requests) if self.requests else None
            if oldest_request is None:
                return 0.0
            return max(0.0, 60 - (now - oldest_request))


class OpenAIClient:
    """
    OpenAI API client with retry logic, rate limiting, and budget control.
    """
    
    def __init__(self):
        if OpenAI is None:
            raise ImportError("OpenAI package not available. Install with: pip install openai")
        
        self.api_key = os.getenv("OPENAI_API_KEY")
        if not self.api_key:
            raise ValueError("OPENAI_API_KEY environment variable is required")
        
        self.client = OpenAI(api_key=self.api_key)
        
        # Configuration from environment
        self.step1_model = os.getenv("OPENAI_MODEL_STEP1", "gpt-5-mini")
        self.step3_model = os.getenv("OPENAI_MODEL_STEP3", "gpt-5-mini") 
        self.max_budget_usd = float(os.getenv("MAX_BUDGET_USD", "50.0"))
        self.concurrent_requests = int(os.getenv("CONCURRENT_REQUESTS", "3"))
        
        # Rate limiting
        self.rate_limiter = RateLimiter(max_requests_per_minute=50)  # Conservative limit
        
        # Concurrency control
        self.semaphore = threading.Semaphore(self.concurrent_requests)
        
        # Initialize components
        self.prompt_loader = PromptLoader()
        self.budget_tracker = BudgetTracker(max_budget_usd=self.max_budget_usd)
    
    def estimate_cost(self, model: str, input_tokens: int, output_tokens: int = 100) -> float:
        """Estimate cost for a request."""
        return self.budget_tracker.estimate_cost(model, input_tokens, output_tokens)
    
    def check_budget(self, estimated_cost: float) -> bool:
        """Check if request is within budget limits."""
        return self.budget_tracker.can_afford(estimated_cost)
    
    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10),
        retry=retry_if_exception_type(OPENAI_EXC)
    )
    def _make_api_call(self, messages: List[Dict[str, str]], model: str, 
                      temperature: Optional[float] = None) -> Dict[str, Any]:
        """Make the actual OpenAI API call with retry logic."""
        start_time = time.time()
        
        try:
            # Try Responses API first if enabled; fallback to Chat Completions
            use_responses = os.getenv("USE_RESPONSES_API", "0").lower() in {"1", "true", "yes"}
            if use_responses:
                try:
                    input_text = "\n\n".join(f"{m['role'].upper()}: {m['content']}" for m in messages)
                    response = self.client.responses.create(
                        model=model,
                        input=input_text,
                        max_completion_tokens=2000,
                        response_format={"type": "json_object"},
                    )
                    duration_ms = int((time.time() - start_time) * 1000)
                    return {"success": True, "response": response, "duration_ms": duration_ms}
                except Exception as e:
                    logger.warning(f"Responses API failed, falling back to chat.completions: {e}")

            # Prepare API call parameters
            api_params = {
                "model": model,
                "messages": messages,
            }
            
            # Use appropriate token limit parameter based on model
            if model == "gpt-5-mini":
                api_params["max_completion_tokens"] = 2000
            else:
                api_params["max_tokens"] = 2000
            
            # Only add temperature if specified and model supports it
            if temperature is not None and model != "gpt-5-mini":
                api_params["temperature"] = temperature
            
            # Add JSON format enforcement for supported models (best effort)
            try:
                api_params["response_format"] = {"type": "json_object"}
            except Exception:
                pass
            
            response = self.client.chat.completions.create(**api_params)
            
            duration_ms = int((time.time() - start_time) * 1000)
            
            return {
                "success": True,
                "response": response,
                "duration_ms": duration_ms
            }
            
        except openai.BadRequestError as bre:
            # Retry once without response_format if server rejects it
            if "response_format" in str(bre).lower():
                try:
                    # Prepare fallback parameters without response_format
                    fallback_params = {
                        "model": model,
                        "messages": messages,
                    }
                    
                    # Use appropriate token limit parameter
                    if model == "gpt-5-mini":
                        fallback_params["max_completion_tokens"] = 2000
                    else:
                        fallback_params["max_tokens"] = 2000
                    
                    # Add temperature if supported
                    if temperature is not None and model != "gpt-5-mini":
                        fallback_params["temperature"] = temperature
                    
                    response = self.client.chat.completions.create(**fallback_params)
                    duration_ms = int((time.time() - start_time) * 1000)
                    return {"success": True, "response": response, "duration_ms": duration_ms}
                except Exception as e2:
                    duration_ms = int((time.time() - start_time) * 1000)
                    logger.error(f"OpenAI API call failed (fallback): {e2}")
                    return {"success": False, "error": str(e2), "duration_ms": duration_ms}
            duration_ms = int((time.time() - start_time) * 1000)
            logger.error(f"OpenAI API bad request: {bre}")
            return {"success": False, "error": str(bre), "duration_ms": duration_ms}
        except Exception as e:
            duration_ms = int((time.time() - start_time) * 1000)
            logger.error(f"OpenAI API call failed: {str(e)}")
            return {
                "success": False,
                "error": str(e),
                "duration_ms": duration_ms
            }
    
    def call_step1_filter(self, articles: List[Dict], context: Dict) -> APICallResult:
        """
        Call OpenAI API for Step 1 title filtering.
        
        Args:
            articles: List of article dicts with title, url, etc.
            context: Context dict with run_id, threshold, etc.
            
        Returns:
            APICallResult with parsed response or error
        """
        # Prepare batch of titles for processing
        titles_batch = [{"id": art.get("id"), "title": art.get("title", "")} 
                       for art in articles]
        
        # Estimate cost
        estimated_tokens = sum(len(t["title"].split()) * 1.3 for t in titles_batch) + 200
        estimated_cost = self.estimate_cost(self.step1_model, int(estimated_tokens))
        
        # Budget check
        if not self.check_budget(estimated_cost):
            budget_status = self.budget_tracker.get_status()
            return APICallResult(
                success=False,
                error=f"Budget exceeded. Current: ${budget_status['total_cost_usd']:.4f}, Estimated: ${estimated_cost:.4f}, Max: ${budget_status['max_budget_usd']}"
            )
        
        # Generate prompt using external template
        prompt_context = {
            "run_id": context.get("run_id", "unknown"),
            "relevance_threshold": context.get("threshold", 7),
            "processing_mode": context.get("processing_mode", "balanced"),
        }
        
        system_prompt = self.prompt_loader.render_step1_prompt(prompt_context)
        
        # Prepare user message with articles
        titles_text = "\n".join([f"ID {t['id']}: {t['title']}" for t in titles_batch])
        user_message = (
            f"Analyze these {len(titles_batch)} crypto news titles and return a JSON object with a 'results' array.\n\n"
            f"{titles_text}"
        )
        
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_message}
        ]
        
        # Acquire semaphore for concurrency control
        with self.semaphore:
            # Check if we should throttle due to budget usage
            if self.budget_tracker.should_throttle_concurrency():
                logger.info("Budget soft cap reached, throttling request")
                time.sleep(0.5)  # Brief throttle delay
            
            # Rate limiting check and record
            wait_time = self.rate_limiter.wait_time()
            if wait_time > 0:
                logger.info(f"Rate limit reached, waiting {wait_time:.1f}s")
                time.sleep(wait_time)
            
            self.rate_limiter.record_request()
            
            # Make API call
            api_response = self._make_api_call(messages, self.step1_model)
        
        if not api_response["success"]:
            return APICallResult(
                success=False,
                error=api_response["error"],
                duration_ms=api_response["duration_ms"]
            )
        
        response = api_response["response"]
        
        # Record usage in budget tracker (supports Responses API and Chat Completions)
        usage = getattr(response, "usage", None)
        prompt_tokens = getattr(usage, "prompt_tokens", getattr(usage, "input_tokens", 0)) if usage else 0
        completion_tokens = getattr(usage, "completion_tokens", getattr(usage, "output_tokens", 0)) if usage else 0
        total_tokens = getattr(usage, "total_tokens", prompt_tokens + completion_tokens) if usage else (prompt_tokens + completion_tokens)
        actual_cost = self.estimate_cost(self.step1_model, prompt_tokens, completion_tokens)
        
        self.budget_tracker.record_usage(
            run_id=context.get("run_id", "unknown"),
            step="step1",
            model=self.step1_model,
            tokens_input=prompt_tokens,
            tokens_output=completion_tokens,
            cost_usd=actual_cost,
            duration_ms=api_response["duration_ms"]
        )
        
        try:
            # Parse JSON response
            # Extract content text (Chat or Responses API)
            try:
                content = response.choices[0].message.content
            except Exception:
                content = getattr(response, "output_text", None)
                if content is None:
                    try:
                        content = response.output[0].content[0].text
                    except Exception:
                        content = str(response)
            parsed_any = json.loads(content)
            # Normalize to {"results": [...]} shape
            if isinstance(parsed_any, list):
                parsed_response = {"results": parsed_any}
            elif isinstance(parsed_any, dict) and "results" in parsed_any:
                parsed_response = parsed_any
            else:
                parsed_response = {"results": []}
            
            logger.info(f"Step1 API call successful. Tokens: {total_tokens}, Cost: ${actual_cost:.4f}")
            
            return APICallResult(
                success=True,
                response=parsed_response,
                tokens_used=total_tokens,
                cost_usd=actual_cost,
                duration_ms=api_response["duration_ms"]
            )
            
        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse API response as JSON: {str(e)}")
            return APICallResult(
                success=False,
                error=f"JSON parsing failed: {str(e)}",
                tokens_used=total_tokens,
                cost_usd=actual_cost,
                duration_ms=api_response["duration_ms"]
            )
    
    def get_budget_status(self) -> Dict[str, Any]:
        """Get current budget and usage statistics."""
        budget_status = self.budget_tracker.get_status()
        budget_status["rate_limit_status"] = {
            "can_make_request": self.rate_limiter.can_make_request(),
            "wait_time_seconds": self.rate_limiter.wait_time()
        }
        return budget_status
