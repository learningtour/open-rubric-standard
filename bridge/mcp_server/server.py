#!/usr/bin/env python3
"""
ORS MCP Server — Model Context Protocol server for rubric evaluation.

Exposes ORS rubric operations as MCP tools that can be used by AI agents
(e.g., Claude Desktop, Claude Code) to validate, score, and evaluate
artifacts against ORS rubrics.

Usage:
    python -m bridge.mcp_server.server

Configure in Claude Desktop's config:
    {
      "mcpServers": {
        "ors": {
          "command": "python",
          "args": ["-m", "bridge.mcp_server.server"],
          "cwd": "/path/to/open-rubric-standard"
        }
      }
    }
"""

import json
import sys
import os
from pathlib import Path
from typing import Any


def read_message() -> dict | None:
    """Read a JSON-RPC message from stdin."""
    header = ""
    while True:
        line = sys.stdin.readline()
        if not line:
            return None
        header += line
        if line == "\r\n" or line == "\n":
            break

    content_length = 0
    for h in header.strip().split("\n"):
        if h.lower().startswith("content-length:"):
            content_length = int(h.split(":")[1].strip())

    if content_length == 0:
        return None

    body = sys.stdin.read(content_length)
    return json.loads(body)


def send_message(msg: dict) -> None:
    """Send a JSON-RPC message to stdout."""
    body = json.dumps(msg)
    header = f"Content-Length: {len(body)}\r\n\r\n"
    sys.stdout.write(header + body)
    sys.stdout.flush()


def send_result(id: Any, result: Any) -> None:
    """Send a JSON-RPC result."""
    send_message({"jsonrpc": "2.0", "id": id, "result": result})


def send_error(id: Any, code: int, message: str) -> None:
    """Send a JSON-RPC error."""
    send_message({
        "jsonrpc": "2.0",
        "id": id,
        "error": {"code": code, "message": message},
    })


# Tool definitions
TOOLS = [
    {
        "name": "ors_validate_rubric",
        "description": "Validate an ORS rubric JSON against the schema. Returns validation result with any errors.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "rubric_json": {
                    "type": "string",
                    "description": "The rubric JSON as a string",
                },
                "file_path": {
                    "type": "string",
                    "description": "Path to a .ors.json rubric file (alternative to rubric_json)",
                },
            },
        },
    },
    {
        "name": "ors_score_evaluation",
        "description": "Calculate scores from an evaluation record against a rubric. Returns total score, per-criterion breakdown, and pass/fail status.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "rubric_path": {
                    "type": "string",
                    "description": "Path to the .ors.json rubric file",
                },
                "evaluation_json": {
                    "type": "string",
                    "description": "The evaluation JSON as a string",
                },
                "evaluation_path": {
                    "type": "string",
                    "description": "Path to evaluation JSON file (alternative to evaluation_json)",
                },
            },
            "required": ["rubric_path"],
        },
    },
    {
        "name": "ors_generate_judge_prompt",
        "description": "Generate an LLM evaluation prompt from an ORS rubric. Use this prompt to evaluate an artifact against the rubric criteria.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "rubric_path": {
                    "type": "string",
                    "description": "Path to the .ors.json rubric file",
                },
                "artifact_description": {
                    "type": "string",
                    "description": "Description of the artifact to evaluate",
                },
            },
            "required": ["rubric_path"],
        },
    },
    {
        "name": "ors_compare_evaluations",
        "description": "Compare two evaluations and detect convergence. Shows improvement/regression per criterion and whether the SRAP cycle should continue.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "eval1_path": {
                    "type": "string",
                    "description": "Path to the first (earlier) evaluation JSON",
                },
                "eval2_path": {
                    "type": "string",
                    "description": "Path to the second (later) evaluation JSON",
                },
            },
            "required": ["eval1_path", "eval2_path"],
        },
    },
    {
        "name": "ors_generate_feedback",
        "description": "Generate structured improvement feedback from an evaluation. Returns strengths, improvements, priorities, and actionable instructions.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "rubric_path": {
                    "type": "string",
                    "description": "Path to the .ors.json rubric file",
                },
                "evaluation_path": {
                    "type": "string",
                    "description": "Path to evaluation JSON file",
                },
            },
            "required": ["rubric_path", "evaluation_path"],
        },
    },
    {
        "name": "ors_list_rubrics",
        "description": "List available ORS rubric files in a directory.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "directory": {
                    "type": "string",
                    "description": "Directory to search for .ors.json files (default: current directory)",
                },
            },
        },
    },
]


def handle_validate_rubric(args: dict) -> dict:
    """Handle ors_validate_rubric tool call."""
    import subprocess

    if "file_path" in args and args["file_path"]:
        file_path = args["file_path"]
    elif "rubric_json" in args and args["rubric_json"]:
        # Write to temp file
        import tempfile
        with tempfile.NamedTemporaryFile(mode="w", suffix=".ors.json", delete=False) as f:
            f.write(args["rubric_json"])
            file_path = f.name
    else:
        return {"valid": False, "error": "Provide either rubric_json or file_path"}

    try:
        result = subprocess.run(
            ["node", "dist/cli/index.js", "validate", file_path],
            capture_output=True, text=True, cwd=str(Path(__file__).parent.parent.parent),
        )
        return {
            "valid": result.returncode == 0,
            "output": result.stdout.strip(),
            "errors": result.stderr.strip() if result.returncode != 0 else None,
        }
    except Exception as e:
        return {"valid": False, "error": str(e)}


def handle_score_evaluation(args: dict) -> dict:
    """Handle ors_score_evaluation tool call."""
    import subprocess

    rubric_path = args["rubric_path"]
    eval_path = args.get("evaluation_path")

    if not eval_path and "evaluation_json" in args:
        import tempfile
        with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as f:
            f.write(args["evaluation_json"])
            eval_path = f.name

    if not eval_path:
        return {"error": "Provide either evaluation_json or evaluation_path"}

    try:
        result = subprocess.run(
            ["node", "dist/cli/index.js", "score", rubric_path, eval_path],
            capture_output=True, text=True, cwd=str(Path(__file__).parent.parent.parent),
        )
        return {"output": result.stdout.strip(), "success": result.returncode == 0}
    except Exception as e:
        return {"error": str(e)}


def handle_generate_judge_prompt(args: dict) -> dict:
    """Handle ors_generate_judge_prompt tool call."""
    try:
        sys.path.insert(0, str(Path(__file__).parent.parent.parent))
        from bridge.prompt_gen import generate_judge_prompt

        rubric_path = args["rubric_path"]
        with open(rubric_path) as f:
            rubric = json.load(f)

        artifact_desc = args.get("artifact_description", "")
        prompt = generate_judge_prompt(rubric, artifact_desc)
        return {"prompt": prompt}
    except Exception as e:
        return {"error": str(e)}


def handle_compare_evaluations(args: dict) -> dict:
    """Handle ors_compare_evaluations tool call."""
    import subprocess

    try:
        result = subprocess.run(
            ["node", "dist/cli/index.js", "compare", args["eval1_path"], args["eval2_path"]],
            capture_output=True, text=True, cwd=str(Path(__file__).parent.parent.parent),
        )
        return {"output": result.stdout.strip(), "success": result.returncode == 0}
    except Exception as e:
        return {"error": str(e)}


def handle_generate_feedback(args: dict) -> dict:
    """Handle ors_generate_feedback tool call."""
    try:
        sys.path.insert(0, str(Path(__file__).parent.parent.parent))
        from bridge.feedback import generate_feedback

        with open(args["rubric_path"]) as f:
            rubric = json.load(f)
        with open(args["evaluation_path"]) as f:
            evaluation = json.load(f)

        feedback = generate_feedback(rubric, evaluation)
        return {"feedback": feedback}
    except Exception as e:
        return {"error": str(e)}


def handle_list_rubrics(args: dict) -> dict:
    """Handle ors_list_rubrics tool call."""
    directory = args.get("directory", ".")
    rubrics = []

    for p in Path(directory).rglob("*.ors.json"):
        try:
            with open(p) as f:
                data = json.load(f)
            rubric = data.get("rubric", {})
            rubrics.append({
                "path": str(p),
                "id": rubric.get("id", "unknown"),
                "name": rubric.get("name", "Untitled"),
                "domain": rubric.get("domain", ""),
                "subject_type": rubric.get("subject_type", "any"),
            })
        except (json.JSONDecodeError, KeyError):
            continue

    return {"rubrics": rubrics, "count": len(rubrics)}


TOOL_HANDLERS = {
    "ors_validate_rubric": handle_validate_rubric,
    "ors_score_evaluation": handle_score_evaluation,
    "ors_generate_judge_prompt": handle_generate_judge_prompt,
    "ors_compare_evaluations": handle_compare_evaluations,
    "ors_generate_feedback": handle_generate_feedback,
    "ors_list_rubrics": handle_list_rubrics,
}


def handle_request(msg: dict) -> None:
    """Handle incoming JSON-RPC request."""
    method = msg.get("method", "")
    id = msg.get("id")
    params = msg.get("params", {})

    if method == "initialize":
        send_result(id, {
            "protocolVersion": "2024-11-05",
            "capabilities": {"tools": {}},
            "serverInfo": {
                "name": "ors-mcp-server",
                "version": "1.0.0",
            },
        })
    elif method == "notifications/initialized":
        pass  # No response needed for notifications
    elif method == "tools/list":
        send_result(id, {"tools": TOOLS})
    elif method == "tools/call":
        tool_name = params.get("name", "")
        tool_args = params.get("arguments", {})
        handler = TOOL_HANDLERS.get(tool_name)

        if handler:
            try:
                result = handler(tool_args)
                send_result(id, {
                    "content": [{"type": "text", "text": json.dumps(result, indent=2)}],
                })
            except Exception as e:
                send_result(id, {
                    "content": [{"type": "text", "text": f"Error: {e}"}],
                    "isError": True,
                })
        else:
            send_error(id, -32601, f"Unknown tool: {tool_name}")
    else:
        if id is not None:
            send_error(id, -32601, f"Method not found: {method}")


def main() -> None:
    """Run the MCP server (stdio transport)."""
    sys.stderr.write("ORS MCP Server starting...\n")

    while True:
        msg = read_message()
        if msg is None:
            break
        handle_request(msg)


if __name__ == "__main__":
    main()
