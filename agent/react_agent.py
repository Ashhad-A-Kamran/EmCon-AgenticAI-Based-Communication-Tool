from langgraph.graph import StateGraph, END, START
from langchain_core.messages import HumanMessage, AIMessage
from dotenv import load_dotenv, find_dotenv
import json
from typing import TypedDict
from langchain.schema import HumanMessage, AIMessage
from langgraph.graph.message import add_messages
from langchain_openai import ChatOpenAI
from typing import Optional, Literal
from typing import Annotated
from json_repair import repair_json
import logger
from typing import List
from mcp.types import Tool 
from pydantic import BaseModel, ValidationError
from pprint import pprint
import os

load_dotenv(find_dotenv())

PROMPT_TEMPLATE_PATH = "./prompt.md"

llm = ChatOpenAI(
    model="gpt-4o-mini",   # or "gpt-4", "gpt-4o", "gpt-3.5-turbo"
    temperature=0.7,
    api_key=os.getenv("OPENAI_API_KEY")
)

def read_file(path: str) -> Optional[str]:
    """
    Reads the content of a markdown file and returns it as a text object.

    Args:
        path (str): The path to the markdown file.

    Returns:
        Optional[str]: The content of the file as a string, or None if the file could not be read.
    """
    try:
        with open(path, 'r', encoding='utf-8') as file:
            content: str = file.read()
        return content
    except FileNotFoundError:
        logger.info(f"File not found: {path}")
        return None
    except Exception as e:
        logger.info(f"Error reading file: {e}")
        return None


def is_valid_llm_output(data: dict) -> bool:
    try:
        obj = LLMOutput.model_validate(data)
        return True
    except ValidationError:
        return False

class Action(BaseModel):
    name: Literal['google_calendar_meet_create', 'gmail_send_email', 'drive_get_drive_file', 'drive_list_all_drive_files', 'date_date_extract', 'doc__generate_report_doc']
    reason: str
    input: Optional[str] = None


class LLMOutput(BaseModel):
    thought: str
    action: Optional[Action] = None
    answer: Optional[str] = None

class SenderInfo(TypedDict):
    name: str
    designation: str
    email: str
    

class State(TypedDict):
    messages: Annotated[list, add_messages]
    sender: SenderInfo
    template: str
    tools: List[Tool]
    tool_to_call: Optional[str]
    tool_input: Optional[str]
    plan: dict
    error: Optional[str]
    retries: int
    response: str

class ReactAgent:

    def __init__(self, llm, tools, client):
        self.llm = llm
        self.tools = tools
        self.query = ""
        self.template = self._load_template()
        self.graph = self._build_langgraph()
        self.client = client
        

    def _load_template(self) -> str:
        """
        Loads the prompt template from a file.

        Returns:
            str: The content of the prompt template file.
        """
        return read_file(PROMPT_TEMPLATE_PATH)
    
    def _get_history(self, state: State) -> list:
        """
        Retrieves the conversation history.

        Returns:
            list: list of history messages.
        """
        return state["messages"]
    
    def _think(self, state: State) -> State:

        query = state.get("query", "")
        history = self._get_history(state)

        prompt = self.template.format(
            query=query,
            history=history,
            tools=self.tools
        )

        response = self.llm.invoke(prompt)
        state["messages"].append(AIMessage(content=response.content))

        state["tool_to_call"] = None
        state["tool_input"] = None

        return state
    
    def _decide(self, state: State) -> State:
        last_msg = state["messages"][-1]
        content = last_msg.content if isinstance(last_msg, AIMessage) else str(last_msg)

        try:
            
            repaired = repair_json(content)
            parsed = json.loads(repaired)
            # print("@@@@@@@INPUT")
            # print(parsed)

            if is_valid_llm_output(parsed):
                # If tool action is proposed
                if "action" in parsed and parsed["action"].get("name", "").lower() != "none":
                    state["tool_to_call"] = parsed["action"]["name"]
                    state["tool_input"] = parsed["action"].get("input", state.get("query", ""))
                    state["plan"] = parsed  # keep full reasoning/action for traceability

                # If final answer is given
                elif "answer" in parsed:
                    state["response"] = parsed["answer"]
                    state["plan"] = parsed

                else:
                    state["error"] = "Decide: JSON parsed but neither action nor answer found."
            
        except json.JSONDecodeError:
            # If parsing fails, fallback to safe state
            state["error"] = f"Decide: Could not parse LLM output as JSON.\nOutput was:\n{content}"

        return state

    async def _act(self, state: State) -> State:
        try:
            action = state.get("plan", {}).get("action", None)
            if not action:
                state["error"] = "Act: No action found in plan."
                return state

            tool_name = action.get("name")
            tool_input = action.get("input", "")

            if tool_name not in self.tools:
                state["error"] = f"Act: Unknown tool '{tool_name}'"
                return state

            if type(tool_input) == str:
                tool_result = await self.client.call_tool(tool_name, {"parameters": json.loads(tool_input)})
            if type(tool_input) == dict:
                tool_result = await self.client.call_tool(tool_name, {"parameters": tool_input})

            # print("@@@@@@@@@@@@@@OUTPUT")
            # print(tool_result)
            # Store execution result
            state["execution_result"] = tool_result

            # Append observation back into messages so LLM can reason over it
            observation_msg = AIMessage(
                content=f"Observation from {tool_name}: {tool_result}"
            )
            state["messages"].append(observation_msg)

        except Exception as e:
            state["error"] = f"Act error: {e}"

        return state
    
    def _build_langgraph(self):
        builder = StateGraph(State)

        builder.add_node("think", self._think)
        builder.add_node("decide", self._decide)
        builder.add_node("act", self._act)

        builder.add_edge(START, "think")
        builder.add_edge("think", "decide")
        
        def decide_edge(state: State):
            if state.get("response"):  # Final answer given
                return END
            if state.get("error"):     # Any error occurred
                return END
            if state.get("tool_to_call"):  # Need to use a tool
                return "act"
            return "think"  # Retry thinking if neither action nor answer is present    

        builder.add_conditional_edges("decide", decide_edge)
        builder.add_edge("act", "think")

        return builder.compile()
    
   
    async def run(self, query: str, sender: SenderInfo, init_state: dict = None) -> State:
        if init_state is None:
            init_state = {
                "messages": [HumanMessage(content=query)],
                "sender": sender,
                "template": self.template,
                "tools": self.tools,
                "tool_to_call": None,
                "tool_input": None,
                "plan": {},
                "execution_result": None,
                "error": None,
                "response": None,
                "retries": 0,
                "query": query,
            }

        return await self.graph.ainvoke(init_state)