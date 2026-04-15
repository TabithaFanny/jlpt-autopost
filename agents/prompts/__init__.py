"""
Prompts Package - Prompt templates for JLPT AutoPost agents

所有 prompt 都以 JSON 格式输入输出
"""

from pathlib import Path
import json

PROMPTS_DIR = Path(__file__).parent


def load_prompt(filename: str) -> str:
    """
    Load a prompt template from file

    Args:
        filename: Prompt filename (e.g., "query_agent.txt")

    Returns:
        Prompt content as string
    """
    path = PROMPTS_DIR / filename
    with open(path, "r", encoding="utf-8") as f:
        return f.read()


def load_prompt_json(filename: str) -> dict:
    """
    Load a prompt template and parse as JSON

    Args:
        filename: Prompt filename (e.g., "query_agent.txt")

    Returns:
        Parsed JSON dict
    """
    content = load_prompt(filename)
    # Find JSON block in the prompt
    import re
    json_match = re.search(r'```json\s*(.*?)\s*```', content, re.DOTALL)
    if json_match:
        return json.loads(json_match.group(1))
    return {}


# Query Agent Prompt
QUERY_AGENT_PROMPT = load_prompt("query_agent.txt")

# Flashcard Generator Prompt
FLASHCARD_GENERATOR_PROMPT = load_prompt("flashcard_generator.txt")

# Image Agent Prompt
IMAGE_AGENT_PROMPT = load_prompt("image_agent.txt")

# Copy Agent Prompt
COPY_AGENT_PROMPT = load_prompt("copy_agent.txt")

# Publish Agent Prompt
PUBLISH_AGENT_PROMPT = load_prompt("publish_agent.txt")

# Supervisor Prompt
SUPERVISOR_PROMPT = load_prompt("supervisor.txt")

# Review Prompt
REVIEW_PROMPT = load_prompt("review.txt")


# ============ Prompt Templates (JSON Schema) ============

# Query Agent Output Schema
QUERY_OUTPUT_SCHEMA = {
    "type": "object",
    "properties": {
        "status": {"type": "string", "enum": ["success", "error"]},
        "data": {
            "type": "object",
            "properties": {
                "words": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "id": {"type": "string"},
                            "word": {"type": "string"},
                            "kana": {"type": "string"},
                            "english": {"type": "string"},
                            "chinese": {"type": "string"},
                            "level": {"type": "string"},
                            "category": {"type": "string"}
                        },
                        "required": ["id", "word", "kana", "level"]
                    }
                }
            },
            "required": ["words"]
        },
        "meta": {"type": "object"}
    },
    "required": ["status", "data"]
}

# Flashcard Output Schema
FLASHCARD_OUTPUT_SCHEMA = {
    "type": "array",
    "items": {
        "type": "object",
        "properties": {
            "word_id": {"type": "string"},
            "word": {"type": "string"},
            "kana": {"type": "string"},
            "english": {"type": "string"},
            "chinese": {"type": "string"},
            "example_jp": {"type": "string"},
            "example_cn": {"type": "string"},
            "level": {"type": "string"},
            "memory_tip": {"type": "string"},
            "visual_prompt_en": {"type": "string", "maxLength": 10, "description": "不超过10个词的英文视觉描述"}
        },
        "required": ["word_id", "word", "kana", "english", "chinese", "example_jp", "example_cn", "level", "memory_tip", "visual_prompt_en"]
    }
}

# Copy Agent Output Schema
COPY_OUTPUT_SCHEMA = {
    "type": "object",
    "properties": {
        "status": {"type": "string", "enum": ["success", "error"]},
        "data": {
            "type": "object",
            "properties": {
                "title": {"type": "string", "maxLength": 20},
                "body": {"type": "string"},
                "hashtags": {"type": "array", "items": {"type": "string"}}
            },
            "required": ["title", "body", "hashtags"]
        }
    },
    "required": ["status", "data"]
}

# Review Output Schema
REVIEW_OUTPUT_SCHEMA = {
    "type": "object",
    "properties": {
        "status": {"type": "string", "enum": ["pass", "fail", "warning"]},
        "review": {
            "type": "object",
            "properties": {
                "passed": {"type": "boolean"},
                "reason": {"type": "string"},
                "details": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "criterion": {"type": "string"},
                            "passed": {"type": "boolean"},
                            "message": {"type": "string"}
                        }
                    }
                },
                "retry_count": {"type": "integer"},
                "can_proceed": {"type": "boolean"}
            },
            "required": ["passed", "reason", "can_proceed"]
        }
    },
    "required": ["status", "review"]
}


__all__ = [
    # Functions
    "load_prompt",
    "load_prompt_json",
    # Prompts
    "QUERY_AGENT_PROMPT",
    "FLASHCARD_GENERATOR_PROMPT",
    "IMAGE_AGENT_PROMPT",
    "COPY_AGENT_PROMPT",
    "PUBLISH_AGENT_PROMPT",
    "SUPERVISOR_PROMPT",
    "REVIEW_PROMPT",
    # Schemas
    "QUERY_OUTPUT_SCHEMA",
    "FLASHCARD_OUTPUT_SCHEMA",
    "COPY_OUTPUT_SCHEMA",
    "REVIEW_OUTPUT_SCHEMA",
]
