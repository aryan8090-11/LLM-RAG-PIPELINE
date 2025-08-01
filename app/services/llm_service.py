"""LLM service for handling different language model providers."""

import asyncio
import time
from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional
import openai
import google.generativeai as genai
import anthropic
import httpx
from loguru import logger

from app.config import get_settings
from app.core.exceptions import LLMProviderError, ConfigurationError

settings = get_settings()


class BaseLLMProvider(ABC):
    """Base class for LLM providers."""
    
    def __init__(self, provider_name: str):
        self.provider_name = provider_name
    
    @abstractmethod
    async def generate_response(
        self,
        query: str,
        context_chunks: List[Dict[str, Any]],
        max_tokens: int = 1000,
        temperature: float = 0.7
    ) -> str:
        """Generate response using the LLM."""
        pass
    
    @abstractmethod
    async def health_check(self) -> bool:
        """Check if the provider is available."""
        pass
    
    def _build_prompt(self, query: str, context_chunks: List[Dict[str, Any]]) -> str:
        """Build prompt with context and query."""
        
        if not context_chunks:
            return f"""Please answer the following question:

Question: {query}

Note: No relevant context was found in the uploaded documents. Please provide a general response or indicate that you need more specific information."""
        
        # Build context from chunks
        context_parts = []
        for i, chunk in enumerate(context_chunks, 1):
            document_title = chunk.get('document_title', 'Unknown Document')
            content = chunk.get('content', chunk.get('chunk_content', ''))
            similarity_score = chunk.get('similarity_score', 0)
            
            context_parts.append(
                f"[Context {i}] (from '{document_title}', relevance: {similarity_score:.3f})\n{content}\n"
            )
        
        context_text = "\n".join(context_parts)
        
        prompt = f"""Based on the following context from uploaded documents, please answer the question. If the context doesn't contain enough information to answer the question, please say so and provide what information you can.

Context:
{context_text}

Question: {query}

Please provide a comprehensive answer based on the context above. If you reference specific information, please indicate which context section it came from."""
        
        return prompt


class OpenAIProvider(BaseLLMProvider):
    """OpenAI GPT provider."""
    
    def __init__(self):
        super().__init__("openai")
        
        if not settings.openai_api_key:
            raise ConfigurationError("OpenAI API key not configured", "openai_api_key")
        
        self.client = openai.AsyncOpenAI(api_key=settings.openai_api_key)
        self.model = settings.openai_model
    
    async def generate_response(
        self,
        query: str,
        context_chunks: List[Dict[str, Any]],
        max_tokens: int = 1000,
        temperature: float = 0.7
    ) -> str:
        """Generate response using OpenAI GPT."""
        
        try:
            prompt = self._build_prompt(query, context_chunks)
            
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {
                        "role": "system",
                        "content": "You are a helpful assistant that answers questions based on provided document context. Be accurate, concise, and cite your sources when possible."
                    },
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                max_tokens=max_tokens,
                temperature=temperature,
                timeout=30.0
            )
            
            return response.choices[0].message.content.strip()
            
        except openai.APIError as e:
            logger.error(f"OpenAI API error: {e}")
            raise LLMProviderError(f"OpenAI API error: {str(e)}", self.provider_name)
        except Exception as e:
            logger.error(f"OpenAI provider error: {e}")
            raise LLMProviderError(f"OpenAI provider error: {str(e)}", self.provider_name)
    
    async def health_check(self) -> bool:
        """Check OpenAI API availability."""
        try:
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=[{"role": "user", "content": "Hello"}],
                max_tokens=5,
                timeout=10.0
            )
            return bool(response.choices[0].message.content)
        except Exception as e:
            logger.warning(f"OpenAI health check failed: {e}")
            return False


class GeminiProvider(BaseLLMProvider):
    """Google Gemini provider."""
    
    def __init__(self):
        super().__init__("gemini")
        
        if not settings.gemini_api_key:
            raise ConfigurationError("Gemini API key not configured", "gemini_api_key")
        
        genai.configure(api_key=settings.gemini_api_key)
        self.model = genai.GenerativeModel(settings.gemini_model)
    
    async def generate_response(
        self,
        query: str,
        context_chunks: List[Dict[str, Any]],
        max_tokens: int = 1000,
        temperature: float = 0.7
    ) -> str:
        """Generate response using Google Gemini."""
        
        try:
            prompt = self._build_prompt(query, context_chunks)
            
            # Configure generation parameters
            generation_config = genai.types.GenerationConfig(
                max_output_tokens=max_tokens,
                temperature=temperature,
            )
            
            # Generate response
            response = await asyncio.to_thread(
                self.model.generate_content,
                prompt,
                generation_config=generation_config
            )
            
            return response.text.strip()
            
        except Exception as e:
            logger.error(f"Gemini provider error: {e}")
            raise LLMProviderError(f"Gemini provider error: {str(e)}", self.provider_name)
    
    async def health_check(self) -> bool:
        """Check Gemini API availability."""
        try:
            response = await asyncio.to_thread(
                self.model.generate_content,
                "Hello",
                generation_config=genai.types.GenerationConfig(max_output_tokens=5)
            )
            return bool(response.text)
        except Exception as e:
            logger.warning(f"Gemini health check failed: {e}")
            return False


class AnthropicProvider(BaseLLMProvider):
    """Anthropic Claude provider."""
    
    def __init__(self):
        super().__init__("anthropic")
        
        if not settings.anthropic_api_key:
            raise ConfigurationError("Anthropic API key not configured", "anthropic_api_key")
        
        self.client = anthropic.AsyncAnthropic(api_key=settings.anthropic_api_key)
        self.model = settings.anthropic_model
    
    async def generate_response(
        self,
        query: str,
        context_chunks: List[Dict[str, Any]],
        max_tokens: int = 1000,
        temperature: float = 0.7
    ) -> str:
        """Generate response using Anthropic Claude."""
        
        try:
            prompt = self._build_prompt(query, context_chunks)
            
            response = await self.client.messages.create(
                model=self.model,
                max_tokens=max_tokens,
                temperature=temperature,
                messages=[
                    {
                        "role": "user",
                        "content": prompt
                    }
                ]
            )
            
            return response.content[0].text.strip()
            
        except anthropic.APIError as e:
            logger.error(f"Anthropic API error: {e}")
            raise LLMProviderError(f"Anthropic API error: {str(e)}", self.provider_name)
        except Exception as e:
            logger.error(f"Anthropic provider error: {e}")
            raise LLMProviderError(f"Anthropic provider error: {str(e)}", self.provider_name)
    
    async def health_check(self) -> bool:
        """Check Anthropic API availability."""
        try:
            response = await self.client.messages.create(
                model=self.model,
                max_tokens=5,
                messages=[{"role": "user", "content": "Hello"}]
            )
            return bool(response.content[0].text)
        except Exception as e:
            logger.warning(f"Anthropic health check failed: {e}")
            return False


class CustomLLMProvider(BaseLLMProvider):
    """Custom LLM provider for REST APIs."""
    
    def __init__(self):
        super().__init__("custom")
        
        if not settings.custom_llm_url:
            raise ConfigurationError("Custom LLM URL not configured", "custom_llm_url")
        
        self.api_url = settings.custom_llm_url
        self.api_key = settings.custom_llm_key
        self.model = settings.custom_llm_model
    
    async def generate_response(
        self,
        query: str,
        context_chunks: List[Dict[str, Any]],
        max_tokens: int = 1000,
        temperature: float = 0.7
    ) -> str:
        """Generate response using custom LLM API."""
        
        try:
            prompt = self._build_prompt(query, context_chunks)
            
            headers = {"Content-Type": "application/json"}
            if self.api_key:
                headers["Authorization"] = f"Bearer {self.api_key}"
            
            payload = {
                "model": self.model,
                "messages": [
                    {
                        "role": "system",
                        "content": "You are a helpful assistant that answers questions based on provided document context."
                    },
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                "max_tokens": max_tokens,
                "temperature": temperature
            }
            
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.post(
                    self.api_url,
                    headers=headers,
                    json=payload
                )
                response.raise_for_status()
                
                result = response.json()
                return result["choices"][0]["message"]["content"].strip()
            
        except httpx.HTTPError as e:
            logger.error(f"Custom LLM HTTP error: {e}")
            raise LLMProviderError(f"Custom LLM HTTP error: {str(e)}", self.provider_name)
        except Exception as e:
            logger.error(f"Custom LLM provider error: {e}")
            raise LLMProviderError(f"Custom LLM provider error: {str(e)}", self.provider_name)
    
    async def health_check(self) -> bool:
        """Check custom LLM API availability."""
        try:
            headers = {"Content-Type": "application/json"}
            if self.api_key:
                headers["Authorization"] = f"Bearer {self.api_key}"
            
            payload = {
                "model": self.model,
                "messages": [{"role": "user", "content": "Hello"}],
                "max_tokens": 5
            }
            
            async with httpx.AsyncClient(timeout=10.0) as client:
                response = await client.post(
                    self.api_url,
                    headers=headers,
                    json=payload
                )
                response.raise_for_status()
                result = response.json()
                return bool(result.get("choices", [{}])[0].get("message", {}).get("content"))
        except Exception as e:
            logger.warning(f"Custom LLM health check failed: {e}")
            return False


class LLMService:
    """Service for managing multiple LLM providers."""
    
    def __init__(self):
        self.providers = {}
        self._initialize_providers()
    
    def _initialize_providers(self):
        """Initialize available LLM providers."""
        
        # OpenAI
        if settings.openai_api_key:
            try:
                self.providers["openai"] = OpenAIProvider()
                logger.info("OpenAI provider initialized")
            except Exception as e:
                logger.warning(f"Failed to initialize OpenAI provider: {e}")
        
        # Gemini
        if settings.gemini_api_key:
            try:
                self.providers["gemini"] = GeminiProvider()
                logger.info("Gemini provider initialized")
            except Exception as e:
                logger.warning(f"Failed to initialize Gemini provider: {e}")
        
        # Anthropic
        if settings.anthropic_api_key:
            try:
                self.providers["anthropic"] = AnthropicProvider()
                logger.info("Anthropic provider initialized")
            except Exception as e:
                logger.warning(f"Failed to initialize Anthropic provider: {e}")
        
        # Custom LLM
        if settings.custom_llm_url:
            try:
                self.providers["custom"] = CustomLLMProvider()
                logger.info("Custom LLM provider initialized")
            except Exception as e:
                logger.warning(f"Failed to initialize Custom LLM provider: {e}")
        
        if not self.providers:
            logger.warning("No LLM providers configured!")
    
    async def generate_response(
        self,
        query: str,
        context_chunks: List[Dict[str, Any]],
        provider: Optional[str] = None,
        max_tokens: int = 1000,
        temperature: float = 0.7
    ) -> Dict[str, Any]:
        """Generate response using specified or default provider."""
        
        # Use default provider if none specified
        if not provider:
            provider = settings.default_llm_provider
        
        # Check if provider is available
        if provider not in self.providers:
            available_providers = list(self.providers.keys())
            if not available_providers:
                raise LLMProviderError("No LLM providers available", "none")
            
            # Use first available provider
            provider = available_providers[0]
            logger.warning(f"Requested provider not available, using {provider}")
        
        start_time = time.time()
        
        try:
            llm_provider = self.providers[provider]
            response = await llm_provider.generate_response(
                query=query,
                context_chunks=context_chunks,
                max_tokens=max_tokens,
                temperature=temperature
            )
            
            llm_time = time.time() - start_time
            
            return {
                "response": response,
                "provider": provider,
                "model": getattr(llm_provider, 'model', 'unknown'),
                "llm_time": llm_time,
                "context_chunks_count": len(context_chunks)
            }
            
        except Exception as e:
            logger.error(f"Error generating response with {provider}: {e}")
            raise
    
    async def health_check(self, provider: Optional[str] = None) -> Dict[str, bool]:
        """Check health of providers."""
        
        if provider:
            if provider in self.providers:
                is_healthy = await self.providers[provider].health_check()
                return {provider: is_healthy}
            else:
                return {provider: False}
        
        # Check all providers
        health_status = {}
        for provider_name, provider_instance in self.providers.items():
            try:
                health_status[provider_name] = await provider_instance.health_check()
            except Exception as e:
                logger.error(f"Health check failed for {provider_name}: {e}")
                health_status[provider_name] = False
        
        return health_status
    
    def get_available_providers(self) -> List[str]:
        """Get list of available providers."""
        return list(self.providers.keys())
    
    def get_provider_info(self) -> Dict[str, Dict[str, Any]]:
        """Get information about all providers."""
        info = {}
        for provider_name, provider_instance in self.providers.items():
            info[provider_name] = {
                "name": provider_name,
                "model": getattr(provider_instance, 'model', 'unknown'),
                "available": True
            }
        return info


# Global instance
llm_service = LLMService()