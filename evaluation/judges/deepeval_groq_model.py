
"""
Module: deepeval_groq_model.py
Purpose: Connect Groq to DeepEval as the LLM judge for evaluation.

Metadata:
    Integration: DeepEval + LangChain ChatGroq
    Model: openai/gpt-oss-20b
    Required environment variable: GROQ_API_KEY

Methods:
    __init__(): Initialize the Groq model and validate API key.
    load_model(): Return the initialized ChatGroq model.
    generate(): Generate synchronous responses with optional structured output.
    a_generate(): Generate asynchronous responses with optional structured output.
    get_model_name(): Return the configured model identifier.

Execution:
    DeepEval prompt -> ChatGroq -> Groq response -> DeepEval metric.

Note:
    Metrics, thresholds and test cases are configured by evaluation modules.
"""

import os
from typing import Optional, Type

from deepeval.models import DeepEvalBaseLLM
from langchain_groq import ChatGroq
from pydantic import BaseModel


class DeepEvalGroqModel(DeepEvalBaseLLM):
    """Adapt LangChain ChatGroq to DeepEval's custom LLM interface."""

    def __init__(self, model_name: str = "openai/gpt-oss-20b", temperature: float = 0) -> None:
        """Initialize Groq using the configured API key."""

        # 1. Read and validate the API key.
        api_key = os.getenv("GROQ_API_KEY")
        if not api_key:
            raise ValueError("GROQ_API_KEY is not configured. Set it in your environment or .env file.")

        # 2. Store model configuration.
        self.model_name = model_name

        # 3. Initialize ChatGroq.
        self.model = ChatGroq(model=model_name, temperature=temperature, api_key=api_key)

    def load_model(self) -> ChatGroq:
        """Return the initialized LangChain model."""
        return self.model

    def generate(self, prompt: str, schema: Optional[Type[BaseModel]] = None):
        """Generate a synchronous response with optional structured output."""

        # 1. Get the initialized Groq model.
        llm = self.load_model()

        # 2. Generate structured output when a Pydantic schema is provided.
        if schema is not None and isinstance(schema, type) and issubclass(schema, BaseModel):
            structured_llm = llm.with_structured_output(schema, method="json_mode")
            return structured_llm.invoke(prompt)

        # 3. Generate an ordinary text response.
        response = llm.invoke(prompt)
        return response.content

    async def a_generate(self, prompt: str, schema: Optional[Type[BaseModel]] = None):
        """Generate an asynchronous response with optional structured output."""

        # 1. Get the initialized Groq model.
        llm = self.load_model()

        # 2. Generate structured output when a Pydantic schema is provided.
        if schema is not None and isinstance(schema, type) and issubclass(schema, BaseModel):
            structured_llm = llm.with_structured_output(schema, method="json_mode")
            return await structured_llm.ainvoke(prompt)

        # 3. Generate an ordinary asynchronous response.
        response = await llm.ainvoke(prompt)
        return response.content

    def get_model_name(self) -> str:
        """Return the configured Groq model identifier."""
        return self.model_name


# WORKFLOW
# 1. Read GROQ_API_KEY and initialize ChatGroq.
# 2. DeepEval calls generate() or a_generate() with an evaluation prompt.
# 3. Send the prompt to Groq, using structured output when a schema is supplied.
# 4. Return the generated response to DeepEval.
# 5. DeepEval uses the response to calculate evaluation metrics.

# FLOWCHART
#
#       START
#         |
#         v
#   Read GROQ_API_KEY
#         |
#         v
#   Initialize ChatGroq
#         |
#         v
#   Receive DeepEval prompt
#         |
#         v
#   Generate response
#    (sync / async)
#         |
#         v
#   Return response
#         |
#         v
#   DeepEval evaluates
#         |
#         v
#        END
