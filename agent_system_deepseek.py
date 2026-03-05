from langgraph.graph import Graph
from langchain_community.tools import DuckDuckGoSearchRun
from langchain_experimental.agents.agent_toolkits import create_pandas_dataframe_agent
from langchain.text_splitter import CharacterTextSplitter
from langchain_community.document_loaders import TextLoader, PyPDFLoader
from langchain_community.vectorstores import FAISS
from langchain_core.messages import HumanMessage, AIMessage
from langchain_community.embeddings import HuggingFaceEmbeddings  # Changed from OpenAIEmbeddings
from datetime import datetime
import pandas as pd
import gradio as gr
import os
from dotenv import load_dotenv
from pydantic import BaseModel
from typing import Any
import requests

# Load environment variables
load_dotenv('.env')

# DeepSeek API configuration
DEEPSEEK_API_URL = "https://api.deepseek.com/v1/chat/completions"
DEEPSEEK_API_KEY = os.getenv("DEEPSEEK_API_KEY")

class DeepSeekLLM:
    def __init__(self, model="deepseek-chat"):
        self.model = model
        
    def invoke(self, prompt: str) -> str:
        headers = {
            "Authorization": f"Bearer {DEEPSEEK_API_KEY}",
            "Content-Type": "application/json"
        }
        payload = {
            "model": self.model,
            "messages": [{"role": "user", "content": prompt}],
            "temperature": 0.3,
            "max_tokens": 2000
        }
        
        try:
            response = requests.post(DEEPSEEK_API_URL, headers=headers, json=payload)
            response.raise_for_status()
            return response.json()["choices"][0]["message"]["content"]
        except Exception as e:
            raise Exception(f"DeepSeek API error: {str(e)}")

class AgentState(BaseModel):
    messages: list[dict[str, Any]]
    timestamps: dict[str, datetime]
    conflicting_info: dict[str, str]

def initialize_resources():
    """Initialize all required resources with proper error handling"""
    try:
        # Initialize DeepSeek LLM
        llm = DeepSeekLLM()
        
        # Load data with validation
        employee_df = pd.read_excel("employees.xlsx")
        project_df = pd.read_excel("projects.xlsx")
        
        # Load and process documents
        text_loader = TextLoader("employee_profiles.txt")
        pdf_loader = PyPDFLoader("project_reports.pdf")
        text_docs = text_loader.load()
        pdf_docs = pdf_loader.load()
        
        text_splitter = CharacterTextSplitter(
            chunk_size=1000,
            chunk_overlap=200,
            separator="\n"
        )
        split_docs = text_splitter.split_documents(text_docs + pdf_docs)
        
        # Using HuggingFace embeddings instead of OpenAI
        embeddings = HuggingFaceEmbeddings(
            model_name="sentence-transformers/all-mpnet-base-v2",
            model_kwargs={'device': 'cpu'}
        )
        
        vectorstore = FAISS.from_documents(split_docs, embeddings)
        
        return {
            "llm": llm,
            "retriever": vectorstore.as_retriever(search_kwargs={"k": 3}),
            "employee_agent": create_pandas_dataframe_agent(
                llm,
                employee_df,
                verbose=False,
                max_iterations=5
            ),
            "project_agent": create_pandas_dataframe_agent(
                llm,
                project_df,
                verbose=False,
                max_iterations=5
            ),
            "search": DuckDuckGoSearchRun()
        }
    except Exception as e:
        raise RuntimeError(f"Initialization failed: {str(e)}")

def create_agent_workflow(resources: dict[str, Any]):
    """Create and configure the LangGraph workflow"""
    workflow = Graph()
    
    # Define agent nodes
    def employee_agent(state: AgentState) -> AgentState:
        try:
            result = resources["employee_agent"].invoke({"input": state.messages[-1]["content"]})
            return AgentState(
                messages=state.messages + [{"content": result["output"], "type": "ai"}],
                timestamps={**state.timestamps, "employee_data": datetime.now()},
                conflicting_info=state.conflicting_info
            )
        except Exception as e:
            return AgentState(
                messages=state.messages + [{"content": f"Employee query failed: {str(e)}", "type": "error"}],
                timestamps=state.timestamps,
                conflicting_info=state.conflicting_info
            )

    def project_agent(state: AgentState) -> AgentState:
        try:
            result = resources["project_agent"].invoke({"input": state.messages[-1]["content"]})
            return AgentState(
                messages=state.messages + [{"content": result["output"], "type": "ai"}],
                timestamps={**state.timestamps, "project_data": datetime.now()},
                conflicting_info=state.conflicting_info
            )
        except Exception as e:
            return AgentState(
                messages=state.messages + [{"content": f"Project query failed: {str(e)}", "type": "error"}],
                timestamps=state.timestamps,
                conflicting_info=state.conflicting_info
            )

    def document_agent(state: AgentState) -> AgentState:
        try:
            docs = resources["retriever"].get_relevant_documents(state.messages[-1]["content"])
            content = "\n\n".join(d.page_content for d in docs)
            return AgentState(
                messages=state.messages + [{"content": content, "type": "ai"}],
                timestamps={**state.timestamps, "documents": datetime.now()},
                conflicting_info=state.conflicting_info
            )
        except Exception as e:
            return AgentState(
                messages=state.messages + [{"content": f"Document search failed: {str(e)}", "type": "error"}],
                timestamps=state.timestamps,
                conflicting_info=state.conflicting_info
            )

    def web_agent(state: AgentState) -> AgentState:
        try:
            result = resources["search"].run(state.messages[-1]["content"])
            return AgentState(
                messages=state.messages + [{"content": result, "type": "ai"}],
                timestamps={**state.timestamps, "web": datetime.now()},
                conflicting_info=state.conflicting_info
            )
        except Exception as e:
            return AgentState(
                messages=state.messages + [{"content": f"Web search failed: {str(e)}", "type": "error"}],
                timestamps=state.timestamps,
                conflicting_info=state.conflicting_info
            )

    def mcp_resolver(state: AgentState) -> AgentState:
        if not state.conflicting_info:
            return AgentState(
                messages=state.messages + [{"content": "No conflicts to resolve", "type": "info"}],
                timestamps=state.timestamps,
                conflicting_info={}
            )
        latest_source = max(state.timestamps.items(), key=lambda x: x[1])[0]
        return AgentState(
            messages=state.messages + [{"content": f"Conflict resolved using {latest_source}", "type": "info"}],
            timestamps=state.timestamps,
            conflicting_info={}
        )

    # Add all nodes to the workflow
    workflow.add_node("start", lambda state: state)  # Entry point
    workflow.add_node("employee", employee_agent)
    workflow.add_node("project", project_agent)
    workflow.add_node("documents", document_agent)
    workflow.add_node("web", web_agent)
    workflow.add_node("mcp", mcp_resolver)
    workflow.add_node("final", lambda state: state)  # Exit point

    # Define routing logic
    def route_query(state: AgentState) -> str:
        last_msg = state.messages[-1]["content"].lower()
        
        if any(term in last_msg for term in ["employee", "staff", "team"]):
            return "employee"
        elif any(term in last_msg for term in ["project", "initiative"]):
            return "project"
        elif any(term in last_msg for term in ["document", "report", "file"]):
            return "documents"
        elif any(term in last_msg for term in ["web", "search", "research"]):
            return "web"
        elif state.conflicting_info:
            return "mcp"
        else:
            return "final"

    # Configure workflow edges
    workflow.add_conditional_edges(
        "start",
        route_query,
        {
            "employee": "employee",
            "project": "project",
            "documents": "documents",
            "web": "web",
            "mcp": "mcp",
            "final": "final"
        }
    )
    
    # Connect all nodes to the final node
    for node in ["employee", "project", "documents", "web", "mcp"]:
        workflow.add_edge(node, "final")

    workflow.set_entry_point("start")
    workflow.set_finish_point("final")
    
    return workflow.compile()

def create_chat_interface(agent_executor):
    """Create Gradio chat interface"""
    def respond(message: str, history: list[list[str]]) -> str:
        try:
            result = agent_executor.invoke({
                "messages": [{"content": message, "type": "human"}],
                "timestamps": {},
                "conflicting_info": {}
            })
            return result.messages[-1]["content"]
        except Exception as e:
            return f"System error: {str(e)}"

    return gr.ChatInterface(
        respond,
        examples=[
            "Show employees working on PROJ-001",
            "What's the status of Project Gamma?",
            "Find documents about machine learning",
            "Search for AI industry trends"
        ],
        title="Corporate Knowledge Agent (DeepSeek)",
        theme="soft"
    )

if __name__ == "__main__":
    try:
        if not DEEPSEEK_API_KEY:
            raise ValueError("DeepSeek API key not found in .env file")
            
        print("🚀 Initializing system resources...")
        resources = initialize_resources()
        
        print("🔗 Creating agent workflow...")
        agent = create_agent_workflow(resources)
        
        print("💻 Launching interface...")
        interface = create_chat_interface(agent)
        interface.launch(server_name="0.0.0.0", server_port=7860)
    except Exception as e:
        print(f"❌ Failed to start application: {str(e)}")
        raise