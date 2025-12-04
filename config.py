"""Configuration management for ServiceNow Report Extraction Agent."""
import os
from pathlib import Path
from dotenv import load_dotenv
from pydantic import BaseModel, Field

# Load environment variables from .env file
load_dotenv()


class Config(BaseModel):
    """Application configuration."""
    
    snow_url: str = Field(..., description="ServiceNow instance URL")
    snow_username: str = Field(..., description="ServiceNow username")
    snow_password: str = Field(..., description="ServiceNow password")
    retry_attempts: int = Field(default=3, description="Number of retry attempts for failed operations")
    retry_delay: float = Field(default=2.0, description="Delay between retry attempts in seconds")
    download_folder: str = Field(default="", description="Download folder path (empty for default)")
    headless: bool = Field(default=False, description="Run browser in headless mode")
    timeout: int = Field(default=30000, description="Default timeout for operations in milliseconds")
    
    @classmethod
    def from_env(cls) -> "Config":
        """Create configuration from environment variables."""
        return cls(
            snow_url=os.getenv("SNOW_URL", ""),
            snow_username=os.getenv("SNOW_USERNAME", ""),
            snow_password=os.getenv("SNOW_PASSWORD", ""),
            retry_attempts=int(os.getenv("RETRY_ATTEMPTS", "3")),
            retry_delay=float(os.getenv("RETRY_DELAY", "2.0")),
            download_folder=os.getenv("DOWNLOAD_FOLDER", ""),
            headless=os.getenv("HEADLESS", "false").lower() == "true",
            timeout=int(os.getenv("TIMEOUT", "30000")),
        )
    
    def validate(self) -> None:
        """Validate configuration."""
        if not self.snow_url:
            raise ValueError("SNOW_URL environment variable is required")
        if not self.snow_username:
            raise ValueError("SNOW_USERNAME environment variable is required")
        if not self.snow_password:
            raise ValueError("SNOW_PASSWORD environment variable is required")

