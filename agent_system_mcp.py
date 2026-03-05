from langgraph.graph import Graph
from langchain_community.tools import DuckDuckGoSearchRun
from langchain_experimental.agents.agent_toolkits import create_pandas_dataframe_agent
from langchain.text_splitter import CharacterTextSplitter
from langchain_community.document_loaders import TextLoader, PyPDFLoader
from langchain_community.vectorstores import FAISS
from langchain_openai import ChatOpenAI, OpenAIEmbeddings
from datetime import datetime
import pandas as pd
import gradio as gr
import os
from dotenv import load_dotenv
from typing import Dict, List, Any, Tuple

# Load environment variables
load_dotenv('.env')

# Initialize OpenAI
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

def initialize_resources():
    """Initialize all required resources with timestamps"""
    try:
        # Initialize LLM and embeddings
        llm = ChatOpenAI(
            model="gpt-3.5-turbo",
            api_key=OPENAI_API_KEY,
            temperature=0.3
        )
        
        embeddings = OpenAIEmbeddings(
            model="text-embedding-3-small",
            openai_api_key=OPENAI_API_KEY
        )
        
        # Load data
        employee_df = pd.read_excel("employees.xlsx")
        project_df = pd.read_excel("projects.xlsx")
        
        # Process documents
        text_loader = TextLoader("employee_profiles.txt")
        pdf_loader = PyPDFLoader("project_reports.pdf")
        docs = text_loader.load() + pdf_loader.load()
        
        text_splitter = CharacterTextSplitter(
            chunk_size=1000,
            chunk_overlap=200
        )
        split_docs = text_splitter.split_documents(docs)
        vectorstore = FAISS.from_documents(split_docs, embeddings)
        
        return {
            "llm": llm,
            "retriever": vectorstore.as_retriever(),
            "employee_agent": create_pandas_dataframe_agent(llm, employee_df),
            "project_agent": create_pandas_dataframe_agent(llm, project_df),
            "search": DuckDuckGoSearchRun()
        }
    except Exception as e:
        raise RuntimeError(f"Initialization failed: {str(e)}")

class AgentState:
    """Proper state class for the workflow"""
    def __init__(self, query: str, responses: Dict[str, Tuple[str, datetime]] = None):
        self.query = query
        self.responses = responses or {}

def create_workflow(resources: Dict[str, Any]):
    """Create the agent workflow with MCP functionality"""
    workflow = Graph()
    
    # Define nodes
    def start_node(state: AgentState) -> AgentState:
        """Initial node that prepares the state"""
        return state
    
    def employee_agent(state: AgentState) -> AgentState:
        try:
            result = resources["employee_agent"].invoke({"input": state.query})
            state.responses["employee"] = (result["output"], datetime.now())
        except Exception as e:
            state.responses["employee"] = (f"Error: {str(e)}", datetime.now())
        return state

    def project_agent(state: AgentState) -> AgentState:
        try:
            result = resources["project_agent"].invoke({"input": state.query})
            state.responses["project"] = (result["output"], datetime.now())
        except Exception as e:
            state.responses["project"] = (f"Error: {str(e)}", datetime.now())
        return state

    def document_agent(state: AgentState) -> AgentState:
        try:
            docs = resources["retriever"].get_relevant_documents(state.query)
            content = "\n\n".join(d.page_content for d in docs)
            state.responses["documents"] = (content, datetime.now())
        except Exception as e:
            state.responses["documents"] = (f"Error: {str(e)}", datetime.now())
        return state

    def web_agent(state: AgentState) -> AgentState:
        try:
            result = resources["search"].run(state.query)
            state.responses["web"] = (result, datetime.now())
        except Exception as e:
            state.responses["web"] = (f"Error: {str(e)}", datetime.now())
        return state

    def mcp_resolver(state: AgentState) -> AgentState:
        """Multi-Agent Consensus Protocol implementation"""
        if not state.responses:
            state.responses["consensus"] = ("No responses to evaluate", datetime.now())
            return state
            
        # Find the most recent valid response
        valid_responses = {k: v for k, v in state.responses.items() if not v[0].startswith("Error")}
        
        if not valid_responses:
            state.responses["consensus"] = ("No valid responses available", datetime.now())
            return state
            
        # Get the most recent response by timestamp
        latest_source, (response, timestamp) = max(
            valid_responses.items(),
            key=lambda item: item[1][1]
        )
        
        state.responses["consensus"] = (
            f"CONSENSUS REACHED using {latest_source}:\n{response}",
            datetime.now()
        )
        return state

    def end_node(state: AgentState) -> Dict:
        """Prepare final output from all responses"""
        return {
            "query": state.query,
            "responses": state.responses,
            "final_output": state.responses.get("consensus", ("No consensus reached", None))[0]
        }

    # Add all nodes to workflow
    workflow.add_node("start", start_node)
    workflow.add_node("employee", employee_agent)
    workflow.add_node("project", project_agent)
    workflow.add_node("documents", document_agent)
    workflow.add_node("web", web_agent)
    workflow.add_node("mcp", mcp_resolver)
    workflow.add_node("end", end_node)
    
    # Define routing logic
    def route(state: AgentState) -> str:
        query = state.query.lower()
        
        # First determine which agents to consult
        agents_to_consult = []
        
        if any(term in query for term in ["employee", "staff", "team"]):
            agents_to_consult.append("employee")
        if any(term in query for term in ["project", "initiative"]):
            agents_to_consult.append("project")
        if any(term in query for term in ["document", "report", "file"]):
            agents_to_consult.append("documents")
        if any(term in query for term in ["web", "search", "research"]):
            agents_to_consult.append("web")
            
        # Default to consulting all agents if none specifically requested
        if not agents_to_consult:
            agents_to_consult = ["employee", "project", "documents", "web"]
            
        # Special case for conflict resolution queries
        if "conflict" in query or "discrepancy" in query:
            return "mcp"
            
        # Route to the first agent in the list
        return agents_to_consult[0] if agents_to_consult else "mcp"

    # Configure workflow edges
    workflow.add_conditional_edges(
        "start",
        lambda state: route(state),
        {
            "employee": "employee",
            "project": "project",
            "documents": "documents",
            "web": "web",
            "mcp": "mcp"
        }
    )
    
    # Connect all agent nodes to MCP resolver
    for node in ["employee", "project", "documents", "web"]:
        workflow.add_edge(node, "mcp")
    
    # Connect MCP to end node
    workflow.add_edge("mcp", "end")
    
    # Set entry and exit points
    workflow.set_entry_point("start")
    workflow.set_finish_point("end")
    
    return workflow.compile()

def create_chat_interface(workflow):
    """Create chat interface with proper state initialization"""
    def respond(message: str, history: List[List[str]] = None):
        """Handle chat queries with proper state initialization"""
        try:
            # Create initial state properly
            initial_state = AgentState(query=message)
            
            # Execute the workflow
            result = workflow.invoke(initial_state)
            
            # Format the output with MCP results
            output = []
            output.append(f"🔍 Query: {result['query']}")
            output.append("\n📊 Responses:")
            
            for agent, (response, timestamp) in result["responses"].items():
                output.append(f"\n{agent.upper()} ({timestamp.strftime('%H:%M:%S')}):")
                output.append(f"{response}")
            
            output.append("\n🎯 FINAL CONSENSUS:")
            output.append(result["final_output"])
            
            return "\n".join(output)
            
        except Exception as e:
            return f"System error: {str(e)}"

    return gr.ChatInterface(
        respond,
        examples=[
            "Show employees working on PROJ-001",
            "What's the current status of Project Alpha?",
            "There's a conflict in project reports",
            "Find discrepancies in employee project assignments"
        ],
        title="Corporate Knowledge Assistant with MCP",
        description="Ask about employees, projects, or resolve conflicts",
        theme="soft"
    )

if __name__ == "__main__":
    try:
        print("🚀 Initializing resources...")
        resources = initialize_resources()
        
        print("🔗 Creating workflow...")
        workflow = create_workflow(resources)
        
        print("💻 Launching interface...")
        interface = create_chat_interface(workflow)
        interface.launch()
    except Exception as e:
        print(f"❌ Failed to start: {str(e)}")