import time
from dataclasses import dataclass
from typing import Optional, Dict, Any
import openai
from openai import OpenAI


@dataclass
class TokenUsage:
    prompt_tokens: int
    completion_tokens: int
    total_tokens: int
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'prompt_tokens': self.prompt_tokens,
            'completion_tokens': self.completion_tokens,
            'total_tokens': self.total_tokens
        }


@dataclass
class CleaningResult:
    success: bool
    cleaned_content: Optional[str] = None
    token_usage: Optional[TokenUsage] = None
    processing_time: float = 0.0
    error_message: Optional[str] = None
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'success': self.success,
            'cleaned_content': self.cleaned_content,
            'token_usage': self.token_usage.to_dict() if self.token_usage else None,
            'processing_time': self.processing_time,
            'error_message': self.error_message
        }


class LLMClient:
    def __init__(self, api_key: str, model: str, temperature: float, 
                 max_completion_tokens: int, base_url: Optional[str] = None, timeout: int = 120):
        self.client = OpenAI(
            api_key=api_key,
            base_url=base_url,
            timeout=timeout
        )
        self.model = model
        self.temperature = temperature
        self.max_completion_tokens = max_completion_tokens
        
        # Statistics
        self.total_tokens_used = 0
        self.total_requests = 0
        self.successful_requests = 0
        self.failed_requests = 0
    
    def clean_content(self, content: str, system_prompt: str) -> CleaningResult:
        """Clean markdown content using LLM API"""
        start_time = time.time()
        
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": content}
                ],
                temperature=self.temperature,
                max_completion_tokens=self.max_completion_tokens
            )
            
            processing_time = time.time() - start_time
            
            # Extract usage information
            usage = response.usage
            token_usage = TokenUsage(
                prompt_tokens=usage.prompt_tokens,
                completion_tokens=usage.completion_tokens,
                total_tokens=usage.total_tokens
            )
            
            # Update statistics
            self.total_tokens_used += token_usage.total_tokens
            self.total_requests += 1
            self.successful_requests += 1
            
            # Extract cleaned content
            cleaned_content = response.choices[0].message.content
            
            return CleaningResult(
                success=True,
                cleaned_content=cleaned_content,
                token_usage=token_usage,
                processing_time=processing_time
            )
            
        except openai.RateLimitError as e:
            self.total_requests += 1
            self.failed_requests += 1
            processing_time = time.time() - start_time
            return CleaningResult(
                success=False,
                processing_time=processing_time,
                error_message=f"Rate limit exceeded: {str(e)}"
            )
            
        except openai.APIError as e:
            self.total_requests += 1
            self.failed_requests += 1
            processing_time = time.time() - start_time
            return CleaningResult(
                success=False,
                processing_time=processing_time,
                error_message=f"OpenAI API error: {str(e)}"
            )
            
        except Exception as e:
            self.total_requests += 1
            self.failed_requests += 1
            processing_time = time.time() - start_time
            return CleaningResult(
                success=False,
                processing_time=processing_time,
                error_message=f"Unexpected error: {str(e)}"
            )
    
    def get_usage_stats(self) -> Dict[str, Any]:
        """Get client usage statistics"""
        return {
            'total_tokens_used': self.total_tokens_used,
            'total_requests': self.total_requests,
            'successful_requests': self.successful_requests,
            'failed_requests': self.failed_requests,
            'success_rate': (self.successful_requests / self.total_requests * 100) if self.total_requests > 0 else 0
        }
    
    def reset_stats(self):
        """Reset usage statistics"""
        self.total_tokens_used = 0
        self.total_requests = 0
        self.successful_requests = 0
        self.failed_requests = 0