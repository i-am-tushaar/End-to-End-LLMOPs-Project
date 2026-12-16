
r"""
Module: deepeval_groq_model.py

Description:
    Custom Groq LLM integration for DeepEval.
    Reuses a single ChatGroq instance and validates
    structured JSON responses using Pydantic.

Metadata:
    Provider: Groq
    Model: openai/gpt-oss-20b
    Framework: DeepEval + LangChain
    Output: Text or validated Pydantic object

Workflow:
    1. Read the Groq API key.
    2. Initialize ChatGroq once.
    3. Generate synchronous or asynchronous responses.
    4. Normalize response content.
    5. Extract a valid JSON object.
    6. Validate JSON using the supplied Pydantic schema.
"""

# ============================================================
# Step 1: IMPORT DEPENDENCIES
# ============================================================

import os
import json
from typing import Type, Optional, Any

from deepeval.models import DeepEvalBaseLLM
from langchain_groq import ChatGroq
from pydantic import BaseModel


# ============================================================
# Step 2: DEFINE CUSTOM GROQ MODEL
# ============================================================

class DeepEvalGroqModel(DeepEvalBaseLLM):

    def __init__(
        self,
        model_name: str = "openai/gpt-oss-20b",
        temperature: float = 0
    ):
        api_key = os.getenv("GROQ_API_KEY")

        if not api_key:
            raise ValueError("GROQ_API_KEY is not configured.")

        self.model_name = model_name
        self.temperature = temperature

        # Initialize ChatGroq only once.
        self.model = ChatGroq(
            model=model_name,
            temperature=temperature,
            api_key=api_key
        )

        super().__init__(model=model_name)

    # ========================================================
    # Step 3: LOAD MODEL
    # ========================================================

    def load_model(self):
        """Return the already initialized Groq model."""
        return self.model

    # ========================================================
    # Step 4: NORMALIZE RESPONSE CONTENT
    # ========================================================

    @staticmethod
    def _extract_text(content: Any) -> str:
        """Convert LangChain response content into plain text."""

        if isinstance(content, str):
            return content.strip()

        if isinstance(content, list):
            text_parts = []

            for block in content:
                if isinstance(block, str):
                    text_parts.append(block)

                elif isinstance(block, dict):
                    if isinstance(block.get("text"), str):
                        text_parts.append(block["text"])

            return "\n".join(text_parts).strip()

        raise ValueError(
            f"Unsupported Groq response content type: {type(content).__name__}"
        )

    # ========================================================
    # Step 5: EXTRACT AND VALIDATE JSON
    # ========================================================

    @staticmethod
    def _parse_structured_response(
        content: str,
        schema: Type[BaseModel]
    ) -> BaseModel:

        if not isinstance(content, str):
            raise ValueError("Expected text for structured JSON parsing.")

        content = content.strip()

        # Remove Markdown code fences.
        if content.startswith("```"):
            lines = content.splitlines()

            if lines and lines[-1].strip() == "```":
                lines = lines[:-1]

            if lines and lines[0].strip().startswith("```"):
                lines = lines[1:]

            content = "\n".join(lines).strip()

        # Find the first valid JSON object.
        decoder = json.JSONDecoder()
        data = None
        last_error = None

        for index, character in enumerate(content):
            if character != "{":
                continue

            try:
                data, _ = decoder.raw_decode(content[index:])
                break

            except json.JSONDecodeError as error:
                last_error = error


        if data is None:
            preview = content[:1000].replace("\n", " ")

            raise ValueError(
                f"No valid JSON object found in Groq response. "
                f"Schema: {schema.__name__}. "
                f"Response preview: {preview!r}"
            )


        # Validate using Pydantic v2 or v1.
        if hasattr(schema, "model_validate"):
            return schema.model_validate(data)

        return schema.parse_obj(data)

    # ========================================================
    # Step 6: SYNCHRONOUS GENERATION
    # ========================================================

    def generate(
        self,
        prompt: str,
        schema: Optional[Type[BaseModel]] = None
    ):

        response = self.load_model().invoke(prompt)
        content = self._extract_text(response.content)

        if schema is not None:
            if not isinstance(schema, type) or not issubclass(schema, BaseModel):
                raise TypeError("schema must be a Pydantic model class.")

            return self._parse_structured_response(content, schema)

        return content

    # ========================================================
    # Step 7: ASYNCHRONOUS GENERATION
    # ========================================================

    async def a_generate(
        self,
        prompt: str,
        schema: Optional[Type[BaseModel]] = None
    ):

        response = await self.load_model().ainvoke(prompt)
        content = self._extract_text(response.content)

        if schema is not None:
            if not isinstance(schema, type) or not issubclass(schema, BaseModel):
                raise TypeError("schema must be a Pydantic model class.")

            return self._parse_structured_response(content, schema)

        return content

    # ========================================================
    # Step 8: RETURN MODEL NAME
    # ========================================================

    def get_model_name(self) -> str:
        return self.model_name


# ============================================================
# WORKFLOW
# ============================================================

# DeepEval
#    |
#    v
# DeepEvalGroqModel
#    |
#    v
# Reused ChatGroq Instance
#    |
#    v
# Groq API
#    |
#    v
# Generated Response
#    |
#    v
# Normalize Response
#    |
#    v
# Extract JSON
#    |
#    v
# Pydantic Validation
#    |
#    v
# Validated Evaluation Result
