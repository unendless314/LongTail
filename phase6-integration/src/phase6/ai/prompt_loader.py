"""
Prompt Template Loader

Loads and renders Jinja2 prompt templates for AI processing.
"""
import os
from pathlib import Path
from typing import Dict, Any, Optional
import yaml
from jinja2 import Environment, FileSystemLoader, Template
import logging

logger = logging.getLogger(__name__)


class PromptLoader:
    """
    Loads and renders Jinja2 prompt templates from the prompts directory.
    """
    
    def __init__(self, prompts_dir: Optional[str] = None):
        """
        Initialize prompt loader.
        
        Args:
            prompts_dir: Path to prompts directory. Defaults to env var PROMPTS_DIR or 'config/prompts'
        """
        self.prompts_dir = Path(prompts_dir or os.getenv("PROMPTS_DIR", "config/prompts"))
        
        if not self.prompts_dir.exists():
            raise ValueError(f"Prompts directory not found: {self.prompts_dir}")
        
        # Initialize Jinja2 environment
        self.env = Environment(
            loader=FileSystemLoader(str(self.prompts_dir)),
            trim_blocks=True,
            lstrip_blocks=True
        )
        
        logger.info(f"PromptLoader initialized with directory: {self.prompts_dir}")
    
    def load_template(self, template_name: str) -> Template:
        """
        Load a Jinja2 template file.
        
        Args:
            template_name: Name of template file (e.g., 'step1_title_filter.prompt.j2')
            
        Returns:
            Jinja2 Template object
        """
        try:
            template = self.env.get_template(template_name)
            logger.debug(f"Loaded template: {template_name}")
            return template
        except Exception as e:
            logger.error(f"Failed to load template {template_name}: {str(e)}")
            raise
    
    def render_template(self, template_name: str, context: Dict[str, Any]) -> str:
        """
        Load and render a template with context variables.
        
        Args:
            template_name: Name of template file
            context: Dictionary of variables for template rendering
            
        Returns:
            Rendered template as string
        """
        template = self.load_template(template_name)
        
        try:
            rendered = template.render(**context)
            logger.debug(f"Rendered template {template_name} with context keys: {list(context.keys())}")
            return rendered
        except Exception as e:
            logger.error(f"Failed to render template {template_name}: {str(e)}")
            raise
    
    def parse_template_metadata(self, template_name: str) -> Dict[str, Any]:
        """
        Parse YAML front matter from template file.
        
        Args:
            template_name: Name of template file
            
        Returns:
            Dictionary of metadata from YAML front matter
        """
        template_path = self.prompts_dir / template_name
        
        if not template_path.exists():
            raise FileNotFoundError(f"Template file not found: {template_path}")
        
        try:
            with open(template_path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # Check for YAML front matter
            if content.startswith('---\n'):
                parts = content.split('---\n', 2)
                if len(parts) >= 2:
                    yaml_content = parts[1]
                    metadata = yaml.safe_load(yaml_content)
                    return metadata or {}
            
            return {}
            
        except Exception as e:
            logger.error(f"Failed to parse metadata from {template_name}: {str(e)}")
            return {}
    
    def get_step1_template(self) -> str:
        """Get Step 1 template name from environment."""
        return os.getenv("PROMPT_STEP1_TEMPLATE", "step1_title_filter.prompt.j2")
    
    def get_step3_template(self) -> str:
        """Get Step 3 template name from environment."""
        return os.getenv("PROMPT_STEP3_TEMPLATE", "step3_project_analysis.prompt.j2")
    
    def render_step1_prompt(self, context: Dict[str, Any]) -> str:
        """
        Render Step 1 title filtering prompt.
        
        Args:
            context: Template context with variables like run_id, threshold, etc.
            
        Returns:
            Rendered prompt string
        """
        template_name = self.get_step1_template()
        
        # Add default context values
        default_context = {
            "relevance_threshold": 7,
            "processing_mode": "balanced",
            "input_tz_fallback": "+00:00",
            "urgency_list": "breaking\nlaunch\nfunding\nupdate\nnormal"
        }
        default_context.update(context)
        
        return self.render_template(template_name, default_context)
    
    def render_step3_prompt(self, context: Dict[str, Any]) -> str:
        """
        Render Step 3 project analysis prompt.
        
        Args:
            context: Template context with variables
            
        Returns:
            Rendered prompt string
        """
        template_name = self.get_step3_template()
        return self.render_template(template_name, context)
    
    def list_templates(self) -> list:
        """
        List all available template files.
        
        Returns:
            List of template file names
        """
        try:
            templates = []
            for file_path in self.prompts_dir.glob("*.j2"):
                templates.append(file_path.name)
            
            logger.debug(f"Found {len(templates)} templates: {templates}")
            return sorted(templates)
            
        except Exception as e:
            logger.error(f"Failed to list templates: {str(e)}")
            return []
    
    def validate_template(self, template_name: str) -> Dict[str, Any]:
        """
        Validate template syntax and metadata.
        
        Args:
            template_name: Name of template to validate
            
        Returns:
            Validation result with success flag and details
        """
        result = {"success": False, "errors": [], "warnings": [], "metadata": {}}
        
        try:
            # Check if file exists
            template_path = self.prompts_dir / template_name
            if not template_path.exists():
                result["errors"].append(f"Template file not found: {template_name}")
                return result
            
            # Parse metadata
            try:
                metadata = self.parse_template_metadata(template_name)
                result["metadata"] = metadata
                
                # Check required metadata fields
                if "prompt_name" not in metadata:
                    result["warnings"].append("Missing prompt_name in metadata")
                if "prompt_version" not in metadata:
                    result["warnings"].append("Missing prompt_version in metadata")
                    
            except Exception as e:
                result["errors"].append(f"Metadata parsing failed: {str(e)}")
            
            # Test template loading
            try:
                template = self.load_template(template_name)
                
                # Test rendering with minimal context
                test_context = {"run_id": "test", "threshold": 7}
                template.render(**test_context)
                
                result["success"] = True
                
            except Exception as e:
                result["errors"].append(f"Template loading/rendering failed: {str(e)}")
            
        except Exception as e:
            result["errors"].append(f"Validation failed: {str(e)}")
        
        return result