from typing import Annotated
from typing_extensions import TypedDict
from langgraph.graph import StateGraph, START, END
from langgraph.graph.message import add_messages
from bs4 import BeautifulSoup

import os
import asyncio
import subprocess
from crawl4ai import AsyncWebCrawler
from langchain.chat_models import init_chat_model

# --- CONFIG ---
os.environ["OPENAI_API_KEY"] = "***REMOVED***"  # Replace with your OpenAI key
llm = init_chat_model("openai:gpt-4.1-mini")


# --- LangGraph State Definition ---
class State(TypedDict):
    messages: Annotated[list, add_messages]
    url: str
    crawl_result: str
    user_instruction: str
    playwright_script: str
    execution_result: str


graph_builder = StateGraph(State)


# --- Step 1: Crawl the Website ---
async def crawl_website(url: str) -> str:
    async with AsyncWebCrawler() as crawler:
        result = await crawler.arun(url=url)
        return result.html


def crawl_node(state: State):
    print("🔍 Crawling:", state["url"])
    crawl_result = asyncio.run(crawl_website(state["url"]))
    return {"crawl_result": crawl_result}


# --- Step 2: Simulated User Instruction ---
def get_instruction(state: State):
    print("✏️ Getting user instruction...")
    return {
        "user_instruction": "Open page,Type username student into Username field,Type password Password123 into Password field,Push Submit button,Verify new page URL contains practicetestautomation.com/logged-in-successfully/,Verify new page contains expected text ('Congratulations' or 'successfully logged in'),Verify button Log out is displayed on the new page"
    }


# --- Step 3: Generate Playwright Script using LLM ---
import re

import re

import re

def generate_script(state: State):
    print("🤖 Generating Playwright script with LLM...")

    context = f"""
You are a senior Python developer and expert in Playwright automation.

A website was crawled:
{state['crawl_result']}

Now write a full working Playwright script to:
➡️ {state['user_instruction']}

⚠️ IMPORTANT RULES:
- If the instruction says "click submit button", assume the button has **visible text** 'Submit' and use:
    • `page.locator("button:has-text('Submit')")` or
    • `page.get_by_role("button", name="Submit")`
- ❗ Do NOT use `button[type='submit']` unless the user **explicitly mentions** the button type.

✅ GENERAL REQUIREMENTS:
- Use `sync_playwright` from `playwright.sync_api`
- Wrap the script in a `def run():` function
- Include `if __name__ == "__main__": run()`
- Use `headless=False` in `browser.launch()`
- Output ONLY valid Python code (no explanation, markdown, or comments)
"""

    result = llm.invoke(context)
    code = result.content.strip()

    # --- Remove markdown code block if present
    if code.startswith("```"):
        code = re.sub(r"^```python\s*|\s*```$", "", code.strip(), flags=re.DOTALL)

    with open("test.py", "w", encoding="utf-8") as f:
        f.write(code)

    return {"playwright_script": code}



# -------- helper: ask LLM to repair the script ------------------
import re

def repair_script(broken_code: str, error_log: str) -> str:
    fix_prompt = f"""
You are a senior Python + Playwright engineer.

The following script threw an error during execution.

### Script:
```python
{broken_code}
Error:
{error_log}

Please fix the script. Keep it runnable using sync_playwright, with a def run() and the if __name__ == "__main__": run() block.

Return ONLY the full corrected code inside a single Python code block (python ... ).
"""
    reply = llm.invoke(fix_prompt)
    if not reply or not getattr(reply, "content", "").strip():
        print("⚠️ LLM did not return a valid fix. Skipping.")
        return broken_code  # fallback

    # Extract the first Python code block
    match = re.search(r"```(?:python)?\s*(.*?)```", reply.content, re.DOTALL)
    if match:
        return match.group(1).strip()

    return reply.content.strip()


# --- Step 4: Execute the Playwright Script ---
def execute_script(state: State):
    print("🚀 Running Playwright script with retries...")
    script_path = "test.py"
    code = state["playwright_script"]
    retries = 3
    for attempt in range(1, retries + 1):
        print(f"\n🟡 Attempt {attempt}/{retries}")
        with open(script_path, "w", encoding="utf-8") as f:
            f.write(code)

        result = subprocess.run(
            ["python", script_path],
            capture_output=True,
            text=True,
            timeout=120
        )
        output = result.stdout + result.stderr

        if result.returncode == 0:
            print("✅ Success!")
            return {"execution_result": f"✅ Success on attempt {attempt}:\n{output}"}

        print("❌ Script failed — asking LLM to fix it...")
        code = repair_script(code, output)

    return {"execution_result": f"❌ Failed after {retries} retries.\nLast error:\n{output}"}



# --- Add Nodes to Graph ---
graph_builder.add_node("crawl", crawl_node)
graph_builder.add_node("get_instruction", get_instruction)
graph_builder.add_node("generate_script", generate_script)
graph_builder.add_node("execute_script", execute_script)

graph_builder.add_edge(START, "crawl")
graph_builder.add_edge("crawl", "get_instruction")
graph_builder.add_edge("get_instruction", "generate_script")
graph_builder.add_edge("generate_script", "execute_script")
graph_builder.add_edge("execute_script", END)

graph = graph_builder.compile()


# --- Run Everything ---
if __name__ == "__main__":
    input_state = {
        "url": "https://practicetestautomation.com/practice-test-login/",
        "messages": []
    }

    final_state = graph.invoke(input_state)
    print("\n📄 Final Execution Output:\n")
    print(final_state["execution_result"])
