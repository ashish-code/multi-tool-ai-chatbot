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
from typing import Dict, List, Any

# Load environment variables
load_dotenv('.env')

# Initialize OpenAI
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

def initialize_resources():
    """Initialize all required resources"""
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

def create_workflow(resources: Dict[str, Any]):
    """Create the agent workflow with all required nodes"""
    workflow = Graph()
    
    # Define nodes as regular functions that return strings
    def start_node(query: str) -> str:
        """Initial node that just passes through the query"""
        return query
    
    def employee_agent(query: str) -> str:
        try:
            result = resources["employee_agent"].invoke({"input": query})
            return result["output"]
        except Exception as e:
            return f"Error retrieving employee data: {str(e)}"

    def project_agent(query: str) -> str:
        try:
            result = resources["project_agent"].invoke({"input": query})
            return result["output"]
        except Exception as e:
            return f"Error retrieving project data: {str(e)}"

    def document_agent(query: str) -> str:
        try:
            docs = resources["retriever"].get_relevant_documents(query)
            return "\n\n".join(d.page_content for d in docs)
        except Exception as e:
            return f"Error searching documents: {str(e)}"

    def web_agent(query: str) -> str:
        try:
            return resources["search"].run(query)
        except Exception as e:
            return f"Error performing web search: {str(e)}"

    def end_node(result: str) -> str:
        """Final node that returns the processed result"""
        return result

    # Add all required nodes to workflow
    workflow.add_node("start", start_node)
    workflow.add_node("employee", employee_agent)
    workflow.add_node("project", project_agent)
    workflow.add_node("documents", document_agent)
    workflow.add_node("web", web_agent)
    workflow.add_node("end", end_node)
    
    # Simplified router function
    def route(query: str) -> str:
        query = query.lower()
        if any(term in query for term in ["employee", "staff", "team"]):
            return "employee"
        elif any(term in query for term in ["project", "initiative"]):
            return "project"
        elif any(term in query for term in ["document", "report", "file"]):
            return "documents"
        elif any(term in query for term in ["web", "search", "research"]):
            return "web"
        return "employee"  # Default fallback

    # Configure all edges
    workflow.add_conditional_edges(
        "start",
        route,
        {
            "employee": "employee",
            "project": "project",
            "documents": "documents",
            "web": "web"
        }
    )
    
    # Connect all agent nodes to the end node
    for node in ["employee", "project", "documents", "web"]:
        workflow.add_edge(node, "end")
    
    # Set entry and exit points
    workflow.set_entry_point("start")
    workflow.set_finish_point("end")
    
    return workflow.compile()

def create_chat_interface(workflow):
    """Create a robust chat interface"""
    def respond(message: str, history: List[List[str]]) -> str:
        try:
            response = workflow.invoke(message)
            return str(response)  # Ensure we always return a string
        except Exception as e:
            return "I encountered an issue processing your request. Please try again."

    return gr.ChatInterface(
        respond,
        examples=[
            "Who are the team members of PROJ-001?",
            "What's the current status of Project Alpha?",
            "Find employees with Python skills",
            "Search for industry benchmarks on AI projects"
        ],
        title="Corporate Knowledge Assistant",
        description="Ask about employees, projects, or company documents",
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