"""CrewAI agent for ServiceNow report extraction."""
from crewai import Agent
from tools.playwright_tools import PlaywrightTools


def create_snow_agent(playwright_tools: PlaywrightTools) -> Agent:
    """Create the ServiceNow report extraction agent."""
    
    agent = Agent(
        role="ServiceNow Report Extraction Specialist",
        goal="Extract incident reports from ServiceNow by automating the complete workflow from login to Excel export",
        backstory="""You are an expert in ServiceNow automation and report generation. 
        You have deep knowledge of ServiceNow's interface, navigation patterns, and report builder.
        Your expertise includes:
        - Automating login and navigation in ServiceNow
        - Creating and configuring reports using the report builder
        - Exporting reports in various formats
        - Handling dynamic web interfaces and waiting for page loads
        - Error recovery and retry mechanisms
        
        You work methodically, ensuring each step completes successfully before moving to the next.
        You are patient and thorough, always waiting for pages to fully load and elements to be ready.""",
        verbose=True,
        allow_delegation=False,
        tools=[],  # Tools will be passed directly to tasks
    )
    
    return agent

